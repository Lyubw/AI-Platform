const $ = id => document.getElementById(id)

function headers() {
  return {
    'X-Tenant-Id': $('tenantId')?.value || 'tenant-demo',
    'X-User-Id': $('userId')?.value || 'user-demo',
    'X-Roles': $('roles')?.value || 'developer',
  }
}

function jsonHeaders() {
  return { ...headers(), 'Content-Type': 'application/json' }
}

function show(id, value) {
  const el = $(id)
  if (!el) return
  el.textContent = typeof value === 'string' ? value : JSON.stringify(value, null, 2)
}

async function api(path, options = {}) {
  const res = await fetch(path, options)
  const text = await res.text()
  let data
  try { data = text ? JSON.parse(text) : {} }
  catch { data = text }
  if (!res.ok)
    throw new Error(typeof data === 'string' ? data : JSON.stringify(data, null, 2))
  return data
}

function item(title, meta = '', tag = '') {
  return `<div class="item"><div><b>${escapeHtml(title)}</b>${meta ? `<span>${escapeHtml(meta)}</span>` : ''}</div>${tag ? `<em>${escapeHtml(tag)}</em>` : ''}</div>`
}

function empty(text) {
  return `<p class="hint">${text}</p>`
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' }[ch]))
}

async function loadReady() {
  const data = await api('/ready', { headers: headers() })
  $('readyState').innerHTML = [
    `Dify API: ${escapeHtml(data.dify_api_base)}`,
    `Dify Web: ${escapeHtml(data.dify_web_base)}`,
    `Mock: ${data.mock_dify_enabled}`,
  ].join('<br>')
  if ($('stripDify'))
    $('stripDify').textContent = data.dify_api_base.includes('mock-dify') ? 'Mock Dify' : 'Real Dify'
  if ($('stripRuntime'))
    $('stripRuntime').textContent = data.mock_dify_enabled ? 'Mock' : 'Production'
  if ($('stripTenant'))
    $('stripTenant').textContent = headers()['X-Tenant-Id']
  show('systemReady', data)
}

async function loadDashboard() {
  const data = await api('/dashboard/summary', { headers: headers() })
  $('countAgents').textContent = data.counts.agents
  $('countTools').textContent = data.counts.tools
  $('countMcp').textContent = data.counts.mcp_servers
  $('countPrompts').textContent = data.counts.prompts
  $('countSkills').textContent = data.counts.skills
  $('countDocs').textContent = data.counts.kb_docs
  $('recentAgents').innerHTML = data.recent_agents.length
    ? data.recent_agents.map(a => item(a.agent_id, a.dify_app_id, a.mode)).join('')
    : empty('暂无智能体')
  $('recentTraces').innerHTML = data.recent_traces.length
    ? data.recent_traces.map(t => item(`${t.span_type} · ${t.name}`, `latency ${t.latency_ms ?? '-'}ms`, t.status)).join('')
    : empty('暂无链路记录')
}

async function refreshAgents() {
  const data = await api('/agents', { headers: headers() })
  $('agentList').innerHTML = data.agents.length
    ? data.agents.map(a => item(a.agent_id, a.dify_app_id, a.mode)).join('')
    : empty('暂无智能体绑定')
}

async function bindAgent() {
  const body = {
    agent_id: $('agentId').value,
    dify_app_id: $('difyAppId').value,
    dify_api_key: $('difyApiKey').value,
    mode: $('agentMode').value,
  }
  const data = await api('/agents/bind', { method: 'POST', headers: jsonHeaders(), body: JSON.stringify(body) })
  show('bindResult', data)
  $('runAgentId').value = body.agent_id
  await Promise.all([refreshAgents(), loadDashboard()])
}

async function refreshModels() {
  const data = await api('/models/routes', { headers: headers() })
  $('modelRoutes').innerHTML = table(data.routes, ['alias', 'provider', 'model', 'rpm_limit', 'fallback_alias'])
}

async function saveModelRoute() {
  const body = {
    alias: $('modelAlias').value,
    provider: $('modelProvider').value,
    model: $('modelName').value,
    rpm_limit: Number($('modelRpm').value || 60),
    cost_input_per_1k: Number($('modelInputCost').value || 0),
    cost_output_per_1k: Number($('modelOutputCost').value || 0),
  }
  const data = await api('/models/routes', { method: 'POST', headers: jsonHeaders(), body: JSON.stringify(body) })
  show('modelResult', data)
  await refreshModels()
}

