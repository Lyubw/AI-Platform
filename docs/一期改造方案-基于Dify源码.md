# 一期改造方案：基于 Dify 的 AI 中台 / 低代码 Agent 平台

> 适用目标：在第一期快速交付一个“类 Dify 的低代码 Agent 开发与治理平台”，同时保留后续升级 Dify 官方版本的能力。

## 1. 结论

一期不建议重写 Dify，也不建议只做 Dify 换皮。推荐方案是：

```text
你的自研前端 + Agent Platform 适配层 + 轻改 Dify 前端 + 保留 Dify Runtime
```

职责划分：

```text
自研 AI 中台：
- 产品门户
- 智能体管理
- 模型网关
- Tool / MCP / Skill 治理
- Prompt 管理
- 记忆
- RAG 增强
- 评测
- 发布
- 可观测
- 认证、权限、审计

Dify：
- Workflow 画布
- 节点配置
- 调试运行
- Workflow Runtime
- Worker
- Sandbox
- 部分知识库能力，一期可复用
```

核心原则：

```text
1. Dify 是编排内核，不是你的完整产品。
2. 你的平台是产品控制层，掌控用户、租户、权限、模型、工具、评测、观测、发布。
3. 不直接读写 Dify 数据库。
4. 不让业务前端或外部系统直接调用 Dify API。
5. 所有 Dify 交互都通过 DifyAdapter 收口。
6. 一期不改 Dify workflow runtime、变量系统、worker、sandbox 核心逻辑。
```

## 2. 源码依据与版本假设

建议一期固定 Dify 官方稳定 tag，不直接跟 `main` 开发。当前调研基于 `langgenius/dify` 官方仓库结构。

关键源码目录：

| 模块 | Dify 源码路径 | 一期用途 |
|---|---|---|
| 前端入口 | `web/app` | Dify Web 前端、路由、控制台页面 |
| Workflow UI | `web/app/components/workflow` | 画布、节点面板、节点配置、调试运行 |
| 前端 API client | `web/service` | apps、workflow、datasets、tools、models 等接口调用 |
| 控制台 API | `api/controllers/console` | Dify 控制台应用、工作流、知识库、模型配置等管理接口 |
| 应用公开 API | `api/controllers/service_api` | Dify 应用运行 API，对外 chat/workflow 调用 |
| Workflow Runtime | `api/core/workflow` | 工作流执行、节点运行、图编译、流式输出 |
| RAG | `api/core/rag` | 知识库检索、召回、上下文处理 |
| Tools | `api/core/tools` | 内置工具、工具调用能力 |
| MCP | `api/core/mcp` | MCP 相关能力 |
| Memory | `api/core/memory` | Dify 原生会话记忆能力 |
| Prompt | `api/core/prompt` | Prompt 处理能力 |
| Model Runtime | `api/core/model_runtime` / 相关 provider 目录 | 模型供应商、模型调用 |
| 部署 | `docker`、`docker-compose.yaml` | Dify web、api、worker、sandbox、plugin daemon 等服务 |

一期需要重点避开：

```text
api/core/workflow/*
api/core/workflow/nodes/*
api/core/model_runtime/*
api/core/rag/*
api/core/tools/*
sandbox
worker 执行流程
数据库主表结构
```

这些位置可以读、可以挂轻量 hook，但不要大规模重写。

## 3. 一期目标

一期交付目标：

```text
1. 用户能在你的 AI 中台里创建、管理、发布智能体。
2. 用户能进入 Dify Workflow 画布完成低代码编排。
3. 模型调用统一经过你的模型网关。
4. 工具、MCP、Skill、Prompt、RAG、记忆、评测、观测、审计都由你的平台治理。
5. 对外调用只暴露你的平台 API，不暴露 Dify API key。
6. 后续 Dify 升级时，主要修改 Adapter 和轻量前端补丁。
```

一期不做：

```text
1. 不自研 Workflow 画布。
2. 不重写 Dify Workflow Runtime。
3. 不重写 Dify Worker / Sandbox。
4. 不直接改 Dify 数据库主结构。
5. 不做完全自研 RAG 引擎替换，先做增强层。
6. 不把全部 Dify 节点开放给普通用户。
```

## 4. 一期整体架构

