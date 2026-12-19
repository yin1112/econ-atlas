import { expect, test } from './offline'

const regions = [{code:'WLD',name:'世界'}, {code:'EAS',name:'东亚',parent:'WLD'},
  {code:'CHN',name:'中国',parent:'EAS'}, {code:'USA',name:'美国',parent:'EAS'},
  {code:'JPN',name:'日本',parent:'EAS'}]
const sample: Record<string, [string, number, number | null]> = {
  'GDP_CURRENT_USD':['GDP',100,120], 'POPULATION':['人口',100,100],
  'GDP_PC_CURRENT_USD':['人均',10,12], 'GDP_PC_PPP':['PPP',15,16],
  'GDP_PC_CONSTANT_USD':['实际人均',100,110], 'GDP_CONSTANT_LCU':['实际产出',100,121],
  'GDP_REAL_GROWTH':['实际增长',5,4], 'CPI_INFLATION':['消费价格',3,null],
  'GDP_DEFLATOR_INFLATION':['生产价格',2,0], 'UNEMPLOYMENT':['失业率',5,4],
  'PARTICIPATION':['劳动参与率',70,66], 'EMPLOYMENT_RATIO':['就业人口比率',66.5,63.36],
  'LENDING_RATE':['贷款利率',5,4], 'REAL_RATE':['实际利率',1,-1],
  'BROAD_MONEY_GROWTH':['广义货币增长率',3,6], 'BROAD_MONEY_GDP':['广义货币占 GDP 比重',150,160],
  'PRIVATE_CREDIT_GDP':['私人部门国内信贷占 GDP 比重',170,165],
  'BANK_PRIVATE_CREDIT_GDP':['银行对私人部门信贷占 GDP 比重',130,124],
}
test.beforeEach(async ({page}) => {
  await page.route('**/api/v2/cycle*/**',r=>r.fulfill({json:{snapshot_id:'S1',clock:{phase:'暂无法判断'},indices:{},dimensions:{},gaps:[]}}))
  await page.route('**/api/v2/profile/**',r=>r.fulfill({json:{snapshot_id:'S1',groups:[],covered:0,total:0}}))
  await page.route('**/api/v2/analysis/**',r=>{
    const [economy,y] = r.request().url().split('/').slice(-4)
    return r.fulfill({json:{snapshot_id:'S1',synced_at:'2026-01-01',world:50,five:y==='2025'?3.89:null,
      delta:y==='2025'?{UNEMPLOYMENT:-1,PARTICIPATION:-4,EMPLOYMENT_RATIO:-3.14,
        LENDING_RATE:economy==='USA'?null:-1,REAL_RATE:-2,BROAD_MONEY_GROWTH:3,PRIVATE_CREDIT_GDP:-5}:{}}})
  })
  const indicators = Object.entries(sample).map(([indicator,[title]]) => ({
    indicator,title,unit:'%',source:`https://data.worldbank.org/indicator/${indicator}`,
  }))
  await page.route('**/api/v2/regions', r => r.fulfill({json:{snapshot_id:'S1',regions,indicators,synced_at:'2026-01-01'}}))
  await page.route('**/api/v2/group/finance/**', r => r.fulfill({json:{snapshot_id:'S1',status:'not_synced'}}))
  await page.route('**/api/v2/series/**', r => {
    const [id,code] = new URL(r.request().url()).pathname.split('/').slice(-2)
    const [,prev,now] = sample[id]
    const points = [2020,2021,2022,2023,2024,2025].map(year=>({year,
      value:code==='WLD'?240:id==='LENDING_RATE' && year===2024 && code==='USA'?null:year===2025?now:prev}))
    return r.fulfill({json:{snapshot_id:'S1',...indicators.find(i=>i.indicator===id),region:regions.find(p=>p.code===code),
      points,synced_at:'2026-01-01'}})
  })
})
async function annual(page:import('@playwright/test').Page){
  await page.goto('/')
  await page.getByText('年度指标与国际比较').click()
  await page.getByText('时间设置').click()
}

