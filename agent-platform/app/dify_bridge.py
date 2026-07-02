from typing import Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from .auth import Principal, principal
from .memory import RecallIn, recall_long_memory
from .prompts import RenderIn, render_prompt
from .rag import SearchIn, search
from .tools import invoke_registered_tool


router = APIRouter(prefix="/dify", tags=["dify-node-bridge"])


class DifyToolPayload(BaseModel):
    arguments: dict[str, Any] | None = None


@router.post("/tools/{name}")
async def call_tool_from_dify(
    name: str,
    payload: dict[str, Any],
    request: Request,
    user: Principal = Depends(principal),
):
    # Dify HTTP Request node can send either {"arguments": {...}} or the raw args directly.
    arguments = payload.get("arguments") if isinstance(payload, dict) and "arguments" in payload else payload
    return await invoke_registered_tool(name, arguments or {}, request, user)


@router.post("/rag/search")
async def search_rag_from_dify(payload: SearchIn, user: Principal = Depends(principal)):
    return await search(payload, user)


@router.post("/memory/recall")
async def recall_memory_from_dify(payload: RecallIn, user: Principal = Depends(principal)):
    return await recall_long_memory(payload, user)


@router.post("/prompts/{prompt_key}/render")
async def render_prompt_from_dify(prompt_key: str, payload: RenderIn, user: Principal = Depends(principal)):
    return await render_prompt(prompt_key, payload, user)
