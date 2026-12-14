# @file /backend/app/core/plugin.py
# @brief Plugin base class with self-describing catalog metadata and config/dry_run helpers
# @create 2026-12-14

from __future__ import annotations

import os
from typing import Any, ClassVar

from app.core.registry import ActionContext, CatalogEntry, Registry
from app.core.settings import is_truthy


def resolve_env_value(value: Any) -> Any:
    """Resolve values prefixed with 'env:VAR' from the environment."""
    if isinstance(value, str) and value.startswith("env:"):
        return os.getenv(value[4:])
    return value


class Plugin:
    """Base class for all AutoFlow plugins.

    Plugins declare their own `name`, `version`, `description`, `actions`, `checks`,
    and optional `action_catalog` / `check_catalog` entries so core never hardcodes
    plugin-specific metadata.
    """

    name: str
    version: str = "0.1.0"
    description: str = ""
    description_en: str = ""
    dry_run_env: str | None = None
    actions: ClassVar[dict[str, Any]] = {}
    checks: ClassVar[dict[str, Any]] = {}
    action_catalog: ClassVar[dict[str, CatalogEntry]] = {}
    check_catalog: ClassVar[dict[str, CatalogEntry]] = {}

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.config = config or {}
        self.defaults = dict(self.config.get("defaults", {}))
        self.secrets = dict(self.config.get("secrets", {}))

    def _bind(self, handler: Any) -> Any:
        """Bind method names to this instance; pass callables through unchanged."""
        return getattr(self, handler) if isinstance(handler, str) else handler

    def register(self, registry: Registry) -> None:
        """Register plugin metadata, actions, checks, and catalog entries."""
        registry.register_plugin(
            self.name,
            self.version,
            description=self.description,
            description_en=self.description_en,
        )
        for type_name, handler in self.actions.items():
            registry.register_action(
                type_name,
                self._bind(handler),
                meta=self.action_catalog.get(type_name),
            )
        for type_name, handler in self.checks.items():
            registry.register_check(
                type_name,
                self._bind(handler),
                meta=self.check_catalog.get(type_name),
            )

    def is_dry_run(self, ctx: ActionContext, params: dict[str, Any]) -> bool:
        """Resolve dry-run flag: params.dry_run > ctx.vars.dry_run > env(dry_run_env)."""
        if "dry_run" in params:
            return is_truthy(params["dry_run"])
        if is_truthy(ctx.vars.get("dry_run")):
            return True
        if self.dry_run_env:
            return is_truthy(os.getenv(self.dry_run_env))
        return False

    def setting(
        self,
        params: dict[str, Any],
        key: str,
        *,
        env_var: str | None = None,
        default: Any = None,
    ) -> Any:
        """Resolve setting: params[key] > defaults[key] > secrets[key] > env_var > default."""
        for source in (params, self.defaults, self.secrets):
            value = source.get(key)
            if value is not None:
                if isinstance(value, str) and not value.strip():
                    continue
                return resolve_env_value(value)
        if env_var is not None:
            value = os.getenv(env_var)
            if value:
                return resolve_env_value(value)
        return default

    def error_result(
        self, error: str, *, error_type: str = "unknown_error", **fields: Any
    ) -> dict[str, Any]:
        """Build a standardized structured error payload."""
        return {"error": error, "error_type": error_type, **fields}


__all__ = ["CatalogEntry", "Plugin", "is_truthy", "resolve_env_value"]
