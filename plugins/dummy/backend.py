# @file /plugins/dummy/backend.py
# @brief Dummy 插件：回传用户输入信息（测试用）
# @create 2026-02-21 00:00:00
# @update 2026-08-11 迁移为类方法形态

from __future__ import annotations

from typing import Any

from app.core.plugin import CatalogEntry, Plugin
from app.core.registry import ActionContext


class DummyPlugin(Plugin):
    """Dummy 插件：回传用户输入信息（测试用）"""

    name = "dummy"
    version = "0.1.0"
    description = "回显测试插件，用于验证最小流程"
    description_en = "Echo test plugin for verifying minimal deterministic workflows"
    actions = {"dummy.echo": "_echo"}
    action_catalog = {
        "dummy.echo": CatalogEntry(
            label="数据回显",
            label_en="Echo Payload",
            desc="原样回显输入数据或构造结构化结果",
            desc_en="Echo input payload or build structured output",
            icon="code",
            category="dummy",
            default_params={"message": "hello"},
        )
    }

    def _echo(self, ctx: ActionContext, params: dict[str, Any]) -> Any:
        return {
            "input": ctx.input,
            "message": params.get("message"),
            "vars": ctx.vars,
        }


PLUGIN = DummyPlugin
