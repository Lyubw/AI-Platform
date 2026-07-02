import time
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from jsonschema import validate, ValidationError
from pydantic import BaseModel

from .auth import Principal, principal, require_role
from . import store


router = APIRouter(prefix="/tools", tags=["tools"])


class ToolRegisterIn(BaseModel):
    name: str
    description: str
    schema: dict[str, Any]
    invoke: dict[str, Any]
    allowed_roles: list[str] = ["developer"]
    source: str = "platform"


class ToolCallIn(BaseModel):
    arguments: dict[str, Any]


@router.post("")
async def register_tool(payload: ToolRegisterIn, user: Principal = Depends(principal)):
    require_role(user, "developer")
    with store.connect() as db:
        db.execute(
            """
            insert into tool_registry(
              tenant_id,name,description,schema_json,invoke_json,allowed_roles_json,source,created_at
            ) values(?,?,?,?,?,?,?,?)
            on conflict(tenant_id,name) do update set
              description=excluded.description,
              schema_json=excluded.schema_json,
              invoke_json=excluded.invoke_json,
              allowed_roles_json=excluded.allowed_roles_json,
              source=excluded.source
            """,
            (
                user.tenant_id,
                payload.name,
                payload.description,
                store.dump(payload.schema),
                store.dump(payload.invoke),
                store.dump(payload.allowed_roles),
                payload.source,
                store.now(),
            ),
        )
    store.audit(user.tenant_id, user.user_id, "tool.upsert", payload.name, payload.model_dump())
    return {"ok": True}


@router.get("")
async def list_tools(user: Principal = Depends(principal)):
    with store.connect() as db:
        rows = db.execute(
            "select name,description,schema_json,allowed_roles_json,source,enabled from tool_registry where tenant_id=? and enabled=1",
            (user.tenant_id,),
        ).fetchall()
    return {
        "tools": [
            {
                "name": r["name"],
                "description": r["description"],
                "schema": store.load(r["schema_json"]),
                "allowed_roles": store.load(r["allowed_roles_json"]),
                "source": r["source"],
            }
            for r in rows
        ]
    }


async def invoke_registered_tool(name: str, arguments: dict[str, Any], request: Request, user: Principal):
    with store.connect() as db:
        row = db.execute(
            "select * from tool_registry where tenant_id=? and name=? and enabled=1",
            (user.tenant_id, name),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="tool not found")

    allowed_roles = set(store.load(row["allowed_roles_json"]))
    if not (allowed_roles & user.roles or user.has_role("platform_admin")):
        raise HTTPException(status_code=403, detail="tool permission denied")

    schema = store.load(row["schema_json"])
    try:
        validate(instance=arguments, schema=schema)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=exc.message) from exc

    invoke = store.load(row["invoke_json"])
    start = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=30, trust_env=False) as client:
            resp = await client.request(
                invoke.get("method", "POST"),
                invoke["url"],
                headers=invoke.get("headers", {}),
                json=arguments,
            )
            resp.raise_for_status()
            data = resp.json()
        store.span(
            user.tenant_id,
            request.state.trace_id,
            "tool",
            name,
            "ok",
            latency_ms=int((time.perf_counter() - start) * 1000),
            metadata={"source": row["source"]},
        )
        return {"ok": True, "result": data}
    except Exception as exc:
        store.span(user.tenant_id, request.state.trace_id, "tool", name, "error", error=repr(exc))
        raise HTTPException(status_code=502, detail="tool invocation failed") from exc


@router.post("/{name}/call")
async def call_tool(name: str, payload: ToolCallIn, request: Request, user: Principal = Depends(principal)):
    return await invoke_registered_tool(name, payload.arguments, request, user)
