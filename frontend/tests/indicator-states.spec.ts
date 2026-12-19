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
    const send=(body:object)=>r.fulfill({json:{snapshot_id:data.snapshot_id,synced_at:'2026-01-01',...body}})
    if(kind==='regions') return send({regions,indicators})
    if(kind==='cycle') return send({clock:{phase:'暂无法判断'},indices:{},gaps:[],dimensions:{}})
    if(kind==='series') return send({...indicators.find(i=>i.indicator===key),region:regions.find(p=>p.code===code),
      points:[{year:2023,value:1},{year:2024,value:2}]})
    if(kind==='analysis') return send({yoy:{GDP_CURRENT_USD:20}})
    if(kind==='profile') return send({covered:2,total:2,insights:[{title:'周期',items:[]}],groups:[]})
    if(kind==='indicator-states'){
      expect(url.searchParams.get('snapshot_id')).toBe(data.snapshot_id)
      return send({...data,economy:key,name:regions.find(p=>p.code===key)?.name})
    }
    return r.fallback()
  })
  await page.goto('/')
}

const open=(page:Page)=>page.getByRole('button',{name:'经济评价',exact:true}).click({timeout:2500})
const panel=(page:Page)=>page.getByRole('dialog',{name:'经济评价'})

test('重查后整条序列未同步应标明证据中断',async({page})=>{
  const data=comparison()
  await start(page,data)
  await open(page)
  const view=panel(page)
  await expect(view).toContainText('仅当前快照')
  await page.keyboard.press('Escape')
  data.snapshot_id='S2'
  data.series[2].points=[]
  data.series[2].status='not_synced'
  await page.route('**/indicator-states/CHN*',r=>r.fulfill({status:409}),{times:1})
  await open(page)
  await page.getByRole('button',{name:'重新核对'}).click()
  await open(page)
  await expect(view).toContainText('实际 GDP 增速 2024 证据中断')
})

test('拒绝混入另一快照的序列',async({page})=>{
  const data=comparison()
  Object.assign(data.series[1],{snapshot_id:'OLD'})
  await start(page,data)
  await open(page)
  await expect(panel(page).getByText('重试评价')).toBeVisible()
})

test('全部空白明确区分未同步与未覆盖',async({page})=>{
  const data=comparison()
  data.series.forEach((row,i)=>{row.points=[];row.status=i?'not_synced':'uncovered'})
  await start(page,data)
  await open(page)
  const view=panel(page)
  await expect(view).toContainText('暂无可用年度观测')
  await expect(view).toContainText('未覆盖')
  await expect(view).toContainText('未同步')
  await expect(view.getByRole('img')).toHaveCount(0)
})

