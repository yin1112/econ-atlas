import { expect, test } from '@playwright/test'

const regions = [{code:'WLD',name:'世界'}, {code:'EAS',name:'东亚',parent:'WLD'},
  {code:'CHN',name:'中国',parent:'EAS'}, {code:'USA',name:'美国',parent:'EAS'},
  {code:'JPN',name:'日本',parent:'EAS'}]
const sample: Record<string, [string, number, number | null]> = {
  'NY.GDP.MKTP.CD':['GDP',100,120], 'SP.POP.TOTL':['人口',100,100],
  'NY.GDP.PCAP.CD':['人均',10,12], 'NY.GDP.PCAP.PP.KD':['PPP',15,16],
  'NY.GDP.PCAP.KD':['实际人均',100,110], 'NY.GDP.MKTP.KN':['实际产出',100,121],
  'NY.GDP.MKTP.KD.ZG':['实际增长',5,4], 'FP.CPI.TOTL.ZG':['消费价格',3,null],
  'NY.GDP.DEFL.KD.ZG':['生产价格',2,0], 'SL.UEM.TOTL.ZS':['失业率',5,4],
  'SL.TLF.CACT.ZS':['劳动参与率',70,66], 'SL.EMP.TOTL.SP.ZS':['就业人口比率',66.5,63.36],
}
test.beforeEach(async ({page}) => {
  const indicators = Object.entries(sample).map(([indicator,[title]]) => ({
    indicator,title,unit:'%',source:`https://data.worldbank.org/indicator/${indicator}`,
  }))
  await page.route('**/api/regions', r => r.fulfill({json:{regions,indicators,synced_at:'2026-01-01'}}))
  await page.route('**/api/series/**', r => {
    const [id,code] = r.request().url().split('/').slice(-2)
    const [,prev,now] = sample[id]
    const points = [2020,2021,2022,2023,2024,2025].map(year=>({year,
      value:code==='WLD'?240:year===2025?now:prev}))
    return r.fulfill({json:{...indicators.find(i=>i.indicator===id),region:regions.find(p=>p.code===code),
      points,synced_at:'2026-01-01'}})
  })
  await page.goto('/')
})

test('画像区分缺年与零，逐项最新标年，共同年回到有数据的年份', async ({page}) => {
  await page.getByRole('button',{name:'经济体画像'}).click()
  await page.getByLabel('研究年份').selectOption('2025')
  const card = (name:string) => page.getByRole('button',{name}).locator('..')
  await expect(card('消费价格')).toContainText('—')
  await expect(card('生产价格')).toContainText('0.00%')
  await expect(page.getByText('占世界 GDP 比重').locator('..')).toContainText('50.00%')
  await expect(page.getByText('近五年实际产出复合年均增长率').locator('..')).toContainText('3.89%')
  await page.getByLabel('年份策略').selectOption({label:'各指标最新值'})
  await expect(card('消费价格')).toContainText('2024')
  await expect(card('生产价格')).toContainText('2025')
  await page.getByLabel('年份策略').selectOption({label:'最新共同年份'})
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
  await expect(page.getByText('近五年实际产出复合年均增长率').locator('..')).toContainText('—')
})

test('画像到就业和历史保留对象与年份，变化按百分点', async ({page}) => {
  await page.getByRole('button',{name:'经济体画像'}).click()
  await page.getByLabel('研究对象').selectOption('USA')
  await page.getByLabel('研究年份').selectOption('2025')
  await page.getByRole('button',{name:'经济增长与就业'}).click()
  await expect(page.getByLabel('研究对象')).toHaveValue('USA')
  await expect(page.getByRole('row').filter({hasText:'就业人口比率'})).toContainText('-3.14')
  await expect(page.getByText(/失业率下降.*就业人口比率下降/)).toBeVisible()
  await page.setViewportSize({width:375,height:800})
  await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth)).toBe(375)
  await page.getByRole('button',{name:'经济体画像'}).click()
  await page.getByRole('button',{name:'就业人口比率'}).click()
  await expect(page.getByLabel('概览指标')).toHaveValue('SL.EMP.TOTL.SP.ZS')
  await expect(page.locator('tr.common')).toContainText('2025')
})

test('目录与序列版本不同拒绝展示，恢复后重试', async ({page}) => {
  const url = '**/api/series/SL.UEM.TOTL.ZS/CHN'
  await page.route(url,r=>r.fulfill({json:{synced_at:'2025-01-01'}}))
  await page.getByRole('button',{name:'经济体画像'}).click()
  await expect(page.getByRole('alert')).toBeVisible()
  await page.unroute(url)
  await page.getByRole('button',{name:'重试'}).click()
  await expect(page.getByRole('button',{name:'就业人口比率'})).toBeVisible()
})

test('首次比较后直接打开专题沿用首个比较对象', async ({page}) => {
  await page.getByRole('button',{name:'经济体比较'}).click()
  await page.getByRole('button',{name:'专题研究'}).click()
  await page.getByRole('button',{name:'经济增长与就业'}).click()
  await expect(page.getByLabel('研究对象')).toHaveValue('CHN')
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
})

test('比较保留选择和区间，画像沿用首个比较对象', async ({page}) => {
  await page.getByRole('button',{name:'经济体比较'}).click()
  await page.getByRole('checkbox',{name:/美国/}).check()
  await page.getByRole('button',{name:'移除中国'}).click()
  await page.getByLabel('起始年份').selectOption('2021')
  await page.getByLabel('结束年份').selectOption('2023')
  await page.getByRole('button',{name:'经济体画像'}).click()
  await expect(page.getByLabel('研究对象')).toHaveValue('USA')
  await expect(page.getByLabel('研究年份')).toHaveValue('2023')
  await expect(page.getByLabel('趋势基期')).toHaveValue('2021')
  await page.getByRole('button',{name:'经济体比较'}).click()
  await expect(page.getByLabel('起始年份')).toHaveValue('2021')
  await expect(page.getByRole('checkbox',{name:/美国/})).toBeChecked()
})
