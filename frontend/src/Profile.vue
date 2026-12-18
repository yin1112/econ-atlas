<script setup lang="ts">
import { computed, ref, toRefs, watch } from 'vue'
import { useAnalysis } from './analysis'
import { fetchSeries, formatValue, type Catalog, type Series, type Study } from './metrics'
import MetricCard from './MetricCard.vue'
import SourceNotes from './SourceNotes.vue'
import FinancePanel from './FinancePanel.vue'
import Trend from './Trend.vue'
import ProfileBoard from './ProfileBoard.vue'
import CyclePanel from './CyclePanel.vue'

const props = defineProps<{ catalog: Catalog; study: Study; mode:'profile'|'labour'|'finance' }>()
const emit = defineEmits<{ open: [mode:'research'|'labour'|'finance'|'overview', indicator?:string] }>()
// App keys this view by mode: each topic has a fixed set of inputs.
const profile = props.mode === 'profile'
const finance = props.mode === 'finance'
const { region, year, base, reference } = toRefs(props.study)
const economies = props.catalog.regions.filter(r => r.parent && r.parent !== 'WLD')
const references = props.catalog.regions.filter(r => !r.parent || r.parent === 'WLD')
const place = computed(() => economies.find(r => r.code === region.value))
const benchmark = computed(() => props.catalog.regions.find(r => r.code === reference.value)?.name)
const gdp = 'GDP_CURRENT_USD', ppp = 'GDP_PC_PPP'
const real = 'GDP_CONSTANT_LCU', perHead = 'GDP_PC_CONSTANT_USD', growth = 'GDP_REAL_GROWTH'
const rates = ['UNEMPLOYMENT','PARTICIPATION','EMPLOYMENT_RATIO']
const lending = 'LENDING_RATE', money = 'BROAD_MONEY_GROWTH', credit = 'PRIVATE_CREDIT_GDP'
const financialGroups = [
  { title:'资金价格', ids:[lending,'REAL_RATE'] },
  { title:'广义货币增长', ids:[money] },
  { title:'货币与产出之比', ids:['BROAD_MONEY_GDP'] },
  { title:'信贷与产出之比', ids:[credit,'BANK_PRIVATE_CREDIT_GDP'] },
]
const financialIds = financialGroups.flatMap(g=>g.ids)
const hasFinance = financialIds.every(id => props.catalog.indicators.some(i => i.indicator === id))
const groups = finance ? [...financialGroups, {title:'实体经济对照',ids:[growth,'CPI_INFLATION']}] : [
  { title:'经济规模', ids:[gdp,'POPULATION','GDP_PC_CURRENT_USD',ppp] },
  { title:'经济增长', ids:[growth] },
  { title:'物价与通胀', ids:['CPI_INFLATION','GDP_DEFLATOR_INFLATION'] },
  { title:'就业与劳动力', ids:rates },
].filter((_,i) => profile || i === 1 || i === 3)
const core = groups.flatMap(g => g.ids)
const inputs = profile ? [...core,real,perHead,...(hasFinance ? financialIds : [])] : core
const supported = inputs.every(id => props.catalog.indicators.some(i => i.indicator === id))
const policy = computed({
  get:()=>profile ? props.study.policy ?? 'fixed' : 'fixed',
  set:(v:string)=>{ props.study.policy=v },
})
const retry = ref(0)
const { stats, calculationFailed } = useAnalysis(props.study,props.catalog,retry,supported)
const failed = ref(false)
const rows = ref<Series[]>()
const local = computed(() => new Map(rows.value?.filter(s => s.region.code === region.value).map(s => [s.indicator,s])))
const years = computed(() => [...new Set(rows.value?.flatMap(s => s.points.map(p => p.year)))].sort((a,b)=>b-a))
function at(id:string, y = year.value, code = region.value) {
  return rows.value?.find(s => s.indicator === id && s.region.code === code)?.points.find(p => p.year === y)?.value ?? null
}
const common = computed(() => years.value.find(y => core.every(id => at(id,y) != null)))
const financeYear = computed(() => years.value.find(y => financialIds.every(id => at(id,y) != null)))
const lastFinanceYears = computed(() => new Map(financialIds.map(id =>
  [id, years.value.find(y => at(id,y) != null)])))
