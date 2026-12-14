# AutoFlow — Notes for Coding Agents

AutoFlow is the deterministic DAG execution and step-debugger engine (`Trigger -> Action -> Check`) for AI agent teams. User docs live in [README.md](README.md) / [README_CN.md](README_CN.md).

## Architecture & Key Pointers

- [docs/zh/architecture/overview.md](docs/zh/architecture/overview.md) — Runtime layering, core-vs-plugin isolation, and storage model.
- [docs/zh/modules/runner.md](docs/zh/modules/runner.md) — `RunSession` linear/DAG execution, replay, time-travel `fork_from_run`, and step diff invariants.
- [docs/zh/modules/mcp.md](docs/zh/modules/mcp.md) — Stateless Streamable HTTP `/mcp` server and tool surface.
- [docs/zh/modules/secrets.md](docs/zh/modules/secrets.md) — AES-256-GCM Secrets Vault (`AUTOFLOW_SECRETS_KEY`), `{{secrets.*}}` injection, and output redaction.
- [docs/en/plugin-dev-guide.md](docs/en/plugin-dev-guide.md) / [docs/zh/plugin-dev-guide.md](docs/zh/plugin-dev-guide.md) — `app.core.plugin.Plugin` ABI and self-describing `CatalogEntry` metadata.
- [plugins/openclaw/openclaw_plugin/AGENTS.md](plugins/openclaw/openclaw_plugin/AGENTS.md) — OpenClaw bridge submodule rules and contract tests.

## Hard Invariants

- **Unidirectional core -> plugin boundary**: `backend/app/` defines `Plugin`, `CatalogEntry`, `Registry`, `FlowStore`, `HubStore`, and built-in `core.*` / `text.contains` primitives. Core MUST NEVER import `plugins.*`, depend on optional plugin packages (e.g. `pyautogui`), or hardcode plugin-specific catalogs/URLs. Enforced by `backend/tests/test_architecture_guards.py`.
- **Typed configuration & fail-fast boot**: Configuration lives in `backend/app/core/settings.py` (`Settings.from_env()`) with zero import-time CLI parsing or logging side effects. `backend/app/core/router_loader.py` MUST raise on broken router imports rather than swallowing errors.
- **Strict FlowSpec schema**: `FlowSpec` / `StepSpec` use Pydantic `extra="forbid"`. Any Quick Start or skill YAML example MUST include `version: "1"`, step `id`, and structured `action: { type, params }`.
- **Single-source storage & honest templates**: REST `/api/v1/flows` and MCP flow tools share `app.runtime.storage.flow_store`; Flow Hub loads templates from `flows/templates/` via `app.runtime.storage.hub_store` without fabricated install counts or ratings.
- **Secrets & hygiene**: Vault master key env var is `AUTOFLOW_SECRETS_KEY` (legacy fallback `VAULT_SECRET_KEY`). Never commit `.env`, credentials, host-local paths, or mirror URLs in lockfiles (`env -u UV_DEFAULT_INDEX uv lock`).
- **Single-image web + API**: Web UI and FastAPI ship together via `backend/Dockerfile` (`:3000` in container, `:3001` default host port; local Vite dev server runs on `:5180`).

## Essential Commands

```bash
# Backend checks & tests (from repo root, single uv workspace)
uv sync --frozen
uv run --frozen ruff check backend/app backend/tests plugins
uv run --frozen ruff format --check backend/app backend/tests plugins
uv run --frozen pytest -q

# Frontend checks & web build
cd frontend && npm run lint && npm run build:web

# Unified check script & local/Docker launch
./scripts/check.sh
./scripts/start.sh                  # Docker full-stack (:3001)
./scripts/start.sh local all        # Local backend (:3001) + frontend (:5180)
```

## Pre-Commit Checklist

- [ ] `uv run ruff check backend/app backend/tests plugins` and `ruff format --check` pass
- [ ] `uv run pytest -q` passes (including architecture, README Quick Start schema, and host-path guards)
- [ ] `cd frontend && npm run lint && npm run build:web` passes
- [ ] Env var or API changes are reflected in `.env.example`, `README*.md`, and `docs/`
