# AutoFlow Documentation & Decision Ledger

Single entry point for all binding user decisions and active architecture, specification, and module documents in AutoFlow. Read this ledger before proposing architecture changes, modifying contracts, or altering deployment workflows.

## User-Approved Anchors (`Authority: user-approved`)

Binding decisions approved by the owner. Never override silently; surface tradeoffs and obtain explicit approval before changing any row.

| Domain | Binding Decision / Anchor | Scope | Date | Canonical Doc |
| --- | --- | --- | --- | --- |
| Core Boundary | Unidirectional `core -> plugin` boundary: `backend/app/` must never import `plugins.*`, depend on optional desktop packages, or hardcode plugin catalogs (AST-guarded by `backend/tests/test_architecture_guards.py`). | `backend/app/`, `plugins/` | 2026-12-14 | [zh/architecture/overview.md](zh/architecture/overview.md#part-i-user-design) |
| Flow Contract | Strict Pydantic `extra="forbid"` v1 `FlowSpec` (`version: "1"`, step `id`, structured `action: { type, params }`); all examples and skills must validate cleanly. | Runtime loader, API, plugins, skills | 2026-12-14 | [zh/specs/flow.md](zh/specs/flow.md#part-i-user-design) |
| Storage & Hub | REST `/api/v1/flows` and MCP share single-source `FlowStore`; `HubStore` loads templates from `flows/templates/` with zero fabricated install counts or ratings. | `backend/app/runtime/storage/` | 2026-12-14 | [zh/architecture/overview.md](zh/architecture/overview.md#part-i-user-design) |
| Secrets Vault | Credentials use AES-256-GCM `SecretsVault` (`AUTOFLOW_SECRETS_KEY`) with `{{secrets.*}}` injection and full-pipeline redaction; never store plaintext secrets in YAML or Git. | `backend/app/core/secrets_vault.py`, plugins | 2026-12-14 | [zh/modules/secrets.md](zh/modules/secrets.md) |
| Packaging & MCP | Web UI, REST API, and stateless Streamable HTTP `/mcp` ship in one `backend/Dockerfile` container (`:3000` internal, `:3001` default host port). | `backend/Dockerfile`, `docker-compose.yml` | 2026-12-14 | [zh/modules/mcp.md](zh/modules/mcp.md) |
| CI vs CD | Push/PR CI runs fast lint, format, unit/contract tests, `docker compose config --quiet`, and doc guard only; Docker builds, GHCR pushes, and GitHub Releases run solely in tag-gated `release.yml`. | `.github/workflows/` | 2026-12-24 | [../.github/workflows/ci.yml](../.github/workflows/ci.yml) |

## Active Docs Routing Table

Every tracked active design, specification, module, and subproject document must appear here with a concrete task-driven read trigger.

| Document | Status | Authority | When to Read (Trigger) |
| --- | --- | --- | --- |
| [zh/architecture/overview.md](zh/architecture/overview.md) | `active` | `mixed (Part I user-approved; Part II ai-derived)` | Before changing runtime layering, core-vs-plugin boundaries, or storage architecture. |
| [zh/specs/flow.md](zh/specs/flow.md) | `active` | `mixed (Part I user-approved; Part II ai-derived)` | Before adding or changing `FlowSpec` / `StepSpec` YAML schema fields or validation rules. |
| [zh/specs/plugin-sdk.md](zh/specs/plugin-sdk.md) | `active` | `mixed (Part I user-approved; Part II ai-derived)` | Before modifying `app.core.plugin.Plugin` ABI, `CatalogEntry`, loader lifecycle, or plugin safety boundaries. |
| [zh/specs/trigger-doc.md](zh/specs/trigger-doc.md) | `active` | `ai-derived` | Before implementing or modifying TriggerDoc schema or scheduled/event trigger contracts. |
| [zh/modules/runner.md](zh/modules/runner.md) | `active` | `mixed (Part I user-approved; Part II ai-derived)` | Before touching `RunSession` linear/DAG execution, debug sessions, replay, time-travel `fork_from_run`, or step `diff`. |
| [zh/modules/mcp.md](zh/modules/mcp.md) | `active` | `mixed (Part I user-approved; Part II ai-derived)` | Before changing `/mcp` Streamable HTTP endpoints, MCP tool schemas, `MCP_TOKEN` auth, or `FLOWS_DIR` discovery. |
| [en/modules/mcp.md](en/modules/mcp.md) | `active` | `mixed (Part I user-approved; Part II ai-derived)` | English mirror of the MCP module guide; update in lockstep with [zh/modules/mcp.md](zh/modules/mcp.md). |
| [zh/modules/secrets.md](zh/modules/secrets.md) | `active` | `user-approved` | Before changing `SecretsVault` encryption, `AUTOFLOW_SECRETS_KEY`, `{{secrets.*}}` substitution, or log/artifact redaction. |
| [en/modules/secrets.md](en/modules/secrets.md) | `active` | `user-approved` | English summary of Secrets Vault rules; update in lockstep with [zh/modules/secrets.md](zh/modules/secrets.md). |
| [zh/modules/observability.md](zh/modules/observability.md) | `active` | `ai-derived` | Before changing structured run logging fields or artifact offloading layout. |
| [zh/backend/overview.md](zh/backend/overview.md) | `active` | `ai-derived` | Before adding backend services, routers, or persistence responsibilities. |
| [zh/backend/api-conventions.md](zh/backend/api-conventions.md) | `active` | `ai-derived` | Before introducing new `/api/v1/*` endpoints, error envelopes, or idempotency semantics. |
| [zh/frontend/overview.md](zh/frontend/overview.md) | `active` | `ai-derived` | Before modifying Vue 3 routes, DAG canvas views, i18n, or frontend-to-API mappings. |
| [en/frontend/overview.md](en/frontend/overview.md) | `active` | `ai-derived` | English mirror of the frontend overview; update in lockstep with [zh/frontend/overview.md](zh/frontend/overview.md). |
| [zh/plugin-dev-guide.md](zh/plugin-dev-guide.md) | `active` | `ai-derived` | Before authoring a new plugin or updating plugin authoring conventions and helpers. |
| [en/plugin-dev-guide.md](en/plugin-dev-guide.md) | `active` | `ai-derived` | English mirror of the plugin development guide; update in lockstep with [zh/plugin-dev-guide.md](zh/plugin-dev-guide.md). |
| [roadmap.md](roadmap.md) | `active` | `ai-derived` | Before prioritizing upcoming framework capabilities or evaluating plugin gap items. |
| [examples/index.md](examples/index.md) | `active` | `ai-derived` | Before adding or verifying runnable engine/team example flows or checking draft capability gaps. |
| [../plugins/openclaw/openclaw_plugin/AGENTS.md](../plugins/openclaw/openclaw_plugin/AGENTS.md) | `active` | `user-approved` | Before modifying `/api/v1/runs*`, `/api/v1/plugins`, or `FlowSpec` contracts consumed by the OpenClaw submodule. |
