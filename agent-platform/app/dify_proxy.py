import time
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from . import store
from .auth import Principal, principal, require_role
from .dify_adapters import (
    DifyApplicationAdapter,
    DifyBinding,
    DifyChatAdapter,
    DifyRouteAdapter,
    DifyWorkflowAdapter,
)
from .dify_client import DifyAPIError, response_cost_ms


router = APIRouter(prefix="/agents", tags=["dify-integration"])


class BindDifyAppIn(BaseModel):
    agent_id: str = Field(..., description="Your platform agent id")
    dify_app_id: str = Field(..., description="Dify app id, used for editor routing")
    dify_api_key: str = Field(..., description="Dify app API key, stored server side only")
    mode: Literal["workflow", "chat"] = "workflow"


class RunIn(BaseModel):
    inputs: dict[str, Any] = {}
    query: str | None = None
    conversation_id: str | None = None
    response_mode: Literal["streaming", "blocking"] = "streaming"
    files: list[dict[str, Any]] | None = None
    user: str | None = None
    auto_generate_name: bool | None = None


class StopIn(BaseModel):
    task_id: str


def get_binding(agent_id: str, user: Principal) -> DifyBinding:
    with store.connect() as db:
        row = db.execute(
            "select * from published_agent where tenant_id=? and agent_id=? and enabled=1",
            (user.tenant_id, agent_id),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="agent is not bound to a Dify app")
    return DifyBinding.from_row(row)


def dify_error(exc: DifyAPIError) -> HTTPException:
    return HTTPException(
        status_code=502,
        detail={
            "message": str(exc),
            "dify_status_code": exc.status_code,
            "dify_body": exc.body,
        },
    )


@router.post("/bind")
async def bind_dify_app(payload: BindDifyAppIn, user: Principal = Depends(principal)):
    require_role(user, "developer")
    with store.connect() as db:
        db.execute(
            """
            insert into published_agent(tenant_id,agent_id,dify_app_id,dify_api_key,mode,created_at)
            values(?,?,?,?,?,?)
            on conflict(tenant_id,agent_id) do update set
              dify_app_id=excluded.dify_app_id,
              dify_api_key=excluded.dify_api_key,
              mode=excluded.mode,
              enabled=1
            """,
            (user.tenant_id, payload.agent_id, payload.dify_app_id, payload.dify_api_key, payload.mode, store.now()),
        )
    store.audit(
        user.tenant_id,
        user.user_id,
        "agent.dify.bind",
        payload.agent_id,
        {"dify_app_id": payload.dify_app_id, "mode": payload.mode},
    )
    return {
        "ok": True,
        "agent_id": payload.agent_id,
        "mode": payload.mode,
        "workflow_editor_url": DifyRouteAdapter().workflow_editor_url(
            DifyBinding(user.tenant_id, payload.agent_id, payload.dify_app_id, payload.dify_api_key, payload.mode)
        ),
    }


@router.post("/publish")
async def publish_agent(payload: BindDifyAppIn, user: Principal = Depends(principal)):
    return await bind_dify_app(payload, user)


@router.get("")
async def list_agents(user: Principal = Depends(principal)):
    with store.connect() as db:
        rows = db.execute(
            """
            select agent_id,dify_app_id,mode,enabled,created_at from published_agent
            where tenant_id=? order by id desc
            """,
            (user.tenant_id,),
        ).fetchall()
    return {"agents": [dict(r) for r in rows]}


@router.get("/{agent_id}")
async def get_agent(agent_id: str, user: Principal = Depends(principal)):
    binding = get_binding(agent_id, user)
    return {
        "agent_id": binding.agent_id,
        "dify_app_id": binding.dify_app_id,
        "mode": binding.mode,
        "workflow_editor_url": DifyRouteAdapter().workflow_editor_url(binding),
    }


@router.delete("/{agent_id}/bind")
async def unbind_agent(agent_id: str, user: Principal = Depends(principal)):
    require_role(user, "developer")
    with store.connect() as db:
        db.execute(
            "update published_agent set enabled=0 where tenant_id=? and agent_id=?",
            (user.tenant_id, agent_id),
        )
    store.audit(user.tenant_id, user.user_id, "agent.dify.unbind", agent_id, {})
    return {"ok": True}