function financeCardYear(id:string) {
  return policy.value === 'common' ? financeYear.value : shownYear(id)
}
const validFinance = computed(()=>financialIds.filter(id=>{
  const y = financeCardYear(id)
  return y!=null && at(id,y)!=null
}))
const missingFinance = computed(()=>financialIds.filter(id=>!validFinance.value.includes(id)))
function shownYear(id:string) {
  return policy.value === 'latest' ? years.value.find(y => at(id,y) != null) : year.value
}
const missingCommon = computed(() => policy.value === 'common' && common.value == null)
watch([policy,common], () => {
  if (policy.value === 'common' && common.value != null) year.value = common.value
})
const bases = computed(() => years.value.filter(y => y < year.value))
watch([year,years], () => {
  if (years.value.length && !bases.value.includes(base.value)) base.value = bases.value.at(-1) ?? year.value
})
watch([region,reference,retry], async (_,__,cleanup) => {
  if (!supported || !place.value) return
  const ctrl = new AbortController()
  cleanup(() => ctrl.abort())
  failed.value = false
  rows.value = undefined
  const pairs: [string,string][] = inputs.map(id => [id,region.value])
  if (profile) pairs.push([gdp,'WLD'],[ppp,reference.value])
  try {
    const result = await fetchSeries(pairs,AbortSignal.any([ctrl.signal,AbortSignal.timeout(15000)]),props.catalog.synced_at)
    if (ctrl.signal.aborted) return
    rows.value = result
    if (years.value.length && !years.value.includes(year.value)) year.value = years.value[0]
  } catch {
    if (!ctrl.signal.aborted) failed.value = true
  }
}, {immediate:true})

function pct(value:number|null) {
  return value == null ? '—' : `${formatValue(value,'%')}%`
}
function delta(id:string) {
  return stats.value.delta?.[id] ?? null
}
const direction = (n:number) => n > 0 ? '上升' : n < 0 ? '下降' : '持平'
const financeReading = computed(() => {
  const rate = delta(lending), supply = delta(money), share = delta(credit)
  if (rate == null || supply == null || share == null) return '缺少相邻年份的贷款利率、货币增速或信贷占比，无法联合判断。'
  return `贷款利率${direction(rate)}，广义货币增速${direction(supply)}，私人部门信贷占比${direction(share)}。`
})
const reading = computed(() => {
  const changes = rates.map(delta)
  if (at(growth) == null || changes.some(v => v == null)) return '增长或就业证据不足，无法联合判断。'
  return `实际产出${direction(at(growth)!) }，` + rates.map((id,i) =>
    local.value.get(id)!.title + direction(changes[i]!)).join('、') + '。'
})
const colors = ['#007565','#3861ad','#ba5315']
function lines(ids:string[]) {
  return ids.map((id,i) => ({
    name:local.value.get(id)!.title, color:colors[i],
    points:years.value.filter(y => y >= base.value && y <= year.value).reverse().map(y => ({year:y,value:at(id,y)})),
  }))
}
const mixed = computed(() => new Set(rows.value?.map(s=>s.upstream_date)).size > 1)
</script>

