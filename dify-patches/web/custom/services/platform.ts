import { platformConfig } from '../platform'

export function platformHeaders() {
  return {
    'X-Tenant-Id': localStorage.getItem('tenant_id') || 'default',
    'X-User-Id': localStorage.getItem('user_id') || 'anonymous',
    'X-Roles': localStorage.getItem('roles') || 'developer',
  }
}

export async function listPlatformTools() {
  const res = await fetch(`${platformConfig.platformApi}/tools`, {
    headers: platformHeaders(),
  })
  if (!res.ok)
    throw new Error('failed to load platform tools')
  return res.json()
}

export async function runPublishedAgent(agentId: string, inputs: Record<string, unknown>) {
  const res = await fetch(`${platformConfig.platformApi}/agents/${agentId}/run`, {
    method: 'POST',
    headers: {
      ...platformHeaders(),
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ inputs, response_mode: 'streaming' }),
  })
  if (!res.ok)
    throw new Error('failed to run agent')
  return res.body
}
