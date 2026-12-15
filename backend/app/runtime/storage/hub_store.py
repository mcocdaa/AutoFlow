# @file /backend/app/runtime/storage/hub_store.py
# @brief Filesystem-backed Flow Hub template catalog loader
# @create 2026-12-14

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class HubFlowSummary(BaseModel):
    id: str
    name: str
    title: str
    category: str
    author: str
    version: str
    description: str
    tags: list[str] = Field(default_factory=list)


class HubFlowDetail(HubFlowSummary):
    yaml: str


def load_hub_templates(templates_dir: Path) -> list[HubFlowDetail]:
    """Load Flow Hub template manifests from templates_dir/*.yaml."""
    if not templates_dir.is_dir():
        return []

    templates: list[HubFlowDetail] = []
    for path in sorted(templates_dir.iterdir(), key=lambda p: p.name):
        if not path.is_file() or path.suffix.lower() not in {".yaml", ".yml"}:
            continue
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                continue
            templates.append(HubFlowDetail.model_validate(raw))
        except Exception as e:
            logger.warning("Skipping invalid hub template %s: %s", path.name, e)
    return templates


def search_hub_templates(
    templates_dir: Path,
    *,
    category: str | None = None,
    query: str | None = None,
) -> list[HubFlowDetail]:
    """Filter Flow Hub templates by optional category and text query."""
    templates = load_hub_templates(templates_dir)
    if category:
        templates = [t for t in templates if t.category == category]
    if query:
        q = query.lower()
        templates = [
            t
            for t in templates
            if q in t.name.lower()
            or q in t.title.lower()
            or q in t.description.lower()
            or any(q in tag.lower() for tag in t.tags)
        ]
    return templates


def get_hub_template(templates_dir: Path, flow_id: str) -> HubFlowDetail | None:
    """Find a single Flow Hub template by id or name."""
    for template in load_hub_templates(templates_dir):
        if template.id == flow_id or template.name == flow_id:
            return template
    return None


def template_to_dict(template: HubFlowDetail) -> dict[str, Any]:
    return template.model_dump(mode="json")
