# @file /app/api/__init__.py
# @brief API 路由总入口 - 支持版本控制
# @create 2026-03-10

import importlib
import logging

from app.core.settings import get_settings
from fastapi import FastAPI

logger = logging.getLogger(__name__)


def register_routers(app: FastAPI, *, api_version: str | None = None):
    """
    自动注册指定版本的 API 路由：
    1. 根据 api_version 或 settings.api_version 获取版本号 (如 v1)
    2. 动态导入版本包 (如 app.api.v1)
    3. 查找该包下的全局 `router` 对象并挂载
    """
    version = api_version or get_settings().api_version

    version_package_name = f"{__name__}.{version}"

    try:
        version_package = importlib.import_module(version_package_name)
    except ModuleNotFoundError as e:
        raise RuntimeError(f"API 版本模块不存在: {version_package_name}") from e

    if hasattr(version_package, "router"):
        app.include_router(
            version_package.router, prefix="/api", tags=[version.upper()]
        )
        logger.info("已注册 API 版本: %s, 前缀: /api", version)
    else:
        raise AttributeError(f"模块 {version_package_name} 中未找到 'router' 对象")
