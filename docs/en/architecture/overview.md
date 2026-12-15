# Architecture Overview

AutoFlow separates its deterministic execution core (`backend/app/`) from optional domain plugins (`plugins/`):

- **Core (`backend/app/`)**: Typed `Settings` (`app.core.settings`), `Plugin` / `CatalogEntry` base ABI (`app.core.plugin`), `Registry`, `RunSession` (linear & topological DAG runner with replay/fork/diff), filesystem `FlowStore` & `HubStore`, AES-256-GCM `SecretsVault`, REST `/api/v1/*`, and stateless Streamable HTTP `/mcp`.
- **Plugins (`plugins/`)**: Subclass `app.core.plugin.Plugin`, declare `actions`, `checks`, and self-describing `action_catalog` / `check_catalog` metadata, and are enabled via `plugins/plugins.yaml`. Optional heavy dependencies (such as `pyautogui` for `desktop_checkin`) live under optional extras (`uv sync --extra desktop`), never in core dependencies.
- **Boundary enforcement**: `backend/tests/test_architecture_guards.py` verifies via AST inspection that `backend/app/` never imports `plugins.*` or hardcodes plugin-specific catalogs.

For detailed Chinese documentation, see [`docs/zh/architecture/overview.md`](../../zh/architecture/overview.md).
