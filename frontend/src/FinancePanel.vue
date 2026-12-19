<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { formatValue } from './metrics'
import Trend from './Trend.vue'

type BisSeries = {
  title:string; flow:string; frequency:'Q'|'M'; area:string; note:string; source:string
  first:string; last:string; count:number; sha256:string
  points:{period:string; value:number}[]
}
type Annual = {
  indicator:string;title:string;unit:string;note:string;status:string;last?:string
  points:{period:string; value:number|null;source:string;url:string;fallback:boolean;batch:string}[]
}
type Snapshot = {status:string; synced_at:string|null; sync_failed:boolean; series:BisSeries[]
  annual?:Annual[]; failed_sources?:string[]; policy?:{institution:string; order:string[]}}
import { readSnapshot } from './snapshot'
const props = defineProps<{snapshotId:string;region:string; year:number; base?:number; summary?:boolean; latest?:boolean}>()
const data = ref<Snapshot>()
const failed = ref(false)
const retry = ref(0)
const publishers:Record<string,string> = {
  PBOC:'人民银行（中国经济网转载）',NBS:'国家统计局',IMF_MA:'IMF · MFS_MA',IMF_IR:'IMF · MFS_IR'
}
const annual = computed(()=>(data.value?.annual ?? []).map(s=>{
  const p = s.points.findLast(p=>p.value!=null && (props.latest || p.period===String(props.year)))
  const value = p?.value
  const shown = value==null ? '' : s.unit==='现价本币'
    ? `${(value/1e12).toLocaleString('zh-CN',{maximumFractionDigits:4})} 万亿本币`
    : s.unit==='%' ? formatValue(value,'%')+'%' : `${value} ${s.unit}`
  return {...s,p,shown}
}))
const available = computed(()=>annual.value.filter(s=>s.p))
const missing = computed(()=>annual.value.filter(s=>!s.p))
watch([()=>props.region,retry], async (_,__,cleanup)=>{
  const controller = new AbortController()
  cleanup(()=>controller.abort())
  data.value = undefined
  failed.value = false
  try {
    const result = await readSnapshot<Snapshot>(`/api/v2/group/finance/${props.region}`,
      props.snapshotId,AbortSignal.any([controller.signal,AbortSignal.timeout(15000)]))
    if (!controller.signal.aborted) data.value = result
  } catch {
    if (!controller.signal.aborted) failed.value = true
  }
},{immediate:true})

const series = computed(() => (data.value?.series ?? []).map(s=>{
  const quarter = s.frequency === 'Q'
  const size = quarter ? 4 : 12
  const values = new Map(s.points.map(p=>[p.period,p.value]))
  const start = Math.min(props.base ?? props.year,props.year)
  const points = Array.from({length:(props.year-start+1)*size},(_,i)=>{
    const n = i%size+1
    const year = `${start+Math.floor(i/size)}-${quarter ? `Q${n}` : String(n).padStart(2,'0')}`
    return {year,value:values.get(year) ?? null}
  })
  const current = points.slice(-size)
  const observation = s.points.findLast(p => p.value != null && (props.latest || p.period.startsWith(`${props.year}-`)))
  return {...s, size, current, observation, valid:current.filter(p=>p.value != null).length,
    label:quarter ? '季度' : '月度', lines:[{name:s.title,points,color:quarter?'#007565':'#3861ad'}]}
}))
</script>

