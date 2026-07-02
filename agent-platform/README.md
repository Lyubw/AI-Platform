# Agent Platform Dify Integration

This is a runnable integration layer between your AI platform and Dify.

It focuses on the integration points:

- bind your `agent_id` to a Dify app API key
- generate a Dify workflow editor URL
- proxy Dify workflow/chat run APIs
- stream Dify SSE responses
- stop Dify tasks
- query Dify app info/parameters
- expose platform Tool/RAG/Memory/Prompt endpoints for Dify HTTP Request nodes
- provide an OpenAI-compatible model gateway for Dify model calls

## Run With Built-In Mock Dify

```powershell
cd C:\Users\bowen.liu\Documents\Codex\2026-07-02\dify\agent-platform
.\scripts\start.ps1
```

In another terminal:

```powershell
cd C:\Users\bowen.liu\Documents\Codex\2026-07-02\dify\agent-platform
.\scripts\smoke.ps1
```

The default `.env.example` points `DIFY_API_BASE` to:

```text
http://127.0.0.1:8088/mock-dify/v1
```

So the integration flow runs even before you start real Dify.

## Connect Real Dify

Edit `agent-platform/.env`:

```text
DIFY_API_BASE=http://localhost/v1
DIFY_WEB_BASE=http://localhost
ENABLE_MOCK_DIFY=false
```

Then bind one Dify app:

```powershell
$headers = @{
  "X-Tenant-Id" = "tenant-demo"
  "X-User-Id" = "user-demo"
  "X-Roles" = "developer"
}

$body = @{
  agent_id = "my-agent"
  dify_app_id = "your-dify-app-id"
  dify_api_key = "app-xxxxxxxx"
  mode = "workflow"
} | ConvertTo-Json

Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:8088/agents/bind" `
  -Headers $headers `
  -ContentType "application/json" `
  -Body $body
```

Run it:

```powershell
$run = @{
  response_mode = "streaming"
  inputs = @{
    question = "hello"
  }
} | ConvertTo-Json

Invoke-WebRequest -Method Post `
  -Uri "http://127.0.0.1:8088/agents/my-agent/run" `
  -Headers $headers `
  -ContentType "application/json" `
  -Body $run
```

## Key Endpoints

```text
GET  /ready
POST /agents/bind
GET  /agents
GET  /agents/{agent_id}
GET  /agents/{agent_id}/workflow-editor-url
GET  /agents/{agent_id}/dify/info
GET  /agents/{agent_id}/dify/parameters
POST /agents/{agent_id}/run
POST /agents/{agent_id}/stop
GET  /agents/{agent_id}/runs/{workflow_run_id}

POST /dify/tools/{name}
POST /dify/rag/search
POST /dify/memory/recall
POST /dify/prompts/{prompt_key}/render

POST /v1/chat/completions
```

## Dify HTTP Request Node

See:

```text
examples/dify-http-node-recipes.md
```

## Important Production Changes

- Replace SQLite with Postgres.
- Store `dify_api_key` in Vault/KMS instead of plain DB.
- Replace header-based demo auth with OIDC/JWT.
- Replace hash embedding demo with real embedding models and pgvector/Milvus/Qdrant.
- Add contract tests against your pinned Dify version.
