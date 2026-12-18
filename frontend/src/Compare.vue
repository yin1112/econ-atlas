<script setup lang="ts">
import { computed, ref, watch, toRef } from 'vue'
import type { Study } from './metrics'
import Trend from './Trend.vue'
import SourceNotes from './SourceNotes.vue'
import { display, fetchSeries, formatValue, matches, type Catalog, type Series } from './metrics'

const props = defineProps<{ catalog: Catalog; initial: string; study: Study }>()
const economies = props.catalog.regions.filter(r => r.parent && r.parent !== 'WLD')
const first = economies.find(r => r.code === props.initial)
  ?? economies.find(r => r.parent === props.initial) ?? economies[0]
const selected = toRef(props.study, 'peers')
if (first && selected.value[0] !== first.code) {
  selected.value = [first.code, ...selected.value.filter(code => code !== first.code)].slice(0,5)
}
watch(selected, codes => { props.study.region = codes[0] ?? '' }, {deep:true, immediate:true})
const query = ref('')
const options = computed(() => economies.filter(r => matches(r, query.value)))
const metricId = ref(props.study.metric ?? props.catalog.indicators.find(i => i.indicator === 'GDP_PC_PPP')?.indicator
  ?? props.catalog.indicators[0].indicator)
const metric = computed(() => props.catalog.indicators.find(i => i.indicator === metricId.value)!)
const unit = computed(() => display[metric.value.unit].label)
const colors = ['#007565', '#3861ad', '#ba5315', '#824ca5', '#ad3257']
const results = ref<Series[]>([])
const failed = ref(false)
const retry = ref(0)
watch(metricId, id => { props.study.metric = id })
const start = toRef(props.study, 'start')
const end = toRef(props.study, 'end')
function shareRange() {
  if (start.value == null || end.value == null) return
  props.study.base = start.value
  props.study.year = end.value
  props.study.region = selected.value[0]
}

watch([metricId, () => selected.value.join(','), retry], async (_, __, cleanup) => {
  const controller = new AbortController()
  cleanup(() => controller.abort())
  results.value = []
  failed.value = false
  try {
    const data = await fetchSeries(selected.value.map(code => [metricId.value, code]),
      AbortSignal.any([controller.signal, AbortSignal.timeout(15000)]), props.catalog.synced_at)
    if (!controller.signal.aborted) results.value = data
  } catch {
    if (!controller.signal.aborted) failed.value = true
  }
}, { immediate: true })

const years = computed(() => {
  const available = results.value.flatMap(s => s.points.map(p => p.year))
  if (!available.length) return []
  const min = Math.min(...available)
  return Array.from({ length: Math.max(...available) - min + 1 }, (_, i) => min + i)
})
watch(years, all => {
  if (!all.length) return
  if (!all.includes(start.value!)) start.value = all[0]
  if (!all.includes(end.value!)) end.value = all.at(-1)
})
const range = computed(() => years.value.filter(y => y >= start.value! && y <= end.value!))
const lines = computed(() => results.value.map((s, i) => {
  const values = new Map(s.points.map(p => [p.year, p.value]))
  return { name: s.region.name, color: colors[i], values,
    points: range.value.map(year => ({ year, value: values.get(year) ?? null })) }
}))
const common = computed(() => range.value.findLast(year => lines.value.every(l => l.values.get(year) != null)))
</script>

<template>
  <section class="picker">
    <div class="controls">
      <label>比较指标
        <select v-model="metricId">
          <option v-for="i in catalog.indicators.filter(i => !i.economy_only)" :key="i.indicator" :value="i.indicator">{{ i.title }}</option>
        </select>
      </label>
      <input v-model="query" type="search" placeholder="搜索经济体或代码" aria-label="搜索经济体或代码">
      <span>已选 {{ selected.length }} / 5</span>
    </div>
    <p>本币金额、汇率与价格指数水平请在地区概览查看。跨经济体比较价格变化时请选择通胀率。</p>
    <div class="choices">
      <label v-for="r in options" :key="r.code">
        <input type="checkbox" v-model="selected" :value="r.code"
          :disabled="selected.includes(r.code) ? selected.length === 1 : selected.length >= 5">
        {{ r.name }} <small>{{ r.code }}</small>
      </label>
      <p v-if="!options.length">没有匹配的经济体</p>
    </div>
    <div class="controls chips">
      <button v-for="(code,i) in selected" :key="code" :disabled="selected.length === 1"
        :aria-label="`移除${economies.find(r => r.code === code)?.name}`" @click="selected.splice(i,1)">
        <span :style="{color:colors[i]}">●</span> {{ economies.find(r => r.code === code)?.name }} ×
      </button>
      <small>至少保留一个经济体</small>
    </div>
  </section>
  <section v-if="failed" role="alert">无法读取同一快照的数据。<button @click="retry++">重试</button></section>
  <section v-else-if="!results.length" role="status">正在加载比较数据…</section>
  <section v-else-if="!years.length">尚无数据。请停止后端，在项目根目录运行 <code>python -m backend.sync</code> 后重启。</section>
  <template v-else>
    <SourceNotes :rows="results" />
    <section class="comparison">
      <div class="meta">
        <h2>{{ metric.title }} <small>{{ unit }}</small></h2>
        <div class="controls">
          <label>起始年份 <select v-model="start" @change="shareRange">
            <option v-for="y in years" :key="y" :value="y" :disabled="end != null && y > end">{{ y }}</option>
          </select></label>
          <label>结束年份 <select v-model="end" @change="shareRange">
            <option v-for="y in years" :key="y" :value="y" :disabled="start != null && y < start">{{ y }}</option>
          </select></label>
        </div>
      </div>
      <p>{{ metric.note }}</p>
      <p v-for="s in results.filter(s => s.status === 'uncovered')" :key="s.region.code">{{ s.region.name }}：来源未覆盖</p>
      <div class="controls legend">
        <span v-if="common">最近共同年份：{{ common }} 年</span>
        <span v-else>所选范围内没有共同有值的年份</span>
        <strong v-for="line in lines" :key="line.name" :style="{ color: line.color }">
          ● {{ line.name }} {{ common ? formatValue(line.values.get(common)!, metric.unit) : '' }}
        </strong>
      </div>
      <Trend :lines="lines" :title="metric.title" :unit="metric.unit" />
      <a :href="metric.source" target="_blank" rel="noopener">世界银行 · {{ metric.indicator }} ↗</a>
    </section>
    <section class="years">
      <h2>年度数据对照 <small>{{ unit }}</small></h2>
      <p>请比较同一行的数值。「—」表示该年缺失，折线不跨缺口连接。</p>
      <div class="scroll" tabindex="0">
        <table aria-label="经济体年度对照">
          <thead><tr><th>年份</th><th v-for="line in lines" :key="line.name">{{ line.name }}</th></tr></thead>
          <tbody><tr v-for="year in range.slice().reverse()" :key="year" :class="{ common: year === common }">
            <td>{{ year }}</td>
            <td v-for="line in lines" :key="line.name">{{ formatValue(line.values.get(year) ?? null, metric.unit) }}</td>
          </tr></tbody>
        </table>
      </div>
    </section>
    <footer v-if="results[0].synced_at">最近同步：{{ new Date(results[0].synced_at).toLocaleString('zh-CN') }}</footer>
  </template>
</template>
