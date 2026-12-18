import { test, expect } from '@playwright/test'

// Synthetic amounts for UI testing only.
const regions = [
  { code: 'WLD', name: '世界' },
  { code: 'EAS', name: '东亚与太平洋', parent: 'WLD' },
  { code: 'CHN', name: '中国', parent: 'EAS' },
]
const amount = { indicator: 'NY.GDP.MKTP.CD', title: '国内生产总值（现价美元）',
  source: 'https://data.worldbank.org/indicator/NY.GDP.MKTP.CD', unit: 'USD' }
const growth = { indicator: 'NY.GDP.MKTP.KD.ZG', title: '实际 GDP 增速', unit: '%',
  source: 'https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG' }
const catalog = { regions, indicators: [amount, growth] }
function series(code: string, rate = false) {
  const index = regions.findIndex(r => r.code === code)
  return { ...(rate ? growth : amount), region: regions[index], synced_at: '2026-12-01T00:00:00Z',
    ... (rate ? { points: [{ year: 2022, value: 0 }, { year: 2024, value: -1.25 }] } : {
    points: [1, null, 3 - index, null].map((n, i) => ({
      year: 2023 + i, value: n === null ? null : n * 1e12,
    })) }) }
}

test.beforeEach(async ({ page }) => {
  await page.route('**/api/regions', route => route.fulfill({ json: catalog }))
  await page.route('**/api/series/**', route =>
    route.fulfill({ json: series(route.request().url().slice(-3), route.request().url().includes(growth.indicator)) }))
})

test('不同截止年按年份对齐，负增长和零保留', async ({ page }) => {
  await page.goto('/')
  await expect(page.locator('main svg')).toHaveCount(2)
  await expect(page.getByText('数据截至 2024 年')).toBeVisible()
  for (const cells of [['2025', '3.000', '—'], ['2024', '—', '-1.25%'], ['2022', '—', '0.00%']]) {
    await expect(page.getByRole('row').filter({ hasText: cells[0] }).locator('td')).toHaveText(cells)
  }
})

test('旧快照仍显示金额并提示升级', async ({ page }) => {
  await page.route('**/api/regions', route => route.fulfill({ json: { regions, indicators: [amount], legacy: true } }))
  await page.goto('/')
  await expect(page.locator('table')).toContainText('3.000')
  await expect(page.getByText('python -m backend.sync')).toBeVisible()
})

test('逐级切换，图表与表格共用序列，缺失不是零', async ({ page }) => {
  await page.goto('/')
  await expect(page.locator('main svg').first()).toBeVisible()
  await page.setViewportSize({ width: 375, height: 800 })
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
  await expect(page.getByText('数据截至 2025 年')).toBeVisible()
  await expect(page.getByRole('row').filter({ hasText: '2024' })).toContainText('—')
  for (const index of [1, 2, 1, 0]) {
    await page.getByRole('button', { name: regions[index].name }).click()
    await expect(page.getByRole('row').filter({ hasText: '2025' })).toContainText(`${3-index}.000`)
  }
})

test('首次无数据给出同步命令', async ({ page }) => {
  await page.route('**/api/series/**', route => route.fulfill({ json: { points: [] } }))
  await page.goto('/')
  await expect(page.getByText('python -m backend.sync')).toBeVisible()
})

test('网络故障可重试', async ({ page }) => {
  await page.route('**/api/regions', route => route.abort(), { times: 1 })
  await page.goto('/')
  await page.getByRole('button', { name: '重试' }).click()
  await expect(page.locator('table')).toBeVisible()
})

test('旧请求不会覆盖新地区', async ({ page }) => {
  let release!: () => void
  const gate = new Promise<void>(resolve => { release = resolve })
  await page.route('**/api/series/**/EAS', async route => {
    await gate
    await route.fulfill({ json: series('EAS') })
  })
  await page.goto('/')
  const sent = page.waitForRequest('**/api/series/**/EAS')
  await page.getByRole('button', { name: '东亚与太平洋' }).click()
  const request = await sent
  await page.getByRole('button', { name: '中国' }).click()
  await expect(page.locator('table')).toContainText('1.000')
  release()
  await request.response()
  await expect(page.getByRole('row').filter({ hasText: '2025' })).toContainText('1.000')
})
