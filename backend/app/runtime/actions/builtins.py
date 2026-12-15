# @file /backend/app/runtime/actions/builtins.py
# @brief 内置 Action/Check（最小集合）
# @create 2026-02-21 00:00:00

from __future__ import annotations

import time
from typing import Any

from app.core.registry import ActionContext, CatalogEntry, CheckContext, Registry


def _action_core_log(ctx: ActionContext, params: dict[str, Any]) -> Any:
    message = params.get("message")
    return {"message": message, "run_id": ctx.run_id, "step_id": ctx.step_id}


def _action_core_sleep(ctx: ActionContext, params: dict[str, Any]) -> Any:
    seconds = float(params.get("seconds", 0))
    if seconds < 0:
        raise ValueError("seconds must be >= 0")
    time.sleep(seconds)
    return {"slept_seconds": seconds}


def _check_core_always_true(ctx: CheckContext, params: dict[str, Any]) -> bool:
    return True


def _check_text_contains(ctx: CheckContext, params: dict[str, Any]) -> bool:
    needle = params.get("needle")
    if needle is None:
        raise ValueError("needle is required")
    haystack = ctx.action_output
    if haystack is None:
        return False
    return str(needle) in str(haystack)


def _check_core_assert_truthy(ctx: CheckContext, params: dict[str, Any]) -> bool:
    val = params["value"] if "value" in params else ctx.action_output
    if isinstance(val, str):
        stripped = val.strip()
        if stripped.startswith("{{") and stripped.endswith("}}"):
            return False
        return stripped.lower() not in ("", "false", "0", "none", "null", "no")
    return bool(val)


def _check_core_assert_equals(ctx: CheckContext, params: dict[str, Any]) -> bool:
    if "actual" in params:
        actual = params["actual"]
    elif "left" in params:
        actual = params["left"]
    elif "value" in params and "expected" in params:
        actual = params["value"]
    elif ("key" in params or "field" in params) and isinstance(ctx.action_output, dict):
        field = str(params.get("key") or params.get("field"))
        actual = ctx.action_output.get(field)
    else:
        actual = ctx.action_output

    if "expected" in params:
        expected = params["expected"]
    elif "right" in params:
        expected = params["right"]
    elif "value" in params:
        expected = params["value"]
    else:
        raise ValueError("expected is required")

    return actual == expected


def _check_core_assert_status(ctx: CheckContext, params: dict[str, Any]) -> bool:
    expected = params.get(
        "expected_status",
        params.get("expected", params.get("status", params.get("status_code", 200))),
    )
    if "actual" in params or "value" in params:
        actual = params.get("actual", params.get("value"))
    elif isinstance(ctx.action_output, dict):
        actual = ctx.action_output.get("status_code", ctx.action_output.get("status"))
    else:
        actual = ctx.action_output

    if actual is None:
        return False
    if isinstance(expected, list):
        return actual in expected
    try:
        return int(actual) == int(expected)
    except (TypeError, ValueError):
        return actual == expected


def register_builtins(registry: Registry) -> None:
    registry.register_plugin(
        name="builtin",
        version="0.1.0",
        description="内置通用 Action（日志、等待）与 Check（真值、相等、状态码、文本包含）",
        description_en="Built-in core Actions (log, sleep) and Checks (truthy, equals, status, text contains)",
    )

    registry.register_action(
        "core.log",
        _action_core_log,
        meta=CatalogEntry(
            label="输出日志",
            label_en="Log Output",
            desc="在执行日志中记录调试信息",
            desc_en="Write structured debug info to run logs",
            icon="file-text",
            category="core",
            default_params={"message": "Processing flow step..."},
        ),
    )
    registry.register_action(
        "core.sleep",
        _action_core_sleep,
        meta=CatalogEntry(
            label="延时等待",
            label_en="Sleep Delay",
            desc="暂停流程执行指定秒数",
            desc_en="Pause workflow execution for N seconds",
            icon="clock",
            category="core",
            default_params={"seconds": 1},
        ),
    )

    registry.register_check(
        "core.always_true",
        _check_core_always_true,
        meta=CatalogEntry(
            label="恒真断言",
            label_en="Always True",
            desc="始终通过的占位校验断言",
            desc_en="Placeholder assertion that always passes",
            icon="check",
            category="check",
            default_params={},
        ),
    )
    registry.register_check(
        "text.contains",
        _check_text_contains,
        meta=CatalogEntry(
            label="文本包含断言",
            label_en="Text Contains",
            desc="校验输出文本包含指定关键字",
            desc_en="Verify output text contains target keyword",
            icon="search",
            category="check",
            default_params={"needle": "ok"},
        ),
    )
    registry.register_check(
        "core.assert_truthy",
        _check_core_assert_truthy,
        meta=CatalogEntry(
            label="真值断言",
            label_en="Assert Truthy",
            desc="强校验 Action 输出必须为真",
            desc_en="Verify action output evaluates to truthy",
            icon="check-circle",
            category="check",
            default_params={"value": True},
        ),
    )
    registry.register_check(
        "core.assert_equals",
        _check_core_assert_equals,
        meta=CatalogEntry(
            label="相等断言",
            label_en="Assert Equals",
            desc="强校验输出或字段等于期望值",
            desc_en="Verify output field equals expected value",
            icon="diff",
            category="check",
            default_params={"actual": "{{input}}", "expected": "ok"},
        ),
    )
    registry.register_check(
        "core.assert_status",
        _check_core_assert_status,
        meta=CatalogEntry(
            label="状态码断言",
            label_en="Assert HTTP Status",
            desc="校验 HTTP 请求状态码为 200/201",
            desc_en="Verify HTTP response status code is 200/201",
            icon="safety",
            category="check",
            default_params={"expected_status": 200},
        ),
    )
