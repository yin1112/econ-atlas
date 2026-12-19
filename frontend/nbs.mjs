// Older NBS pages load the published document after browser navigation.
// Return the original HTTP bytes, not the rendered DOM.
import {chromium} from '@playwright/test'

const browser = await chromium.launch()
try {
  const page = await browser.newPage()
  for (const key of process.argv.slice(2)) {
    if (!/^t\d{8}_\d+$/.test(key)) throw new Error('无效公报编号')
    const url = `https://www.stats.gov.cn/sj/zxfb/${key.slice(1,7)}/${key}.html`
    const document = page.waitForResponse(async response => {
      if (response.url() !== url || !response.ok() || response.request().resourceType() !== 'document') return false
      try { return (await response.text()).includes('<tr') } catch { return false }
    })
    const [response] = await Promise.all([document, page.goto(url,{waitUntil:'commit'})])
    console.log((await response.body()).toString('base64'))
  }
} finally {
  await browser.close()
}