```text
浏览器
  |
  | /console
  v
你的自研前端
  - 工作台
  - 智能体中心
  - 模型中心
  - 能力中心
  - 知识中心
  - Prompt/Skill
  - 评测中心
  - 发布中心
  - 观测中心
  - 系统管理
  |
  | /dify/*
  v
轻改后的 Dify Web
  - Workflow 画布
  - 节点配置
  - 调试运行
  - 必要知识库页面
  |
  v
Agent Platform 适配层
  - DifyAdapter
  - Model Gateway
  - Tool/MCP Gateway
  - RAG Gateway
  - Memory Service
  - Prompt/Skill Service
  - Eval Service
  - Observability
  - Auth/Audit
  |
  v
Dify API / Worker / Sandbox
```

部署路由建议：

```text
https://agent.example.com/console        -> 你的自研前端
https://agent.example.com/dify           -> Dify Web
https://agent.example.com/platform-api   -> Agent Platform API
https://agent.example.com/dify-api       -> Dify API
https://agent.example.com/model-gateway  -> 模型网关，可合并到 Agent Platform
```

## 5. 页面菜单规划

一期你的系统菜单：

```text
工作台
智能体中心
模型中心
知识中心
能力中心
Prompt 中心
Skill 中心
评测中心
发布中心
观测中心
系统管理
```

页面归属：

| 页面 | 一期归属 | 说明 |
|---|---|---|
| 工作台 | 自研 | 总览、最近编辑、运行统计、告警 |
| 智能体列表 | 自研 | 展示你的 `agent_id`，不是直接展示 Dify app |
| 新建智能体 | 自研 | 选择模板、初始化 Dify app/workflow |
| Workflow 画布 | Dify Web | 跳转或 iframe 到 Dify Workflow 页面 |
| 节点配置 | Dify Web | 加节点白名单和业务节点模板 |
| 模型中心 | 自研 | 管模型网关，不让用户直接配 Dify provider key |
| 知识中心 | 混合 | 一期可复用 Dify KB，增强能力自研 |
| 能力中心 | 自研 | Tool、MCP、连接、Schema、权限 |
| Prompt/Skill | 自研 | 模板、版本、评测、复用 |
| 评测中心 | 自研 | Agent、Prompt、Skill、知识库评测 |
| 发布中心 | 自研 | API、Web、渠道发布、密钥托管 |
| 观测中心 | 自研 | Token、延迟、首 token、模型/工具链路、错误 |
| 系统管理 | 自研 | 用户、租户、角色、审计、配置 |

## 6. Dify 前端改造

### 6.1 新增平台配置层

在 Dify `web` 中新增：

```text
web/custom/platform.ts
web/custom/workflow-block-filter.ts
web/custom/business-node-presets.ts
web/custom/services/platform.ts
```

参考实现已放在：

```text
dify-patches/web/custom/platform.ts
dify-patches/web/custom/workflow-block-filter.ts
dify-patches/web/custom/business-node-presets.ts
dify-patches/web/custom/services/platform.ts
```

配置示例：

```ts
export const platformConfig = {
  name: process.env.NEXT_PUBLIC_PLATFORM_NAME || 'Agent Studio',
  platformApi: process.env.NEXT_PUBLIC_PLATFORM_API || 'http://localhost:8088',
  hideMenus: ['explore', 'tools', 'model-provider', 'billing'],
  allowedWorkflowBlocks: [
    'start',
    'llm',
    'knowledge-retrieval',
    'http-request',
    'code',
    'answer',
  ],
}
```

### 6.2 隐藏 Dify 原菜单

涉及源码：

```text
web/app
web/app/(commonLayout)
web/app/components
web/app/components/main-nav
web/app/components/app-sidebar
```

改造方式：

```ts
import { filterMainMenus } from '@/custom/workflow-block-filter'

const visibleMenus = filterMainMenus(menus)
```

目标：

```text
1. 用户不直接看到 Dify 原始产品结构。
2. Dify Web 只作为编排器，不作为完整平台门户。
3. Explore、Tools、Model Provider、Billing 等入口一期隐藏。
```

### 6.3 Workflow 节点白名单

涉及源码：

```text
web/app/components/workflow
web/app/components/workflow/block-selector
web/app/components/workflow/nodes
web/app/components/workflow/hooks
```

