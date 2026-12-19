<script setup lang="ts">
import { computed, ref, watch, toRefs } from 'vue'
import type { Study } from './metrics'
import { useAnalysis } from './analysis'
import { fetchSeries, formatValue, type Catalog, type Series } from './metrics'
import StudyControls from './StudyControls.vue'
import type { EvidenceTarget } from './study'
const emit=defineEmits<{evidence:[target:EvidenceTarget]}>()
import Trend from './Trend.vue'
import SourceNotes from './SourceNotes.vue'

const props = defineProps<{ catalog: Catalog; study: Study }>()
const economies = props.catalog.regions.filter(r => r.parent && r.parent !== 'WLD')
const { region, year, base } = toRefs(props.study)
const place = computed(() => economies.find(r => r.code === region.value))
const ids = {
  usd: 'GDP_CURRENT_USD', real: 'GDP_REAL_GROWTH',
  nominal: 'GDP_CURRENT_LCU', constant: 'GDP_CONSTANT_LCU',
  deflator: 'GDP_DEFLATOR', prices: 'GDP_DEFLATOR_INFLATION',
  cpi: 'CPI', inflation: 'CPI_INFLATION', fx: 'FX_LCU_USD',
}
const supported = Object.values(ids).every(id => props.catalog.indicators.some(i => i.indicator === id))
const retry = ref(0)
const { stats, calculationFailed } = useAnalysis(props.study,props.catalog,retry,supported)
const failed = ref(false)
const data = ref<Series[]>()
const years = computed(() => [...new Set(data.value?.flatMap(s=>s.points.map(p=>p.year)))].sort((a,b)=>a-b))
const gdp = computed(()=>data.value?.find(s=>s.indicator===ids.usd && s.region.code===region.value)?.points.find(p=>p.year===year.value))
const priorYears = computed(() => years.value.filter(y => y < year.value))
watch(year, () => {
  if (years.value.length && !priorYears.value.includes(base.value)) base.value = priorYears.value.at(-1) ?? year.value
})
watch([region, retry], async (_, __, cleanup) => {
  if (!supported || !region.value) return
  const controller = new AbortController()
  cleanup(() => controller.abort())
  failed.value = false
  data.value = undefined
  try {
    const pairs: [string, string][] = Object.values(ids).map(id => [id, region.value])
    pairs.push([ids.usd, 'WLD'])
    const rows = await fetchSeries(pairs, AbortSignal.any([controller.signal, AbortSignal.timeout(15000)]), props.catalog.snapshot_id)
    if (controller.signal.aborted) return
    data.value = rows
    if (!priorYears.value.includes(base.value)) base.value = priorYears.value[0] ?? year.value
  } catch {
    if (!controller.signal.aborted) failed.value = true
  }
}, { immediate: true })

