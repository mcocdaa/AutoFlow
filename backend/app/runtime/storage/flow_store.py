# @file /backend/app/runtime/storage/flow_store.py
# @brief Shared filesystem-backed Flow YAML CRUD storage used by REST API and MCP tools
# @create 2026-12-14

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime
from pathlib import Path

from app.runtime.loaders import FlowLoadError, load_flow_spec_from_yaml_text
from pydantic import BaseModel

logger = logging.getLogger(__name__)

SLUG_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")
FLOW_SUFFIXES = {".yaml", ".yml"}


class FlowRecord(BaseModel):
    slug: str
    filename: str
    name: str
    version: str
    description: str | None = None
    steps_count: int
    webhook_enabled: bool = False
    updated_at: str
    flow_yaml: str


def validate_flow_slug(slug: str) -> str:
    """Validate slug characters to prevent path traversal."""
    cleaned = slug.strip()
    if not cleaned or not SLUG_PATTERN.fullmatch(cleaned):
        raise ValueError(f"Invalid flow slug: {slug}")
    return cleaned


def _slug_from_path(path: Path) -> str:
    return path.stem.removesuffix(".flow")


def _ensure_within_flows_dir(flows_dir: Path, target: Path) -> Path:
    base = flows_dir.resolve()
    resolved = target.resolve()
    if not resolved.is_relative_to(base):
        raise ValueError(f"Path traversal denied: {target}")
    return resolved


def _build_flow_record(path: Path, text: str | None = None) -> FlowRecord:
    raw_yaml = text if text is not None else path.read_text(encoding="utf-8")
    flow = load_flow_spec_from_yaml_text(raw_yaml)
    stat = path.stat()
    updated_at = datetime.fromtimestamp(stat.st_mtime, tz=UTC).isoformat()
    webhook_enabled = bool(flow.trigger and flow.trigger.webhook_enabled)
    return FlowRecord(
        slug=_slug_from_path(path),
        filename=path.name,
        name=flow.name,
        version=flow.version,
        description=flow.description,
        steps_count=len(flow.steps),
        webhook_enabled=webhook_enabled,
        updated_at=updated_at,
        flow_yaml=raw_yaml,
    )


def list_flow_records(flows_dir: Path) -> list[FlowRecord]:
    """Scan flows_dir for valid Flow YAML files (non-recursive)."""
    if not flows_dir.is_dir():
        return []

    records_by_slug: dict[str, FlowRecord] = {}
    candidates = sorted(
        path
        for path in flows_dir.iterdir()
        if path.is_file() and path.suffix.lower() in FLOW_SUFFIXES
    )
    for path in candidates:
        slug = _slug_from_path(path)
        if not SLUG_PATTERN.fullmatch(slug):
            continue
        try:
            record = _build_flow_record(path)
        except (FlowLoadError, OSError, ValueError) as e:
            logger.warning("Skipping invalid flow file %s: %s", path.name, e)
            continue
        if slug not in records_by_slug or path.name == f"{slug}.yaml":
            records_by_slug[slug] = record

    return list(records_by_slug.values())


def _find_flow_file(flows_dir: Path, slug: str) -> Path | None:
    cleaned = validate_flow_slug(slug)
    if not flows_dir.is_dir():
        return None

    for name in (
        f"{cleaned}.yaml",
        f"{cleaned}.flow.yaml",
        f"{cleaned}.yml",
        f"{cleaned}.flow.yml",
    ):
        candidate = _ensure_within_flows_dir(flows_dir, flows_dir / name)
        if candidate.is_file():
            return candidate
    return None


def get_flow_record(flows_dir: Path, slug: str) -> FlowRecord:
    """Read a single FlowRecord by slug."""
    path = _find_flow_file(flows_dir, slug)
    if path is None:
        raise FileNotFoundError(f"Flow not found: {slug}")
    return _build_flow_record(path)


def save_flow_record(
    flows_dir: Path,
    *,
    slug: str | None,
    flow_yaml: str,
) -> FlowRecord:
    """Validate and save Flow YAML into flows_dir/{slug}.yaml."""
    flow = load_flow_spec_from_yaml_text(flow_yaml)
    raw_slug = slug if (slug is not None and slug.strip()) else flow.name
    cleaned_slug = validate_flow_slug(raw_slug)

    flows_dir.mkdir(parents=True, exist_ok=True)
    target = _ensure_within_flows_dir(flows_dir, flows_dir / f"{cleaned_slug}.yaml")
    target.write_text(flow_yaml, encoding="utf-8")

    for alt_name in (
        f"{cleaned_slug}.flow.yaml",
        f"{cleaned_slug}.yml",
        f"{cleaned_slug}.flow.yml",
    ):
        alt_path = _ensure_within_flows_dir(flows_dir, flows_dir / alt_name)
        if alt_path != target and alt_path.is_file():
            try:
                alt_path.unlink()
            except OSError:
                pass

    return _build_flow_record(target, text=flow_yaml)


def delete_flow_record(flows_dir: Path, slug: str) -> None:
    """Delete Flow YAML file(s) matching slug."""
    cleaned_slug = validate_flow_slug(slug)
    if not flows_dir.is_dir():
        raise FileNotFoundError(f"Flow not found: {cleaned_slug}")

    deleted = False
    for name in (
        f"{cleaned_slug}.yaml",
        f"{cleaned_slug}.flow.yaml",
        f"{cleaned_slug}.yml",
        f"{cleaned_slug}.flow.yml",
    ):
        candidate = _ensure_within_flows_dir(flows_dir, flows_dir / name)
        if candidate.is_file():
            candidate.unlink()
            deleted = True

    if not deleted:
        raise FileNotFoundError(f"Flow not found: {cleaned_slug}")
