import { expect, test } from '@playwright/test'

test('专题展示乘法分解、来源和缺失提示，不跨年份取基期', async ({ page }) => {
  const sample: Record<string, number[]> = {
    'NY.GDP.MKTP.CD': [100, 95], 'NY.GDP.MKTP.KD.ZG': [1, 2],
    'NY.GDP.MKTP.CN': [700, 756], 'NY.GDP.MKTP.KN': [600, 612],
    'NY.GDP.DEFL.ZS': [100, 105], 'NY.GDP.DEFL.KD.ZG': [1, 5],
    'FP.CPI.TOTL': [100, 109], 'FP.CPI.TOTL.ZG': [4, 9], 'PA.NUS.FCRF': [7, 8],
  }
  const regions = [{code:'WLD',name:'世界'}, {code:'EAS',name:'东亚与太平洋',parent:'WLD'},
    {code:'JPN',name:'日本',parent:'EAS'}]
  const indicators = Object.keys(sample).map(indicator => ({
    indicator, title: indicator, unit: indicator.endsWith('ZG') ? '%' : 'USD',
    source: `https://data.worldbank.org/indicator/${indicator}`,
  }))
  await page.route('**/api/regions', r => r.fulfill({json:{regions, indicators}}))
  await page.route('**/api/series/**', r => {
    const [id, code] = r.request().url().split('/').slice(-2)
    const points = [null, ...sample[id], null].map((value, i) => ({year:2020+i, value}))
    return r.fulfill({json:{...indicators.find(i=>i.indicator===id),region:regions.find(p=>p.code===code),
      points, synced_at:'2026-12-18T12:00:00Z'}})
  })
  await page.goto('/')
  await page.getByRole('button', {name:'专题研究'}).click()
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
  await page.getByRole('button',{name:'经济体画像'}).click()
  await expect(page.getByText(/快照缺少画像/)).toBeVisible()
  await page.setViewportSize({width:375,height:800})
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
})
