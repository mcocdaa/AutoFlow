# AutoFlow — Notes for Coding Agents

AutoFlow is the deterministic DAG execution and step-debugger engine (`Trigger -> Action -> Check`) for AI agent teams. User docs live in [README.md](README.md) / [README_CN.md](README_CN.md).

## Navigation & Pre-Decision Gate (Read First)

- **Decision & Doc Ledger**: [docs/README.md](docs/README.md) — **read before any design choice, contract edit, config change, or release operation** (lists all `user-approved` anchors and every active doc with concrete read triggers).
- **Parent / Umbrella Workspace Check**: Directory-based rule loaders stop at `.git`. Before cross-repo integration, scheduling, deployment, or release tasks, locate and read any umbrella workspace `AGENTS.md` via `git rev-parse --show-superproject-working-tree` (or inspect ancestor directories for an umbrella `AGENTS.md`).
- **OpenClaw Bridge Submodule**: [plugins/openclaw/openclaw_plugin/AGENTS.md](plugins/openclaw/openclaw_plugin/AGENTS.md) — read before modifying `/api/v1/runs*`, `/api/v1/plugins`, or `FlowSpec` contracts.

## Hard Invariants

- **Unidirectional core -> plugin boundary**: `backend/app/` defines `Plugin`, `CatalogEntry`, `Registry`, `FlowStore`, `HubStore`, and built-in `core.*` / `text.contains` primitives. Core MUST NEVER import `plugins.*`, depend on optional plugin packages (e.g. `pyautogui`), or hardcode plugin-specific catalogs/URLs. Enforced by `backend/tests/test_architecture_guards.py` and anchored in [docs/zh/architecture/overview.md](docs/zh/architecture/overview.md#part-i-user-design).
- **Typed configuration & fail-fast boot**: Configuration lives in `backend/app/core/settings.py` (`Settings.from_env()`) with zero import-time CLI parsing or logging side effects. `backend/app/core/router_loader.py` MUST raise on broken router imports rather than swallowing errors.
- **Strict FlowSpec schema**: `FlowSpec` / `StepSpec` use Pydantic `extra="forbid"`. Any Quick Start or skill YAML example MUST include `version: "1"`, step `id`, and structured `action: { type, params }`. See [docs/zh/specs/flow.md](docs/zh/specs/flow.md#part-i-user-design).
- **Single-source storage & honest templates**: REST `/api/v1/flows` and MCP flow tools share `app.runtime.storage.flow_store`; Flow Hub loads templates from `flows/templates/` via `app.runtime.storage.hub_store` without fabricated install counts or ratings.
- **Secrets & hygiene**: Vault master key env var is `AUTOFLOW_SECRETS_KEY` (legacy fallback `VAULT_SECRET_KEY`). Never commit `.env`, credentials, host-local paths, or mirror URLs in lockfiles (`env -u UV_DEFAULT_INDEX uv lock`).
- **Single-image web + API**: Web UI, REST API, and stateless `/mcp` ship together via `backend/Dockerfile` (`:3000` in container, `:3001` default host port; local Vite dev server runs on `:5180`).
- **Documentation hygiene**: Every tracked active doc under `docs/` must declare `Status:` and `Authority:` within its first 10 lines and be indexed in [docs/README.md](docs/README.md), verified by `python3 scripts/check_docs_architecture.py`.

## Essential Commands

```bash
# Docs architecture guard & backend checks (from repo root, single uv workspace)
python3 scripts/check_docs_architecture.py
uv sync --frozen
uv run --frozen ruff check backend/app backend/tests plugins scripts/check_docs_architecture.py
uv run --frozen ruff format --check backend/app backend/tests plugins scripts/check_docs_architecture.py
uv run --frozen pytest -q

# Frontend checks & web build
cd frontend && npm run lint && npm run build:web

# Unified check script & local/Docker launch
./scripts/check.sh
./scripts/start.sh                  # Docker full-stack (:3001)
./scripts/start.sh local all        # Local backend (:3001) + frontend (:5180)
```

## Pre-Commit Checklist

- [ ] `python3 scripts/check_docs_architecture.py` passes
- [ ] `uv run ruff check backend/app backend/tests plugins` and `ruff format --check` pass
- [ ] `uv run pytest -q` passes (including architecture, README Quick Start schema, and host-path guards)
- [ ] `cd frontend && npm run lint && npm run build:web` passes
- [ ] Env var or API changes are reflected in `.env.example`, `README*.md`, and `docs/`