<template>
  <section v-if="!supported || !place">当前快照缺少{{ finance ? '金融' : '画像或就业' }}指标，请备份并重新同步后刷新页面。</section>
  <div v-else class="research">
    <section class="picker controls">
      <label>研究对象 <select v-model="region">
        <option v-for="r in economies" :key="r.code" :value="r.code">{{ r.name }} · {{ r.code }}</option>
      </select></label>
      <label v-if="profile">年份策略 <select v-model="policy">
        <option value="fixed">指定年份</option><option value="common">最新共同年份</option><option value="latest">各指标最新值</option>
      </select></label>
      <template v-if="years.length">
        <label>研究年份 <select v-model="year" :disabled="policy === 'common'">
          <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
        </select></label>
        <label>趋势基期 <select v-model="base" :disabled="!bases.length">
          <option v-for="y in bases.length ? bases : [year]" :key="y" :value="y">{{ y }}</option>
        </select></label>
      </template>
      <label v-if="profile">参照对象 <select v-model="reference">
        <option v-for="r in references" :key="r.code" :value="r.code">{{ r.name }}</option>
        <option v-for="r in economies" :key="r.code" :value="r.code">{{ r.name }}</option>
      </select></label>
    </section>
    <ProfileBoard v-if="profile" :study="study" :policy="policy" :stamp="catalog.synced_at" />
    <CyclePanel v-if="profile" :study="study" :policy="policy" :places="economies" :snapshot="catalog.snapshot_id" />
    <FinancePanel v-if="finance" :region="region" :year="year" :base="base" />
    <section v-if="failed || calculationFailed" role="alert">读取失败或快照已变化，请重试或刷新页面。<button @click="retry++">重试</button></section>
    <section v-else-if="!rows" role="status">正在读取年度数据…</section>
    <section v-else-if="!years.length">尚无数据，请运行 <code>python -m backend.sync</code> 后重启。</section>
    <section v-else-if="missingCommon">核心公布指标没有共同年份，请切换年份策略。</section>
    <template v-else>
      <SourceNotes :rows="rows" />
      <aside v-if="policy === 'latest'">公布值各自标年，不能视作同期数据。计算、趋势和专题仍以研究年份 {{ year }} 年为准。</aside>
      <aside v-if="policy === 'common'">共同年按下方 {{ core.length }} 项核心公布值确定，不含派生值及参照对象。</aside>
      <aside v-if="mixed">各序列的上游更新日期不同，请核对来源。</aside>
      <section v-if="finance">
        <small>{{ place.name }} · {{ year }} 年 / 对比 {{ year-1 }} 年</small>
        <h2>利率变化是否伴随信贷扩张？</h2>
        <b>{{ financeReading }}</b>
        <p>贷款利率不同于政策利率。实际利率采用按 GDP 平减指数调整的公布值。货币增长与信贷扩张不等价。</p>
        <p>信贷占比下降可能来自名义 GDP 增长更快，不能据此断定余额下降。银行信贷与全部金融机构信贷口径重叠，不能相加。同期变化不能证明因果。</p>
        <p>金融共同年：{{ financeYear ? `${financeYear} 年` : '无' }} · 仅检查六项金融值，不包含增长和 CPI。</p>
        <button v-if="financeYear && financeYear !== year" @click="year = financeYear">查看 {{ financeYear }} 年</button>
      </section>
      <section v-if="mode === 'labour'">
        <small>{{ place.name }} · {{ year }} 年</small>
        <h2>经济增长是否改善就业？</h2>
        <b>{{ reading }}</b>
        <p>失业率的分母是劳动力，劳动参与率和就业人口比率的分母是 15 岁及以上人口。参与率下降时，失业率降低也可能伴随就业覆盖面收窄。</p>
        <p>同口径下，就业人口比率 ≈ 劳动参与率 × (1 − 失业率)，各率用小数代入。比率不能直接说明就业人数、工时或收入变化，同期变动不能证明因果。</p>
      </section>
      <section v-for="group in groups" :key="group.title" class="plot">
        <h2>{{ group.title }} <small>{{ place.name }} · {{ policy === 'latest' ? '各项最新' : year }}</small></h2>
        <p v-if="group.ids === rates">ILO 模型估计 · 与各国调查口径可能不同</p>
        <div class="facts">
          <MetricCard v-for="id in group.ids" :key="id" :series="local.get(id)!" :year="shownYear(id)"
            :value="at(id,shownYear(id))" @history="emit('open','overview',id)" />
          <template v-if="profile && group.ids[0] === growth">
            <div><p>近五年实际产出复合年均增长率</p><strong>{{ pct(stats.five ?? null) }}</strong>
              <small>计算值 · {{ year-5 }}—{{ year }} 年</small></div>
            <div><p>实际人均产出同比</p><strong>{{ pct(stats.yoy?.[perHead] ?? null) }}</strong>
              <small>计算值 · {{ year }} 年</small></div>
          </template>
        </div>
        <template v-if="group.ids[0] !== gdp">
          <div class="controls legend">
            <span v-for="(id,i) in group.ids" :key="id" :style="{color:colors[i]}">● {{ local.get(id)!.title }}</span>
            <span>{{ base }}—{{ year }} 年 · %</span>
          </div>
          <p v-if="group.ids.every(id => local.get(id)?.status === 'uncovered')">来源未覆盖该组指标。</p>
          <Trend v-else :title="group.title" :lines="lines(group.ids)" unit="%" />
        </template>
      </section>
      <section v-if="profile && hasFinance">
        <h2>货币与金融 <small>{{ place.name }}</small></h2>
        <FinancePanel :region="region" :year="year" summary :latest="policy === 'latest'" />
        <div class="meta"><b>年度指标 · WDI 优先</b><small>金融共同年：{{ financeYear ? `${financeYear} 年` : '无' }}</small></div>
        <p v-if="policy === 'common'">六项金融指标单独选年。下方证据和专题仍使用核心研究年 {{ year }} 年。</p>
        <p v-if="policy === 'common' && financeYear == null">没有六项都有值的年份，请切换至指定年份或各指标最新值查看部分数据。</p>
        <div v-if="validFinance.length" class="facts">
          <MetricCard v-for="id in validFinance" :key="id" :series="local.get(id)!" :year="financeCardYear(id)"
            :value="at(id,financeCardYear(id))" @history="emit('open','overview',id)" />
        </div>
        <details v-if="missingFinance.length && !(policy==='common' && financeYear==null)" :key="region+year+policy">
          <summary>WDI 年度缺失（{{ missingFinance.length }} 项）· 查看原因和历史</summary>
          <p>国别货币、市场利率及 BIS 信贷与这些年度指标口径不同，不能直接代填。</p>
          <div v-for="id in missingFinance" :key="id">
            <button @click="emit('open','overview',id)">{{ local.get(id)?.title }} ↗</button>
            {{ lastFinanceYears.get(id) ? `所选年缺值，数据截至 ${lastFinanceYears.get(id)} 年` : '来源未覆盖' }}
          </div>
        </details>
        <button v-if="policy==='fixed' && missingFinance.length && financeYear && financeYear!==year" @click="year=financeYear">切换研究年到 {{ financeYear }} 年</button>
        <button @click="emit('open','finance')">货币、利率与信贷</button>
      </section>
      <section v-if="profile">
        <h2>国际比较 <small>{{ year }} 年 · 计算值</small></h2>
        <div class="facts">
          <div><p>占世界 GDP 比重</p><strong>{{ pct(stats.world ?? null) }}</strong><small>同年现价美元</small></div>
          <div><p>相对{{ benchmark }}人均 GDP 水平</p><strong>{{ pct(stats.relative ?? null) }}</strong><small>同年 PPP · 参照对象 = 100%</small></div>
        </div>
        <p>比重与相对水平为本经济体数值除以对应汇总值。实际产出用不变价本币 GDP，五年复合增长率为两端比值的五次方根减一；实际人均同比为不变价人均 GDP 与上年之比减一。</p>
        <h2>相关专题研究 <small>{{ place.name }} · {{ year }} 年</small></h2>
        <div class="controls">
          <button @click="emit('open','labour')">经济增长与就业</button>
          <button @click="emit('open','research')">经济增长、价格与汇率</button>
        </div>
      </section>
      <section>
        <h2>年度证据与来源 <small>统一观测 · WDI 优先</small></h2>
        <p>研究年 {{ year }} 年。「—」表示缺失或无法计算。百分比指标的变化为当年减上年，按原始值计算。点击指标名查看来源。</p>
        <div class="scroll" tabindex="0">
          <table aria-label="年度证据"><thead><tr><th>指标与口径</th><th v-if="profile">{{ year-5 }}</th>
            <th>{{ year-1 }}</th><th>{{ year }}</th><th>变化（百分点）</th><th>上游更新</th></tr></thead>
            <tbody><tr v-for="s in rows" :key="s.region.code+s.indicator">
              <td><a :href="s.source" target="_blank" rel="noopener">{{ s.region.name }} · {{ s.title }}</a>
                <p>{{ s.indicator }} · {{ s.unit }}</p><details><summary>统计口径</summary>{{ s.note }}</details></td>
              <td v-if="profile">{{ at(s.indicator,year-5,s.region.code) ?? '—' }}</td>
              <td>{{ at(s.indicator,year-1,s.region.code) ?? '—' }}</td>
              <td>{{ at(s.indicator,year,s.region.code) ?? '—' }}</td>
              <td>{{ s.unit === '%' ? formatValue(delta(s.indicator),'%') : '不适用' }}</td>
              <td>{{ s.upstream_date ?? '未知' }}</td>
            </tr></tbody>
          </table>
        </div>
      </section>
      <footer v-if="rows[0].synced_at">最近同步：{{ new Date(rows[0].synced_at).toLocaleString('zh-CN') }}</footer>
    </template>
  </div>
</template>
