import asyncio
import json
import uuid
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel


router = APIRouter(prefix="/mock-dify/v1", tags=["mock-dify"])


class MockWorkflowRunIn(BaseModel):
    inputs: dict[str, Any] = {}
    response_mode: str = "streaming"
    user: str
    files: list[dict[str, Any]] | None = None


class MockChatIn(BaseModel):
    inputs: dict[str, Any] = {}
    query: str
    response_mode: str = "streaming"
    conversation_id: str = ""
    user: str
    files: list[dict[str, Any]] | None = None


@router.get("/info")
async def info():
    return {
        "name": "Mock Dify App",
        "description": "Local mock used by Agent Platform integration tests",
        "tags": ["mock", "dify"],
    }


@router.get("/parameters")
async def parameters():
    return {
        "opening_statement": "Mock Dify is ready.",
        "suggested_questions": ["Run a workflow", "Send a chat message"],
        "user_input_form": [],
        "file_upload": {"image": {"enabled": False}},
    }


@router.get("/site")
async def site():
    return {"title": "Mock Dify Site", "icon": "", "icon_background": "#2563eb"}


@router.post("/workflows/run")
async def run_workflow(payload: MockWorkflowRunIn):
    workflow_run_id = f"run-{uuid.uuid4().hex[:12]}"
    task_id = f"task-{uuid.uuid4().hex[:12]}"
    answer = f"mock workflow result for inputs={payload.inputs}"

    if payload.response_mode == "blocking":
        return {
            "workflow_run_id": workflow_run_id,
            "task_id": task_id,
            "data": {
                "id": workflow_run_id,
                "workflow_id": "mock-workflow",
                "status": "succeeded",
                "outputs": {"answer": answer},
                "elapsed_time": 0.12,
                "total_tokens": 42,
            },
        }

    async def events():
        chunks = [
            {"event": "workflow_started", "workflow_run_id": workflow_run_id, "task_id": task_id},
            {"event": "node_started", "workflow_run_id": workflow_run_id, "node_id": "llm-1"},
            {"event": "text_chunk", "workflow_run_id": workflow_run_id, "data": {"text": "mock "}},
            {"event": "text_chunk", "workflow_run_id": workflow_run_id, "data": {"text": "workflow result"}},
            {
                "event": "workflow_finished",
                "workflow_run_id": workflow_run_id,
                "task_id": task_id,
                "data": {"status": "succeeded", "outputs": {"answer": answer}},
            },
        ]
        for chunk in chunks:
            yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n".encode("utf-8")
            await asyncio.sleep(0.05)

    return StreamingResponse(events(), media_type="text/event-stream")


@router.post("/chat-messages")
async def chat_messages(payload: MockChatIn):
    message_id = f"msg-{uuid.uuid4().hex[:12]}"
    task_id = f"task-{uuid.uuid4().hex[:12]}"
    conversation_id = payload.conversation_id or f"conv-{uuid.uuid4().hex[:12]}"
    answer = f"mock chat answer: {payload.query}"

    if payload.response_mode == "blocking":
        return {
            "event": "message",
            "message_id": message_id,
            "conversation_id": conversation_id,
            "answer": answer,
            "metadata": {"usage": {"total_tokens": 24}},
        }

    async def events():
        chunks = [
            {"event": "message", "task_id": task_id, "message_id": message_id, "conversation_id": conversation_id, "answer": "mock "},
            {"event": "message", "task_id": task_id, "message_id": message_id, "conversation_id": conversation_id, "answer": "chat answer"},
            {"event": "message_end", "task_id": task_id, "message_id": message_id, "conversation_id": conversation_id, "metadata": {"usage": {"total_tokens": 24}}},
        ]
        for chunk in chunks:
            yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n".encode("utf-8")
            await asyncio.sleep(0.05)

    return StreamingResponse(events(), media_type="text/event-stream")


@router.post("/workflows/tasks/{task_id}/stop")
async def stop_workflow(task_id: str, request: Request):
    return {"result": "success", "task_id": task_id}


@router.post("/chat-messages/{task_id}/stop")
async def stop_chat(task_id: str, request: Request):
    return {"result": "success", "task_id": task_id}


@router.get("/workflows/run/{workflow_run_id}")
async def workflow_run_detail(workflow_run_id: str):
    return {
        "id": workflow_run_id,
        "workflow_id": "mock-workflow",
        "status": "succeeded",
        "outputs": {"answer": "mock workflow detail"},
        "elapsed_time": 0.12,
        "total_tokens": 42,
    }
