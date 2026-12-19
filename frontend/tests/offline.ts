import { test as base } from '@playwright/test'

export { expect } from '@playwright/test'

// Page-specific fixtures take precedence over this context-wide safety net.
export const test = base.extend({
  page: async ({page,context}, use) => {
    const unexpected:string[]=[]
    await context.route('**/api/**', route => {
      unexpected.push(new URL(route.request().url()).pathname)
      return route.abort()
    })
    await use(page)
    if(unexpected.length) throw new Error(`未声明的离线请求：${unexpected.join(', ')}`)
  }
})
