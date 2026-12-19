import { expect, test } from './offline'

test('专题展示乘法分解、来源和缺失提示，不跨年份取基期', async ({ page }) => {
  await page.route('**/api/v2/analysis/**',r=>r.fulfill({json:r.request().url().includes('/2022/')?
    {snapshot_id:'S1',yoy:{GDP_CURRENT_USD:-5,GDP_CURRENT_LCU:8,FX_LCU_USD:14.2857},delta:{CPI_INFLATION:5},
      model:-6.29,residual:1.29,converted:-5.5}:{snapshot_id:'S1'}}))
  const sample: Record<string, number[]> = {
    'GDP_CURRENT_USD': [100, 95], 'GDP_REAL_GROWTH': [1, 2],
    'GDP_CURRENT_LCU': [700, 756], 'GDP_CONSTANT_LCU': [600, 612],
    'GDP_DEFLATOR': [100, 105], 'GDP_DEFLATOR_INFLATION': [1, 5],
    'CPI': [100, 109], 'CPI_INFLATION': [4, 9], 'FX_LCU_USD': [7, 8],
  }
  const regions = [{code:'WLD',name:'世界'}, {code:'EAS',name:'东亚与太平洋',parent:'WLD'},
    {code:'JPN',name:'日本',parent:'EAS'}]
  const indicators = Object.keys(sample).map(indicator => ({
    indicator, title: indicator, unit: indicator.endsWith('ZG') ? '%' : 'USD',
    source: `https://data.worldbank.org/indicator/${indicator}`,
  }))
  await page.route('**/api/v2/regions', r => r.fulfill({json:{snapshot_id:'S1',regions, indicators}}))
  await page.route('**/api/v2/series/**', r => {
    const [id, code] = new URL(r.request().url()).pathname.split('/').slice(-2)
    const points = [null, ...sample[id], null].map((value, i) => ({year:2020+i, value}))
    return r.fulfill({json:{snapshot_id:'S1',...indicators.find(i=>i.indicator===id),region:regions.find(p=>p.code===code),
      points, synced_at:'2026-12-18T12:00:00Z'}})
  })
  await page.goto('/')
  await page.getByRole('button', {name:'专题研究'}).click()
  await page.getByRole('button',{name:'日本'}).click()
  await page.getByLabel('研究年份').selectOption('2022')
  await expect(page.getByText('重构变化率', {exact:true}).locator('..')).toContainText('-6.29%')
  await expect(page.getByText('残差', {exact:true}).locator('..')).toContainText('1.29')
  await expect(page.locator('main svg')).toHaveCount(3)
  await expect(page.getByRole('table',{name:'专题原始证据'}).locator('tbody tr')).toHaveCount(10)
  await expect(page.getByText(/CPI 通胀率：9.00%/)).toBeVisible()
  await expect(page.getByText(/通胀率上升 5.00 个百分点/)).toBeVisible()
  await expect(page.getByText(/按上年汇率折算/)).toContainText('8.00%')
  await page.getByLabel('研究年份').selectOption('2021')
  await expect(page.getByText(/分解所需数据不足/)).toBeVisible()
  await expect(page.getByText('-6.29%')).toHaveCount(0)
  await page.getByLabel('研究年份').selectOption('2020')
  await expect(page.getByText(/没有更早的趋势基期/)).toBeVisible()
  await expect(page.locator('main')).not.toContainText('1/0')
  await page.getByRole('button',{name:'国家研究'}).click()
  await expect(page.getByText(/快照缺少画像/)).toBeVisible()
  await page.getByRole('button',{name:'专题研究'}).click()
  await page.getByRole('button',{name:'货币、利率与信贷'}).click()
  await expect(page.getByText(/快照缺少金融/)).toBeVisible()
  await page.setViewportSize({width:375,height:800})
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
})
