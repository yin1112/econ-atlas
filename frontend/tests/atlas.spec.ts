import { test, expect } from './offline'

// Synthetic amounts for UI testing only.
const regions = [
  { code: 'WLD', name: '世界' },
  { code: 'EAS', name: '东亚与太平洋', parent: 'WLD' },
  { code: 'CHN', name: '中国', parent: 'EAS' },
]
const amount = { indicator: 'GDP_CURRENT_USD', title: '国内生产总值（现价美元）',
  source: 'https://data.worldbank.org/indicator/NY.GDP.MKTP.CD', unit: 'USD' }
const growth = { indicator: 'GDP_REAL_GROWTH', title: '实际 GDP 增速', unit: '%',
  source: 'https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG' }
const catalog = { snapshot_id:'S1',regions, indicators: [amount, growth] }
async function explore(page:import('@playwright/test').Page){
  await page.getByRole('button',{name:'数据探索'}).click()
  await page.getByRole('button',{name:'世界'}).click()
}
function series(code: string, rate = false) {
  const index = regions.findIndex(r => r.code === code)
  return { snapshot_id:'S1', ...(rate ? growth : amount), region: regions[index], synced_at: '2026-12-01T00:00:00Z',
    ... (rate ? { points: [{ year: 2022, value: 0 }, { year: 2024, value: -1.25 }] } : {
    points: [1, null, 3 - index, null].map((n, i) => ({
      year: 2023 + i, value: n === null ? null : n * 1e12,
    })) }) }
}

test.beforeEach(async ({ page }) => {
  await page.route('**/api/v2/regions', route => route.fulfill({ json: catalog }))
  await page.route('**/api/v2/series/**', route =>
    route.fulfill({ json: series(new URL(route.request().url()).pathname.slice(-3), route.request().url().includes(growth.indicator)) }))
})

test('不同截止年按年份对齐，负增长和零保留', async ({ page }) => {
  await page.goto('/')
  await explore(page)
  await expect(page.locator('main svg')).toHaveCount(2)
  await expect(page.getByText('数据截至 2024 年')).toBeVisible()
  for (const cells of [['2025', '3.000', '—'], ['2024', '—', '-1.25%'], ['2022', '—', '0.00%']]) {
    await expect(page.getByRole('row').filter({ hasText: cells[0] }).locator('td')).toHaveText(cells)
  }
})

test('目录已变化时显示当前快照并提示刷新', async ({ page }) => {
  await page.route('**/api/v2/regions', route => route.fulfill({ json: { ...catalog, indicators: [amount], update_available: true } }))
  await page.goto('/')
  await explore(page)
  await expect(page.locator('table')).toContainText('3.000')
  await expect(page.getByText('python -m backend.sync')).toBeVisible()
})

test('逐级切换，图表与表格共用序列，缺失不是零', async ({ page }) => {
  await page.goto('/')
  await explore(page)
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
  await page.route('**/api/v2/series/**', route => route.fulfill({ json: { snapshot_id:'S1',points: [] } }))
  await page.goto('/')
  await explore(page)
  await expect(page.getByText('python -m backend.sync')).toBeVisible()
})

test('网络故障可重试', async ({ page }) => {
  await page.route('**/api/v2/regions', route => route.abort(), { times: 1 })
  await page.goto('/')
  await page.getByRole('button', { name: '重试' }).click()
  await explore(page)
  await expect(page.locator('table')).toBeVisible()
})

test('旧请求不会覆盖新地区', async ({ page }) => {
  let release!: () => void
  const gate = new Promise<void>(resolve => { release = resolve })
  await page.route('**/api/v2/series/**/EAS*', async route => {
    await gate
    await route.fulfill({ json: series('EAS') })
  })
  await page.goto('/')
  await explore(page)
  const sent = page.waitForRequest('**/api/v2/series/**/EAS*')
  await page.getByRole('button', { name: '东亚与太平洋' }).click()
  const request = await sent
  await page.getByRole('button', { name: '中国' }).click()
  await expect(page.locator('table')).toContainText('1.000')
  release()
  await request.response()
  await expect(page.getByRole('row').filter({ hasText: '2025' })).toContainText('1.000')
})

test('跨区域搜索和 PPP 对照按共同年份计算，缺年不借值', async ({ page }) => {
  const places = [...regions, { code: 'NAC', name: '北美洲', parent: 'WLD' },
    { code: 'USA', name: '美国', parent: 'NAC' }, { code: 'JPN', name: '日本', parent: 'EAS' }]
  const ppp = { indicator: 'GDP_PC_PPP', title: '人均 GDP（购买力平价 PPP）',
    unit: '2021年不变国际元/人', note: '国际元不是可兑换美元', source: 'https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.KD' }
  await page.route('**/api/v2/regions', route => route.fulfill({ json: { snapshot_id:'S1',regions: places, indicators: [amount, growth, ppp] } }))
  await page.route('**/api/v2/series/**', route => {
    const [id, code] = new URL(route.request().url()).pathname.split('/').slice(-2)
    const metric = [amount, growth, ppp].find(i => i.indicator === id)!
    return route.fulfill({ json: { snapshot_id:'S1',...metric, region: places.find(r => r.code === code), synced_at: '2026-01-01',
      points: [{ year: 2023, value: code === 'USA' ? 70000 : 20000 },
        { year: 2024, value: code === 'USA' ? null : 22000 }] } })
  })
  await page.goto('/')
  await page.getByRole('button',{name:'数据探索'}).click()
  await page.getByRole('button', { name: '经济体比较' }).click()
  await page.getByLabel('比较指标').selectOption(ppp.indicator)
  await page.getByPlaceholder('搜索经济体或代码').fill('usa')
  await page.getByRole('checkbox', { name: /美国/ }).check()
  await expect(page.getByText('最近共同年份：2023 年')).toBeVisible()
  await expect(page.locator('tbody tr').first().locator('td')).toHaveText(['2024', '22000.00', '—'])
  await expect(page.getByRole('img', { name: /2021年不变国际元/ })).toBeVisible()
  await page.getByLabel('起始年份').selectOption('2024')
  await expect(page.locator('tbody tr')).toHaveCount(1)
  await expect(page.getByText('所选范围内没有共同有值的年份')).toBeVisible()
  await page.getByRole('button', { name: '移除美国' }).click()
  await expect(page.locator('tbody td')).toHaveCount(2)
  await page.setViewportSize({width: 375, height: 800})
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
})
