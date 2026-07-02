from dataclasses import dataclass
from typing import Any

from .config import settings
from .dify_client import DifyClient


@dataclass(frozen=True)
class DifyBinding:
    tenant_id: str
    agent_id: str
    dify_app_id: str
    dify_api_key: str
    mode: str

    @classmethod
    def from_row(cls, row) -> "DifyBinding":
        return cls(
            tenant_id=row["tenant_id"],
            agent_id=row["agent_id"],
            dify_app_id=row["dify_app_id"],
            dify_api_key=row["dify_api_key"],
            mode=row["mode"],
        )


class DifyRouteAdapter:
    def workflow_editor_url(self, binding: DifyBinding) -> str:
        path = settings.dify_workflow_editor_path.format(
            dify_app_id=binding.dify_app_id,
            agent_id=binding.agent_id,
        )
        return f"{settings.dify_web_base}{path}"


class DifyApplicationAdapter:
    def __init__(self, binding: DifyBinding):
        self.binding = binding
        self.client = DifyClient(binding.dify_api_key)

    async def info(self) -> dict[str, Any]:
        return await self.client.get_json("/info")

    async def parameters(self) -> dict[str, Any]:
        return await self.client.get_json("/parameters")

    async def site(self) -> dict[str, Any]:
        return await self.client.get_json("/site")


class DifyWorkflowAdapter:
    def __init__(self, binding: DifyBinding):
        self.binding = binding
        self.client = DifyClient(binding.dify_api_key)

    def build_run_body(self, payload: dict[str, Any], user_id: str) -> dict[str, Any]:
        body: dict[str, Any] = {
            "inputs": payload.get("inputs") or {},
            "response_mode": payload.get("response_mode") or "streaming",
            "user": payload.get("user") or user_id,
        }
        if payload.get("files") is not None:
            body["files"] = payload["files"]
        return body

    async def run_blocking(self, payload: dict[str, Any], user_id: str) -> dict[str, Any]:
        return await self.client.post_json("/workflows/run", self.build_run_body(payload, user_id))

    async def run_streaming(self, payload: dict[str, Any], user_id: str):
        return await self.client.open_stream("/workflows/run", self.build_run_body(payload, user_id))

    async def stop(self, task_id: str, user_id: str) -> dict[str, Any]:
        return await self.client.post_json(f"/workflows/tasks/{task_id}/stop", {"user": user_id})

    async def run_detail(self, workflow_run_id: str) -> dict[str, Any]:
        return await self.client.get_json(f"/workflows/run/{workflow_run_id}")


class DifyChatAdapter:
    def __init__(self, binding: DifyBinding):
        self.binding = binding
        self.client = DifyClient(binding.dify_api_key)

    def build_chat_body(self, payload: dict[str, Any], user_id: str) -> dict[str, Any]:
        body: dict[str, Any] = {
            "inputs": payload.get("inputs") or {},
            "query": payload.get("query") or "",
            "response_mode": payload.get("response_mode") or "streaming",
            "conversation_id": payload.get("conversation_id") or "",
            "user": payload.get("user") or user_id,
        }
        if payload.get("files") is not None:
            body["files"] = payload["files"]
        if payload.get("auto_generate_name") is not None:
            body["auto_generate_name"] = payload["auto_generate_name"]
        return body

    async def send_blocking(self, payload: dict[str, Any], user_id: str) -> dict[str, Any]:
        return await self.client.post_json("/chat-messages", self.build_chat_body(payload, user_id))

    async def send_streaming(self, payload: dict[str, Any], user_id: str):
        return await self.client.open_stream("/chat-messages", self.build_chat_body(payload, user_id))

    async def stop(self, task_id: str, user_id: str) -> dict[str, Any]:
        return await self.client.post_json(f"/chat-messages/{task_id}/stop", {"user": user_id})
