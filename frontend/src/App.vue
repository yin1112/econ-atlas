<script setup lang="ts">
import { computed, nextTick, reactive, ref } from 'vue'
import Profile from './Profile.vue'
import SourceNotes from './SourceNotes.vue'
import Coverage from './Coverage.vue'
import CyclePanel from './CyclePanel.vue'
import { initialStudy, requiresEconomy, type EvidenceTarget } from './study'
import { readSnapshot, snapshotChanged } from './snapshot'
import Trend from './Trend.vue'
import Compare from './Compare.vue'
import Research from './Research.vue'
import IndicatorStates from './IndicatorStates.vue'
import { display, formatValue, fetchSeries, matches, type Catalog, type Series } from './metrics'

const catalog = ref<Catalog>()
const titles = { overview:'地区概览', profile:'国家研究', compare:'经济体比较', research:'经济增长、价格与汇率',
  labour:'经济增长与就业', finance:'货币、利率与信贷' }
type Mode = keyof typeof titles
const mode = ref<Mode>('profile')
const study = reactive(initialStudy())
const pending = ref<Mode>()
const countries = computed(()=>catalog.value?.regions.filter(r=>r.parent && r.parent!=='WLD') ?? [])
const exploring = computed(()=>mode.value==='overview'||mode.value==='compare')
const coverage = ref<HTMLDialogElement>()
const showCoverage = ref(false)
const cycleDialog=ref<HTMLDialogElement>()
const showCycle=ref(false)
const dialog = ref<HTMLDialogElement>()
const evidence = ref<{raw_value:number; source:string; batch:string}>()
const target = ref<EvidenceTarget>()
const unavailable = ref(false)
let detailRequest:AbortController|undefined
async function openEvidence(item:EvidenceTarget) {
  target.value=item
  unavailable.value=false
  evidence.value=undefined
  dialog.value?.showModal()
  const request=detailRequest=new AbortController()
  const {indicator,economy,period,batch,snapshotId}=item
  try {
    evidence.value=await readSnapshot(`/api/v2/lineage/${indicator}/${economy}/${period}?batch=${encodeURIComponent(batch)}`,
      snapshotId,AbortSignal.any([request.signal,AbortSignal.timeout(15000)]))
  } catch {
    if(!request.signal.aborted) unavailable.value=true
  }
}
function returnToStudy(){
  detailRequest?.abort()
  target.value=undefined
}
const lastTopic = ref<'research' | 'labour' | 'finance'>('research')
const origin = ref<{code:string;year:number;scroll:number}>()
function studyGrowth(year:number) {
  open('research')
  origin.value={code:selected.value,year,scroll:window.scrollY}
  study.year=year
  window.scrollTo(0,0)
}
async function returnToOverview(){
  const saved=origin.value
  if(!saved) return
  origin.value=undefined
  study.region=saved.code
  study.year=saved.year
  mode.value='overview'
  await nextTick()
  document.getElementById(`growth-${saved.year}`)?.focus({preventScroll:true})
  window.scrollTo(0,saved.scroll)
}
function open(next: Mode, indicator?: string) {
  if(!catalog.value) return
  if(next!=='overview' && requiresEconomy(study.region,catalog.value.regions)){
    pending.value=next
    return
  }
  pending.value=undefined
  origin.value=undefined
  mode.value = next
  if (next === 'research' || next === 'labour' || next === 'finance') lastTopic.value = next
  if (next === 'overview') {
    if (indicator) topic.value = indicator
    load(study.region || selected.value)
  } else {
    active?.abort()
  }
}
const query = ref('')
const topic = ref('')
const groups = computed(() => {
  const regions = catalog.value?.regions ?? []
  return regions.filter(r => r.parent === 'WLD').map(parent => ({
    parent, children: regions.filter(r => r.parent === parent.code && (matches(parent, query.value) || matches(r, query.value)))
  })).filter(group => group.children.length || matches(group.parent, query.value))
})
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
    const response = await fetch('/api/v2/' + path, { signal })
    if (!response.ok) throw new Error(response.statusText)
    return response.json()
  }
  selected.value = code
  failed.value = false
  series.value = undefined
  try {
    const info: Catalog = catalog.value ?? await get('regions')
    if (active !== request) return
    if (!info.snapshot_id) { snapshotChanged.value=true; return }
    catalog.value = info
    if(mode.value!=='overview'){
      if(requiresEconomy(study.region,info.regions)) study.region=''
      return
    }
    study.region = requiresEconomy(code,info.regions) ? '' : code
    const metrics = topic.value ? info.indicators.filter(i => i.indicator === topic.value)
      : info.indicators.filter(i => ['GDP_CURRENT_USD', 'GDP_REAL_GROWTH'].includes(i.indicator))
    const data = await fetchSeries(metrics.map(i => [i.indicator, code]), signal, info.snapshot_id)
    if (active === request) series.value = data
  } catch {
    if (active === request) failed.value = true
  }
}
function refresh(){
  returnToStudy()
  origin.value=undefined
  showCycle.value=false
  showCoverage.value=false
  catalog.value=undefined
  snapshotChanged.value=false
  load(selected.value)
}
refresh()
</script>