for(const width of [375,1440]){
  test(`${width} 第四条规则可切换、键盘回看、核对来源`,async({page})=>{
    await page.setViewportSize({width,height:width===375?812:900})
    const data=comparison()
    data.series.push({...data.series[0],indicator:'UNEMPLOYMENT',title:'测试失业率'})
    await start(page,data)
    await page.route('**/lineage/UNEMPLOYMENT/CHN/2024*',r=>r.fulfill({json:{
      indicator:'UNEMPLOYMENT',code:'TEST',raw_value:.2181,unit:'%',selected:true,economy:'CHN',
      source:'WDI',batch:'B1',snapshot_id:'S1',period:'2024',url:'https://example.org'
    }}))
    await open(page)
    const view=panel(page)
    await expect(view.locator('.switch')).toBeVisible()
    await page.keyboard.press('Escape')
    await open(page)
    await view.getByRole('button',{name:/测试失业率 2023/}).click()
    await page.keyboard.press('ArrowRight')
    await expect(view.locator('.switch')).toContainText('2024 年')
    await expect(view.getByRole('img',{name:/测试失业率/})).toBeVisible()
    if(width===1440) await expect(view.locator('svg')).toContainText('低通胀')
    await view.getByRole('button',{name:'核对原始记录'}).click()
    await expect(view).toContainText('原始记录 TEST · 0.2181%')
    expect(await view.evaluate(el=>el.scrollWidth-el.clientWidth)).toBeLessThanOrEqual(1)
    expect(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBeLessThanOrEqual(1)
  })
}

test('阶段裁剪至选中年，跨窗口定位历史转折',async({page})=>{
  const data=sample()
  data.series[0].segments=[
    {start:2008,end:2008,count:1,state_code:'4',label:'高通胀',end_reason:'转档'},
    {start:2009,end:2009,count:1,state_code:'0',label:'价格下降',end_reason:'缺期'},
    {start:2023,end:2025,count:3,state_code:'1',label:'低通胀',end_reason:'转档'}]
  await start(page,data)
  await open(page)
  const view=panel(page)
  await view.getByText('近 10 年').click()
  await view.getByText('阶段记录',{exact:true}).click()
  await expect(view.locator('.history')).toContainText('2023—2024 · 2 年 · 观察截止')
  await expect(view.locator('.history')).not.toContainText('2025')
  await view.getByRole('button',{name:/2009—2009/}).click()
  await expect(view.locator('.switch')).toContainText('2009 年')
  await expect(view.locator('.explain')).toContainText('从「高通胀」转入「价格下降」')
})

test('test_revision 首访、重查失败、修订、新增、换版不混作转折',async({page})=>{
  const data=sample()
  await start(page,data)
  await open(page)
  const view=panel(page)
  await expect(view).toContainText('仅当前快照')
  await page.keyboard.press('Escape')
  data.snapshot_id='S2'
  await page.route('**/indicator-states/CHN*',r=>r.fulfill({status:409}),{times:1})
  await open(page)
  await page.getByRole('button',{name:'重新核对'}).click()
  await page.route('**/indicator-states/CHN*',r=>r.fulfill({status:500}),{times:1})
  await open(page)
  await expect(view.getByText('重试评价')).toBeVisible()
  data.series[0].points[3].value=.35
  data.series[0].points.push({...data.series[0].points[4],year:2026,period:'2026'})
  await view.getByText('重试评价').click()
  await view.getByText(/更新复核/).click()
  await expect(view.getByText(/2024 历史修订/)).toBeVisible()
  await view.getByText(/回到末年/).click()
  await expect(view).toContainText('2026 新增观测')
  await page.keyboard.press('Escape')
  data.rule_version='v2'
  await open(page)
  await expect(view).toContainText('评价口径变化')
  await expect(view).not.toContainText('历史修订')
})

test('零值持平，上一年缺值不宣称转折，无批次不生成链接',async({page})=>{
  const data=sample()
  Object.assign(data.series[0].points[3],{value:0,batch:null,since:2024,years_in_state:1,delta_pp:null})
  await start(page,data)
  await open(page)
  const view=panel(page)
  await expect(view.locator('.explain')).toContainText('自 2024 年起有记录')
  await expect(view.locator('.explain')).toContainText('持平')
  await expect(view.getByRole('button',{name:'核对原始记录'})).toBeDisabled()
})

test('价格方向相反，来源携带批次与快照，409 中止旧评价',async({page})=>{
  const data=comparison()
  data.topics=[{id:'price_alignment',points:[{year:2025,label:'消费价格上涨，产出价格下降 · 分化'}]}]
  await start(page,data)
  await page.route('**/lineage/**',r=>{
    const url=new URL(r.request().url())
    expect(url.pathname).toBe('/api/v2/lineage/CPI_INFLATION/CHN/2025')
    expect(url.searchParams.get('batch')).toBe('B1')
    expect(url.searchParams.get('snapshot_id')).toBe('S1')
    return r.fulfill({status:409})
  })
  await open(page)
  const view=panel(page)
  await expect(view.locator('.switch')).toContainText('2024 年')
  await page.keyboard.press('ArrowRight')
  await expect(view.locator('.explain')).toContainText('消费价格上涨，产出价格下降 · 分化')
  await view.getByRole('button',{name:'核对原始记录'}).click()
  await expect(page.getByRole('button',{name:'重新核对'})).toBeVisible()
  await expect(view).not.toBeVisible()
})

function comparison(){
  const data=sample(), cpi=data.series[0]
  data.series.push({...cpi,indicator:'GDP_DEFLATOR_INFLATION',title:'GDP 平减指数涨幅',
    points:[2022,2023,2024,2025].map(year=>({...cpi.points[4],year,period:String(year),value:-.92,state_code:'0',since:2022,years_in_state:year-2021}))},
    {...cpi,indicator:'GDP_REAL_GROWTH',title:'实际 GDP 增速',points:[{...cpi.points[3],value:5}]})
  return data
}

test('专题判断依据定位同年证据',async({page})=>{
  const data=comparison()
  data.topics=[{id:'growth_price_mix',title:'量价组合',basis:'算术贡献',limits:'不解释因果',next:'核对汇率',
    points:[{year:2024,label:'实际产出增长，产出价格下降',years_in_state:2,contribution:-.966,nominal:4.034,
      observed_nominal:4,residual:-.034,nominal_inputs:[],
      evidence:[{indicator:'GDP_REAL_GROWTH',role:'实际增速',value:5,source:'WDI',batch:'B1'}]}]}]
  await start(page,data)
  await open(page)
  const view=panel(page)
  await view.getByText('判断依据',{exact:true}).click()
  await expect(view).toContainText('-0.97 个百分点')
  await expect(view).toContainText('残差 -0.03 个百分点')
  await view.getByRole('button',{name:/实际增速.*5%/}).click()
  await expect(view.getByRole('heading',{name:/实际 GDP 增速/})).toBeVisible()
})

test('色带按年份对齐，缺值不借年，切换保留锁年',async({page})=>{
  await start(page,comparison())
  await open(page)
  const view=panel(page)
  await view.getByRole('button',{name:/实际 GDP 增速 2025 当年缺值/}).click()
  await expect(view.getByRole('heading',{name:/实际 GDP 增速/})).toBeVisible()
  await expect(view.locator('.reading')).toContainText('当年缺值')
  await view.getByRole('button',{name:/GDP 平减指数涨幅 2022/}).click()
  await expect(view.locator('.reading')).toContainText('-0.92%')
  await view.getByRole('button',{name:'CPI 通胀率',exact:true}).click()
  await expect(view.locator('.reading')).toContainText('当年缺值')
})

test('缩放保留持续时间和研究年，窗口只裁显示',async({page})=>{
  const data=sample(),row=data.series[0]
  row.points=Array.from({length:13},(_,i)=>({...row.points[3],year:2012+i,period:String(2012+i),since:2012,years_in_state:i+1}))
  await start(page,data)
  await open(page)
  const view=panel(page)
  await view.getByText('近 10 年').click()
  await expect(view).toContainText('连续 13 年')
  await expect(view.getByRole('button',{name:/CPI 通胀率 2012/})).toHaveCount(0)
  await view.getByText('全部 25 年').click()
  await view.getByRole('button',{name:/CPI 通胀率 2012/}).click()
  await expect(view).toContainText('连续 1 年')
  await view.getByText('近 10 年').click()
  await expect(view.locator('.switch')).toContainText('2015 年')
  await page.keyboard.press('Escape')
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
})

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
  await expect(page.locator('header')).toContainText('v1.2')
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