async function refreshKnowledge() {
  const data = await api('/knowledge/bases', { headers: headers() })
  $('knowledgeList').innerHTML = data.knowledge_bases.length
    ? data.knowledge_bases.map(k => item(k.kb_id, `${k.documents} docs · ${k.chunks} chunks`, 'RAG')).join('')
    : empty('暂无知识库')
}

async function ingestDoc() {
  const body = { kb_id: $('kbId').value, doc_id: $('docId').value, text: $('docText').value }
  const data = await api('/rag/ingest', { method: 'POST', headers: jsonHeaders(), body: JSON.stringify(body) })
  show('knowledgeResult', data)
  await Promise.all([refreshKnowledge(), loadDashboard()])
}

async function searchRag() {
  const body = { kb_id: $('kbId').value, query: $('docText').value.slice(0, 30), top_k: 5 }
  const data = await api('/rag/search', { method: 'POST', headers: jsonHeaders(), body: JSON.stringify(body) })
  show('knowledgeResult', data)
}

async function registerEcho() {
  const tool = {
    name: 'echo',
    description: 'Echo input arguments back to caller',
    schema: { type: 'object', properties: { text: { type: 'string' } }, required: ['text'] },
    invoke: { method: 'POST', url: `${window.location.origin}/examples/echo` },
    allowed_roles: ['developer', 'operator'],
    source: 'platform',
  }
  const data = await api('/tools', { method: 'POST', headers: jsonHeaders(), body: JSON.stringify(tool) })
  show('toolResult', data)
  await loadDashboard()
}

async function callEcho() {
  const data = await api('/dify/tools/echo', {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify({ arguments: { text: 'hello from capability center' } }),
  })
  show('toolResult', data)
}

async function saveMcp() {
  const body = { name: $('mcpName').value, endpoint: $('mcpEndpoint').value, transport: 'streamable_http', auth: {} }
  await api('/mcp/servers', { method: 'POST', headers: jsonHeaders(), body: JSON.stringify(body) })
  await refreshMcp()
  await loadDashboard()
}

async function refreshMcp() {
  const data = await api('/mcp/servers', { headers: headers() })
  $('mcpList').innerHTML = data.servers.length
    ? data.servers.map(s => item(s.name, s.endpoint, s.transport)).join('')
    : empty('暂无 MCP Server')
}

async function refreshPrompts() {
  const data = await api('/prompts', { headers: headers() })
  $('promptList').innerHTML = data.prompts.length
    ? data.prompts.map(p => item(p.prompt_key, `version ${p.version}`, p.created_by)).join('')
    : empty('暂无 Prompt')
}

async function savePrompt() {
  const body = { prompt_key: $('promptKey').value, version: $('promptVersion').value, template: $('promptTemplate').value, metadata: {} }
  const data = await api('/prompts', { method: 'POST', headers: jsonHeaders(), body: JSON.stringify(body) })
  show('promptResult', data)
  await Promise.all([refreshPrompts(), loadDashboard()])
}

async function refreshSkills() {
  const data = await api('/skills', { headers: headers() })
  $('skillList').innerHTML = data.skills.length
    ? data.skills.map(s => item(s.skill_key, `version ${s.version}`, s.created_by)).join('')
    : empty('暂无 Skill')
}

async function saveSkill() {
  let definition
  try { definition = JSON.parse($('skillDefinition').value || '{}') }
  catch (err) { show('skillResult', `Definition JSON 格式错误: ${err.message}`); return }
  const body = { skill_key: $('skillKey').value, version: $('skillVersion').value, definition }
  const data = await api('/skills', { method: 'POST', headers: jsonHeaders(), body: JSON.stringify(body) })
  show('skillResult', data)
  await Promise.all([refreshSkills(), loadDashboard()])
}

async function runEval() {
  let cases
  try { cases = JSON.parse($('evalCases').value || '[]') }
  catch (err) { show('evalResult', `Cases JSON 格式错误: ${err.message}`); return }
  const body = { target_url: $('evalTarget').value, cases }
  const data = await api('/evals/run', { method: 'POST', headers: jsonHeaders(), body: JSON.stringify(body) })
  show('evalResult', data)
}

