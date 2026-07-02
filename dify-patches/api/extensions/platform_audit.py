import time
import uuid
from flask import Flask, g, request


def init_platform_audit(app: Flask):
    @app.before_request
    def before_request():
        g.platform_trace_id = request.headers.get("X-Trace-Id") or str(uuid.uuid4())
        g.platform_started_at = time.perf_counter()

    @app.after_request
    def after_request(response):
        response.headers["X-Trace-Id"] = g.get("platform_trace_id")
        latency_ms = int((time.perf_counter() - g.get("platform_started_at", time.perf_counter())) * 1000)

        app.logger.info(
            "platform_audit",
            extra={
                "trace_id": g.get("platform_trace_id"),
                "tenant_id": request.headers.get("X-Tenant-Id"),
                "user_id": request.headers.get("X-User-Id"),
                "method": request.method,
                "path": request.path,
                "status": response.status_code,
                "latency_ms": latency_ms,
            },
        )
        return response