test('画像证据可独立重试，移动端保留地区年份',async ({page})=>{
  await page.setViewportSize({width:375,height:812})
  await page.route('**/api/v2/profile/**',r=>r.abort(),{times:1})
  await page.goto('/')
  await page.getByRole('button',{name:'重试画像'}).click({timeout:3000})
  await expect(page.getByText('核心覆盖 0 / 0')).toBeVisible()
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
  await expect(page.getByLabel('研究对象')).toHaveValue('CHN')
})

test('窄屏核对财政变化与来源，刷新失败保留已验证读数', async ({page})=>{
  await page.setViewportSize({width:375,height:812})
  const item={id:'GOV_DEBT',title:'一般政府总债务/GDP',period:'2024',unit:'%',value:48,
    before:50,change:-2,changeUnit:'个百分点',history:[],inputs:[{indicator:'GOV_DEBT',
      source:'FISCAL',economy:'CHN',period:'2024',value:48,batch:'v1'}]}
  await page.route('**/api/v2/profile/**',r=>r.fulfill({json:{snapshot_id:'S1',covered:1,total:24,
    failed_feeds:['FISCAL'],groups:[{title:'政府财政',items:[item],extra:[]}]}}))
  await page.goto('/')
  await page.getByText('维度详情',{exact:true}).click()
  const board=page.locator('.board')
  await expect(board).toContainText('FISCAL 刷新失败')
  await board.getByText('政府财政',{exact:false}).first().click()
  await board.getByRole('button',{name:/一般政府总债务/}).click()
  await expect(page.getByRole('dialog')).toContainText('-2.00 个百分点')
  await expect(page.getByRole('dialog').getByRole('link')).toHaveAttribute('href',/CHN\/2024\?batch=v1/)
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(375)
})

test('切换经济体后丢弃旧响应，住房与银行缺口分开显示',async ({page})=>{
  let resume!:()=>void
  const pending=new Promise<void>(resolve=>{resume=resolve})
  await page.route('**/api/v2/profile/**',async r=>{
    const old=r.request().url().includes('/CHN/')
    if(old) await pending
    const missing={id:'NPL',title:'银行不良贷款率',period:'2024',status:'missing',value:null}
    const price={id:'HOUSE_INDEX',title:'实际住宅价格同比',period:'2024-Q4',value:-5,unit:'%'}
    await r.fulfill({json:{snapshot_id:'S1',covered:old?24:23,total:24,groups:[{title:'金融稳定与资产',items:[missing,price],extra:[]}]}})
  })
  const start=page.waitForRequest('**/api/v2/profile/CHN/**')
  await page.goto('/')
  await page.getByText('维度详情',{exact:true}).click()
  await start
  await page.getByLabel('研究对象').selectOption('USA')
  const board=page.locator('.board')
  await expect(board).toContainText('核心覆盖 23 / 24')
  resume()
  await board.locator('summary').filter({hasText:'证据缺口'}).click()
  await expect(board).toContainText('银行不良贷款率 · 当期缺值')
  await expect(board).toContainText('2024-Q4 -5.00 %')
  await expect(board).toContainText('核心覆盖 23 / 24')
})

test('画像标明实际补位来源和时期，计算使用服务结果',async ({page})=>{
  await page.route('**/api/v2/series/LENDING_RATE/CHN*',r=>r.fulfill({json:{snapshot_id:'S1',
    indicator:'LENDING_RATE',title:'贷款利率',unit:'%',region:regions[2],synced_at:'2026-01-01',
    points:[{year:2024,value:0,source:'SECOND',fallback:true,batch:'abc'}],
  }}))
  await page.route('**/api/v2/analysis/**',r=>r.fulfill({json:{snapshot_id:'S1',synced_at:'2026-01-01',world:17.75}}))
  await annual(page)
  await expect(page.getByText('占世界 GDP 比重').locator('..')).toContainText('17.75%')
  await expect(page.getByRole('button',{name:'贷款利率'}).locator('..')).toContainText('SECOND 补位')
})