改造点：

```text
1. 节点选择器只展示平台允许的节点。
2. 迭代/循环/子流程等二级节点入口也要走同一套白名单。
3. 普通用户、开发者、平台管理员按角色看到不同节点。
```

示例：

```ts
import { filterWorkflowBlocks } from '@/custom/workflow-block-filter'

const visibleBlocks = filterWorkflowBlocks(allBlocks)
```

一期普通用户建议开放：

```text
Start
LLM
Knowledge Retrieval
HTTP Request
Code
Answer
```

开发者可额外开放：

```text
Condition
Variable Aggregator
Iteration
Loop
Template Transform
Tool
```

平台管理员可看到全部 Dify 节点。

### 6.4 业务节点模板

一期不要重写 Dify 节点执行引擎。业务节点通过 HTTP Request 节点 preset 实现。

示例：

```ts
export const businessNodePresets = [
  {
    key: 'query_order',
    title: '查询订单',
    baseBlockType: 'http-request',
    preset: {
      method: 'GET',
      url: '{{PLATFORM_API}}/internal/orders/{{order_id}}',
    },
  },
]
```

用户看到的是：

```text
查询订单节点
创建工单节点
查询库存节点
客户信息节点
```

底层仍然是：

```text
Dify HTTP Request Node -> Agent Platform Tool API -> 企业系统
```

兼容收益：

```text
1. 不改 api/core/workflow/nodes。
2. 后续 Dify 升级时，HTTP 节点兼容概率高。
3. 业务逻辑留在你的平台服务里。
```

## 7. Dify 后端改造

### 7.1 审计与 Trace Hook

涉及源码：

```text
api/extensions
api/controllers
api/app.py 或 Dify 当前 app 初始化入口
```

新增：

```text
api/extensions/platform_audit.py
```

参考实现：

```text
dify-patches/api/extensions/platform_audit.py
```

职责：

```text
1. 注入 trace_id。
2. 记录 tenant_id、user_id、path、status、latency。
3. 与 Agent Platform 观测链路对齐。
```

注意：

```text
一期只做轻量日志 hook，不改 Dify 原有请求生命周期。
```

### 7.2 统一登录

涉及源码：

```text
api/controllers/console/auth
web/app/signin
web/service/sso
```

一期方案：

```text
1. 你的系统作为主登录入口。
2. 登录后做 token exchange。
3. 平台维护 user/tenant/workspace 映射。
4. Dify 仅接收已认证用户，不让用户再单独注册/登录。
```

不要直接做：

```text
1. 不直接修改 Dify account 表结构。
2. 不让 Dify 成为主用户中心。
```

### 7.3 模型供应商配置收敛

涉及源码：

```text
web/app/components/header/account-setting/model-provider-page
web/service/use-models.ts
api/controllers/console/workspace
api/core/model_runtime
```

一期改法：

```text
1. 隐藏 Dify 模型供应商配置页面。
2. Dify 只配置你的 OpenAI-compatible 模型网关。
3. 模型路由、密钥、额度、成本、限流、降级都在 Agent Platform。
```

Dify 侧只看到：

```text
model: fast-chat
model: reasoning
base_url: https://agent.example.com/model-gateway/v1
```

## 8. Agent Platform 适配层设计

一期建议新建独立服务：

```text
agent-platform
```

参考代码已放在：

```text
agent-platform/app
```

核心模块：

| 模块 | 参考文件 | 职责 |
|---|---|---|
| Auth | `agent-platform/app/auth.py` | tenant/user/role 上下文 |
| Store | `agent-platform/app/store.py` | 一期 SQLite 示例，生产换 Postgres |
| Model Gateway | `agent-platform/app/model_gateway.py` | 路由、限流、降级、成本 |
| Memory | `agent-platform/app/memory.py` | 短期/长期记忆 |
| Prompt | `agent-platform/app/prompts.py` | 模板、版本、渲染 |
| Tool | `agent-platform/app/tools.py` | 注册、Schema、权限、调用 |
| MCP | `agent-platform/app/mcp_manager.py` | Server 接入、Tool 镜像 |
| Skill | `agent-platform/app/skills.py` | 技能模板、版本 |
| RAG | `agent-platform/app/rag.py` | 分片、嵌入、召回 |
| Eval | `agent-platform/app/evals.py` | 回归评测、安全评测 |
| Publish | `agent-platform/app/dify_proxy.py` | 包装 Dify app/workflow API |
| Observability | `agent-platform/app/observability.py` | trace、latency、错误 |

