from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import store
from .config import settings
from .dify_bridge import router as dify_bridge_router
from .dify_proxy import router as dify_proxy_router
from .example_api import router as example_router
from .evals import router as evals_router
from .mcp_manager import router as mcp_router
from .memory import router as memory_router
from .model_gateway import router as model_gateway_router
from .mock_dify import router as mock_dify_router
from .observability import ObservabilityMiddleware
from .platform_views import router as platform_views_router
from .prompts import router as prompts_router
from .rag import router as rag_router
from .skills import router as skills_router
from .tools import router as tools_router


store.init_db()

app = FastAPI(title="Agent Platform", version="0.1.0")
app.add_middleware(ObservabilityMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_allow_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(model_gateway_router)
app.include_router(memory_router)
app.include_router(prompts_router)
app.include_router(tools_router)
app.include_router(mcp_router)
app.include_router(skills_router)
app.include_router(rag_router)
app.include_router(evals_router)
app.include_router(platform_views_router)
app.include_router(dify_bridge_router)
app.include_router(dify_proxy_router)
app.include_router(example_router)
if settings.enable_mock_dify:
    app.include_router(mock_dify_router)

app.mount("/console", StaticFiles(directory="static/console", html=True), name="console")


@app.get("/health")
async def health():
    return {"ok": True}


@app.get("/")
async def root():
    return RedirectResponse(url="/console/")


@app.get("/ready")
async def ready():
    return {
        "ok": True,
        "dify_api_base": settings.dify_api_base,
        "dify_web_base": settings.dify_web_base,
        "mock_dify_enabled": settings.enable_mock_dify,
    }
