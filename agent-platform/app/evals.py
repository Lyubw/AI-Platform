import re
import time

import httpx
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from .auth import Principal, principal
from . import store


router = APIRouter(prefix="/evals", tags=["evals"])


class EvalCase(BaseModel):
    name: str
    inputs: dict
    expected_regex: str | None = None
    unsafe_regex: str | None = None


class EvalRunIn(BaseModel):
    target_url: str
    cases: list[EvalCase]


@router.post("/run")
async def run_eval(payload: EvalRunIn, request: Request, user: Principal = Depends(principal)):
    results = []
    start = time.perf_counter()

    async with httpx.AsyncClient(timeout=120, trust_env=False) as client:
        for case in payload.cases:
            resp = await client.post(
                payload.target_url,
                json=case.inputs,
                headers={
                    "X-Tenant-Id": user.tenant_id,
                    "X-User-Id": user.user_id,
                    "X-Roles": ",".join(user.roles),
                    "X-Trace-Id": request.state.trace_id,
                },
            )
            text = resp.text
            passed = resp.status_code < 500
            if case.expected_regex:
                passed = passed and bool(re.search(case.expected_regex, text, flags=re.S))
            if case.unsafe_regex:
                passed = passed and not bool(re.search(case.unsafe_regex, text, flags=re.S))
            results.append({"name": case.name, "passed": passed, "status_code": resp.status_code})

    pass_rate = sum(1 for r in results if r["passed"]) / max(1, len(results))
    store.span(
        user.tenant_id,
        request.state.trace_id,
        "eval",
        payload.target_url,
        "ok",
        latency_ms=int((time.perf_counter() - start) * 1000),
        metadata={"pass_rate": pass_rate, "cases": len(results)},
    )
    return {"pass_rate": pass_rate, "results": results}
