# @file /backend/app/api/v1/plugins.py
# @brief 插件与可用 Action/Check 列表及动态自描述 Catalog API
# @create 2026-02-21 00:00:00

from __future__ import annotations

from typing import Any, Literal

from app.core.registry import CatalogEntry, PluginInfo, PluginLoadErrorInfo, Registry
from app.runtime import get_registry
from fastapi import APIRouter
from pydantic import BaseModel, Field


class PluginItem(BaseModel):
    name: str
    version: str
    description: str = ""
    description_en: str = ""

    @classmethod
    def from_info(cls, info: PluginInfo) -> PluginItem:
        """从 registry.PluginInfo 构造"""
        return cls(
            name=info.name,
            version=info.version,
            description=info.description,
            description_en=info.description_en,
        )


class PluginErrorItem(BaseModel):
    plugin_id: str
    file_path: str
    error: str

    @classmethod
    def from_info(cls, info: PluginLoadErrorInfo) -> PluginErrorItem:
        """从 registry.PluginLoadErrorInfo 构造"""
        return cls(
            plugin_id=info.plugin_id,
            file_path=info.file_path,
            error=info.error,
        )


class PluginCatalogItem(BaseModel):
    type: str
    label: str
    desc: str
    icon: str
    category: str
    kind: Literal["action", "check"]
    defaultParams: dict[str, Any] = Field(default_factory=dict)
    label_en: str = ""
    desc_en: str = ""


class PluginsResponse(BaseModel):
    plugins: list[PluginItem]
    actions: list[str]
    checks: list[str]
    errors: list[PluginErrorItem]
    catalog: list[PluginCatalogItem] = Field(default_factory=list)


def _build_catalog_item(
    type_name: str,
    kind: Literal["action", "check"],
    meta: CatalogEntry | None,
) -> PluginCatalogItem:
    if meta is not None:
        return PluginCatalogItem(
            type=type_name,
            label=meta.label,
            desc=meta.desc,
            icon=meta.icon,
            category="check" if kind == "check" else meta.category,
            kind=kind,
            defaultParams=dict(meta.default_params),
            label_en=meta.label_en or meta.label,
            desc_en=meta.desc_en or meta.desc,
        )

    prefix = type_name.split(".")[0] if "." in type_name else "core"
    short_name = type_name.split(".")[-1].replace("_", " ").title()
    if kind == "check":
        return PluginCatalogItem(
            type=type_name,
            label=short_name,
            desc=f"动态注册校验断言: {type_name}",
            desc_en=f"Registered check: {type_name}",
            label_en=short_name,
            icon="safety",
            category="check",
            kind=kind,
            defaultParams={},
        )

    return PluginCatalogItem(
        type=type_name,
        label=short_name,
        desc=f"动态注册动作插件: {type_name}",
        desc_en=f"Registered action: {type_name}",
        label_en=short_name,
        icon="api",
        category=prefix or "core",
        kind=kind,
        defaultParams={},
    )


def build_plugins_response(registry: Registry) -> PluginsResponse:
    plugins = [PluginItem.from_info(p) for p in registry.list_plugins()]
    errors = [PluginErrorItem.from_info(e) for e in registry.list_plugin_errors()]
    actions = registry.list_actions()
    checks = registry.list_checks()
    catalog: list[PluginCatalogItem] = [
        *(
            _build_catalog_item(a, "action", registry.get_action_meta(a))
            for a in actions
        ),
        *(_build_catalog_item(c, "check", registry.get_check_meta(c)) for c in checks),
    ]
    return PluginsResponse(
        plugins=plugins,
        actions=actions,
        checks=checks,
        errors=errors,
        catalog=catalog,
    )


router = APIRouter()


@router.get("/plugins", response_model=PluginsResponse)
def list_plugins() -> PluginsResponse:
    return build_plugins_response(get_registry())


@router.get("/plugins/catalog", response_model=PluginsResponse)
def get_plugin_catalog() -> PluginsResponse:
    return build_plugins_response(get_registry())
