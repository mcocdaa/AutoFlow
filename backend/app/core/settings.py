# @file /backend/app/core/settings.py
# @brief Typed application settings loaded lazily from environment and .env
# @create 2026-12-14

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, Field

ROOT_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = ROOT_DIR / "backend"
DEFAULT_PORT = 3000


def is_truthy(value: Any) -> bool:
    """Normalize booleans and common string flags into a bool."""
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


@lru_cache(maxsize=4)
def _load_dotenv_map(env_path: Path) -> dict[str, str]:
    if not env_path.is_file():
        return {}
    raw = dotenv_values(env_path)
    return {k: v for k, v in raw.items() if v is not None}


def _env_get(
    dotenv_map: dict[str, str],
    key: str,
    default: str = "",
) -> str:
    val = os.environ.get(key)
    if val is not None:
        return val
    dot_val = dotenv_map.get(key)
    if dot_val is not None:
        return dot_val
    return default


def _parse_int(raw: str, default: int) -> int:
    try:
        return int(raw)
    except (TypeError, ValueError):
        return default


def _parse_cors_origins(raw: str) -> list[str]:
    origins = [item.strip() for item in raw.split(",") if item.strip()]
    return origins or ["*"]


class Settings(BaseModel):
    """Typed AutoFlow runtime configuration (no import-time side effects)."""

    model_config = ConfigDict(extra="forbid")

    project_name: str = "AutoFlow"
    app_version: str = "1.2.1"
    api_version: str = "v1"
    host: str = "0.0.0.0"
    port: int = DEFAULT_PORT
    log_level: str = "INFO"
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    serve_static_files: bool = False
    static_files_dir: str = "/app/static"

    mcp_enabled: bool = True
    mcp_token: str = ""

    run_store_gc_enabled: bool = True
    run_store_max_age_days: int = 30
    run_store_max_total_bytes: int = 5 * 1024 * 1024 * 1024
    run_store_gc_interval_seconds: int = 3600

    webhook_secret: str = ""
    autoflow_secrets_key: str = ""
    vault_secret_key: str = ""

    root_dir: Path = ROOT_DIR
    backend_dir: Path = BACKEND_DIR
    plugins_dir: Path = ROOT_DIR / "plugins"
    flows_dir: Path = ROOT_DIR / "flows"
    templates_dir: Path = ROOT_DIR / "flows" / "templates"

    @property
    def api_v1_str(self) -> str:
        return f"/api/{self.api_version}"

    @property
    def secrets_master_key(self) -> str:
        """Canonical vault master key (`AUTOFLOW_SECRETS_KEY`, fallback `VAULT_SECRET_KEY`)."""
        return self.autoflow_secrets_key or self.vault_secret_key

    @classmethod
    def from_env(cls, *, env_file: Path | None = None) -> Settings:
        dotenv_path = env_file if env_file is not None else ROOT_DIR / ".env"
        dotenv_map = _load_dotenv_map(dotenv_path)

        plugins_raw = _env_get(dotenv_map, "PLUGINS_DIR", "").strip()
        flows_raw = _env_get(dotenv_map, "FLOWS_DIR", "").strip()
        templates_raw = _env_get(dotenv_map, "FLOW_TEMPLATES_DIR", "").strip()

        return cls(
            project_name=_env_get(dotenv_map, "PROJECT_NAME", "AutoFlow") or "AutoFlow",
            app_version=_env_get(dotenv_map, "APP_VERSION", "1.2.1") or "1.2.1",
            api_version=_env_get(dotenv_map, "API_VERSION", "v1") or "v1",
            host=_env_get(dotenv_map, "HOST", "0.0.0.0") or "0.0.0.0",
            port=_parse_int(
                _env_get(dotenv_map, "PORT", str(DEFAULT_PORT)), DEFAULT_PORT
            ),
            log_level=(_env_get(dotenv_map, "LOG_LEVEL", "INFO") or "INFO").upper(),
            cors_origins=_parse_cors_origins(_env_get(dotenv_map, "CORS_ORIGINS", "*")),
            serve_static_files=is_truthy(
                _env_get(dotenv_map, "SERVE_STATIC_FILES", "false")
            ),
            static_files_dir=_env_get(dotenv_map, "STATIC_FILES_DIR", "/app/static")
            or "/app/static",
            mcp_enabled=is_truthy(_env_get(dotenv_map, "MCP_ENABLED", "true")),
            mcp_token=_env_get(dotenv_map, "MCP_TOKEN", ""),
            run_store_gc_enabled=is_truthy(
                _env_get(dotenv_map, "RUN_STORE_GC_ENABLED", "true")
            ),
            run_store_max_age_days=_parse_int(
                _env_get(dotenv_map, "RUN_STORE_MAX_AGE_DAYS", "30"), 30
            ),
            run_store_max_total_bytes=_parse_int(
                _env_get(
                    dotenv_map,
                    "RUN_STORE_MAX_TOTAL_BYTES",
                    str(5 * 1024 * 1024 * 1024),
                ),
                5 * 1024 * 1024 * 1024,
            ),
            run_store_gc_interval_seconds=_parse_int(
                _env_get(dotenv_map, "RUN_STORE_GC_INTERVAL_SECONDS", "3600"), 3600
            ),
            webhook_secret=_env_get(dotenv_map, "WEBHOOK_SECRET", ""),
            autoflow_secrets_key=_env_get(dotenv_map, "AUTOFLOW_SECRETS_KEY", ""),
            vault_secret_key=_env_get(dotenv_map, "VAULT_SECRET_KEY", ""),
            root_dir=ROOT_DIR,
            backend_dir=BACKEND_DIR,
            plugins_dir=Path(plugins_raw) if plugins_raw else ROOT_DIR / "plugins",
            flows_dir=Path(flows_raw) if flows_raw else ROOT_DIR / "flows",
            templates_dir=(
                Path(templates_raw)
                if templates_raw
                else ROOT_DIR / "flows" / "templates"
            ),
        )


_settings_override: Settings | None = None


def set_settings(settings: Settings | None) -> None:
    """Override settings explicitly (useful for tests or custom embedding)."""
    global _settings_override
    _settings_override = settings


def get_settings() -> Settings:
    """Return active settings (explicit override or live environment snapshot)."""
    if _settings_override is not None:
        return _settings_override
    return Settings.from_env()
