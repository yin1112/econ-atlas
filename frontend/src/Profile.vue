<script setup lang="ts">
import { computed, ref, toRefs, watch } from 'vue'
import { annualized, change, ratio100 } from './calculations'
import { fetchSeries, formatValue, type Catalog, type Series, type Study } from './metrics'
import MetricCard from './MetricCard.vue'
import Trend from './Trend.vue'

const props = defineProps<{ catalog: Catalog; study: Study; labour: boolean }>()
const emit = defineEmits<{ open: [mode:'research'|'labour'|'overview', indicator?:string] }>()
const { region, year, base, reference } = toRefs(props.study)
const economies = props.catalog.regions.filter(r => r.parent && r.parent !== 'WLD')
const references = props.catalog.regions.filter(r => !r.parent || r.parent === 'WLD')
const place = computed(() => economies.find(r => r.code === region.value))
const benchmark = computed(() => references.find(r => r.code === reference.value)?.name)
const gdp = 'NY.GDP.MKTP.CD', ppp = 'NY.GDP.PCAP.PP.KD'
const real = 'NY.GDP.MKTP.KN', perHead = 'NY.GDP.PCAP.KD', growth = 'NY.GDP.MKTP.KD.ZG'
const rates = ['SL.UEM.TOTL.ZS','SL.TLF.CACT.ZS','SL.EMP.TOTL.SP.ZS']
const groups = [
  { title:'经济规模', ids:[gdp,'SP.POP.TOTL','NY.GDP.PCAP.CD',ppp] },
  { title:'经济增长', ids:[growth] },
  { title:'物价与通胀', ids:['FP.CPI.TOTL.ZG','NY.GDP.DEFL.KD.ZG'] },
  { title:'就业与劳动力', ids:rates },
].filter((_,i) => !props.labour || i === 1 || i === 3)
const core = groups.flatMap(g => g.ids)
const inputs = props.labour ? core : [...core,real,perHead]
const supported = inputs.every(id => props.catalog.indicators.some(i => i.indicator === id))
const policy = ref('fixed')
const retry = ref(0)
const failed = ref(false)
const rows = ref<Series[]>()
const local = computed(() => new Map(rows.value?.filter(s => s.region.code === region.value).map(s => [s.indicator,s])))
const years = computed(() => [...new Set(rows.value?.flatMap(s => s.points.map(p => p.year)))].sort((a,b)=>b-a))
function at(id:string, y = year.value, code = region.value) {
  return rows.value?.find(s => s.indicator === id && s.region.code === code)?.points.find(p => p.year === y)?.value ?? null
}
const common = computed(() => years.value.find(y => core.every(id => at(id,y) != null)))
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
  if (!props.labour) pairs.push([gdp,'WLD'],[ppp,reference.value])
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
  const current = at(id), previous = at(id,year.value-1)
  return current == null || previous == null ? null : current - previous
}
const reading = computed(() => {
  const changes = rates.map(delta)
  if (at(growth) == null || changes.some(v => v == null)) return '增长或就业证据不足，无法联合判断。'
  const direction = (n:number) => n > 0 ? '上升' : n < 0 ? '下降' : '持平'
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
  <section v-if="!supported || !place">当前快照缺少画像或就业指标，请备份并重新同步后刷新页面。</section>
  <div v-else class="research">
    <section class="picker controls">
      <label>研究对象 <select v-model="region">
        <option v-for="r in economies" :key="r.code" :value="r.code">{{ r.name }} · {{ r.code }}</option>
      </select></label>
      <label v-if="!labour">年份策略 <select v-model="policy">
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
      <label v-if="!labour">参照对象 <select v-model="reference">
        <option v-for="r in references" :key="r.code" :value="r.code">{{ r.name }}</option>
      </select></label>
    </section>
    <section v-if="failed" role="alert">读取失败或快照已变化，请重试或刷新页面。<button @click="retry++">重试</button></section>
    <section v-else-if="!rows" role="status">正在读取年度数据…</section>
    <section v-else-if="!years.length">尚无数据，请运行 <code>python -m backend.sync</code> 后重启。</section>
    <section v-else-if="missingCommon">核心公布指标没有共同年份，请切换年份策略。</section>
    <template v-else>
      <aside v-if="policy === 'latest'">公布值各自标年，不能视作同期数据。计算、趋势和专题仍以研究年份 {{ year }} 年为准。</aside>
      <aside v-if="policy === 'common'">共同年按下方 {{ core.length }} 项核心公布值确定，不含派生值及参照对象。</aside>
      <aside v-if="mixed">各序列的上游更新日期不同，请核对来源。</aside>
      <section v-if="labour">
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
          <template v-if="!labour && group.ids[0] === growth">
            <div><p>近五年实际产出复合年均增长率</p><strong>{{ pct(annualized(at(real),at(real,year-5),5)) }}</strong>
              <small>计算值 · {{ year-5 }}—{{ year }} 年</small></div>
            <div><p>实际人均产出同比</p><strong>{{ pct(change(at(perHead),at(perHead,year-1))) }}</strong>
              <small>计算值 · {{ year }} 年</small></div>
          </template>
        </div>
        <template v-if="group.ids[0] !== gdp">
          <div class="controls legend">
            <span v-for="(id,i) in group.ids" :key="id" :style="{color:colors[i]}">● {{ local.get(id)!.title }}</span>
            <span>{{ base }}—{{ year }} 年 · %</span>
          </div>
          <Trend :title="group.title" :lines="lines(group.ids)" unit="%" />
        </template>
      </section>
      <section v-if="!labour">
        <h2>国际比较 <small>{{ year }} 年 · 计算值</small></h2>
        <div class="facts">
          <div><p>占世界 GDP 比重</p><strong>{{ pct(ratio100(at(gdp),at(gdp,year,'WLD'))) }}</strong><small>同年现价美元</small></div>
          <div><p>相对{{ benchmark }}人均 GDP 水平</p><strong>{{ pct(ratio100(at(ppp),at(ppp,year,reference))) }}</strong><small>同年 PPP · 参照对象 = 100%</small></div>
        </div>
        <p>比重与相对水平为本经济体数值除以对应汇总值。实际产出用不变价本币 GDP，五年复合增长率为两端比值的五次方根减一；实际人均同比为不变价人均 GDP 与上年之比减一。</p>
        <h2>相关专题研究 <small>{{ place.name }} · {{ year }} 年</small></h2>
        <div class="controls">
          <button @click="emit('open','labour')">经济增长与就业</button>
          <button @click="emit('open','research')">经济增长、价格与汇率</button>
        </div>
      </section>
      <section>
        <h2>年度证据与来源 <small>世界银行 WDI · 原始单位</small></h2>
        <p>「—」表示缺失或无法计算。百分比指标的变化为当年减上年，按原始值计算。点击指标名查看来源。</p>
        <div class="scroll" tabindex="0">
          <table aria-label="年度证据"><thead><tr><th>指标与口径</th><th v-if="!labour">{{ year-5 }}</th>
            <th>{{ year-1 }}</th><th>{{ year }}</th><th>变化（百分点）</th><th>上游更新</th></tr></thead>
            <tbody><tr v-for="s in rows" :key="s.region.code+s.indicator">
              <td><a :href="s.source" target="_blank" rel="noopener">{{ s.region.name }} · {{ s.title }}</a>
                <p>{{ s.indicator }} · {{ s.unit }}</p><details><summary>统计口径</summary>{{ s.note }}</details></td>
              <td v-if="!labour">{{ at(s.indicator,year-5,s.region.code) ?? '—' }}</td>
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
