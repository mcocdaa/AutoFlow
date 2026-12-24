# 架构总览

> Status: active | Authority: mixed (Part I user-approved; Part II ai-derived)

本文档给出 AutoFlow 的框架级架构视图：核心概念、模块边界与关键数据流。更细的格式/约定请以规范文档为准：

- Flow：[`../specs/flow.md`](../specs/flow.md)
- TriggerDoc：[`../specs/trigger-doc.md`](../specs/trigger-doc.md)
- Plugin SDK：[`../specs/plugin-sdk.md`](../specs/plugin-sdk.md)

## Part I: User Design

以下为核心绑定约束（`Authority: user-approved`），跨会话与重构期间必须保持一致：

### 核心与插件单向边界

- **通用核心（`backend/app/`）**：仅包含 `Settings`、`Plugin` / `CatalogEntry` 基类、`Registry`、`RunSession`（线性与 DAG 分层执行）、`FlowStore`、`HubStore`、`SecretsVault`、REST `/api/v1/*` 与 `/mcp` Server，以及 `core.*` / `text.contains` 最小内置原语。
- **插件层（`plugins/`）**：通过继承 `app.core.plugin.Plugin` 声明自身的 `description`、`actions`、`checks` 与 `action_catalog` / `check_catalog` 元数据，由 `plugin_loader` 根据 `plugins/plugins.yaml` 动态装配。
- **机器守卫**：`backend/tests/test_architecture_guards.py` 以 AST 静态检查保证 `backend/app/` 零反向导入 `plugins.*`、零引入可选插件依赖（如 `pyautogui`）、零硬编码插件专属元数据。

### 单一存储源与诚实模板目录

- REST `/api/v1/flows` 与 MCP 流程工具共享同一 `app.runtime.storage.flow_store`。
- Flow Hub 通过 `app.runtime.storage.hub_store` 从 `flows/templates/` 加载模板，不虚构安装数或评分字段。

## Part II: AI-Derived Implementation

以下为服务于 Part I 的当前分层与实现结构（`Authority: ai-derived`，可根据演进需要重构替换）：

### 分层与边界

AutoFlow 按“框架运行时 + 多端客户端 + 插件扩展”拆分，核心目标是把自动化任务稳定地跑起来，并让领域能力以插件方式接入。

- **Trigger 层**：决定何时启动某个 Flow（定时/事件/文档触发等）。
- **Flow 层**：描述要执行的步骤序列（Step），每步包含 Action，可选 Check。
- **Runner 层**：负责加载 TriggerDoc/Flow，执行步骤，管理状态机、重试、幂等与产物。
- **Adapter/Driver 层**：对接桌面/移动等多端能力（点击、输入、抓取、OCR 等），屏蔽平台差异。
- **Plugin 层**：扩展 TriggerType/Action/Check 与配置 UI；插件只描述领域能力，不侵入框架核心。

### 核心数据流

1. 用户通过 UI 或文件生成 TriggerDoc/Flow（可版本化）。
2. Trigger 触发后，Runner 装载配置，生成一次执行实例（Run）。
3. Runner 按 Step 顺序执行 Action，并按配置决定是否执行 Check。
4. Runner 产生日志与产物（截图/HTML/JSON），并更新执行状态（成功/失败/暂停/重跑）。
5. 可选：通过后端持久化执行记录与产物索引，供前端查询与回放。

### 可靠性与可观测性（框架约定）

- **可选校验**：每步可配置 Check；未配置时默认不校验（先跑通，再加严）。
- **失败策略**：按错误类型区分“可重试/不可重试”；支持指数退避与最大次数。
- **幂等与去重**：建议以 TriggerDoc/Flow 版本 + 业务主键生成幂等键，避免重复执行。
- **产物落盘**：关键步骤建议落盘截图/页面快照/原始响应，便于复现与追责。

## 相关索引

- 架构文档索引：[`../../architecture/index.md`](../../architecture/index.md)
- 插件开发指南：[`../plugin-dev-guide.md`](../plugin-dev-guide.md)