<template>
  <header>
    <div class="wrap bar">
      <svg viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
        <circle cx="20" cy="20" r="17"/><ellipse cx="20" cy="20" rx="8" ry="17"/>
        <path d="M3 20H37M6 10Q20 16 34 10M6 30Q20 24 34 30"/>
      </svg>
      <strong>Econ Atlas</strong><span>经济图谱</span>
      <small>v1.0</small>
      <button v-if="catalog && !snapshotChanged" @click="showCoverage=true;coverage?.showModal()">数据覆盖</button>
    </div>
  </header>
  <main class="wrap">
    <section v-if="snapshotChanged" role="alert">
      <p>快照已变化，请重新核对</p><button @click="refresh">重新核对</button>
    </section>
    <template v-else>
    <div class="intro">
      <div><small>{{ ['profile','finance'].includes(mode) ? '国别与国际来源 · 年度、季度与月度' : '世界发展指标 / 年度数据' }}</small><h1>{{ titles[mode] }}</h1></div>
      <nav v-if="catalog" aria-label="研究模式">
        <button :aria-pressed="mode === 'profile'" @click="open('profile')">国家研究</button>
        <button :aria-pressed="exploring" @click="open('overview')">数据探索</button>
        <button :aria-pressed="mode === lastTopic" @click="open(lastTopic)">专题研究</button>
      </nav>
    </div>
    <div v-if="exploring" class="controls picker">
      <button :aria-pressed="mode==='overview'" @click="open('overview')">地区概览</button>
      <button :aria-pressed="mode==='compare'" @click="open('compare')">经济体比较</button>
    </div>
    <section v-if="pending" class="controls picker">
      请选择研究对象
      <button v-for="r in countries" :key="r.code" @click="study.region=r.code;open(pending)">{{ r.name }}</button>
      <button @click="pending=undefined">取消</button>
    </section>
    <aside v-if="catalog?.update_available">目录已更新。请停止后端，备份后运行 <code>python -m backend.sync</code> 并重启、刷新页面。</aside>
    <aside v-if="catalog?.refresh_required?.length">请停止后端，备份并移走 {{ catalog.refresh_required.join('、') }} 原库，重新同步后重启。</aside>
    <aside v-if="catalog?.sync_failed" role="alert">上次同步失败，未更新数据。若有旧快照，仍显示上次成功同步的结果。</aside>
    <div class="controls picker" v-if="mode === lastTopic">
      <button v-if="origin" @click="returnToOverview">返回数据探索</button>
      <button :aria-pressed="mode === 'research'" @click="open('research')">{{ titles.research }}</button>
      <button :aria-pressed="mode === 'labour'" @click="open('labour')">{{ titles.labour }}</button>
      <button :aria-pressed="mode === 'finance'" @click="open('finance')">{{ titles.finance }}</button>
      <button @click="showCycle=true;cycleDialog?.showModal()">经济周期分析</button>
    </div>
    <dialog ref="cycleDialog" aria-label="经济周期分析" @close="showCycle=false">
      <button @click="cycleDialog?.close()">返回专题</button>
      <CyclePanel v-if="showCycle && catalog" :study="study" :places="countries"
        :snapshot="catalog.snapshot_id" :policy="study.policy ?? 'fixed'" detail />
    </dialog>
    <dialog ref="coverage" aria-label="数据覆盖" @close="showCoverage=false">
      <div class="meta"><h2>数据覆盖</h2><button @click="coverage?.close()">返回研究</button></div>
      <Coverage v-if="showCoverage && catalog" :catalog="catalog" :study="study" :initial="study.region || selected"/>
    </dialog>
    <dialog ref="dialog" aria-label="原始观测" @close="returnToStudy">
      <div class="meta"><h2>原始观测</h2><button autofocus @click="dialog?.close()">返回研究</button></div>
      <p v-if="target">{{ target.economy }} · {{ target.period }} · {{ target.indicator }}</p>
      <p v-if="evidence">{{ evidence.raw_value }} 美元 · {{ evidence.source }} · 批次 {{ evidence.batch }}</p>
      <p v-else>{{ unavailable?'原始记录不可用，请核对来源和批次。':'正在核对原始记录…' }}</p>
    </dialog>
    <Profile v-if="(mode === 'profile' || mode === 'labour' || mode === 'finance') && catalog" :key="mode"
      :catalog="catalog" :study="study" :mode="mode" @open="open">
      <template #evaluation><IndicatorStates :study="study" :snapshot-id="catalog.snapshot_id"/></template>
    </Profile>
    <Research v-else-if="mode === 'research' && catalog" :catalog="catalog" :study="study" @evidence="openEvidence">
      <template #evaluation><IndicatorStates :study="study" :snapshot-id="catalog.snapshot_id"/></template>
    </Research>
    <Compare v-else-if="mode === 'compare' && catalog" :catalog="catalog" :study="study" :initial="study.region || selected" @apply="open('profile')" />
    <template v-else>
    <section v-if="catalog" class="picker">
      <div class="controls">
        <button :aria-pressed="selected === 'WLD'" @click="load('WLD')">世界</button>
        <input type="search" v-model="query" placeholder="搜索地区或代码" aria-label="搜索地区或代码">
        <select aria-label="概览指标" v-model="topic" @change="load(selected)">
          <option value="">经济规模与增长</option>
          <option v-for="i in catalog.indicators" :key="i.indicator" :value="i.indicator">{{ i.title }}</option>
        </select>
      </div>
      <div class="group" v-for="{parent, children} in groups" :key="parent.code">
        <button :aria-pressed="selected === parent.code" @click="load(parent.code)">{{ parent.name }}</button>
        <button v-for="r in children" :key="r.code" :aria-pressed="selected === r.code" @click="load(r.code)">{{ r.name }}</button>
      </div>
      <p v-if="!groups.length">未找到匹配的区域或经济体。</p>
    </section>
    <section v-if="failed" role="alert">无法访问数据服务。<button @click="load(selected)">重试</button></section>
    <section v-else-if="!series" role="status">正在加载年度数据…</section>
    <section v-else-if="series[0]?.status === 'not_applicable'">此指标不适用于世界或区域汇总。请选择单个经济体。</section>
    <section v-else-if="series[0]?.status === 'uncovered'">来源未覆盖：当前快照中该地区没有此指标的有效观测。请查看「数据覆盖」。</section>
    <section v-else-if="!years.length">尚无数据。请停止后端，在项目根目录运行 <code>python -m backend.sync</code> 后重启。</section>
    <template v-else-if="catalog">
      <SourceNotes :rows="series" />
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
          <Trend :lines="[{name:s.title, points:s.points}]" :unit="s.unit" :title="s.title" />
          <p>{{ s.note }}</p>
          <a :href="s.source" target="_blank" rel="noopener">主来源 · {{ s.indicator }} ↗</a>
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
            <tbody><tr v-for="year in years.slice().reverse()" :key="year" :class="{common:study.region && study.year === year}">
              <td>
                <button v-if="study.region && columns.some(s=>s.indicator==='GDP_CURRENT_USD')"
                  :id="`growth-${year}`" :aria-label="`研究 ${year} 年增长`" title="进入当年增长专题"
                  @click="studyGrowth(year)">{{ year }}</button>
                <template v-else>{{ year }}</template>
              </td>
              <td v-for="s in columns" :key="s.indicator">{{ formatValue(s.values.get(year) ?? null, s.unit) }}{{ s.unit === '%' && s.values.get(year) != null ? '%' : '' }}</td>
            </tr></tbody>
          </table>
        </div>
      </section>
      <footer v-if="series[0].synced_at">
        <span>最近同步：{{ new Date(series[0].synced_at).toLocaleString('zh-CN') }}</span>
      </footer>
    </template>
    </template>
    </template>
  </main>
</template>