## 9. DifyAdapter 设计

所有 Dify 交互必须收口到 Adapter。

### 9.1 DifyAppAdapter

职责：

```text
create_app()
get_app()
archive_app()
bind_platform_agent()
sync_app_status()
```

涉及 Dify 源码/API：

```text
api/controllers/console/app
web/service/apps.ts
```

兼容策略：

```text
1. 你的业务系统只认 agent_id。
2. Dify app_id 只存在映射表。
3. Dify 控制台 API 变化时，只改 DifyAppAdapter。
```

### 9.2 DifyWorkflowAdapter

职责：

```text
get_editor_url()
import_dsl()
export_dsl()
publish()
run()
stop()
get_run_detail()
```

涉及 Dify 源码/API：

```text
web/app/components/workflow
web/service/workflow.ts
api/controllers/console/app/workflow*
api/controllers/service_api
api/core/workflow
```

兼容策略：

```text
1. 前端路由由 DifyRouteAdapter 统一生成。
2. Workflow DSL 外面包一层你的 AgentTemplateSchema。
3. 不把 Dify DSL 裸存为你的唯一模板格式。
```

### 9.3 DifyKnowledgeAdapter

职责：

```text
create_dataset()
upload_document()
sync_document_status()
retrieve()
delete_document()
```

涉及 Dify 源码/API：

```text
api/controllers/console/datasets
api/controllers/service_api
api/core/rag
web/service/datasets.ts
```

一期策略：

```text
1. 知识库管理入口放在你的平台。
2. 一期文档可同步到 Dify dataset。
3. 增强 RAG 可走 Agent Platform /rag/search。
4. 后续可逐步替换 Dify KB。
```

### 9.4 DifyCredentialAdapter

职责：

```text
create_app_api_key()
rotate_app_api_key()
disable_app_api_key()
store_secret()
```

原则：

```text
1. Dify API Key 只存服务端。
2. 前端和外部调用方永远拿不到 Dify 原 key。
3. 发布中心负责 key 生命周期。
```

### 9.5 DifyRouteAdapter

职责：

```text
get_workflow_editor_url(agent_id)
get_debug_url(agent_id)
get_dataset_url(dataset_id)
```

兼容策略：

```text
1. Dify 前端路由变化时只改这里。
2. 你的业务前端不直接拼 Dify 路由。
```

## 10. 能力分项改造

### 10.1 智能体构建与编排

Dify 源码位置：

```text
web/app/components/workflow
api/core/workflow
api/controllers/console/app/workflow*
```

一期改造：

```text
1. 自研智能体列表、创建、模板选择页面。
2. 创建智能体时绑定 Dify app/workflow。
3. 编辑编排时进入 Dify Workflow 画布。
4. 节点面板做白名单。
5. 业务节点通过 HTTP preset 显示。
```

不改：

```text
api/core/workflow
api/core/workflow/nodes
```

验收：

```text
1. 用户可从你的智能体中心创建智能体。
2. 点击编辑可进入 Dify Workflow 画布。
3. 用户只能看到角色允许的节点。
4. 工作流保存、调试、发布正常。
```

### 10.2 模型网关

Dify 关联位置：

```text
api/core/model_runtime
api/controllers/console/workspace/model_provider*
web/service/use-models.ts
```

一期改造：

```text
1. 自研模型中心。
2. 自研 OpenAI-compatible 模型网关。
3. Dify 只配置一个网关供应商。
4. 模型别名由你的平台暴露。
```

模型网关能力：

```text
模型接入
模型路由
租户限流
失败降级
成本记录
调用审计
模型调用 trace
```

兼容：

```text
1. 不改 Dify model runtime。
2. Dify 升级时，只要 OpenAI-compatible 调用方式稳定，影响小。
```

### 10.3 短期记忆

Dify 关联位置：

```text
api/core/memory
api/core/app
api/controllers/service_api
```

一期方案：

