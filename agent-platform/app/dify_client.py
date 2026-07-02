import time
from typing import Any

import httpx

from .config import settings


class DifyAPIError(RuntimeError):
    def __init__(self, status_code: int, message: str, body: Any = None):
        super().__init__(message)
        self.status_code = status_code
        self.body = body


class DifyClient:
    def __init__(self, api_key: str, base_url: str | None = None):
        self.api_key = api_key
        self.base_url = (base_url or settings.dify_api_base).rstrip("/")

    def headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    async def get_json(self, path: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds, trust_env=False) as client:
            resp = await client.get(f"{self.base_url}{path}", headers=self.headers())
            return await self._json_or_error(resp)

    async def post_json(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds, trust_env=False) as client:
            resp = await client.post(f"{self.base_url}{path}", headers=self.headers(), json=body)
            return await self._json_or_error(resp)

    async def open_stream(self, path: str, body: dict[str, Any]) -> tuple[httpx.AsyncClient, httpx.Response]:
        client = httpx.AsyncClient(timeout=settings.request_timeout_seconds, trust_env=False)
        req = client.build_request(
            "POST",
            f"{self.base_url}{path}",
            headers=self.headers(),
            json=body,
        )
        resp = await client.send(req, stream=True)
        if resp.status_code >= 400:
            text = await resp.aread()
            await resp.aclose()
            await client.aclose()
            raise DifyAPIError(resp.status_code, "dify stream request failed", text.decode("utf-8", errors="ignore"))
        return client, resp

    async def _json_or_error(self, resp: httpx.Response) -> dict[str, Any]:
        if resp.status_code >= 400:
            try:
                body = resp.json()
            except Exception:
                body = resp.text
            raise DifyAPIError(resp.status_code, "dify request failed", body)
        if not resp.content:
            return {}
        return resp.json()


def response_cost_ms(start: float) -> int:
    return int((time.perf_counter() - start) * 1000)
