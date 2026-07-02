export const platformConfig = {
  name: process.env.NEXT_PUBLIC_PLATFORM_NAME || 'Agent Studio',
  logo: process.env.NEXT_PUBLIC_PLATFORM_LOGO || '/logo.svg',
  platformApi: process.env.NEXT_PUBLIC_PLATFORM_API || 'http://localhost:8088',
  ssoUrl: process.env.NEXT_PUBLIC_PLATFORM_SSO_URL || '',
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

export type PlatformConfig = typeof platformConfig
