$ErrorActionPreference = "Stop"

$base = "http://127.0.0.1:8088"
$headers = @{
  "X-Tenant-Id" = "tenant-demo"
  "X-User-Id" = "user-demo"
  "X-Roles" = "developer"
}

$tool = @{
  name = "echo"
  description = "Echo input arguments back to caller"
  schema = @{
    type = "object"
    properties = @{
      text = @{
        type = "string"
      }
    }
    required = @("text")
  }
  invoke = @{
    method = "POST"
    url = "$base/examples/echo"
  }
  allowed_roles = @("developer", "operator")
  source = "platform"
} | ConvertTo-Json -Depth 20

Invoke-RestMethod -Method Post -Uri "$base/tools" -Headers $headers -ContentType "application/json" -Body $tool | ConvertTo-Json -Depth 10