test('画像金融区保留 WDI 缺口，BIS 只展示选年内最后有效期', async ({page})=>{
  await page.route('**/api/v2/series/LENDING_RATE/CHN*',r=>r.fulfill({json:{snapshot_id:'S1',
    indicator:'LENDING_RATE',title:'贷款利率',unit:'%',region:regions[2],synced_at:'2026-01-01',
    points:[{year:2024,value:4.35},{year:2025,value:null}],
  }}))
  await page.route('**/api/v2/group/finance/CHN*',r=>r.fulfill({json:{snapshot_id:'S1',status:'available',synced_at:'2026-01-02',
    annual:[{indicator:'CN_M2',title:'广义货币 M2 余额',unit:'万亿元',points:[
      {period:'2025',value:340.29,source:'PBOC',url:'https://example.org'}]}],series:[
    {title:'央行政策利率',frequency:'M',area:'CN',flow:'WS_CBPOL',
      points:[{period:'2025-08',value:2},{period:'2025-11',value:0},{period:'2026-01',value:3}]},
    {title:'私人非金融部门信贷',frequency:'Q',area:'CN',flow:'WS_TC',points:[{period:'2025-Q4',value:175}]},
  ]}}))
  await annual(page)
  await page.getByLabel('研究年份').selectOption('2025')
  const group = page.locator('section').filter({hasText:'货币与金融'})
  await expect(group).toContainText('340.29 万亿元')
  await expect(group.getByRole('button',{name:'贷款利率'})).toHaveCount(0)
  await group.locator('summary').filter({hasText:'缺失'}).click()
  const loan = group.getByRole('button',{name:'贷款利率'}).locator('..')
  await expect(loan).toContainText('截至 2024 年')
  const bis = group.getByRole('region',{name:'BIS 金融数据'})
  await expect(bis).toContainText('2025-11')
  await expect(bis).toContainText('0.00%')
  await expect(bis).toContainText('2025-Q4')
  await expect(bis).toContainText('175.00%')
  await page.getByLabel('研究年份').selectOption('2024')
  await expect(group).not.toContainText('340.29 万亿元')
  await expect(bis).not.toContainText('2025-11')
  await expect(bis).toContainText('年内暂无观测')
  await page.getByLabel('年份策略').selectOption('latest')
  await expect(bis).toContainText('2026-01')
})

test('BIS 保留原频率、空月和零值，覆盖页沿用研究对象', async ({page})=>{
  await page.route('**/api/v2/coverage/**',r=>r.fulfill({json:{snapshot_id:'S1',synced_at:'2026-01-01',series:[]}}))
  await page.route('**/api/v2/group/finance/CHN*',r=>r.fulfill({json:{snapshot_id:'S1',status:'available',synced_at:'2026-01-02',series:[
    {title:'政策利率',frequency:'M',area:'CN',flow:'WS_CBPOL',count:2,first:'2024-01',last:'2024-03',
      points:[{period:'2024-01',value:-0.5},{period:'2024-03',value:0}]},
    {title:'私人非金融部门信贷',frequency:'Q',area:'CN',flow:'WS_TC',count:1,first:'2024-Q1',last:'2024-Q1',
      points:[{period:'2024-Q1',value:165.1}]},
  ]}}))
  await page.goto('/')
  await page.getByRole('button',{name:'货币、利率与信贷'}).click()
  const bis = page.getByRole('region',{name:'BIS 金融数据'})
  await expect(bis.locator('svg')).toHaveCount(2)
  await expect(bis.getByRole('row').filter({hasText:'2024-02'})).toContainText('—')
  await expect(bis.getByRole('row').filter({hasText:'2024-03'})).toContainText('0.00%')
  await expect(bis.getByRole('row').filter({hasText:'2024-Q1'})).toContainText('165.10%')
  await page.getByLabel('研究年份').selectOption('2025')
  await expect(bis.getByText('2024-03',{exact:true})).toHaveCount(0)
  await page.getByRole('button',{name:'数据覆盖'}).click()
  const coverage=page.getByRole('dialog')
  await expect(coverage).toContainText('WS_CBPOL')
  await expect(coverage).toContainText('0 / 12')
})