const values = computed(() => new Map((data.value ?? []).map(s => [
  s.region.code === 'WLD' ? 'world' : s.indicator, new Map(s.points.map(p => [p.year, p.value])),
])))
function at(id: string, y = year.value) {
  return values.value.get(id)?.get(y) ?? null
}
function yoy(id: string) {
  return stats.value.yoy?.[id] ?? null
}
const usd = computed(() => yoy(ids.usd))
const fx = computed(() => yoy(ids.fx))
const model = computed(() => stats.value.model ?? null)
const residual = computed(() => stats.value.residual ?? null)
const cards = computed(() => [
  { label: '美元 GDP 同比', value: usd.value, kind: '计算值' },
  { label: '实际 GDP 增速', value: at(ids.real), kind: '公布值' },
  { label: 'GDP 平减指数通胀率', value: at(ids.prices), kind: '公布值' },
  { label: '本币/美元变动', value: fx.value, kind: '计算值' },
])
const period = computed(() => {
  return [
    { label: '实际产出累计增长', value: stats.value.change ?? null },
    { label: '实际产出年均复合增长', value: stats.value.cagr ?? null },
    { label: `${year.value} 年美元 GDP 占世界比重`, value: stats.value.world ?? null },
  ]
})
function percent(value: number | null, suffix = '%') {
  if (value == null) return '—'
  return (Math.abs(value) < 1e-10 ? 0 : value).toFixed(2) + suffix
}
const reading = computed(() => {
  const real = at(ids.real)
  if (usd.value == null || real == null) return '缺少相邻年份的美元 GDP 或当年实际增速，无法判断两者方向是否一致。'
  const direction = (v: number) => v > 0 ? '增长' : v < 0 ? '下降' : '持平'
  return `美元计价规模${direction(usd.value)}，实际产出${direction(real)}。`
})
const inflationReading = computed(() => {
  const current = at(ids.inflation)
  const delta = stats.value.delta?.[ids.inflation]
  if (current == null || delta == null) return '缺少当年或上年通胀率，无法判断通胀加速或放缓。'
  const comparison = delta === 0 ? '通胀率持平' :
    `通胀率${delta > 0 ? '上升' : '下降'} ${percent(Math.abs(delta), ' 个百分点')}`
  return `与上年相比，${comparison}；居民消费价格水平${current > 0 ? '上涨' : current < 0 ? '下降' : '持平'}。`
})
const converted = computed(() => stats.value.converted ?? null)
function line(id: string, name: string, color: string, rebase = false) {
  return { name, color, points: years.value.filter(y => y >= base.value && y <= year.value).map(y => ({
    year: y, value: rebase ? stats.value.rebased?.[id]?.[y] ?? null : at(id, y),
  })) }
}
const charts = computed(() => [
  { title: '本币 GDP · 名义与实际', unit: '基期=100' as const, lines: [
    line(ids.nominal, '现价', '#007565', true), line(ids.constant, '不变价', '#3861ad', true)] },
  { title: '生产价格与消费价格 · 年度变化', unit: '%' as const, lines: [
    line(ids.prices, 'GDP 平减指数', '#007565'), line(ids.inflation, 'CPI', '#ba5315')] },
  { title: '官方年平均汇率', unit: '本币/美元' as const, lines: [
    line(ids.fx, '每美元兑换本币', '#3861ad')] },
])
const versions = computed(() => new Set(data.value?.map(s => s.upstream_date ?? '未知')))
</script>

