import { test, expect } from '@playwright/test'

test('国家画像切换与缺口',async ({page})=>{
  await page.setViewportSize({width:375,height:780})
  const regions = [{code:'WLD',name:'世界'},{code:'EAS',name:'东亚',parent:'WLD'},
    {code:'CHN',name:'中国',parent:'EAS'},{code:'USA',name:'美国',parent:'EAS'}]
  const indicators = 'GDP_CURRENT_USD POPULATION GDP_PC_CURRENT_USD GDP_PC_PPP GDP_PC_CONSTANT_USD GDP_CONSTANT_LCU GDP_REAL_GROWTH CPI_INFLATION GDP_DEFLATOR_INFLATION UNEMPLOYMENT PARTICIPATION EMPLOYMENT_RATIO'.split(' ').map(indicator=>({indicator,title:indicator,unit:'%'}))
  await page.route('**/api/v2/**',async r=>{
    const path=new URL(r.request().url()).pathname
    if(path.endsWith('regions')) return r.fulfill({json:{regions,indicators}})
    if(path.includes('/cycle/')) return r.fulfill({json:{quarter:'2024-Q4',clock:{phase:path.includes('CHN')?'暂无法判断':'复苏'},indices:{},dimensions:{},gaps:[],evidence:[],conflicts:[]}})
    if(path.includes('/series/')) return r.fulfill({json:{...indicators[0],region:regions[0],points:[]}})
    return r.fulfill({status:503})
  })
  await page.goto('/')
  await page.getByRole('button',{name:'经济体画像'}).click()
  const panel=page.getByRole('region',{name:'经济周期分析'})
  await expect(panel).toContainText('暂无法判断')
  await page.getByLabel('研究对象').selectOption('USA')
  await expect(panel).toContainText('复苏')
  await page.getByLabel('年份策略').selectOption('latest')
  await expect(panel).not.toContainText('复苏')
})
