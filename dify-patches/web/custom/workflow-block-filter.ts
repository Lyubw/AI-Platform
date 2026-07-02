import { platformConfig } from './platform'

type WorkflowBlockLike = {
  type?: string
  key?: string
  id?: string
}

export function filterWorkflowBlocks<T extends WorkflowBlockLike>(blocks: T[]) {
  const allowed = new Set(platformConfig.allowedWorkflowBlocks)
  if (!allowed.size)
    return blocks

  return blocks.filter((block) => {
    const key = block.type || block.key || block.id
    return key ? allowed.has(key) : true
  })
}

export function filterMainMenus<T extends { key?: string; id?: string }>(menus: T[]) {
  const hidden = new Set(platformConfig.hideMenus)
  return menus.filter((menu) => {
    const key = menu.key || menu.id
    return key ? !hidden.has(key) : true
  })
}