test('金融共同年独立，专题按指定年比较相邻百分点，缺失不借值', async ({page}) => {
  await annual(page)
  await page.getByLabel('年份策略').selectOption('common')
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
  await expect(page.getByText('金融共同年：2025 年')).toBeVisible()
  await page.getByRole('button',{name:'货币、利率与信贷'}).click()
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
  await page.getByLabel('研究年份').selectOption('2025')
  await expect(page.getByText(/贷款利率下降.*广义货币增速上升.*私人部门信贷占比下降/)).toBeVisible()
  await expect(page.locator('tbody tr').filter({hasText:'REAL_RATE'})).toContainText('-2.00')
  await expect(page.locator('main svg')).toHaveCount(5)
  await page.getByLabel('研究对象').selectOption('USA')
  await expect(page.getByText(/缺少相邻年份/)).toBeVisible()
  await page.setViewportSize({width:375,height:800})
  await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth)).toBe(375)
})

test('数据覆盖区分已缺年、未覆盖和不适用，失败后可重试', async ({page}) => {
  let fail = true
  await page.route('**/api/v2/coverage/**', r => {
    if (fail) return r.fulfill({status:503})
    const [code,y] = new URL(r.request().url()).pathname.split('/').slice(-2)
    const series = ['missing','uncovered','not_applicable','available'].map((status,i)=>({
      status,indicator:'EX'+i,title:'指标'+i,first:i===0?2000:null,last:i===0?2021:null,count:i===0?22:0,
      dataset:'WDI',frequency:'A',source_code:'EX'+i,
    }))
    return r.fulfill({json:{snapshot_id:'S1',region:regions.find(p=>p.code===code),year:Number(y),synced_at:'2026-01-01',series}})
  })
  await page.goto('/')
  await page.getByRole('button',{name:'数据覆盖'}).click()
  await expect(page.getByRole('alert')).toBeVisible()
  fail=false
  await page.getByRole('button',{name:'重试'}).click()
  for (const text of ['年度缺失','来源未覆盖','不适用','有效观测','2021']) {
    await expect(page.locator('tbody')).toContainText(text)
  }
})

test('画像区分缺年与零，逐项最新标年，共同年不影响研究年', async ({page}) => {
  await annual(page)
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
  await expect(page.getByLabel('研究年份')).toHaveValue('2025')
  await page.getByText('切换研究年到 2024 年').click()
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
  await expect(page.getByText('近五年实际产出复合年均增长率').locator('..')).toContainText('—')
})

test('画像到就业和历史保留对象与年份，变化按百分点', async ({page}) => {
  await page.goto('/')
  await page.getByLabel('研究对象').selectOption('USA')
  await page.getByLabel('研究年份').selectOption('2025')
  await page.getByRole('button',{name:'经济增长与就业'}).click()
  await expect(page.getByLabel('研究对象')).toHaveValue('USA')
  await expect(page.getByRole('row').filter({hasText:'就业人口比率'})).toContainText('-3.14')
  await expect(page.getByText(/失业率下降.*就业人口比率下降/)).toBeVisible()
  await page.setViewportSize({width:375,height:800})
  await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth)).toBe(375)
  await page.getByRole('button',{name:'国家研究'}).click()
  await page.getByText('年度指标与国际比较').click()
  await page.getByRole('button',{name:'就业人口比率'}).click()
  await expect(page.getByLabel('概览指标')).toHaveValue('EMPLOYMENT_RATIO')
  await expect(page.locator('tr.common')).toContainText('2025')
})

