# Secrets Vault & Credential Management

> Status: active | Authority: user-approved

Credentials (API keys, cookies, tokens, passwords) must never be written in plaintext inside Flow YAML or committed to git. AutoFlow supports two layers:

1. **AES-256-GCM Secrets Vault** (`backend/app/core/secrets_vault.py`, `/api/v1/secrets`):
   - Master key env var: **`AUTOFLOW_SECRETS_KEY`** (legacy fallback alias: `VAULT_SECRET_KEY`). When unset, a 256-bit key is generated and persisted with mode `0600` under `artifacts/vault/.vault_key`.
   - Steps reference secrets via `{{secrets.NAME}}`; logs, run outputs, and artifacts are automatically redacted.
2. **Plugin `config.yaml` env references**:
   - Individual plugins declare `env:VAR` entries in their own `config.yaml` and resolve them through `app.core.plugin.Plugin.setting()`.

See also [`docs/zh/modules/secrets.md`](../../zh/modules/secrets.md).
