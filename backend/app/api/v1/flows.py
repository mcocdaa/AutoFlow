# @file /backend/app/api/v1/flows.py
# @brief 服务端 Flow YAML 文件 CRUD 接口 (/api/v1/flows)
# @create 2026-10-14

from __future__ import annotations

from pathlib import Path

from app.core.settings import get_settings
from app.runtime.loaders import FlowLoadError
from app.runtime.storage.flow_store import (
    FlowRecord,
    delete_flow_record,
    get_flow_record,
    list_flow_records,
    save_flow_record,
    validate_flow_slug,
)
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/flows", tags=["flows"])


class SaveFlowRequest(BaseModel):
    slug: str | None = None
    flow_yaml: str = Field(..., min_length=1)


def _flows_dir() -> Path:
    return get_settings().flows_dir


@router.get("", response_model=list[FlowRecord])
def list_flows() -> list[FlowRecord]:
    """扫描服务端 flows/ 目录并返回全部合法的 FlowRecord 列表"""
    return list_flow_records(_flows_dir())


@router.post("", response_model=FlowRecord)
def create_or_save_flow(req: SaveFlowRequest) -> FlowRecord:
    """校验并保存 Flow YAML 到服务端 flows/{slug}.yaml"""
    try:
        return save_flow_record(_flows_dir(), slug=req.slug, flow_yaml=req.flow_yaml)
    except (FlowLoadError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/{slug:path}", response_model=FlowRecord)
def get_flow(slug: str) -> FlowRecord:
    """按 slug 获取服务端单个 FlowRecord"""
    try:
        return get_flow_record(_flows_dir(), slug)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except FlowLoadError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.put("/{slug:path}", response_model=FlowRecord)
def put_flow(slug: str, req: SaveFlowRequest) -> FlowRecord:
    """按 slug 校验并写入服务端 flows/{slug}.yaml"""
    try:
        cleaned_slug = validate_flow_slug(slug)
        return save_flow_record(
            _flows_dir(), slug=cleaned_slug, flow_yaml=req.flow_yaml
        )
    except (FlowLoadError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.delete("/{slug:path}")
def delete_flow(slug: str) -> dict[str, str]:
    """删除服务端 flows/{slug}.yaml"""
    try:
        cleaned_slug = validate_flow_slug(slug)
        delete_flow_record(_flows_dir(), cleaned_slug)
        return {"status": "deleted", "slug": cleaned_slug}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