<template>
  <section v-if="!supported">当前快照缺少专题指标。请备份后重新同步并刷新页面。</section>
  <div v-else class="research">
    <StudyControls :catalog="catalog" :study="study" :years="years" @select-economy="region=$event" @select-year="year=$event"/>
    <section v-if="failed || calculationFailed" role="alert">无法读取同一快照的研究数据。<button @click="retry++">重试</button></section>
    <section v-else-if="!data" role="status">正在核对年度序列…</section>
    <section v-else-if="!years.length">尚无数据，请先运行 <code>python -m backend.sync</code>。</section>
    <template v-else>
      <SourceNotes :rows="data" />
      <section>
        <small>{{ place?.name }} · {{ year }} 年 / 对比 {{ year - 1 }} 年</small>
        <h2>美元 GDP 和实际产出变化方向一致吗？</h2>
        <slot name="evaluation"/>
        <div class="controls">
          现价 GDP <strong>{{ gdp?.value==null?'当年缺值':`${formatValue(gdp.value,'USD')} 万亿美元` }}</strong>
          <button v-if="gdp?.batch && gdp.value!=null" @click="emit('evidence',{indicator:ids.usd,economy:region,period:String(year),batch:gdp.batch,snapshotId:catalog.snapshot_id})">核对 GDP 原始记录</button>
          <small v-else>无当年来源记录</small>
        </div>
        <div class="facts">
          <div v-for="card in cards" :key="card.label">
            <p>{{ card.label }}</p><strong>{{ percent(card.value) }}</strong><small>{{ card.kind }}</small>
          </div>
        </div>
        <b>{{ reading }}</b>
        <p>汇率按每美元可兑换的本币数量报价，上升表示本币相对美元贬值。汇率变动率不是本币贬值幅度。</p>
      </section>
      <section>
        <h2>美元 GDP 变化分解 <small>计算值</small></h2>
        <p>重构 = (1 + 实际增速) × (1 + GDP 平减指数通胀率) ÷ (1 + 汇率变动率) − 1。百分数先转成小数。</p>
        <div class="facts">
          <div><p>本币现价 GDP 同比</p><strong>{{ percent(yoy(ids.nominal)) }}</strong></div>
          <div><p>重构变化率</p><strong>{{ percent(model) }}</strong></div>
          <div><p>残差</p><strong>{{ percent(residual, ' 个百分点') }}</strong></div>
        </div>
        <p v-if="residual == null" role="status">分解所需数据不足，无法完整核对。请查看下方原始值，缺失年份不补零。</p>
        <aside v-if="converted != null">
          两年都按上年汇率折算，美元规模变化为 {{ percent(yoy(ids.nominal)) }}；
          改用各年平均汇率折算为 {{ percent(converted) }}。这是固定本币金额的换算对照，并非官方美元 GDP 的替代值。
        </aside>
        <p>残差 = 美元 GDP 同比 − 重构变化率。折算方法、修订和舍入都可能产生差异。这是核算关系，不能证明因果。</p>
        <p v-if="versions.size > 1">各序列上游版本不完全一致，请核对来源后解读。</p>
      </section>
      <section>
        <h2>{{ base }}—{{ year }} 年的产出与价格 <small>计算值</small></h2>
        <div class="facts">
          <div v-for="stat in period" :key="stat.label"><p>{{ stat.label }}</p><strong>{{ percent(stat.value) }}</strong></div>
        </div>
        <p v-if="year === base">没有更早的趋势基期，无法计算跨年增长。</p>
        <p v-else>累计增长 = 不变价本币 GDP 期末值 / 基期值 − 1；年均复合增长 = 该比值的 1/{{ year-base }} 次方 − 1。占比按同年现价美元金额计算。</p>
      </section>
      <div class="panels">
        <section v-for="chart in charts" :key="chart.title" class="plot">
          <h2>{{ chart.title }} <small>{{ chart.unit }}</small></h2>
          <div class="controls legend">
            <span v-for="l in chart.lines" :key="l.name" :style="{color:l.color}">● {{ l.name }}</span>
          </div>
          <Trend :title="chart.title" :lines="chart.lines" :unit="chart.unit" />
          <p v-if="chart.lines.some(l => l.points.every(p => p.value == null))">部分序列缺少有效基期或区间数据。</p>
          <p v-if="chart.unit === '基期=100'">指数 = 当年值 / {{ base }} 年值 × 100。两条线分别换基，不能直接比较金额。</p>
          <p v-if="chart.unit === '%'">当年 CPI 通胀率：{{ percent(at(ids.inflation)) }}。{{ inflationReading }}CPI 衡量居民消费价格，不能代替国内产出价格。</p>
        </section>
      </div>
      <section class="years">
        <h2>原始证据 <small>世界银行 WDI · 公布值</small></h2>
        <p>点击指标查看来源。表中按原始单位列示，「—」表示缺失。上游更新日期不同于本地同步时间。</p>
        <div class="scroll" tabindex="0">
          <table aria-label="专题原始证据">
            <thead><tr><th>指标 / 单位</th><th>{{ base }} 基期</th><th>{{ year-1 }} 上年</th><th>{{ year }} 当年</th><th>上游更新</th></tr></thead>
            <tbody><tr v-for="s in data" :key="s.region.code+s.indicator">
              <td><a :href="s.source" target="_blank" rel="noopener">{{ s.region.name }} · {{ s.title }}</a><p>{{ s.indicator }} · {{ s.unit }}</p></td>
              <td v-for="(y,i) in [base,year-1,year]" :key="i">{{ at(s.region.code === 'WLD' ? 'world' : s.indicator, y) ?? '—' }}</td>
              <td>{{ s.upstream_date ?? '未知' }}</td>
            </tr></tbody>
          </table>
        </div>
      </section>
      <footer v-if="data[0].synced_at">最近同步：{{ new Date(data[0].synced_at).toLocaleString('zh-CN') }}</footer>
    </template>
  </div>
</template>
