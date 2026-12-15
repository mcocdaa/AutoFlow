# @file /backend/app/api/v1/hub.py
# @brief Flow 流程模板市场 (Flow Hub) 接口 — 由 flows/templates/*.yaml 驱动
# @create 2026-09-20

from __future__ import annotations

from typing import Any

from app.core.settings import get_settings
from app.runtime.storage.hub_store import (
    HubFlowDetail,
    HubFlowSummary,
    get_hub_template,
    search_hub_templates,
)
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()


class InstallHubFlowRequest(BaseModel):
    flow_id: str
    overwrite: bool = False


@router.get("/hub/flows", response_model=list[HubFlowSummary])
def list_hub_flows(
    category: str | None = None, query: str | None = None
) -> list[HubFlowDetail]:
    """浏览 Flow Hub 模板列表"""
    return search_hub_templates(
        get_settings().templates_dir, category=category, query=query
    )


@router.get("/hub/flows/{flow_id}", response_model=HubFlowDetail)
def get_hub_flow(flow_id: str) -> HubFlowDetail:
    """查看 Hub 模板详情与 YAML 源码"""
    template = get_hub_template(get_settings().templates_dir, flow_id)
    if template is None:
        raise HTTPException(status_code=404, detail="Hub flow template not found")
    return template


@router.post("/hub/install", status_code=200)
def install_hub_flow(req: InstallHubFlowRequest) -> dict[str, Any]:
    """一键将 Hub 模板安装到本地 flows/ 目录"""
    settings = get_settings()
    flow_template = get_hub_template(settings.templates_dir, req.flow_id)
    if flow_template is None:
        raise HTTPException(status_code=404, detail="Hub flow template not found")

    flows_dir = settings.flows_dir
    flows_dir.mkdir(parents=True, exist_ok=True)
    target_file = flows_dir / f"{flow_template.name}.flow.yaml"

    if target_file.exists() and not req.overwrite:
        raise HTTPException(
            status_code=409,
            detail=f"Flow file '{target_file.name}' already exists. Set overwrite=true to replace.",
        )

    target_file.write_text(flow_template.yaml, encoding="utf-8")
    return {
        "status": "installed",
        "flow_name": flow_template.name,
        "path": str(target_file),
    }
