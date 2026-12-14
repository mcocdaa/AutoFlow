# @file /plugins/desktop_checkin/backend.py
# @brief 桌面自动打卡插件后端实现
# @create 2026-03-15 00:00:00
# @update 2026-08-10 迁移为 Plugin 基类新 ABI(工具函数收敛至 plugins.common.helpers)
# @update 2026-08-11 迁移为类方法形态,dry_run 统一走 self.is_dry_run

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any

from app.core.plugin import CatalogEntry, Plugin
from app.core.registry import ActionContext, CheckContext

from plugins.common.helpers import is_truthy, safe_name


def _require_pyautogui() -> Any:
    try:
        import pyautogui
    except ImportError as e:
        raise RuntimeError(
            "pyautogui is not installed; install desktop extras with 'uv sync --extra desktop'"
        ) from e
    return pyautogui


def _resolve_path(p: str) -> Path:
    path = Path(p)
    if path.is_absolute():
        return path
    repo_root = Path(__file__).resolve().parents[2]
    return (repo_root / path).resolve()


class DesktopCheckinPlugin(Plugin):
    """桌面自动打卡插件"""

    name = "desktop-checkin"
    version = "0.1.0"
    description = "桌面自动化：窗口、点击、输入与截图"
    description_en = (
        "Desktop RPA automation: window focus, mouse click, typing, and screenshot"
    )
    dry_run_env = "AUTOFLOW_DESKTOP_DRY_RUN"
    actions = {
        "desktop.activate_window": "_activate_window",
        "desktop.click": "_click",
        "desktop.double_click": "_double_click",
        "desktop.drag": "_drag",
        "desktop.type_text": "_type_text",
        "desktop.hotkey": "_hotkey",
        "desktop.wait": "_wait",
        "desktop.screenshot": "_screenshot",
    }
    checks = {
        "desktop.image_exists": "_image_exists",
        "desktop.window_title_contains": "_window_title_contains",
    }
    action_catalog = {
        "desktop.activate_window": CatalogEntry(
            label="激活桌面窗口",
            label_en="Focus Desktop Window",
            desc="按窗口标题查找并激活前置目标应用窗口",
            desc_en="Find and focus desktop window by title",
            icon="desktop",
            category="desktop",
            default_params={"title": "App", "dry_run": True},
        ),
        "desktop.click": CatalogEntry(
            label="模拟鼠标点击",
            label_en="Mouse Click",
            desc="控制桌面鼠标在指定坐标点击",
            desc_en="Click desktop cursor at target coordinates",
            icon="aim",
            category="desktop",
            default_params={"x": 500, "y": 300, "dry_run": True},
        ),
        "desktop.double_click": CatalogEntry(
            label="模拟鼠标双击",
            label_en="Double Click",
            desc="控制桌面鼠标在指定坐标双击",
            desc_en="Double-click cursor at target coordinates",
            icon="aim",
            category="desktop",
            default_params={"x": 500, "y": 300, "dry_run": True},
        ),
        "desktop.drag": CatalogEntry(
            label="鼠标拖拽移动",
            label_en="Mouse Drag",
            desc="从起始坐标按住拖拽至目标坐标",
            desc_en="Drag cursor from start to target coordinates",
            icon="drag",
            category="desktop",
            default_params={
                "from_x": 100,
                "from_y": 100,
                "to_x": 400,
                "to_y": 400,
                "dry_run": True,
            },
        ),
        "desktop.type_text": CatalogEntry(
            label="键盘文本输入",
            label_en="Type Text",
            desc="模拟键盘向当前焦点窗口输入字符串",
            desc_en="Type text string into focused desktop window",
            icon="key",
            category="desktop",
            default_params={"text": "hello", "dry_run": True},
        ),
        "desktop.hotkey": CatalogEntry(
            label="组合快捷键",
            label_en="Send Hotkey",
            desc="发送 Ctrl/Alt/Shift 等系统组合快捷键",
            desc_en="Send Ctrl/Alt/Shift keyboard shortcuts",
            icon="thunderbolt",
            category="desktop",
            default_params={"keys": ["ctrl", "s"], "dry_run": True},
        ),
        "desktop.wait": CatalogEntry(
            label="桌面等待",
            label_en="Desktop Wait",
            desc="在桌面自动化步骤之间等待指定时长",
            desc_en="Wait between desktop automation actions",
            icon="clock",
            category="desktop",
            default_params={"seconds": 1, "dry_run": True},
        ),
        "desktop.screenshot": CatalogEntry(
            label="屏幕截屏",
            label_en="Screenshot",
            desc="截取当前桌面屏幕保存为产物",
            desc_en="Capture desktop screen and save as artifact",
            icon="camera",
            category="desktop",
            default_params={"name": "screenshot.png", "dry_run": True},
        ),
    }
    check_catalog = {
        "desktop.image_exists": CatalogEntry(
            label="屏幕图像匹配校验",
            label_en="Image Match Check",
            desc="检测屏幕上是否存在指定模板图像",
            desc_en="Verify template image exists on screen",
            icon="picture",
            category="check",
            default_params={"template_path": "template.png", "timeout_seconds": 1},
        ),
        "desktop.window_title_contains": CatalogEntry(
            label="窗口标题包含校验",
            label_en="Window Title Check",
            desc="校验当前活动窗口标题包含指定文本",
            desc_en="Verify active window title contains text",
            icon="desktop",
            category="check",
            default_params={"needle": "App"},
        ),
    }

    def _activate_window(self, ctx: ActionContext, params: dict[str, Any]) -> Any:
        title = str(params.get("title", ""))
        if not title:
            raise ValueError("title is required")

        timeout_seconds = float(params.get("timeout_seconds", 0))
        use_regex = is_truthy(params.get("regex"))
        focus = is_truthy(params.get("focus", True))

        if self.is_dry_run(ctx, params):
            return {
                "activated": True,
                "title": title,
                "regex": use_regex,
                "focus": focus,
                "dry_run": True,
            }

        try:
            import pygetwindow as gw
        except Exception as e:
            raise RuntimeError(f"pygetwindow unavailable: {e}") from e

        deadline = time.time() + max(0.0, timeout_seconds)
        last_titles: list[str] = []
        while True:
            try:
                windows = gw.getAllWindows()
            except Exception:
                windows = []

            match = None
            if use_regex:
                pattern = re.compile(title)
                for w in windows:
                    t = getattr(w, "title", "") or ""
                    if pattern.search(t):
                        match = w
                        break
            else:
                for w in windows:
                    t = getattr(w, "title", "") or ""
                    if title in t:
                        match = w
                        break

            last_titles = [getattr(w, "title", "") or "" for w in windows]
            if match is not None:
                if focus:
                    try:
                        match.activate()
                    except Exception:
                        pass
                return {
                    "activated": True,
                    "title": getattr(match, "title", "") or "",
                    "dry_run": False,
                }

            if time.time() >= deadline:
                return {
                    "activated": False,
                    "title": title,
                    "dry_run": False,
                    "seen_titles": last_titles[:50],
                }
            time.sleep(0.2)

    def _click(self, ctx: ActionContext, params: dict[str, Any]) -> Any:
        x = int(params["x"])
        y = int(params["y"])
        button = str(params.get("button", "left"))
        clicks = int(params.get("clicks", 1))
        interval = float(params.get("interval", 0))

        if self.is_dry_run(ctx, params):
            return {
                "clicked": True,
                "x": x,
                "y": y,
                "button": button,
                "clicks": clicks,
                "dry_run": True,
            }

        pyautogui = _require_pyautogui()

        pyautogui.click(x=x, y=y, clicks=clicks, interval=interval, button=button)
        return {
            "clicked": True,
            "x": x,
            "y": y,
            "button": button,
            "clicks": clicks,
            "dry_run": False,
        }

    def _double_click(self, ctx: ActionContext, params: dict[str, Any]) -> Any:
        params = dict(params)
        params["clicks"] = 2
        return self._click(ctx, params)

    def _drag(self, ctx: ActionContext, params: dict[str, Any]) -> Any:
        from_x = int(params["from_x"])
        from_y = int(params["from_y"])
        to_x = int(params["to_x"])
        to_y = int(params["to_y"])
        duration = float(params.get("duration", 0))
        button = str(params.get("button", "left"))

        if self.is_dry_run(ctx, params):
            return {
                "dragged": True,
                "from": {"x": from_x, "y": from_y},
                "to": {"x": to_x, "y": to_y},
                "duration": duration,
                "button": button,
                "dry_run": True,
            }

        pyautogui = _require_pyautogui()

        pyautogui.moveTo(from_x, from_y)
        pyautogui.dragTo(to_x, to_y, duration=duration, button=button)
        return {
            "dragged": True,
            "from": {"x": from_x, "y": from_y},
            "to": {"x": to_x, "y": to_y},
            "duration": duration,
            "button": button,
            "dry_run": False,
        }

    def _type_text(self, ctx: ActionContext, params: dict[str, Any]) -> Any:
        text = str(params.get("text", ""))
        interval = float(params.get("interval", 0))
        secret = is_truthy(params.get("secret"))

        if self.is_dry_run(ctx, params):
            return {
                "typed": True,
                "length": len(text),
                "secret": secret,
                "dry_run": True,
            }

        pyautogui = _require_pyautogui()

        pyautogui.typewrite(text, interval=interval)
        if secret:
            return {
                "typed": True,
                "length": len(text),
                "secret": True,
                "dry_run": False,
            }
        return {"typed": True, "text": text, "secret": False, "dry_run": False}

    def _hotkey(self, ctx: ActionContext, params: dict[str, Any]) -> Any:
        keys = params.get("keys")
        if not isinstance(keys, list) or not keys:
            raise ValueError("keys must be a non-empty list")
        keys = [str(k) for k in keys]

        if self.is_dry_run(ctx, params):
            return {"sent": True, "keys": keys, "dry_run": True}

        pyautogui = _require_pyautogui()

        pyautogui.hotkey(*keys)
        return {"sent": True, "keys": keys, "dry_run": False}

    def _wait(self, ctx: ActionContext, params: dict[str, Any]) -> Any:
        seconds = float(params.get("seconds", 0))
        if seconds < 0:
            raise ValueError("seconds must be >= 0")
        dry_run = self.is_dry_run(ctx, params)
        if not dry_run:
            time.sleep(seconds)
        return {"waited_seconds": seconds, "dry_run": dry_run}

    def _screenshot(self, ctx: ActionContext, params: dict[str, Any]) -> Any:
        name = safe_name(
            str(params.get("name", "screenshot.png")), fallback="screenshot.png"
        )
        region = params.get("region")
        fmt = str(params.get("format", "png")).lower()
        if fmt != "png":
            raise ValueError("only png is supported")

        out_dir = ctx.artifacts_dir / "screenshots"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / name

        if self.is_dry_run(ctx, params):
            try:
                from PIL import Image

                Image.new("RGB", (1, 1), color=(0, 0, 0)).save(out_path, format="PNG")
            except Exception:
                out_path.write_bytes(b"")
            return {
                "saved": True,
                "path": str(out_path.relative_to(ctx.artifacts_dir)),
                "dry_run": True,
            }

        pyautogui = _require_pyautogui()

        if region is not None:
            if not isinstance(region, list) or len(region) != 4:
                raise ValueError("region must be [left, top, width, height]")
            region_tuple = (
                int(region[0]),
                int(region[1]),
                int(region[2]),
                int(region[3]),
            )
        else:
            region_tuple = None

        img = pyautogui.screenshot(region=region_tuple)
        img.save(out_path)
        return {
            "saved": True,
            "path": str(out_path.relative_to(ctx.artifacts_dir)),
            "dry_run": False,
        }

    def _image_exists(self, ctx: CheckContext, params: dict[str, Any]) -> bool:
        template_path = params.get("template_path")
        if template_path is None:
            raise ValueError("template_path is required")
        timeout_seconds = float(params.get("timeout_seconds", 0))
        confidence = params.get("confidence")

        deadline = time.time() + max(0.0, timeout_seconds)
        pyautogui = _require_pyautogui()

        template = _resolve_path(str(template_path))

        while True:
            try:
                if confidence is None:
                    found = pyautogui.locateOnScreen(str(template))
                else:
                    found = pyautogui.locateOnScreen(
                        str(template), confidence=float(confidence)
                    )
            except Exception:
                found = None
            if found is not None:
                return True
            if time.time() >= deadline:
                return False
            time.sleep(0.2)

    def _window_title_contains(self, ctx: CheckContext, params: dict[str, Any]) -> bool:
        needle = str(params.get("needle", ""))
        if not needle:
            raise ValueError("needle is required")
        try:
            import pygetwindow as gw
        except Exception:
            return False
        try:
            w = gw.getActiveWindow()
        except Exception:
            w = None
        title = getattr(w, "title", "") if w is not None else ""
        return needle in (title or "")


PLUGIN = DesktopCheckinPlugin
