# @file /backend/tests/test_architecture_guards.py
# @brief Machine-enforced architectural boundaries, Quick Start contract, config & hygiene guards
# @create 2026-12-14

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest
from app.api.v1.plugins import build_plugins_response
from app.core.plugin import CatalogEntry, Plugin
from app.core.registry import ActionContext, Registry
from app.core.router_loader import include_routers_from_directory
from app.core.settings import Settings
from app.runtime.loaders import load_flow_spec_from_yaml_text
from fastapi import APIRouter
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_APP_DIR = REPO_ROOT / "backend" / "app"


def _iter_python_files(root: Path) -> list[Path]:
    return sorted(
        p for p in root.rglob("*.py") if "__pycache__" not in p.parts and p.is_file()
    )


def _extract_imports(tree: ast.AST) -> list[str]:
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def test_core_never_imports_plugins_or_optional_desktop_deps() -> None:
    forbidden_prefixes = ("plugins", "pyautogui", "pygetwindow")
    violations: list[str] = []

    for py_file in _iter_python_files(BACKEND_APP_DIR):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for mod in _extract_imports(tree):
            if mod == "plugins" or any(
                mod == prefix or mod.startswith(f"{prefix}.")
                for prefix in forbidden_prefixes
            ):
                violations.append(f"{py_file.relative_to(REPO_ROOT)} imports {mod}")

    assert not violations, "Core boundary violations:\n" + "\n".join(violations)


def test_core_contains_no_hardcoded_plugin_domain_catalog() -> None:
    forbidden_tokens = (
        "KNOWN_CATALOG_METADATA",
        "zhihu",
        "deepseek",
        "desktop_checkin",
    )
    violations: list[str] = []

    for py_file in _iter_python_files(BACKEND_APP_DIR):
        text = py_file.read_text(encoding="utf-8")
        lowered = text.lower()
        for token in forbidden_tokens:
            if token.lower() in lowered:
                violations.append(
                    f"{py_file.relative_to(REPO_ROOT)} references '{token}'"
                )

    assert not violations, "Plugin domain leaked into core:\n" + "\n".join(violations)


def test_mcp_layer_does_not_import_http_routes() -> None:
    mcp_dir = BACKEND_APP_DIR / "mcp"
    violations: list[str] = []
    for py_file in _iter_python_files(mcp_dir):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for mod in _extract_imports(tree):
            if mod == "app.api" or mod.startswith("app.api."):
                violations.append(f"{py_file.relative_to(REPO_ROOT)} imports {mod}")

    assert not violations, "MCP -> API layering violation:\n" + "\n".join(violations)


def test_pyproject_keeps_pyautogui_out_of_core_dependencies() -> None:
    data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    core_deps = [d.lower() for d in data["project"]["dependencies"]]
    assert not any("pyautogui" in d for d in core_deps)

    desktop_extra = [
        d.lower() for d in data["project"]["optional-dependencies"]["desktop"]
    ]
    assert any("pyautogui" in d for d in desktop_extra)


def test_settings_unifies_vault_key_and_rejects_unknown_attributes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    empty_env = tmp_path / ".env"
    empty_env.write_text("", encoding="utf-8")

    monkeypatch.delenv("AUTOFLOW_SECRETS_KEY", raising=False)
    monkeypatch.setenv("VAULT_SECRET_KEY", "legacy-key")
    s_legacy = Settings.from_env(env_file=empty_env)
    assert s_legacy.secrets_master_key == "legacy-key"

    monkeypatch.setenv("AUTOFLOW_SECRETS_KEY", "canonical-key")
    s_canonical = Settings.from_env(env_file=empty_env)
    assert s_canonical.secrets_master_key == "canonical-key"

    with pytest.raises(AttributeError):
        _ = s_canonical.NON_EXISTENT_SETTING_TYPO  # type: ignore[attr-defined]


def test_router_loader_fails_fast_on_broken_router(tmp_path: Path) -> None:
    pkg_dir = tmp_path / "broken_routers_pkg"
    pkg_dir.mkdir()
    (pkg_dir / "__init__.py").write_text("", encoding="utf-8")
    (pkg_dir / "bad_route.py").write_text(
        "raise RuntimeError('broken router boom')\n", encoding="utf-8"
    )

    sys.path.insert(0, str(tmp_path))
    try:
        parent = APIRouter()
        with pytest.raises(RuntimeError, match="broken router boom"):
            include_routers_from_directory(parent, "broken_routers_pkg", pkg_dir)
    finally:
        sys.path.remove(str(tmp_path))
        for mod_name in list(sys.modules):
            if mod_name == "broken_routers_pkg" or mod_name.startswith(
                "broken_routers_pkg."
            ):
                sys.modules.pop(mod_name, None)