```text
1. Dify 原生会话记忆继续可用。
2. 你的平台额外记录 conversation_id 维度短期消息。
3. 对外运行 API 先写短期记忆，再调用 Dify。
4. 必要时把记忆摘要注入 workflow inputs。
```

验收：

```text
1. 同一用户同一会话可查询历史消息。
2. 发布 API 调用可写入短期记忆。
3. 支持按租户隔离。
```

### 10.4 长期记忆

一期方案：

```text
1. Agent Platform 负责提取、压缩、存储、召回。
2. 一期使用后台任务从短期会话中抽取长期记忆。
3. 召回结果作为 workflow input 或 prompt context 注入 Dify。
```

数据字段：

```text
tenant_id
user_id
memory_type
content
summary
embedding
importance
created_at
updated_at
```

兼容：

```text
长期记忆不写入 Dify 内部表，避免升级冲突。
```

### 10.5 Prompt

Dify 关联位置：

```text
api/core/prompt
web/app/components/app/configuration
```

一期方案：

```text
1. Prompt 模板、版本、评测放在你的平台。
2. Dify workflow 里使用已渲染后的 prompt 或变量引用。
3. 发布时记录 prompt_version。
```

验收：

```text
1. Prompt 可创建版本。
2. 可按变量渲染。
3. Agent 运行记录能追踪 prompt version。
```

### 10.6 Tool

Dify 关联位置：

```text
api/core/tools
web/app/components/tools
web/app/components/workflow/nodes/tool
```

一期方案：

```text
1. Tool 注册、权限、Schema 放在你的平台。
2. Dify 中优先通过 HTTP Request 节点调用 Tool Gateway。
3. 后续再接 Dify 原生 Tool 节点或插件机制。
```

调用链：

```text
Dify HTTP Node
  -> /platform-api/tools/{name}/call
  -> Schema 校验
  -> 权限校验
  -> 企业系统 / MCP Tool
  -> trace/audit
```

安全要求：

```text
1. 限制可访问域名。
2. 工具参数必须 JSON Schema 校验。
3. 工具调用必须记录审计。
4. 工具超时、重试、熔断必须配置。
```

### 10.7 MCP

Dify 关联位置：

```text
api/core/mcp
api/controllers/mcp
```

一期方案：

```text
1. MCP Server 注册和连接管理放在你的平台。
2. 同步 MCP tools 到 Tool Registry。
3. Dify 一期通过 HTTP Tool Gateway 调用。
4. 后续再逐步接 Dify MCP 原生能力。
```

兼容：

```text
MCP Server、Tool 元数据不依赖 Dify 内部结构。
```

### 10.8 Skill

一期方案：

```text
1. Skill 作为可复用能力模板。
2. Skill 可以包含 prompt、tool、workflow snippet、评测用例。
3. Skill 版本由你的平台管理。
4. 应用到 Agent 时转换成 Dify workflow 配置或节点 preset。
```

数据建议：

```text
skill_key
version
definition_json
required_tools
required_prompts
eval_cases
created_by
```

### 10.9 RAG

Dify 关联位置：

```text
api/core/rag
api/controllers/console/datasets
web/service/datasets.ts
```

一期方案：

```text
1. 知识库管理入口放你的平台。
2. 文档上传后可写 Dify dataset，也可写自研 RAG。
3. 第一版保留 Dify knowledge retrieval 节点。
4. 增强 RAG 走你的 /rag/search，通过 HTTP 节点或变量注入。
```

能力：

```text
解析
分片
嵌入
索引
重排
向量库接入
召回测试
知识库评测
```

兼容：

```text
1. Dataset 映射放你的平台。
2. 不直接改 Dify dataset 表。
3. 若 Dify RAG API 变更，只改 DifyKnowledgeAdapter。
```

### 10.10 可观测

涉及 Dify：

```text
api/controllers
api/core/workflow
api/core/model_runtime
worker
```

一期方案：

```text
1. 请求入口生成 trace_id。
2. 你的平台运行 API、模型网关、工具网关、RAG、评测都写 trace span。
3. Dify 后端加轻量 audit hook，把 trace_id 透传。
4. 模型 token、成本由模型网关主记录。
```

指标：