test('目录与序列版本不同拒绝展示，恢复后重试', async ({page}) => {
  const url = '**/api/v2/series/UNEMPLOYMENT/CHN*'
  await page.route(url,r=>r.fulfill({json:{snapshot_id:'S2',synced_at:'2025-01-01'}}))
  await page.goto('/')
  await expect(page.getByRole('alert')).toBeVisible()
  await page.unroute(url)
  await page.getByRole('button',{name:'重新核对'}).click()
  await page.getByText('年度指标与国际比较').click()
  await expect(page.getByRole('button',{name:'就业人口比率'})).toBeVisible()
})

test('首次比较后直接打开专题沿用首个比较对象', async ({page}) => {
  await page.goto('/')
  await page.getByText('数据探索').click()
  await page.getByRole('button',{name:'经济体比较'}).click()
  await page.getByRole('button',{name:'专题研究'}).click()
  await page.getByRole('button',{name:'经济增长与就业'}).click()
  await expect(page.getByLabel('研究对象')).toHaveValue('CHN')
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
})

test('比较保留选择和区间，只有显式应用才改变研究年', async ({page}) => {
  await page.goto('/')
  await page.getByText('数据探索').click()
  await page.getByRole('button',{name:'经济体比较'}).click()
  await page.getByRole('checkbox',{name:/美国/}).check()
  await page.getByRole('button',{name:'移除中国'}).click()
  await page.getByLabel('起始年份').selectOption('2021')
  await page.getByLabel('结束年份').selectOption('2023')
  await page.getByRole('button',{name:'国家研究',exact:true}).click()
  await expect(page.getByLabel('研究对象')).toHaveValue('CHN')
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
  await page.getByText('数据探索').click()
  await page.getByText('经济体比较').click()
  await page.getByText('应用到国家研究').click()
  await expect(page.getByLabel('研究对象')).toHaveValue('USA')
  await expect(page.getByLabel('研究年份')).toHaveValue('2023')
  await page.getByText(/趋势设置/).click()
  await expect(page.getByLabel('趋势基期')).toHaveValue('2021')
  await page.getByText('数据探索').click()
  await page.getByRole('button',{name:'经济体比较'}).click()
  await expect(page.getByLabel('起始年份')).toHaveValue('2021')
  await expect(page.getByRole('checkbox',{name:/美国/})).toBeChecked()
})

test('金融零值不改研究年，覆盖查询锁定快照',async({page})=>{
  await page.route('**/api/v2/series/LENDING_RATE/CHN*',r=>r.fulfill({json:{snapshot_id:'S1',
    region:regions[2],indicator:'LENDING_RATE',title:'贷款利率',unit:'%',points:[{year:2022,value:0}]}}))
  await page.route('**/api/v2/coverage/**',r=>r.fulfill({json:{snapshot_id:'S2',series:[]}}))
  await annual(page)
  await page.getByLabel('年份策略').selectOption('common')
  await expect(page.getByText('金融共同年：2022 年')).toBeVisible()
  await expect(page.getByRole('button',{name:'贷款利率'}).locator('..')).toContainText('0.00')
  await expect(page.getByLabel('研究年份')).toHaveValue('2024')
  await page.getByRole('button',{name:'数据覆盖'}).click()
  await expect(page.getByText('快照已变化，请重新核对')).toBeVisible()
})

test('核心无共同年份时不能用研究年冒充共同年',async({page})=>{
  await page.route('**/series/UNEMPLOYMENT/CHN*',r=>r.fulfill({json:{snapshot_id:'S1',
    region:regions[2],indicator:'UNEMPLOYMENT',title:'失业率',unit:'%',points:[]}}))
  await annual(page)
  await page.getByLabel('年份策略').selectOption('common')
  await expect(page.getByRole('button',{name:'劳动参与率'}).locator('..').locator('strong')).toHaveText('—')
  await expect(page.getByText('金融共同年：2025 年')).toBeVisible()
})