async function runAgent(streaming = false) {
  let inputs
  try { inputs = JSON.parse($('runInputs').value || '{}') }
  catch (err) { show('runResult', `Inputs JSON 格式错误: ${err.message}`); return }
  const body = { response_mode: streaming ? 'streaming' : 'blocking', inputs }
  const res = await fetch(`/agents/${encodeURIComponent($('runAgentId').value)}/run`, {
    method: 'POST',
    headers: jsonHeaders(),
    body: JSON.stringify(body),
  })
  if (!res.ok) { show('runResult', await res.text()); return }
  if (streaming) {
    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let output = ''
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      output += decoder.decode(value, { stream: true })
      $('runResult').textContent = output
    }
    return
  }
  show('runResult', await res.json())
}

async function refreshTraces() {
  const data = await api('/observability/traces', { headers: headers() })
  $('traceList').innerHTML = data.traces.length
    ? data.traces.map(t => item(`${t.span_type} · ${t.name}`, `${t.latency_ms ?? '-'}ms · ${t.trace_id}`, t.status)).join('')
    : empty('暂无 Trace')
}

async function refreshAudit() {
  const data = await api('/audit-logs', { headers: headers() })
  $('auditList').innerHTML = data.audit_logs.length
    ? data.audit_logs.map(a => item(a.action, a.resource || '', a.user_id)).join('')
    : empty('暂无审计日志')
}

function table(rows, keys) {
  if (!rows.length) return empty('暂无数据')
  return `<table><thead><tr>${keys.map(k => `<th>${k}</th>`).join('')}</tr></thead><tbody>${
    rows.map(row => `<tr>${keys.map(k => `<td>${escapeHtml(row[k] ?? '')}</td>`).join('')}</tr>`).join('')
  }</tbody></table>`
}

function setupTabs() {
  document.querySelectorAll('.nav-item').forEach(button => {
    button.addEventListener('click', async () => {
      document.querySelectorAll('.nav-item').forEach(item => item.classList.remove('active'))
      document.querySelectorAll('.view').forEach(view => view.classList.remove('active'))
      button.classList.add('active')
      $(`view-${button.dataset.view}`).classList.add('active')
      await loadView(button.dataset.view)
    })
  })
}

async function loadView(view) {
  const loaders = {
    dashboard: loadDashboard,
    agents: refreshAgents,
    models: refreshModels,
    knowledge: refreshKnowledge,
    capabilities: refreshMcp,
    prompts: refreshPrompts,
    skills: refreshSkills,
    observability: async () => { await refreshTraces(); await refreshAudit() },
    system: loadReady,
  }
  if (loaders[view]) await loaders[view]().catch(err => console.error(err))
}

function on(id, fn) {
  const el = $(id)
  if (el) el.addEventListener('click', () => fn().catch(err => alert(err.message)))
}

function setupEvents() {
  on('refreshDashboard', loadDashboard)
  on('refreshAgents', refreshAgents)
  on('bindAgent', bindAgent)
  on('fillChatAgent', async () => {
    $('agentId').value = 'demo-chat-agent'
    $('difyAppId').value = 'mock-dify-chat-app'
    $('difyApiKey').value = 'mock-api-key'
    $('agentMode').value = 'chat'
  })
  on('refreshModels', refreshModels)
  on('saveModelRoute', saveModelRoute)
  on('refreshKnowledge', refreshKnowledge)
  on('ingestDoc', ingestDoc)
  on('searchRag', searchRag)
  on('registerEcho', registerEcho)
  on('callEcho', callEcho)
  on('saveMcp', saveMcp)
  on('refreshPrompts', refreshPrompts)
  on('savePrompt', savePrompt)
  on('refreshSkills', refreshSkills)
  on('saveSkill', saveSkill)
  on('runEval', runEval)
  on('runAgent', async () => runAgent(false))
  on('runAgentStream', async () => runAgent(true))
  on('refreshTraces', refreshTraces)
  on('refreshAudit', refreshAudit)
}

async function boot() {
  setupTabs()
  setupEvents()
  ;['tenantId', 'userId', 'roles'].forEach(id => {
    const el = $(id)
    if (el) el.addEventListener('change', () => loadReady().catch(() => {}))
  })
  await loadReady()
  await loadDashboard()
}

boot().catch(err => {
  if ($('readyState')) $('readyState').textContent = err.message
})