```text
总延迟
首 token 延迟
输入 token
输出 token
模型成本
模型 provider
工具调用链路
RAG 召回耗时
Workflow 运行状态
错误码
```

### 10.11 智能体评测

一期方案：

```text
1. 评测中心调用你的发布 API。
2. 支持 case replay。
3. 支持 expected_regex、unsafe_regex。
4. 记录 pass_rate、耗时、错误。
```

后续增强：

```text
LLM Judge
任务成功率
多轮会话评测
人工标注
安全红队用例
知识库召回评测
```

### 10.12 发布

Dify 关联位置：

```text
api/controllers/service_api
api/controllers/console/app
```

一期方案：

```text
1. 用户在你的发布中心发布。
2. 平台保存 agent_id -> dify_app_id/api_key 映射。
3. 外部只调用 /platform-api/agents/{agent_id}/run。
4. 平台再转发 Dify /workflows/run 或 /chat-messages。
```

发布数据：

```text
tenant_id
agent_id
dify_app_id
dify_api_key
mode
status
version
created_by
created_at
```

兼容：

```text
Dify API key 生命周期由 DifyCredentialAdapter 管理。
```

### 10.13 审计、权限、认证

一期方案：

```text
1. 主认证在你的平台。
2. Dify 登录通过 SSO/token exchange。
3. 平台维护 tenant/user/role。
4. 所有发布运行、工具调用、模型调用、知识库操作都记审计。
```

角色建议：

```text
platform_admin
tenant_admin
agent_developer
operator
viewer
end_user
```

权限控制：

```text
1. 菜单权限
2. Agent 权限
3. 节点权限
4. Tool 权限
5. MCP Server 权限
6. 模型权限
7. 知识库权限
8. 发布权限
```

## 11. 平台数据模型

一期建议由你的平台维护这些表：

```text
tenant
user
role
permission
agent
agent_dify_binding
agent_version
agent_publish
model_provider
model_route
model_quota
prompt_version
skill_version
tool_registry
mcp_server
mcp_tool_binding
knowledge_base
knowledge_dataset_binding
short_memory
long_memory
eval_case
eval_run
trace_span
audit_log
secret_binding
```

关键映射表：

```sql
create table agent_dify_binding (
  id bigserial primary key,
  tenant_id varchar(64) not null,
  agent_id varchar(64) not null,
  dify_app_id varchar(128) not null,
  dify_workspace_id varchar(128),
  dify_api_key_secret_id varchar(128),
  mode varchar(32) not null,
  created_at timestamp not null,
  updated_at timestamp not null,
  unique(tenant_id, agent_id)
);
```

## 12. API 设计

### 12.1 智能体

```text
POST   /platform-api/agents
GET    /platform-api/agents
GET    /platform-api/agents/{agent_id}
PUT    /platform-api/agents/{agent_id}
DELETE /platform-api/agents/{agent_id}
GET    /platform-api/agents/{agent_id}/workflow-editor-url
POST   /platform-api/agents/{agent_id}/sync-dify
```

### 12.2 发布运行

```text
POST /platform-api/agents/{agent_id}/publish
POST /platform-api/agents/{agent_id}/run
POST /platform-api/agents/{agent_id}/stop
GET  /platform-api/agents/{agent_id}/runs/{run_id}
```

### 12.3 模型网关

```text
POST /model-gateway/v1/chat/completions
GET  /platform-api/models
POST /platform-api/model-routes
POST /platform-api/model-quotas
GET  /platform-api/model-costs
```

### 12.4 Tool / MCP

```text
POST /platform-api/tools
GET  /platform-api/tools
POST /platform-api/tools/{name}/call

POST /platform-api/mcp/servers
GET  /platform-api/mcp/servers
POST /platform-api/mcp/servers/{name}/sync-tools
```

### 12.5 RAG / Memory / Prompt / Skill

```text
POST /platform-api/rag/ingest
POST /platform-api/rag/search

POST /platform-api/memory/short
GET  /platform-api/memory/short/{conversation_id}
POST /platform-api/memory/long
POST /platform-api/memory/long/recall

POST /platform-api/prompts
POST /platform-api/prompts/{prompt_key}/render

POST /platform-api/skills
GET  /platform-api/skills/{skill_key}
```

### 12.6 评测观测