@router.get("/{agent_id}/workflow-editor-url")
async def workflow_editor_url(agent_id: str, user: Principal = Depends(principal)):
    binding = get_binding(agent_id, user)
    return {"url": DifyRouteAdapter().workflow_editor_url(binding)}


@router.get("/{agent_id}/dify/info")
async def dify_info(agent_id: str, user: Principal = Depends(principal)):
    binding = get_binding(agent_id, user)
    try:
        return await DifyApplicationAdapter(binding).info()
    except DifyAPIError as exc:
        raise dify_error(exc) from exc


@router.get("/{agent_id}/dify/parameters")
async def dify_parameters(agent_id: str, user: Principal = Depends(principal)):
    binding = get_binding(agent_id, user)
    try:
        return await DifyApplicationAdapter(binding).parameters()
    except DifyAPIError as exc:
        raise dify_error(exc) from exc


@router.post("/{agent_id}/run")
async def run_agent(agent_id: str, payload: RunIn, request: Request, user: Principal = Depends(principal)):
    binding = get_binding(agent_id, user)
    payload_dict = payload.model_dump(exclude_none=True)
    start = time.perf_counter()

    try:
        if binding.mode == "workflow":
            adapter = DifyWorkflowAdapter(binding)
            if payload.response_mode == "streaming":
                client, resp = await adapter.run_streaming(payload_dict, user.user_id)
                return streaming_response(client, resp, request, user, agent_id, binding.mode, start)
            data = await adapter.run_blocking(payload_dict, user.user_id)
        else:
            if not payload.query:
                raise HTTPException(status_code=400, detail="query is required for chat mode")
            adapter = DifyChatAdapter(binding)
            if payload.response_mode == "streaming":
                client, resp = await adapter.send_streaming(payload_dict, user.user_id)
                return streaming_response(client, resp, request, user, agent_id, binding.mode, start)
            data = await adapter.send_blocking(payload_dict, user.user_id)

        store.span(
            user.tenant_id,
            request.state.trace_id,
            f"dify_{binding.mode}",
            agent_id,
            "ok",
            latency_ms=response_cost_ms(start),
            metadata={"response_mode": payload.response_mode},
        )
        return data
    except DifyAPIError as exc:
        store.span(user.tenant_id, request.state.trace_id, f"dify_{binding.mode}", agent_id, "error", error=repr(exc))
        raise dify_error(exc) from exc


def streaming_response(client, resp, request: Request, user: Principal, agent_id: str, mode: str, start: float):
    async def events():
        first_token_ms = None
        status = "ok"
        error = None
        try:
            async for chunk in resp.aiter_bytes():
                if first_token_ms is None and chunk.strip():
                    first_token_ms = response_cost_ms(start)
                yield chunk
        except Exception as exc:
            status = "error"
            error = repr(exc)
            raise
        finally:
            store.span(
                user.tenant_id,
                request.state.trace_id,
                f"dify_{mode}",
                agent_id,
                status,
                latency_ms=response_cost_ms(start),
                first_token_ms=first_token_ms,
                error=error,
                metadata={"response_mode": "streaming"},
            )
            await resp.aclose()
            await client.aclose()

    return StreamingResponse(events(), media_type="text/event-stream")


@router.post("/{agent_id}/stop")
async def stop_agent_task(agent_id: str, payload: StopIn, user: Principal = Depends(principal)):
    binding = get_binding(agent_id, user)
    try:
        if binding.mode == "workflow":
            data = await DifyWorkflowAdapter(binding).stop(payload.task_id, user.user_id)
        else:
            data = await DifyChatAdapter(binding).stop(payload.task_id, user.user_id)
    except DifyAPIError as exc:
        raise dify_error(exc) from exc

    store.audit(user.tenant_id, user.user_id, "agent.dify.stop", agent_id, {"task_id": payload.task_id})
    return data


@router.get("/{agent_id}/runs/{workflow_run_id}")
async def get_workflow_run_detail(agent_id: str, workflow_run_id: str, user: Principal = Depends(principal)):
    binding = get_binding(agent_id, user)
    if binding.mode != "workflow":
        raise HTTPException(status_code=400, detail="run detail endpoint is only implemented for workflow mode")
    try:
        return await DifyWorkflowAdapter(binding).run_detail(workflow_run_id)
    except DifyAPIError as exc:
        raise dify_error(exc) from exc
