import os
import time
from collections import defaultdict, deque
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

from .auth import Principal, principal
from . import store


router = APIRouter(prefix="/v1", tags=["model-gateway"])

MODEL_ROUTES = {
    "fast-chat": [
        {"provider": "deepseek", "base_url": "https://api.deepseek.com", "api_key_env": "DEEPSEEK_API_KEY", "model": "deepseek-chat"},
        {"provider": "openai", "base_url": "https://api.openai.com", "api_key_env": "OPENAI_API_KEY", "model": "gpt-4.1-mini"},
    ],
    "reasoning": [
        {"provider": "openai", "base_url": "https://api.openai.com", "api_key_env": "OPENAI_API_KEY", "model": "gpt-5"},
    ],
}

MODEL_COST_PER_1K = {
    "fast-chat": {"input": 0.0002, "output": 0.0008},
    "reasoning": {"input": 0.005, "output": 0.015},
}

RATE_LIMITS_PER_MINUTE = {
    "default": 120,
    "fast-chat": 300,
    "reasoning": 60,
}

_buckets: dict[str, deque[float]] = defaultdict(deque)


def check_rate_limit(tenant_id: str, model: str) -> None:
    limit = RATE_LIMITS_PER_MINUTE.get(model, RATE_LIMITS_PER_MINUTE["default"])
    key = f"{tenant_id}:{model}"
    now = time.time()
    bucket = _buckets[key]
    while bucket and now - bucket[0] > 60:
        bucket.popleft()
    if len(bucket) >= limit:
        raise HTTPException(status_code=429, detail="model rate limit exceeded")
    bucket.append(now)


def usage_cost(alias: str, usage: dict[str, Any]) -> float:
    price = MODEL_COST_PER_1K.get(alias, {"input": 0, "output": 0})
    prompt = usage.get("prompt_tokens", 0)
    completion = usage.get("completion_tokens", 0)
    return round(prompt / 1000 * price["input"] + completion / 1000 * price["output"], 8)


async def call_provider(route: dict[str, str], body: dict[str, Any], stream: bool):
    api_key = os.environ.get(route["api_key_env"])
    if not api_key:
        raise RuntimeError(f"missing env {route['api_key_env']}")

    provider_body = {**body, "model": route["model"]}
    client = httpx.AsyncClient(timeout=120)
    req = client.build_request(
        "POST",
        f"{route['base_url'].rstrip('/')}/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=provider_body,
    )
    resp = await client.send(req, stream=stream)
    if resp.status_code >= 500:
        await resp.aclose()
        await client.aclose()
        raise RuntimeError(f"provider {route['provider']} failed: {resp.status_code}")
    return client, resp


@router.post("/chat/completions")
async def chat_completions(request: Request, user: Principal = Depends(principal)):
    body = await request.json()
    alias = body.get("model")
    if alias not in MODEL_ROUTES:
        raise HTTPException(status_code=400, detail=f"unknown model alias: {alias}")

    check_rate_limit(user.tenant_id, alias)
    stream = bool(body.get("stream"))
    start = time.perf_counter()
    last_error = None

    for route in MODEL_ROUTES[alias]:
        try:
            client, resp = await call_provider(route, body, stream)

            if stream:
                async def events():
                    first_token_ms = None
                    try:
                        async for chunk in resp.aiter_bytes():
                            if first_token_ms is None and chunk.strip():
                                first_token_ms = int((time.perf_counter() - start) * 1000)
                            yield chunk
                    finally:
                        latency_ms = int((time.perf_counter() - start) * 1000)
                        store.span(
                            user.tenant_id,
                            request.state.trace_id,
                            "model",
                            alias,
                            "ok",
                            latency_ms=latency_ms,
                            first_token_ms=first_token_ms,
                            metadata={"provider": route["provider"], "stream": True},
                        )
                        await resp.aclose()
                        await client.aclose()

                return StreamingResponse(events(), media_type="text/event-stream")

            data = resp.json()
            await resp.aclose()
            await client.aclose()
            cost = usage_cost(alias, data.get("usage", {}))
            store.span(
                user.tenant_id,
                request.state.trace_id,
                "model",
                alias,
                "ok",
                latency_ms=int((time.perf_counter() - start) * 1000),
                input_tokens=data.get("usage", {}).get("prompt_tokens"),
                output_tokens=data.get("usage", {}).get("completion_tokens"),
                cost_usd=cost,
                metadata={"provider": route["provider"], "stream": False},
            )
            return JSONResponse(data)
        except Exception as exc:
            last_error = exc
            continue

    store.span(user.tenant_id, request.state.trace_id, "model", alias, "error", error=repr(last_error))
    raise HTTPException(status_code=502, detail="all model routes failed")
