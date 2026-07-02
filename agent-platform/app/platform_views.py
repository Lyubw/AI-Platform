from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from .auth import Principal, principal, require_role
from . import store


router = APIRouter(tags=["platform-console"])


class ModelRouteIn(BaseModel):
    alias: str
    provider: str
    model: str
    priority: int = 100
    rpm_limit: int = 60
    cost_input_per_1k: float = 0
    cost_output_per_1k: float = 0
    fallback_alias: str | None = None


def rows(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    with store.connect() as db:
        return [dict(r) for r in db.execute(sql, params).fetchall()]


def one(sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any]:
    with store.connect() as db:
        row = db.execute(sql, params).fetchone()
        return dict(row) if row else {}


@router.get("/dashboard/summary")
async def dashboard_summary(user: Principal = Depends(principal)):
    tenant = user.tenant_id
    counts = {
        "agents": one("select count(*) as c from published_agent where tenant_id=? and enabled=1", (tenant,)).get("c", 0),
        "tools": one("select count(*) as c from tool_registry where tenant_id=? and enabled=1", (tenant,)).get("c", 0),
        "mcp_servers": one("select count(*) as c from mcp_server where tenant_id=? and enabled=1", (tenant,)).get("c", 0),
        "prompts": one("select count(distinct prompt_key) as c from prompt_version where tenant_id=?", (tenant,)).get("c", 0),
        "skills": one("select count(distinct skill_key) as c from skill_version where tenant_id=?", (tenant,)).get("c", 0),
        "kb_docs": one("select count(distinct doc_id) as c from rag_chunk where tenant_id=?", (tenant,)).get("c", 0),
        "traces": one("select count(*) as c from trace_span where tenant_id=?", (tenant,)).get("c", 0),
    }
    recent_agents = rows(
        """
        select agent_id,dify_app_id,mode,created_at from published_agent
        where tenant_id=? and enabled=1 order by id desc limit 5
        """,
        (tenant,),
    )
    recent_traces = rows(
        """
        select trace_id,span_type,name,status,latency_ms,created_at from trace_span
        where tenant_id=? order by id desc limit 8
        """,
        (tenant,),
    )
    return {"counts": counts, "recent_agents": recent_agents, "recent_traces": recent_traces}


@router.get("/models/routes")
async def list_model_routes(user: Principal = Depends(principal)):
    items = rows(
        """
        select alias,provider,model,priority,rpm_limit,cost_input_per_1k,cost_output_per_1k,fallback_alias,enabled,created_at
        from model_route where tenant_id=? order by alias asc, priority asc
        """,
        (user.tenant_id,),
    )
    if not items:
        items = [
            {
                "alias": "fast-chat",
                "provider": "deepseek",
                "model": "deepseek-chat",
                "priority": 10,
                "rpm_limit": 300,
                "cost_input_per_1k": 0.0002,
                "cost_output_per_1k": 0.0008,
                "fallback_alias": "reasoning",
                "enabled": 1,
            },
            {
                "alias": "reasoning",
                "provider": "openai",
                "model": "gpt-5",
                "priority": 20,
                "rpm_limit": 60,
                "cost_input_per_1k": 0.005,
                "cost_output_per_1k": 0.015,
                "fallback_alias": None,
                "enabled": 1,
            },
        ]
    return {"routes": items}


@router.post("/models/routes")
async def create_model_route(payload: ModelRouteIn, user: Principal = Depends(principal)):
    require_role(user, "developer")
    with store.connect() as db:
        db.execute(
            """
            insert into model_route(
              tenant_id,alias,provider,model,priority,rpm_limit,cost_input_per_1k,cost_output_per_1k,fallback_alias,created_at
            ) values(?,?,?,?,?,?,?,?,?,?)
            on conflict(tenant_id,alias,provider,model) do update set
              priority=excluded.priority,
              rpm_limit=excluded.rpm_limit,
              cost_input_per_1k=excluded.cost_input_per_1k,
              cost_output_per_1k=excluded.cost_output_per_1k,
              fallback_alias=excluded.fallback_alias,
              enabled=1
            """,
            (
                user.tenant_id,
                payload.alias,
                payload.provider,
                payload.model,
                payload.priority,
                payload.rpm_limit,
                payload.cost_input_per_1k,
                payload.cost_output_per_1k,
                payload.fallback_alias,
                store.now(),
            ),
        )
    store.audit(user.tenant_id, user.user_id, "model.route.upsert", payload.alias, payload.model_dump())
    return {"ok": True}


@router.get("/knowledge/bases")
async def list_knowledge_bases(user: Principal = Depends(principal)):
    items = rows(
        """
        select kb_id,count(distinct doc_id) as documents,count(*) as chunks,max(created_at) as updated_at
        from rag_chunk where tenant_id=? group by kb_id order by updated_at desc
        """,
        (user.tenant_id,),
    )
    return {"knowledge_bases": items}


@router.get("/prompts")
async def list_prompts(user: Principal = Depends(principal)):
    items = rows(
        """
        select prompt_key,version,created_by,created_at,metadata_json
        from prompt_version where tenant_id=? order by id desc
        """,
        (user.tenant_id,),
    )
    for item in items:
        item["metadata"] = store.load(item.pop("metadata_json"))
    return {"prompts": items}


@router.get("/skills")
async def list_skills(user: Principal = Depends(principal)):
    items = rows(
        """
        select skill_key,version,created_by,created_at,definition_json
        from skill_version where tenant_id=? order by id desc
        """,
        (user.tenant_id,),
    )
    for item in items:
        item["definition"] = store.load(item.pop("definition_json"))
    return {"skills": items}


@router.get("/mcp/servers")
async def list_mcp_servers(user: Principal = Depends(principal)):
    items = rows(
        """
        select name,transport,endpoint,enabled,created_at from mcp_server
        where tenant_id=? order by id desc
        """,
        (user.tenant_id,),
    )
    return {"servers": items}


@router.get("/observability/traces")
async def list_traces(limit: int = Query(default=50, ge=1, le=200), user: Principal = Depends(principal)):
    items = rows(
        """
        select trace_id,span_type,name,latency_ms,first_token_ms,input_tokens,output_tokens,cost_usd,status,error,metadata_json,created_at
        from trace_span where tenant_id=? order by id desc limit ?
        """,
        (user.tenant_id, limit),
    )
    for item in items:
        item["metadata"] = store.load(item.pop("metadata_json"))
    return {"traces": items}


@router.get("/audit-logs")
async def list_audit_logs(limit: int = Query(default=50, ge=1, le=200), user: Principal = Depends(principal)):
    items = rows(
        """
        select user_id,action,resource,payload_json,created_at from audit_log
        where tenant_id=? order by id desc limit ?
        """,
        (user.tenant_id, limit),
    )
    for item in items:
        item["payload"] = store.load(item.pop("payload_json"))
    return {"audit_logs": items}