<template>
  <div v-if="annual.length" class="bis" aria-label="国别金融数据" role="region">
    <h3>国别金融指标 <small>{{ latest ? '各项最新观测' : `${year} 年` }}</small></h3>
    <aside v-if="data?.failed_sources?.length">{{ data.failed_sources.join('、') }} 最近同步失败，已保留上次成功批次。</aside>
    <div v-if="available.length" class="facts">
      <div v-for="s in available" :key="s.indicator">
        <p>{{ s.title }}</p><strong>{{ s.shown }}</strong>
        <small>{{ s.p!.period }} · <a :href="s.p!.url" target="_blank" rel="noopener">{{ publishers[s.p!.source] }}</a>{{ s.p!.fallback ? ' · 补位' : '' }}</small>
        <details><summary>统计口径与原件</summary>{{ s.note }}
          <a :href="`/api/v2/lineage/${s.indicator}/${region}/${s.p!.period}?batch=${encodeURIComponent(s.p!.batch)}&snapshot_id=${snapshotId}`" target="_blank" rel="noopener">查看来源记录</a>
        </details>
      </div>
    </div>
    <details v-if="missing.length">
      <summary>国别指标暂无观测（{{ missing.length }}）</summary>
      <p v-for="s in missing" :key="s.indicator">{{ s.title }} · {{ s.status==='not_synced' ? '请运行 python -m backend.country' : s.last ? `所选年缺值，最近有值期 ${s.last}` : '来源未覆盖' }}</p>
    </details>
  </div>
  <details v-if="!summary && data?.policy">
    <summary>国别来源策略 · {{ region }}</summary>
    <p>本地参考机构：{{ data.policy.institution }}。已配置来源：{{ data.policy.order.join(' → ') }}。仅同口径指标按顺序取值。</p>
  </details>
  <component :is="summary ? 'div' : 'section'" role="region" aria-label="BIS 金融数据" class="bis">
    <b v-if="summary">国际清算银行 · BIS · {{ latest ? '各项最新观测' : `${year} 年内最后有效观测` }}</b>
    <h2 v-else>国际清算银行 · BIS <small>{{ region }} · {{ year }} 年</small></h2>
    <p v-if="failed" role="alert">无法读取国别与 BIS 金融数据。<button @click="retry++">重试</button></p>
    <p v-else-if="!data" role="status">正在读取 BIS 序列…</p>
    <template v-else>
      <aside v-if="data.sync_failed">最近一次 BIS 同步失败。已有数据来自上次成功快照。</aside>
      <p v-if="data.status === 'not_synced'">尚未同步 BIS，请运行 <code>python -m backend.bis</code> 后刷新。</p>
      <p v-else-if="data.status !== 'available'">请选择单个经济体查看 BIS 数据。</p>
      <div v-else-if="summary" class="facts">
        <div v-for="s in series" :key="s.flow">
          <p>{{ s.area === 'XM' ? '欧元区（XM）' : '' }}{{ s.title }}</p>
          <strong>{{ s.observation ? formatValue(s.observation.value,'%')+'%' : '—' }}</strong>
          <small>{{ s.observation?.period ?? '年内暂无观测' }} · {{ s.frequency === 'Q' ? '季末' : '月末' }}</small>
        </div>
      </div>
      <template v-else>
        <p>独立快照 · {{ new Date(data.synced_at!).toLocaleString('zh-CN') }}。按原频率展示，不填补 WDI 年度缺口。</p>
        <div class="panels">
          <article v-for="s in series" :key="s.flow">
            <h3>{{ s.title }} <small>{{ s.label }} · %</small></h3>
            <b v-if="s.area === 'XM'">欧元区政策利率（XM），不是该国单独制定的利率。</b>
            <p>{{ s.note }}</p>
            <p>{{ s.first }} 至 {{ s.last }} · 共 {{ s.count }} 期</p>
            <strong>{{ year }} 年有值 {{ s.valid }} / {{ s.size }} 期</strong>
            <template v-if="base != null">
              <Trend :lines="s.lines" :title="s.title" :frequency="s.label" unit="%" />
              <div class="scroll">
                <table :aria-label="s.title">
                  <thead><tr><th>时期</th><th>期末公布值</th></tr></thead>
                  <tbody><tr v-for="p in s.current" :key="p.year">
                    <td>{{ p.year }}</td><td>{{ p.value == null ? '—' : formatValue(p.value,'%')+'%' }}</td>
                  </tr></tbody>
                </table>
              </div>
            </template>
            <a :href="s.source" target="_blank" rel="noopener">{{ s.flow }} · {{ s.area }} · 来源 CSV ↗</a>
            <details><summary>下载版本指纹</summary><code>SHA-256: {{ s.sha256 }}</code></details>
          </article>
        </div>
        <p v-if="base != null">图示 {{ base }}—{{ year }} 年，表格仅列研究年。「—」表示无可用观测，含尚未发布的时期。</p>
      </template>
    </template>
  </component>
</template>

<style scoped>
.bis { margin:16px 0; overflow-wrap:anywhere }
article { min-width:0; background:#f5f9f9; border-radius:12px; padding:14px }
h3 { margin:0 0 6px }
article strong { font-size:16px }
a { display:inline-block; margin:10px 0 }
details { font-size:13px }
</style>
