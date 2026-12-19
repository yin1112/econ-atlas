<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { display, formatValue, type Study, type Unit } from './metrics'
import Trend from './Trend.vue'
import { readSnapshot } from './snapshot'

type Input = {
  indicator:string; economy:string; period:string; batch:string; source:string; code:string
  value:number; unit:string; synced_at:string; area:string; fallback:boolean
}
type Reading = {
  evaluation?:string|null
  id:string; title:string; value:number|null; unit:Unit; frequency:string; period:string; last:string|null
  status:string; note:string; change:number|null; changeUnit:string; before:number|null
  benchmark:number|null; history:{year:string; value:number|null}[]
  stats?:{mean:number|null; count:number; rank:number|null}
  inputs:Input[]; formula?:string; source?:string; version?:string
}
type Group = {
  finding?:string; tradeInputs?:Reading[]
  title:string; note:string; items:Reading[]; extra:Reading[]; common?:string
  openness?:number; net?:number; error?:string
}
type Board = {
  failed_feeds:string[]
  groups:Group[]; insights:Group[]; covered:number; total:number; synced_at?:string
}
const props = defineProps<{study:Study; policy:string; snapshotId:string}>()
const expanded=ref(false)
const board = ref<Board>()
const failed = ref(false)
const retry = ref(0)
const selected = ref<Reading>()
const span = computed({
  get:()=>props.study.window ?? '5',
  set:(value:string)=>{props.study.window=value},
})
const gaps = computed(()=>board.value?.groups.flatMap(g=>g.items.filter(i=>i.value==null)) ?? [])
const status:Record<string,string> = {
  missing:'当期缺值或缺同比基数', not_synced:'尚未同步', uncovered:'来源未覆盖',
  not_connected:'尚未接入', no_common:'无共同年', not_applicable:'不适用',
}
const show = (r:Reading,v = r.value)=>v==null?'—':`${formatValue(v,r.unit)} ${display[r.unit].label}`
const delta = (r:Reading)=>r.change==null?'—':`${r.change>0?'+':''}${r.change.toFixed(2)} ${r.changeUnit}`
const query = computed(()=>{
  const {region,year,reference} = props.study
  return `/api/v2/profile/${region}/${year}?reference=${reference}&policy=${props.policy}&window=${span.value}`
})
watch([query,retry],async ([url],old,cleanup)=>{
  const ctrl = new AbortController()
  cleanup(()=>ctrl.abort())
  if(old?.[0]!==url) board.value=undefined
  selected.value=undefined
  failed.value=false
  try {
    const data=await readSnapshot<Board>(url,props.snapshotId,AbortSignal.any([ctrl.signal,AbortSignal.timeout(15000)]))
    if(!ctrl.signal.aborted) board.value=data
  } catch {
    if(!ctrl.signal.aborted) failed.value=true
  }
},{immediate:true})
</script>

