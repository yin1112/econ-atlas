import type { Page } from '@playwright/test'
import { expect, test } from './offline'

async function start(page:Page, options:{missing?:boolean; conflict?:boolean; delayed?:Promise<void>}={}) {
  const regions = [{code:'WLD',name:'世界'}, {code:'EAS',name:'东亚',parent:'WLD'},
    {code:'CHN',name:'中国',parent:'EAS'}, {code:'USA',name:'美国',parent:'EAS'}]
  const indicators = ('GDP_CURRENT_USD GDP_REAL_GROWTH POPULATION GDP_PC_CURRENT_USD GDP_PC_PPP GDP_PC_CONSTANT_USD GDP_CONSTANT_LCU CPI_INFLATION GDP_DEFLATOR_INFLATION UNEMPLOYMENT PARTICIPATION EMPLOYMENT_RATIO GDP_CURRENT_LCU GDP_DEFLATOR CPI FX_LCU_USD').split(' ')
    .map(indicator=>({indicator,title:indicator,unit:indicator==='GDP_CURRENT_USD'?'USD':'%',source:'https://example.org'}))
  let latest='S1', first=true
  await page.route('**/api/v2/cycle-history/**',r=>r.fulfill({json:{snapshot_id:'S1',rows:[],turns:[],backtest:{n:0}}}))
  await page.route('**/api/v2/cycle-compare*',r=>r.fulfill({json:{snapshot_id:'S1',rows:[]}}))
  await page.route('**/api/v2/**',async r=>{
    const url=new URL(r.request().url())
    const [kind,key,code]=url.pathname.slice(8).split('/')
    const send=(body:object)=>r.fulfill({json:{snapshot_id:latest,synced_at:'2026-01-01',...body}})
    if(kind==='sources') return r.fallback()
    if(kind==='regions') return send({regions,indicators})
    if(kind==='series') return send({...indicators.find(i=>i.indicator===key),region:regions.find(p=>p.code===code),
      points:[{year:2023,value:1e12},...(code==='USA'?[]:[{year:2024,batch:'B1',source:'WDI',
        value:key==='GDP_CURRENT_USD'?1.2e12:options.missing?null:4}])]})
    if(kind==='analysis'){
      if(options.conflict && latest==='S1') {latest='S2';return send({yoy:{GDP_CURRENT_USD:99}})}
      return send({synced_at:'2026-02-01',yoy:{GDP_CURRENT_USD:20}})
    }
    if(kind==='profile'){
      const old=first
      first=false
      if(old && options.delayed) await options.delayed
      return send({covered:old && options.delayed?1:20,total:24,
        insights:['体量','结构','周期','风险','潜力'].map(title=>({title,items:[]})),
        groups:Array.from({length:12},(_,i)=>({title:`维度${i}`,items:[],extra:[]}))})
    }
    if(kind==='cycle') return send({clock:{phase:'暂无法判断'},indices:{},gaps:[],dimensions:{}})
    if(kind==='lineage' && key==='GDP_CURRENT_USD' && code==='CHN' && url.pathname.endsWith('/2024')
      && url.searchParams.get('batch')==='B1' && url.searchParams.get('snapshot_id')===latest)
      return send({raw_value:1.2e12,source:'WDI',batch:'B1',selected:true})
    return r.fallback()
  })
  await page.goto('/')
}

test('扩展证据限定研究年和快照，切国后拒绝旧版本并可重试',async ({page})=>{
  await page.setViewportSize({width:375,height:780})
  let conflict=true
  await page.route('**/api/v2/sources/**',route=>{
    const u=new URL(route.request().url())
    expect(u.searchParams.get('snapshot_id')).toBe('S1')
    expect(u.pathname).toContain('/2024')
    if(u.pathname.includes('USA') && conflict){
      conflict=false
      return route.fulfill({status:409})
    }
    return route.fulfill({json:{snapshot_id:'S1',failed:[],trade:[],points:[{
      title:'领先指标',period:'2024-01',value:u.pathname.includes('USA')?99:100,
      unit:'指数',source:'OECD',indicator:'CLI',batch:'abc',url:'https://example.org'}]}})
  })
  await start(page)
  await page.getByText('景气、贸易与商品价格').click()
  const panel=page.getByRole('region',{name:'扩展数据'})
  await expect(panel).toContainText('100.00')
  await page.getByLabel('研究对象').selectOption('USA')
  await expect(panel).toContainText('快照已变化')
  await expect(panel).not.toContainText('100.00')
  await panel.getByText('重试').click()
  await expect(panel).toContainText('99.00')
  expect(await page.evaluate(()=>document.body.scrollWidth)).toBe(375)
})

test('入口与取消选国',async({page})=>{
  await start(page)
  await expect(page.locator('h1')).toHaveText('国家研究')
  await page.getByText('专题研究',{exact:true}).click()
  await expect(page.getByLabel('研究对象')).toHaveValue('CHN')
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
  await page.getByText('数据探索',{exact:true}).click()
  await page.getByRole('button',{name:'东亚'}).click()
  await page.getByLabel('概览指标').selectOption('GDP_CURRENT_USD')
  await page.getByText('专题研究',{exact:true}).click()
  await page.getByText('取消',{exact:true}).click()
  await expect(page.getByRole('button',{name:'东亚'})).toHaveAttribute('aria-pressed','true')
  await expect(page.getByLabel('概览指标')).toHaveValue('GDP_CURRENT_USD')
})

