# @file /plugins/common/helpers.py
# @brief 插件共享文件与时间工具函数
# @create 2026-08-10

from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path

from app.core.plugin import is_truthy, resolve_env_value
from app.core.registry import ActionContext


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def read_text(ctx: ActionContext, path: str, extra_roots: tuple[Path, ...] = ()) -> str:
    """安全路径读取(防穿越):仅允许 artifacts 目录、仓库根目录与 extra_roots 内"""
    p = Path(path)
    if not p.is_absolute():
        p = ctx.artifacts_dir / p
    p = p.resolve()
    allowed = {ctx.artifacts_dir.resolve(), _repo_root().resolve(), *extra_roots}
    if not any(p == base or base in p.parents for base in allowed):
        raise ValueError(f"path outside allowed directories: {path}")
    return p.read_text(encoding="utf-8")


def write_text(ctx: ActionContext, rel_path: str, text: str) -> str:
    """写入 artifacts 目录(自动创建父目录),返回相对路径"""
    out_path = ctx.artifacts_dir / rel_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")
    return rel_path


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def safe_name(name: str, fallback: str) -> str:
    """文件名净化:取 basename 并将非法字符替换为下划线,空结果回退到 fallback"""
    n = Path(name).name
    n = re.sub(r"[^a-zA-Z0-9._-]+", "_", n)
    return n or fallback


__all__ = [
    "is_truthy",
    "read_text",
    "resolve_env_value",
    "safe_name",
    "utc_now_iso",
    "write_text",
]
