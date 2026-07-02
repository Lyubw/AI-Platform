import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


def env_bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass(frozen=True)
class Settings:
    platform_api_base: str = os.environ.get("PLATFORM_API_BASE", "http://127.0.0.1:8088").rstrip("/")
    dify_api_base: str = os.environ.get("DIFY_API_BASE", "http://127.0.0.1:8088/mock-dify/v1").rstrip("/")
    dify_web_base: str = os.environ.get("DIFY_WEB_BASE", "http://localhost").rstrip("/")
    dify_workflow_editor_path: str = os.environ.get(
        "DIFY_WORKFLOW_EDITOR_PATH",
        "/apps/{dify_app_id}/workflow",
    )
    request_timeout_seconds: float = float(os.environ.get("REQUEST_TIMEOUT_SECONDS", "180"))
    cors_allow_origins: list[str] = tuple(
        origin.strip()
        for origin in os.environ.get("CORS_ALLOW_ORIGINS", "http://localhost,http://127.0.0.1").split(",")
        if origin.strip()
    )
    enable_mock_dify: bool = env_bool("ENABLE_MOCK_DIFY", True)


settings = Settings()
