$ErrorActionPreference = "Stop"

$base = "http://127.0.0.1:8088"
$headers = @{
  "X-Tenant-Id" = "tenant-demo"
  "X-User-Id" = "user-demo"
  "X-Roles" = "developer"
}

Write-Output "1. readiness"
Invoke-RestMethod -Uri "$base/ready" -Headers $headers | ConvertTo-Json -Depth 10

Write-Output "2. bind mock Dify workflow app"
$bindBody = @{
  agent_id = "demo-workflow-agent"
  dify_app_id = "mock-dify-app"
  dify_api_key = "mock-api-key"
  mode = "workflow"
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$base/agents/bind" -Headers $headers -ContentType "application/json" -Body $bindBody | ConvertTo-Json -Depth 10

Write-Output "3. get Dify app info via adapter"
Invoke-RestMethod -Uri "$base/agents/demo-workflow-agent/dify/info" -Headers $headers | ConvertTo-Json -Depth 10

Write-Output "4. run workflow in blocking mode"
$runBody = @{
  response_mode = "blocking"
  inputs = @{
    question = "hello from platform"
  }
} | ConvertTo-Json -Depth 10
Invoke-RestMethod -Method Post -Uri "$base/agents/demo-workflow-agent/run" -Headers $headers -ContentType "application/json" -Body $runBody | ConvertTo-Json -Depth 10

Write-Output "5. bind mock Dify chat app"
$chatBindBody = @{
  agent_id = "demo-chat-agent"
  dify_app_id = "mock-dify-chat-app"
  dify_api_key = "mock-api-key"
  mode = "chat"
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$base/agents/bind" -Headers $headers -ContentType "application/json" -Body $chatBindBody | ConvertTo-Json -Depth 10

Write-Output "6. run chat in blocking mode"
$chatRunBody = @{
  response_mode = "blocking"
  query = "你好，Dify"
  inputs = @{}
} | ConvertTo-Json -Depth 10
Invoke-RestMethod -Method Post -Uri "$base/agents/demo-chat-agent/run" -Headers $headers -ContentType "application/json" -Body $chatRunBody | ConvertTo-Json -Depth 10

Write-Output "Smoke test finished."
