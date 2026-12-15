# @file /app/core/router_loader.py
# @brief 自动路由加载器 - 非递归版 (分层负责)
# @create 2026-03-10
import importlib
import logging
from pathlib import Path

from fastapi import APIRouter

logger = logging.getLogger(__name__)


def include_routers_from_directory(
    parent_router: APIRouter,
    package_name: str,
    directory_path: Path,
    *,
    skip_modules: list[str] | None = None,
    auto_tag: bool = False,
    auto_prefix: bool = False,
) -> None:
    """
    非递归：仅扫描当前目录下的文件和文件夹。
    遇到文件夹时，仅尝试导入该文件夹的 __init__.py 中的 router。
    """
    if skip_modules is None:
        skip_modules = []

    base_name = package_name.split(".")[-1]

    for path in sorted(directory_path.iterdir(), key=lambda p: p.name):
        # 1. 跳过自己
        if path.name == "__init__.py":
            continue

        module_name = None

        # 2. 识别模块 (文件 或 包目录)
        if path.is_file() and path.suffix == ".py":
            module_name = path.stem
        elif path.is_dir() and (path / "__init__.py").exists():
            module_name = path.name

        if not module_name or module_name in skip_modules:
            continue

        # 3. 动态导入 — 失败立即上抛，不在启动期静默吞错
        try:
            module = importlib.import_module(f".{module_name}", package=package_name)
        except Exception:
            logger.exception("加载路由模块失败: %s.%s", package_name, module_name)
            raise

        # 4. 检查并挂载 router
        if hasattr(module, "router"):
            sub_router = module.router

            kwargs: dict[str, object] = {"prefix": f"/{base_name}"}
            if auto_tag:
                kwargs["tags"] = [module_name]
            if auto_prefix:
                kwargs["prefix"] = f"{kwargs['prefix']}/{module_name}"

            parent_router.include_router(sub_router, **kwargs)
            logger.info("已挂载路由: %s.%s, **%s", package_name, module_name, kwargs)
