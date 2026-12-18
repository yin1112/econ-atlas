<script setup lang="ts">
import { computed, ref } from 'vue'
import Trend from './Trend.vue'

type Region = { code: string; name: string; note?: string; parent?: string }
type Catalog = { regions: Region[]; indicator: string; title: string; note: string; source: string }
type Series = { region: Region; synced_at: string; points: {year: number; value: number | null}[] }
const catalog = ref<Catalog>()
const selected = ref('WLD')
const series = ref<Series>()
const failed = ref(false)
const reverse = computed(() => series.value?.points.slice().reverse() ?? [])
const latest = computed(() => reverse.value.find(p => p.value !== null))
const trillions = (amount: number | null) => amount === null ? '—' : (amount / 1e12).toFixed(3)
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
    const data = await get(`series/${info.indicator}/${code}`)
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
      <div><small>经济规模 &nbsp; / &nbsp; GDP</small><h1>{{ catalog?.title ?? '国内生产总值' }}</h1></div>
      <nav aria-label="地区层级">
        <template v-for="r in catalog?.regions" :key="r.code">
          <span v-if="r.parent" aria-hidden="true">›</span>
          <button :aria-pressed="selected === r.code" @click="load(r.code)">{{ r.name }}</button>
        </template>
      </nav>
    </div>
    <section v-if="failed" role="alert">无法访问数据服务。<button @click="load(selected)">重试</button></section>
    <section v-else-if="!series" role="status">正在加载年度数据…</section>
    <section v-else-if="!latest">尚无数据。请停止后端，在项目根目录运行 <code>python -m backend.sync</code> 后重启。</section>
    <template v-else-if="catalog">
      <div class="panels">
        <section class="plot">
          <div class="meta">
            <h2>{{ series.region.name }} <small>{{ series.region.code }}</small></h2>
            <span>数据截至 {{ latest.year }} 年</span>
          </div>
          <p v-if="series.region.note">{{ series.region.note }}</p>
          <div class="value">{{ trillions(latest.value) }} <span>万亿美元</span></div>
          <Trend :points="series.points" />
        </section>
        <section class="years">
          <h2>年度数据</h2>
          <div class="scroll" tabindex="0">
            <table aria-label="GDP 年度数据">
              <thead><tr><th>年份</th><th>万亿美元</th></tr></thead>
              <tbody><tr v-for="p in reverse" :key="p.year">
                <td>{{ p.year }}</td><td>{{ trillions(p.value) }}</td>
              </tr></tbody>
            </table>
          </div>
        </section>
      </div>
      <aside><b>指标解读</b> {{ catalog.note }} 缺失值以「—」表示，图中不连线。</aside>
      <footer>
        <a :href="catalog.source" target="_blank" rel="noopener">世界银行 · {{ catalog.indicator }} ↗</a>
        <span>最近同步：{{ new Date(series.synced_at).toLocaleString('zh-CN') }}</span>
      </footer>
    </template>
  </main>
</template>
