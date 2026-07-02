import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .auth import Principal, principal, require_role
from . import store
from .tools import ToolRegisterIn, register_tool


router = APIRouter(prefix="/mcp", tags=["mcp"])


class MCPServerIn(BaseModel):
    name: str
    transport: str = "streamable_http"
    endpoint: str
    auth: dict = {}


@router.post("/servers")
async def register_mcp_server(payload: MCPServerIn, user: Principal = Depends(principal)):
    require_role(user, "developer")
    with store.connect() as db:
        db.execute(
            """
            insert into mcp_server(tenant_id,name,transport,endpoint,auth_json,created_at)
            values(?,?,?,?,?,?)
            on conflict(tenant_id,name) do update set
              transport=excluded.transport, endpoint=excluded.endpoint, auth_json=excluded.auth_json
            """,
            (user.tenant_id, payload.name, payload.transport, payload.endpoint, store.dump(payload.auth), store.now()),
        )
    store.audit(user.tenant_id, user.user_id, "mcp.server.upsert", payload.name, payload.model_dump())
    return {"ok": True}


@router.post("/servers/{name}/sync-tools")
async def sync_mcp_tools(name: str, user: Principal = Depends(principal)):
    require_role(user, "developer")
    with store.connect() as db:
        row = db.execute(
            "select * from mcp_server where tenant_id=? and name=? and enabled=1",
            (user.tenant_id, name),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="mcp server not found")

    async with httpx.AsyncClient(timeout=30, trust_env=False) as client:
        resp = await client.get(f"{row['endpoint'].rstrip('/')}/tools", headers=store.load(row["auth_json"]).get("headers", {}))
        resp.raise_for_status()
        tools = resp.json().get("tools", [])

    mirrored = []
    for tool in tools:
        tool_name = f"mcp.{name}.{tool['name']}"
        await register_tool(
            ToolRegisterIn(
                name=tool_name,
                description=tool.get("description", ""),
                schema=tool.get("inputSchema", {"type": "object"}),
                invoke={
                    "method": "POST",
                    "url": f"{row['endpoint'].rstrip('/')}/tools/{tool['name']}/call",
                    "headers": store.load(row["auth_json"]).get("headers", {}),
                },
                allowed_roles=tool.get("allowed_roles", ["developer"]),
                source="mcp",
            ),
            user,
        )
        mirrored.append(tool_name)

    return {"ok": True, "tools": mirrored}
