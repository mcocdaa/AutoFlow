# @file /backend/app/main.py
# @brief FastAPI 应用工厂与默认应用入口
# @create 2026-03-15 10:00:00

from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from app.api import register_routers
from app.core.settings import Settings, get_settings
from app.mcp import MCPBinding, create_mcp_binding, install_mcp
from app.runtime import get_registry, get_runner, get_store
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

logger = logging.getLogger(__name__)


def _configure_logging(log_level: str) -> None:
    root_logger = logging.getLogger()
    if not root_logger.handlers:
        logging.basicConfig(
            level=getattr(logging, log_level, logging.INFO),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )


def _create_mcp_binding(settings: Settings) -> MCPBinding | None:
    """按配置构建 MCP 绑定(MCP_ENABLED=0 时不挂载)"""
    if not settings.mcp_enabled:
        return None
    return create_mcp_binding(
        get_registry(),
        get_store(),
        get_runner(),
        flows_dir=settings.flows_dir,
        token=settings.mcp_token,
        version=settings.app_version,
    )


def create_app(
    settings: Settings | None = None,
    *,
    enable_background_tasks: bool | None = None,
) -> FastAPI:
    """Construct the FastAPI application from explicit or environment settings."""
    cfg = settings or get_settings()
    mcp_binding = _create_mcp_binding(cfg)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        """根应用托管 MCP 会话、GC 协程与 Cron 调度协程"""
        _configure_logging(cfg.log_level)

        run_bg = (
            enable_background_tasks
            if enable_background_tasks is not None
            else os.environ.get("PYTEST_CURRENT_TEST") is None
        )
        stop_event = asyncio.Event()
        bg_tasks: list[asyncio.Task] = []

        if run_bg:
            if cfg.run_store_gc_enabled:
                from app.runtime.storage import RunStoreGC

                gc = RunStoreGC(
                    get_store(),
                    max_age_days=cfg.run_store_max_age_days,
                    max_total_bytes=cfg.run_store_max_total_bytes,
                    interval_seconds=float(cfg.run_store_gc_interval_seconds),
                )
                bg_tasks.append(asyncio.create_task(gc.start_gc_loop(stop_event)))

            from app.runtime.cron.scheduler import get_cron_scheduler

            scheduler = get_cron_scheduler()
            bg_tasks.append(
                asyncio.create_task(
                    scheduler.start_scheduler_loop(
                        stop_event, check_interval_seconds=5.0
                    )
                )
            )

        try:
            if mcp_binding is not None:
                async with mcp_binding.lifespan():
                    yield
            else:
                yield
        finally:
            stop_event.set()
            for task in bg_tasks:
                task.cancel()
                try:
                    await task
                except (asyncio.CancelledError, Exception):
                    pass

    application = FastAPI(
        title=cfg.project_name,
        openapi_url=f"{cfg.api_v1_str}/openapi.json",
        version=cfg.app_version,
        lifespan=lifespan,
    )
    application.state.settings = cfg

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=(cfg.cors_origins != ["*"]),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get("/health")
    async def health_check():
        return {"status": "healthy"}

    register_routers(application, api_version=cfg.api_version)

    # MCP 路由需在静态资源兜底挂载("/")之前注入
    if mcp_binding is not None:
        install_mcp(application, mcp_binding)

    if cfg.serve_static_files:
        static_dir = Path(cfg.static_files_dir)
        if static_dir.is_dir():
            application.mount(
                "/", StaticFiles(directory=str(static_dir), html=True), name="static"
            )
        else:
            logger.warning(
                "Static files directory %s not found. Skipping static file serving.",
                static_dir,
            )
    else:

        @application.get("/")
        async def root():
            return {
                "message": f"Welcome to {cfg.project_name} API",
                "version": cfg.app_version,
                "docs": "/docs",
            }

    return application


app = create_app()
