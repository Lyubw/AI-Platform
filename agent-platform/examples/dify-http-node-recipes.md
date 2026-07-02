# Dify HTTP Request Node Recipes

Use these URLs in Dify HTTP Request nodes after the Agent Platform is running.

Headers:

```text
X-Tenant-Id: tenant-demo
X-User-Id: user-demo
X-Roles: developer
Content-Type: application/json
```

## Call Platform Tool

```text
POST http://127.0.0.1:8088/dify/tools/echo
```

Body:

```json
{
  "arguments": {
    "text": "hello from Dify HTTP node"
  }
}
```

## Search Platform RAG

```text
POST http://127.0.0.1:8088/dify/rag/search
```

Body:

```json
{
  "kb_id": "kb-demo",
  "query": "quality inspection process",
  "top_k": 5
}
```

## Recall Long-Term Memory

```text
POST http://127.0.0.1:8088/dify/memory/recall
```

Body:

```json
{
  "query": "user preferences",
  "limit": 5
}
```

## Render Prompt

```text
POST http://127.0.0.1:8088/dify/prompts/customer_reply/render
```

Body:

```json
{
  "variables": {
    "customer_name": "Bowen",
    "issue": "delivery delay"
  }
}
```