```text
POST /platform-api/evals/run
GET  /platform-api/evals/runs
GET  /platform-api/observability/traces
GET  /platform-api/observability/model-costs
GET  /platform-api/audit-logs
```

## 13. 部署方案

一期服务：

```text
Nginx / API Gateway
你的前端 console
Agent Platform API
Model Gateway
Dify Web
Dify API
Dify Worker
Dify Sandbox
Dify Plugin Daemon
PostgreSQL
Redis
Object Storage
Vector DB
Observability Stack
```

Nginx 路由示例：

```nginx
location /console/ {
  proxy_pass http://your-console-web/;
}

location /platform-api/ {
  proxy_pass http://agent-platform-api/;
}

location /model-gateway/ {
  proxy_pass http://agent-platform-api/;
}

location /dify/ {
  proxy_pass http://dify-web/;
}

location /dify-api/ {
  proxy_pass http://dify-api/;
}
```

关键环境变量：

```text
NEXT_PUBLIC_PLATFORM_API
NEXT_PUBLIC_PLATFORM_NAME
NEXT_PUBLIC_PLATFORM_SSO_URL
DIFY_API_URL
MODEL_GATEWAY_BASE_URL
PLATFORM_SECRET_KEY
OIDC_CLIENT_ID
OIDC_CLIENT_SECRET
```

## 14. 升级兼容策略

分层：

```text
外置层：你的平台，正常演进
轻改层：Dify 前端菜单/节点/SSO/audit hook
核心层：Dify runtime，尽量不动
```

升级流程：

```text
1. 固定当前 Dify tag。
2. 新建 upgrade/dify-x.y.z 分支。
3. 合并官方 tag。
4. 只修复：
   - web/custom 补丁
   - 菜单挂点
   - 节点白名单挂点
   - SSO callback
   - audit hook
   - DifyAdapter 契约
5. 跑契约测试和黄金 workflow。
6. 再合并到你的主分支。
```

契约测试：

```text
DifyAppAdapter.create_app
DifyRouteAdapter.get_workflow_editor_url
DifyWorkflowAdapter.run
DifyWorkflowAdapter.stop
DifyWorkflowAdapter.get_run_detail
DifyKnowledgeAdapter.upload_document
DifyCredentialAdapter.rotate_api_key
SSE streaming adapter
Tool node call
Model gateway call
```

黄金 workflow：

```text
1. LLM 单节点问答
2. RAG + LLM
3. HTTP Tool + LLM
4. Code + LLM
5. 多节点串联
6. 流式输出
7. 错误分支
8. 发布后 API 调用
```

## 15. 一期验收标准

产品验收：

```text
1. 可在你的平台创建智能体。
2. 可进入 Dify Workflow 画布编辑。
3. 菜单和节点按角色收敛。
4. 可通过模板创建智能体。
5. 可发布 API。
6. 可运行并流式返回。
7. 可查看运行日志、模型成本、错误。
```

工程验收：

```text
1. 不直接读写 Dify 数据库。
2. Dify API Key 不暴露给前端。
3. Dify 核心 runtime 无侵入改造。
4. 所有 Dify 交互经过 Adapter。
5. 平台 API 有 trace_id。
6. 工具调用有 Schema 校验和权限校验。
7. 模型调用有路由、限流、降级、成本记录。
8. 一期核心接口有契约测试。
```

安全验收：

```text
1. 租户隔离。
2. 用户权限控制。
3. 工具调用域名白名单。
4. 敏感密钥服务端托管。
5. 审计日志可查。
6. 发布 API 支持限流。
```

## 16. 一期实施计划

### 第 1 周：底座与 Dify 轻改

```text
1. Fork Dify，锁定 tag。
2. 搭建 Dify 本地和测试环境。
3. 新建 Agent Platform 服务。
4. 接入统一网关路由。
5. Dify 前端新增 web/custom。
6. 完成菜单隐藏、节点白名单。
```

### 第 2 周：智能体与发布链路

```text
1. 自研智能体列表和创建页。
2. 建 agent_id -> dify_app_id 映射。
3. 完成 Workflow 编辑入口。
4. 完成发布中心基础能力。
5. 完成 /agents/{id}/run 代理 Dify workflow run。
```