<template>
  <section class="board">
    <div class="meta">
      <h2>国家经济画像 <small>{{ study.region }} · {{ study.year }}</small></h2>
      <button :aria-expanded="expanded" @click="expanded=!expanded">维度详情</button>
    </div>
    <p v-if="failed" role="alert">画像读取失败，请重试或刷新快照。<button @click="retry++">重试画像</button></p>
    <template v-if="board">
      <b>核心覆盖 {{ board.covered }} / {{ board.total }}</b>
      <p v-for="feed in board.failed_feeds" :key="feed" role="alert">{{ feed }} 刷新失败，请核对读数的上次同步时间。</p>
      <p v-if="policy==='common'">各组按两项核心中的年度序列取最新共同年，月季仍取研究年。</p>
      <p v-if="policy==='latest'">各项独立取最新，不能合并为同期判断。</p>
      <details v-if="gaps.length">
        <summary>查看 {{ gaps.length }} 项证据缺口</summary>
        <p v-for="r in gaps" :key="r.id">{{ r.title }} · {{ status[r.status] }} · 最近有效期 {{ r.last ?? '—' }}</p>
      </details>
      <div class="questions">
        <div v-for="q in board.insights" :key="q.title">
          <small>{{ q.title }} · {{ study.year }}</small>
          <button v-for="r in q.items" :key="r.id" @click="selected=r">
            {{ r.title }} · {{ r.period }} <b>{{ show(r) }}</b>
            <span v-if="r.change!=null">较上年 {{ delta(r) }}</span>
          </button>
          <p>{{ q.note }}</p>
          <slot v-if="q.title==='周期'" name="evaluation"/>
        </div>
      </div>
      <p v-if="!board.insights?.length">暂无综合摘要，请在维度详情核对读数与缺口。</p>
      <div v-show="expanded" role="region" aria-label="维度详情" class="dimensions">
        <p>年度、月末和季度分别标期，变化对照上年同期。财政实绩状态未知，可能含估计或预测。</p>
        <details v-for="g in board.groups" :key="g.title">
          <summary>{{ g.title }}
            <span v-for="r in g.items" :key="r.id">{{ r.title }} · {{ r.period }} <b>{{ show(r) }}</b></span>
          </summary>
          <p>{{ g.note }}</p>
          <b v-if="g.finding">{{ g.finding }}</b>
          <button v-if="g.error" @click="retry++">{{ g.error }} · 重试画像</button>
          <button v-for="r in [...g.items,...g.extra]" :key="r.id" @click="selected=r">
            {{ r.title }} · {{ r.period }} · {{ show(r) }} <span>同比变化 {{ delta(r) }} ›</span>
          </button>
          <p v-if="g.openness!=null && g.net!=null">{{ study.year }} 年出口与进口占比相加：{{ g.openness.toFixed(2) }}%；相减（净出口/GDP）：{{ g.net.toFixed(2) }}%。</p>
          <template v-if="policy!=='fixed' && g.net!=null">
            <button v-for="r in g.tradeInputs" :key="'trade'+r.id" @click="selected=r">复算依据 · {{ r.period }} {{ r.title }} {{ show(r) }}</button>
          </template>
        </details>
      </div>
      <div v-if="selected" class="shade" @click.self="selected=undefined" @keydown.esc="selected=undefined">
        <section role="dialog" aria-modal="true" :aria-label="selected.title">
          <div class="meta"><h2>{{ selected.title }}</h2><button @click="selected=undefined">关闭</button></div>
          <strong>{{ selected.period }} · {{ show(selected) }}</strong>
          <p>{{ selected.note }}</p>
          <p v-if="selected.evaluation">年度示例分档 {{ selected.evaluation }} · 在周期摘要打开经济评价</p>
          <p v-else>尚无评价规则</p>
          <p v-if="selected.value==null">{{ status[selected.status] }} · 最近有效期 {{ selected.last ?? '—' }}</p>
          <p>上年同期 {{ show(selected,selected.before) }} · 变化 {{ delta(selected) }}</p>
          <p>同期参照 {{ study.reference }}：{{ show(selected,selected.benchmark) }}</p>
          <p v-if="selected.history.length">历史截至 {{ selected.history.at(-1)?.year }} · {{ display[selected.unit].label }}（原值 ÷ {{ display[selected.unit].divisor }}）</p>
          <Trend v-if="selected.history.length" :title="selected.title" :frequency="selected.frequency"
            :lines="[{name:selected.title,points:selected.history}]" :unit="selected.unit" />
          <p v-if="selected.stats">有效 {{ selected.stats.count }} 年 · 均值 {{ show(selected,selected.stats.mean) }} · 窗口末年分位 {{ selected.stats.rank==null?'—':selected.stats.rank.toFixed(1)+'%' }}</p>
          <p>{{ selected.formula ?? '来源公布值' }} · <a :href="selected.source" target="_blank" rel="noopener">原始来源</a> {{ selected.version }}</p>
          <p v-for="p in selected.inputs" :key="p.period">
            <a :href="`/api/v2/lineage/${p.indicator}/${p.economy}/${p.period}?batch=${encodeURIComponent(p.batch)}&snapshot_id=${snapshotId}`" target="_blank" rel="noopener">{{ p.source }} {{ p.code }} · {{ p.area }} {{ p.period }}</a>
            {{ p.value }} {{ p.unit }} {{ p.fallback?'补位':'' }} · 同步 {{ p.synced_at }} · 批次 {{ p.batch }}
          </p>
        </section>
      </div>
    </template>
    <p v-else-if="!failed">正在核对画像…</p>
  </section>
</template>

<style scoped>
.board { overflow-wrap:anywhere }
.questions,.dimensions { display:grid; gap:12px; margin:16px 0; grid-template-columns:repeat(auto-fit,minmax(min(100%,245px),1fr)) }
.questions { grid-template-columns:repeat(auto-fit,minmax(min(100%,175px),1fr)) }
.questions>div,details { border:1px solid #d7e6e4; padding:12px; border-radius:10px }
.questions>div { background:#f4f9f8 }
summary { cursor:pointer; font-weight:600 }
span { display:block; font-size:13px; font-weight:400; margin-top:5px }
.questions button,details button { display:block; text-align:left; width:100%; margin:6px 0; padding:8px }
.questions b { display:block; font-size:17px }
.shade { position:fixed; inset:0; background:#102e4280; z-index:20; display:grid; place-items:center }
.shade section { width:min(92vw,680px); max-height:90vh; overflow:auto }
.shade p { margin-top:8px }
</style>
