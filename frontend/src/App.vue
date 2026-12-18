<script setup lang="ts">
import { computed, ref } from 'vue'
import Trend from './Trend.vue'
import { display, formatValue, type Point, type Unit } from './metrics'

type Region = { code: string; name: string; note?: string; parent?: string }
type Metric = { indicator: string; title: string; note: string; source: string; unit: Unit }
type Catalog = { regions: Region[]; indicators: Metric[]; legacy: boolean }
type Series = Metric & { region: Region; synced_at: string | null; points: Point[] }
const catalog = ref<Catalog>()
const selected = ref('WLD')
const series = ref<Series[]>()
const failed = ref(false)
const years = computed(() => Array.from(new Set(
  series.value?.flatMap(s => s.points.map(p => p.year))
)).sort((a, b) => a - b))
const columns = computed(() => (series.value ?? []).map(s => {
  const values = new Map(s.points.map(p => [p.year, p.value]))
  const points = years.value.map(year => ({ year, value: values.get(year) ?? null }))
  return { ...s, points, values, latest: points.findLast(p => p.value !== null) }
}))
let active: AbortController | undefined

async function load(code: string) {
  active?.abort()
  const request = active = new AbortController()
  const signal = AbortSignal.any([request.signal, AbortSignal.timeout(15000)])
  async function get(path: string) {
    const response = await fetch('/api/' + path, { signal })
    if (!response.ok) throw new Error(response.statusText)
    return response.json()
  }
  selected.value = code
  failed.value = false
  series.value = undefined
  try {
    const info: Catalog = catalog.value ?? await get('regions')
    catalog.value = info
    const data: Series[] = await Promise.all(info.indicators.map(i => get(`series/${i.indicator}/${code}`)))
    if (data.some(s => s.synced_at !== data[0].synced_at)) throw new Error('数据快照不一致')
    if (active === request) series.value = data
  } catch {
    if (active === request) failed.value = true
  }
}
load('WLD')
</script>

<template>
  <header>
    <div class="wrap bar">
      <svg viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
        <circle cx="20" cy="20" r="17"/><ellipse cx="20" cy="20" rx="8" ry="17"/>
        <path d="M3 20H37M6 10Q20 16 34 10M6 30Q20 24 34 30"/>
      </svg>
      <strong>Econ Atlas</strong><span>经济图谱</span>
      <small>世界发展指标 · WDI</small>
    </div>
  </header>
  <main class="wrap">
    <div class="intro">
      <div><small>年度指标 &nbsp; / &nbsp; GDP</small><h1>经济规模与增长</h1></div>
      <nav aria-label="地区层级">
        <template v-for="r in catalog?.regions" :key="r.code">
          <span v-if="r.parent" aria-hidden="true">›</span>
          <button :aria-pressed="selected === r.code" @click="load(r.code)">{{ r.name }}</button>
        </template>
      </nav>
    </div>
    <section v-if="failed" role="alert">无法访问数据服务。<button @click="load(selected)">重试</button></section>
    <section v-else-if="!series" role="status">正在加载年度数据…</section>
    <section v-else-if="!years.length">尚无数据。请停止后端，在项目根目录运行 <code>python -m backend.sync</code> 后重启。</section>
    <template v-else-if="catalog">
      <aside v-if="catalog.legacy">当前为旧版快照，仅可查询现价 GDP。请停止后端，备份后运行 <code>python -m backend.sync</code> 并重启、刷新页面。</aside>
      <p v-if="series[0].region.note">{{ series[0].region.note }}</p>
      <div class="panels">
        <section v-for="s in columns" :key="s.indicator" class="plot">
          <div class="meta">
            <h2>{{ s.title }} <small>{{ s.region.name }}</small></h2>
            <span v-if="s.latest">数据截至 {{ s.latest.year }} 年</span>
          </div>
          <div class="value" :style="{color: display[s.unit].color}">
            {{ formatValue(s.latest?.value ?? null, s.unit) }} <span>{{ display[s.unit].label }}</span>
          </div>
          <Trend :points="s.points" :unit="s.unit" :title="s.title" />
          <p>{{ s.note }}</p>
          <a :href="s.source" target="_blank" rel="noopener">世界银行 · {{ s.indicator }} ↗</a>
        </section>
      </div>
      <section class="years">
        <h2>年度数据对照 <small>{{ series[0].region.name }}</small></h2>
        <p>各指标截止年可能不同，请按同一行比较。缺失值以「—」表示，图中不连线。</p>
        <div class="scroll" tabindex="0">
          <table aria-label="GDP 年度数据">
            <thead><tr><th>年份</th>
              <th v-for="s in columns" :key="s.indicator">{{ s.unit === 'USD' ? '现价 GDP' : s.title }}（{{ display[s.unit].label }}）</th>
            </tr></thead>
            <tbody><tr v-for="year in years.slice().reverse()" :key="year">
              <td>{{ year }}</td>
              <td v-for="s in columns" :key="s.indicator">{{ formatValue(s.values.get(year) ?? null, s.unit) }}{{ s.unit === '%' && s.values.get(year) != null ? '%' : '' }}</td>
            </tr></tbody>
          </table>
        </div>
      </section>
      <footer v-if="series[0].synced_at">
        <span>最近同步：{{ new Date(series[0].synced_at).toLocaleString('zh-CN') }}</span>
      </footer>
    </template>
  </main>
</template>
