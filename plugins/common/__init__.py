# @file /plugins/common/__init__.py
# @brief 插件共享代码:重导出核心 Plugin/CatalogEntry 与文件辅助函数(不注册进 plugins.yaml)
# @create 2026-08-10

from app.core.plugin import CatalogEntry, Plugin, is_truthy, resolve_env_value

from plugins.common.helpers import (
    read_text,
    safe_name,
    utc_now_iso,
    write_text,
)

__all__ = [
    "CatalogEntry",
    "Plugin",
    "is_truthy",
    "read_text",
    "resolve_env_value",
    "safe_name",
    "utc_now_iso",
    "write_text",
]