### 第 3 周：模型网关与工具治理

```text
1. 完成 OpenAI-compatible 模型网关。
2. 完成模型路由、限流、降级。
3. 完成 Tool Registry。
4. 完成 Tool Schema 校验和调用审计。
5. 完成 Dify HTTP 节点调用 Tool Gateway。
```

### 第 4 周：RAG、记忆、Prompt、Skill

```text
1. 完成短期记忆。
2. 完成长期记忆抽取和召回。
3. 完成 Prompt 模板和版本。
4. 完成 Skill 模板和版本。
5. 完成 RAG ingest/search 基础能力。
```

### 第 5 周：评测与观测

```text
1. 完成 Agent 回归评测。
2. 完成安全规则评测。
3. 完成 trace span 采集。
4. 完成模型成本统计。
5. 完成工具链路和错误追踪。
```

### 第 6 周：联调、权限、验收

```text
1. 接入 SSO。
2. 完成租户/角色权限。
3. 完成审计日志。
4. 跑黄金 workflow。
5. 跑升级兼容契约测试。
6. 输出上线手册和回滚方案。
```

## 17. 风险与应对

| 风险 | 影响 | 应对 |
|---|---|---|
| Dify 前端路由变化 | 编辑入口失效 | DifyRouteAdapter 统一维护 |
| Dify Workflow DSL 变化 | 模板导入失败 | 外层 AgentTemplateSchema，按版本转换 |
| Dify API 变化 | 发布/运行失败 | Adapter 契约测试 |
| 节点全开放导致安全风险 | 数据泄露、成本失控 | 节点白名单 + 角色控制 |
| HTTP Tool 滥用 | 内网接口风险 | 域名白名单、超时、审计、密钥托管 |
| 模型成本不可控 | 费用失控 | 模型网关限流、额度、成本看板 |
| RAG 权限与租户不一致 | 数据越权 | 平台知识库映射和访问校验 |
| 直接改 Dify runtime | 升级困难 | 一期禁止修改核心 runtime |

## 18. 推荐仓库结构

```text
your-agent-platform/
  console-web/
  agent-platform-api/
  model-gateway/
  adapters/
    dify/
      DifyAppAdapter
      DifyWorkflowAdapter
      DifyKnowledgeAdapter
      DifyCredentialAdapter
      DifyRouteAdapter
  dify-fork/
    web/custom/
    api/extensions/platform_audit.py
  docs/
  tests/
    contract/
    golden-workflows/
```

当前工作区参考实现：

```text
agent-platform/
dify-patches/
architecture/
docs/一期改造方案-基于Dify源码.md
```

## 19. 最终判断

一期最稳的路径：

```text
自研 AI 中台产品层
  +
Agent Platform 适配层
  +
轻改 Dify Web 编排器
  +
保留 Dify Workflow Runtime
```

这条路径可以同时满足：

```text
1. 第一版交付速度快。
2. 用户看到的是你的 AI 中台，不是原生 Dify。
3. Dify 的成熟编排能力可以复用。
4. 模型、工具、RAG、记忆、评测、观测、权限审计掌握在你手里。
5. 后续升级 Dify 时，主要修 Adapter 和少量补丁。
```

## 20. 参考源码与官方文档

源码：

```text
https://github.com/langgenius/dify
https://github.com/langgenius/dify/tree/main/web/app
https://github.com/langgenius/dify/tree/main/web/app/components/workflow
https://github.com/langgenius/dify/tree/main/web/service
https://github.com/langgenius/dify/tree/main/api
https://github.com/langgenius/dify/tree/main/api/controllers
https://github.com/langgenius/dify/tree/main/api/core
```

官方文档：

```text
https://docs.dify.ai/api-reference/workflows/run-workflow
https://docs.dify.ai/en/cloud/use-dify/publish/developing-with-apis
https://docs.dify.ai/en/cloud/use-dify/nodes/http-request
https://docs.dify.ai/en/cloud/use-dify/nodes/tools
https://docs.dify.ai/en/cloud/use-dify/build/mcp
https://docs.dify.ai/en/cloud/use-dify/knowledge/manage-knowledge/maintain-dataset-via-api
https://docs.dify.ai/en/cloud/use-dify/workspace/model-providers
```
