import time
import uuid
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from . import store


class ObservabilityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        trace_id = request.headers.get("X-Trace-Id") or str(uuid.uuid4())
        request.state.trace_id = trace_id
        start = time.perf_counter()
        status = "ok"
        error = None

        try:
            response = await call_next(request)
            status_code = response.status_code
            if status_code >= 500:
                status = "error"
            response.headers["X-Trace-Id"] = trace_id
            return response
        except Exception as exc:
            status = "error"
            status_code = 500
            error = repr(exc)
            raise
        finally:
            latency_ms = int((time.perf_counter() - start) * 1000)
            store.span(
                tenant_id=request.headers.get("X-Tenant-Id", "default"),
                trace_id=trace_id,
                span_type="http",
                name=f"{request.method} {request.url.path}",
                latency_ms=latency_ms,
                status=status,
                error=error,
                metadata={"status_code": status_code},
            )
