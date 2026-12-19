import type { Page } from '@playwright/test'
import { test, expect } from './offline'

function sample() {
  const points = [
    [2008,5.9253,'4',2008,null,null],[2009,-.7282,'0',2009,'4',-6.6535],
    [2023,.2348,'1',2023,null,null],[2024,.2181,'1',2023,null,-.0167],[2025,.0596,'1',2023,null,-.1585]
  ] as const
  return {snapshot_id:'S1',economy:'CHN',name:'中国',rule_version:'annual-bands-v1',topics:[] as object[],
    series:[{indicator:'CPI_INFLATION',title:'CPI 通胀率',status:'available',cuts:[0,1,3,5],
      labels:['价格下降','低通胀','温和上涨','涨幅偏高','高通胀'],unit:'%',segments:[] as object[],
      points:points.map(([year,value,state_code,since,previous_state,delta_pp])=>({
        year:Number(year),period:String(year),value:Number(value),since:Number(since),state_code:String(state_code),
        previous_state,delta_pp,years_in_state:year-since+1,source:'WDI',batch:'B1',status:'available'
      }))}]}
}

async function start(page:Page, data=sample()) {
  const regions=[{code:'WLD',name:'世界'},{code:'EAS',name:'东亚',parent:'WLD'},
    {code:'CHN',name:'中国',parent:'EAS'},{code:'USA',name:'美国',parent:'EAS'}]
  const indicators='GDP_CURRENT_USD GDP_REAL_GROWTH POPULATION GDP_PC_CURRENT_USD GDP_PC_PPP GDP_PC_CONSTANT_USD GDP_CONSTANT_LCU CPI_INFLATION GDP_DEFLATOR_INFLATION UNEMPLOYMENT PARTICIPATION EMPLOYMENT_RATIO GDP_CURRENT_LCU GDP_DEFLATOR CPI FX_LCU_USD'.split(' ')
    .map(indicator=>({indicator,title:indicator,unit:'%',source:'https://example.org'}))
  await page.route('**/api/v2/**',r=>{
    const url=new URL(r.request().url())
    const [kind,key,code]=url.pathname.slice(8).split('/')
    const send=(body:object)=>r.fulfill({json:{snapshot_id:'S1',synced_at:'2026-01-01',...body}})
    if(kind==='regions') return send({regions,indicators})
    if(kind==='cycle') return send({clock:{phase:'暂无法判断'},indices:{},gaps:[],dimensions:{}})
    if(kind==='series') return send({...indicators.find(i=>i.indicator===key),region:regions.find(p=>p.code===code),
      points:[{year:2023,value:1},{year:2024,value:2}]})
    if(kind==='analysis') return send({yoy:{GDP_CURRENT_USD:20}})
    if(kind==='profile') return send({covered:2,total:2,insights:[{title:'周期',items:[]}],groups:[]})
    if(kind==='indicator-states'){
      expect(url.searchParams.get('snapshot_id')).toBe('S1')
      return send({...data,economy:key,name:regions.find(p=>p.code===key)?.name})
    }
    return r.fallback()
  })
  await page.goto('/')
}

const open=(page:Page)=>page.getByRole('button',{name:'经济评价',exact:true}).click({timeout:2500})
const panel=(page:Page)=>page.getByRole('dialog',{name:'经济评价'})

test('CPI 状态回看，键盘不改研究年，游标预览和锁定',async({page})=>{
  await start(page)
  await open(page)
  const view=panel(page)
  await expect(view).toContainText('连续 2 年')
  await page.keyboard.press('ArrowRight')
  await expect(view).toContainText('连续 3 年')
  await expect(view).toContainText('-0.16 个百分点')
  const chart=view.getByRole('img',{name:/年度折线/})
  await expect(chart.locator('svg')).toBeVisible()
  const box=(await chart.boundingBox())!
  const pos=(year:number)=>({x:52+(box.width-52-102)*(year-2000)/25,y:90})
  await chart.hover({position:pos(2008)})
  await expect(view).toContainText('5.93%')
  await page.mouse.move(0,0)
  await expect(view).toContainText('0.06%')
  await chart.click({position:pos(2009)})
  await page.mouse.move(0,0)
  await expect(view).toContainText('-0.73%')
  await page.keyboard.press('ArrowRight')
  await expect(view).toContainText('当年缺值')
  await page.keyboard.press('Escape')
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
})

test('CPI 单点、极端与边界不误读',async({page})=>{
  const data=sample(), row=data.series[0]
  row.points=[{...row.points[3],value:.9999},{...row.points[4],value:490,state_code:'4'}]
  await start(page,data)
  await open(page)
  await expect(panel(page)).toContainText('0.9999%')
  await page.keyboard.press('ArrowRight')
  await expect(panel(page)).toContainText('490.00%')
})

test('按需打开，继承中国 2024，关闭回到入口，增长专题共用',async({page})=>{
  let calls=0
  page.on('request',r=>{if(r.url().includes('indicator-states/')) calls++})
  await start(page)
  const entry=page.getByRole('button',{name:'经济评价',exact:true})
  await expect(entry).toBeVisible()
  expect(calls).toBe(0)
  await open(page)
  await expect(panel(page)).toContainText('中国经济状态观察')
  await expect(panel(page)).toContainText('2024 年')
  await page.keyboard.press('Escape')
  await expect(entry).toBeFocused()
  await page.getByText('经济增长、价格与汇率',{exact:true}).first().click()
  await open(page)
  await expect(panel(page)).toContainText('中国经济状态观察')
  expect(calls).toBe(2)
})

test('切国关闭后旧请求晚到不覆盖，快照不符要求重查',async({page})=>{
  await start(page)
  let release!:()=>void
  const wait=new Promise<void>(resolve=>release=resolve)
  await page.route('**/indicator-states/CHN*',async r=>{
    await wait
    await r.fulfill({json:{...sample(),name:'过期'}})
  },{times:1})
  const req=page.waitForRequest('**/indicator-states/CHN*')
  await open(page)
  await req
  await page.keyboard.press('Escape')
  await page.getByLabel('研究对象').selectOption('USA')
  await open(page)
  await expect(panel(page)).toContainText('美国经济状态观察')
  await page.keyboard.press('Escape')
  await page.getByLabel('研究对象').selectOption('CHN')
  await open(page)
  release()
  await expect(panel(page)).toContainText('中国经济状态观察')
  await page.keyboard.press('Escape')
  await page.route('**/indicator-states/CHN*',r=>r.fulfill({json:{...sample(),snapshot_id:'S2'}}))
  await open(page)
  await expect(page.getByRole('button',{name:'重新核对'})).toBeVisible()
})
