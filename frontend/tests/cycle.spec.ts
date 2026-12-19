import { test, expect } from '@playwright/test'

test('国家画像切换与缺口',async ({page})=>{
  await page.setViewportSize({width:375,height:780})
  const regions = [{code:'WLD',name:'世界'},{code:'EAS',name:'东亚',parent:'WLD'},
    {code:'CHN',name:'中国',parent:'EAS'},{code:'USA',name:'美国',parent:'EAS'},{code:'JPN',name:'日本',parent:'EAS'}]
  const indicators = 'GDP_CURRENT_USD POPULATION GDP_PC_CURRENT_USD GDP_PC_PPP GDP_PC_CONSTANT_USD GDP_CONSTANT_LCU GDP_REAL_GROWTH CPI_INFLATION GDP_DEFLATOR_INFLATION UNEMPLOYMENT PARTICIPATION EMPLOYMENT_RATIO'.split(' ').map(indicator=>({indicator,title:indicator,unit:'%'}))
  await page.route('**/api/v2/**',async r=>{
    const path=new URL(r.request().url()).pathname
    if(path.endsWith('regions')) return r.fulfill({json:{regions,indicators}})
    if(path.includes('/cycle-history/')) return r.fulfill({json:{rows:[{quarter:'2023-Q1',phase:'双降'}],turns:[],backtest:{n:0}}})
    if(path.includes('/cycle-compare')) return r.fulfill({json:{rows:[{economy:'JPN',clock:{phase:'暂无法判断'},gaps:['缺少同期 CPI']}]}})
    if(path.includes('/cycle/')) return r.fulfill({json:{quarter:path.split('/').at(-1),clock:{phase:path.includes('CHN')?'暂无法判断':'复苏'},indices:{},dimensions:path.includes('CHN')?{'就业':{indicator:'CN_JOBS',value:48,delta:0}}:{},gaps:[],evidence:[],conflicts:[]}})
    if(path.includes('/series/')) return r.fulfill({json:{...indicators[0],region:regions[0],points:[]}})
    return r.fulfill({status:503})
  })
  await page.goto('/')
  await page.getByRole('button',{name:'经济体画像'}).click()
  const panel=page.getByRole('region',{name:'经济周期分析'})
  await expect(panel).toContainText('暂无法判断')
  await panel.getByText('展开周期分析').click()
  await expect(panel).toContainText('制造业 PMI 从业人员')
  await expect(panel.locator('table')).toContainText('缺少同期 CPI')
  await panel.getByText('收起分析').click()
  let finish!:()=>void
  const delayed=new Promise<void>(resolve=>{finish=resolve})
  await page.route('**/api/v2/cycle/CHN/2024-Q2*',async r=>{
    await delayed
    await r.fulfill({json:{clock:{phase:'过期数据'},gaps:[]}})
  })
  const started=page.waitForRequest('**/api/v2/cycle/CHN/2024-Q2*')
  await panel.getByLabel('研究季度').selectOption({label:'第 2 季度'})
  await started
  await page.getByLabel('研究对象').selectOption('USA')
  await expect(panel).toContainText('复苏')
  finish()
  await panel.getByLabel('研究季度').selectOption({label:'第 4 季度'})
  await expect(panel).not.toContainText('过期数据')
  await panel.getByText('展开周期分析').click()
  await page.getByLabel('参照对象').selectOption('JPN')
  await expect(panel.getByRole('checkbox',{name:'日本'})).toBeChecked()
  await panel.getByRole('button',{name:/2023-Q1/}).click()
  await expect(panel).toContainText('2023-Q1 · 当季证据')
  await expect(panel).toContainText('USA · 2024-Q4')
  await page.route('**/api/v2/cycle/USA/2024-Q3*',r=>r.fulfill({status:409}),{times:1})
  await panel.getByLabel('研究季度').selectOption({label:'第 3 季度'})
  await expect(panel).toContainText('快照已变化')
  await panel.getByRole('button',{name:'重试',exact:true}).click()
  await expect(panel).toContainText('复苏')
  await page.getByLabel('年份策略').selectOption('latest')
  await expect(panel).not.toContainText('复苏')
})