def test_self_describing_plugin_populates_catalog_without_core_changes() -> None:
    class CustomPlugin(Plugin):
        name = "custom-demo"
        version = "1.2.3"
        description = "自定义插件"
        description_en = "Custom plugin"
        actions = {"custom.ping": "_ping"}
        action_catalog = {
            "custom.ping": CatalogEntry(
                label="自定义 Ping",
                label_en="Custom Ping",
                desc="返回 pong",
                desc_en="Returns pong",
                icon="api",
                category="custom",
                default_params={"target": "local"},
            )
        }

        def _ping(self, ctx: ActionContext, params: dict[str, Any]) -> dict[str, Any]:
            return {"pong": params.get("target")}

    reg = Registry()
    CustomPlugin().register(reg)
    resp = build_plugins_response(reg)

    assert len(resp.plugins) == 1
    assert resp.plugins[0].description == "自定义插件"
    assert resp.plugins[0].description_en == "Custom plugin"
    assert len(resp.catalog) == 1
    assert resp.catalog[0].type == "custom.ping"
    assert resp.catalog[0].label == "自定义 Ping"
    assert resp.catalog[0].label_en == "Custom Ping"
    assert resp.catalog[0].defaultParams == {"target": "local"}


def test_hub_templates_have_no_fabricated_metrics() -> None:
    from app.main import app

    client = TestClient(app)
    res = client.get("/api/v1/hub/flows")
    assert res.status_code == 200
    items = res.json()
    assert len(items) >= 3
    for item in items:
        assert "installs" not in item
        assert "rating" not in item


@pytest.mark.parametrize("readme_name", ["README.md", "README_CN.md"])
def test_readme_quickstart_curl_passes_strict_schema_and_executes(
    readme_name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.main import app

    text = (REPO_ROOT / readme_name).read_text(encoding="utf-8")
    match = re.search(
        r"PUT http://localhost:3001/api/v1/flows/hello-agent[\s\S]*?-d '(\{[\s\S]*?\})'",
        text,
    )
    assert match is not None, f"Could not find Quick Start PUT curl in {readme_name}"
    payload = json.loads(match.group(1))
    flow_yaml = payload["flow_yaml"]

    # 1. Strict FlowSpec validation (extra='forbid')
    spec = load_flow_spec_from_yaml_text(flow_yaml)
    assert spec.name == "hello-agent"
    assert spec.version == "1"

    # 2. Live save + execute flow via TestClient
    flows_dir = tmp_path / "flows"
    flows_dir.mkdir()
    monkeypatch.setenv("FLOWS_DIR", str(flows_dir))

    client = TestClient(app)
    put_res = client.put("/api/v1/flows/hello-agent", json=payload)
    assert put_res.status_code == 200, put_res.text
    saved_file = flows_dir / "hello-agent.yaml"
    assert saved_file.is_file()

    exec_res = client.post(
        "/api/v1/runs/execute",
        json={"flow_yaml": saved_file.read_text(encoding="utf-8")},
    )
    assert exec_res.status_code == 200, exec_res.text
    run = exec_res.json()
    assert run["status"] == "success"
    assert run["steps"][0]["check_passed"] is True


def test_openclaw_submodule_skill_example_executes_against_backend() -> None:
    from app.main import app

    skill_path = (
        REPO_ROOT
        / "plugins"
        / "openclaw"
        / "openclaw_plugin"
        / "skills"
        / "autoflow"
        / "SKILL.md"
    )
    if not skill_path.is_file():
        pytest.skip("openclaw_plugin submodule not initialized")

    text = skill_path.read_text(encoding="utf-8")
    match = re.search(r"```json\s*(\{[\s\S]*?\"flowYaml\"[\s\S]*?\})\s*```", text)
    assert match is not None
    example = json.loads(match.group(1))

    client = TestClient(app)
    res = client.post(
        "/api/v1/runs/execute",
        json={
            "flow_yaml": example["flowYaml"],
            "input": example.get("input"),
            "vars": example.get("vars") or {},
        },
    )
    assert res.status_code == 200, res.text
    run = res.json()
    assert run["status"] == "success"
    assert run["steps"][0]["action_output"]["message"] == "Hello, John!"


def test_tracked_files_have_no_host_paths_or_lockfile_mirrors() -> None:
    tracked = subprocess.check_output(
        ["git", "ls-files"], cwd=REPO_ROOT, text=True
    ).splitlines()

    forbidden_paths = (
        "/" + "home" + "/" + "mcocdaa",
        "/" + "Users" + "/",
        "C:" + "\\" + "Users" + "\\",
        "C:" + "\\" + "ALLFileDir",
    )
    violations: list[str] = []
    for rel in tracked:
        path = REPO_ROOT / rel
        if not path.is_file() or path.is_symlink():
            continue
        if path.suffix.lower() in {".png", ".gif", ".jpg", ".jpeg", ".ico", ".woff2"}:
            continue
        content = path.read_text(encoding="utf-8", errors="ignore")
        for needle in forbidden_paths:
            if needle in content:
                violations.append(f"{rel} contains forbidden path fragment")

    assert not violations, "Host path leaks found:\n" + "\n".join(violations)

    mirror_hosts = ("tsinghua", "npmmirror", "mirrors.aliyun", "pypi.tuna")
    for lock_rel in ("uv.lock", "frontend/package-lock.json"):
        lock_path = REPO_ROOT / lock_rel
        if lock_path.is_file():
            lock_text = lock_path.read_text(encoding="utf-8").lower()
            for host in mirror_hosts:
                assert host not in lock_text, (
                    f"Mirror host '{host}' leaked in {lock_rel}"
                )