test('快照相异但同步时间相同',async({page})=>{
  await start(page,{conflict:true})
  await expect(page.getByText('快照已变化，请重新核对')).toBeVisible()
  await page.getByRole('button',{name:'重新核对'}).click()
  await expect(page.getByText('核心覆盖 20 / 24')).toBeVisible()
})

test('两个常驻参数与同国旧请求晚到',async({page})=>{
  let release!:()=>void
  const delayed=new Promise<void>(resolve=>release=resolve)
  const sent=page.waitForRequest('**/profile/CHN/**')
  await start(page,{delayed})
  await expect(page.getByRole('region',{name:'研究条件'}).getByRole('combobox')).toHaveCount(2)
  const request=await sent
  await page.getByLabel('研究对象').selectOption('USA')
  await expect(page.getByText('核心覆盖 20 / 24')).toBeVisible()
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
  await page.getByLabel('研究对象').selectOption('CHN')
  release()
  await request.response()
  await expect(page.getByText('核心覆盖 20 / 24')).toBeVisible()
})

for(const width of [375,1440]) test(`中国增长证据往返 ${width}`,async({page})=>{
  await page.setViewportSize({width,height:width===375?812:900})
  await start(page)
  await page.getByRole('button',{name:'经济增长、价格与汇率'}).click()
  await expect(page.getByText('1.200 万亿美元',{exact:true})).toBeVisible()
  await expect(page.getByText('20.00%',{exact:true}).first()).toBeVisible()
  await expect(page.getByText('4.00%',{exact:true}).first()).toBeVisible()
  const trigger=page.getByRole('button',{name:'核对 GDP 原始记录'})
  await trigger.click()
  await expect(page.getByRole('dialog')).toContainText('1200000000000')
  await expect(page.getByRole('dialog')).toContainText('WDI')
  await expect(page.getByRole('dialog')).toContainText('B1')
  await page.keyboard.press('Escape')
  await expect(trigger).toBeFocused()
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
})

test('缺年不借值',async({page})=>{
  await start(page,{missing:true})
  await page.getByText('专题研究',{exact:true}).click()
  await expect(page.getByText(/无法判断两者方向/)).toBeVisible()
})

test('专题进入同一周期详情并返回，证据快照失效时阻断',async({page})=>{
  await start(page)
  await page.getByText('专题研究',{exact:true}).click()
  await page.getByRole('button',{name:'经济周期分析'}).click()
  await expect(page.getByLabel('研究季度')).toBeVisible()
  await page.getByRole('button',{name:'返回专题'}).click()
  await page.route('**/lineage/**',r=>r.fulfill({status:409}))
  await page.getByRole('button',{name:'核对 GDP 原始记录'}).click()
  await expect(page.getByText('快照已变化，请重新核对')).toBeVisible()
  await expect(page.getByRole('dialog')).toHaveCount(0)
})

test('覆盖年份只影响弹窗，窄屏可返回原维度',async({page})=>{
  await page.setViewportSize({width:375,height:812})
  await start(page)
  await page.route('**/coverage/**',r=>r.fulfill({json:{snapshot_id:'S1',series:[]}}))
  await page.route('**/group/finance/**',r=>r.fulfill({json:{snapshot_id:'S1',status:'not_synced'}}))
  await page.getByText('维度详情',{exact:true}).click()
  await page.getByRole('button',{name:'数据覆盖'}).click()
  await page.getByLabel('覆盖年份').selectOption('2022')
  const dialog=page.getByRole('dialog')
  expect(await dialog.evaluate(el=>el.scrollWidth<=el.clientWidth)).toBe(true)
  await dialog.getByText('返回研究').click()
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
  await expect(page.getByRole('region',{name:'维度详情'})).toBeVisible()
})

test('五问与十二维',async({page})=>{
  await start(page)
  await expect(page.getByText('核心覆盖 20 / 24')).toBeVisible()
  const detail=page.getByRole('region',{name:'维度详情'})
  await expect(detail).toBeHidden()
  await page.getByText('维度详情',{exact:true}).click()
  await expect(detail.locator('summary')).toHaveCount(12)
})

test('从年度 GDP 行进入专题并返回同一指标和年份',async({page})=>{
  await start(page)
  await page.getByRole('button',{name:'数据探索'}).click()
  await page.getByLabel('概览指标').selectOption('GDP_CURRENT_USD')
  const trigger=page.getByRole('button',{name:'研究 2023 年增长'})
  await trigger.click()
  await expect(page.getByLabel('研究年份')).toHaveValue('2023')
  await expect(page.getByText('1.000 万亿美元',{exact:true})).toBeVisible()
  await page.getByText('返回数据探索').click()
  await expect(page.getByLabel('概览指标')).toHaveValue('GDP_CURRENT_USD')
  await expect(trigger).toBeFocused()
})
