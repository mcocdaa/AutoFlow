# Secrets（敏感信息管理）

> Status: active | Authority: user-approved

任何凭证（Cookie / Token / API Key / 密码）不得明文写入 Flow YAML 或提交至 Git。AutoFlow 提供两层机制管理敏感凭据：

## 1. AES-256-GCM 密钥保险箱（Secrets Vault）

- 实现位于 `backend/app/core/secrets_vault.py`，REST 接口位于 `/api/v1/secrets`。
- 主密钥通过环境变量 **`AUTOFLOW_SECRETS_KEY`** 配置（兼容旧别名 `VAULT_SECRET_KEY`）；未配置时首次启动自动生成 256 位随机密钥并持久化到 `artifacts/vault/.vault_key`（权限 `0600`）。
- 流程步骤参数中通过 `{{secrets.NAME}}` 模板注入明文值；运行记录与大产物自动应用 `SecretsVault.mask_text()` / `mask_data()` 全链路脱敏。

## 2. 插件级环境变量引用（`config.yaml`）

- 插件目录 `config.yaml` 中的 `secrets` / `defaults` 支持 `"env:VAR"` 语法，由 `app.core.plugin.Plugin.setting()` 在运行时按需解析对应环境变量，不在核心代码中硬编码任何插件专属密钥名。
