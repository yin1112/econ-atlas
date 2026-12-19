<script setup lang="ts">
import { computed, ref, shallowRef, watch } from 'vue'
import StateChart from './StateChart.vue'
import StateSource from './StateSource.vue'
import { asSelected, compareSnapshot, describeYear, interval } from './indicatorStates'
import type { Study } from './metrics'
import { at, colors, label, reading, visibleYears, numberText, loadStates, type StateResponse, type WindowSize } from './indicatorStates'

const props=defineProps<{study:Study;snapshotId:string}>()
const dialog=ref<HTMLDialogElement>()
const opened=ref(false)
const retry=ref(0)
const failed=ref(false)
const data=shallowRef<StateResponse>()
const changes=ref<string[]>([])
const selectedYear=ref(props.study.year)
const preview=ref<number|null>(null)
const active= computed(()=>preview.value??selectedYear.value)
const indicator=ref('')
const range=ref<WindowSize>('all')
const ranges=[10,15,'all'] as const
const row=computed(()=>data.value?.series.find(r=>r.indicator===indicator.value)??data.value?.series[0])
const point=computed(()=>row.value && at(row.value,active.value))
const topics=computed(()=>data.value?.topics.map(topic=>({
  ...topic, point:topic.points.find(p=>p.year===active.value)
})))
const histories=computed(()=>[row.value,...(data.value?.topics??[])].map(item=>({
  title:item?.title, runs:asSelected(item?.segments??[],selectedYear.value)
})))
function jump(year:number){
  if(!years.value.includes(year)) range.value='all'
  pin(year)
  dialog.value?.scrollTo({top:0})
}
const years=computed(()=>visibleYears(data.value?.series??[],props.study.year,range.value))
function zoom(size:WindowSize){
  range.value=size
  pin(selectedYear.value)
}
function pin(year:number){
  preview.value=null
  selectedYear.value=Math.max(years.value[0],Math.min(year,years.value.at(-1)!))
}

function open(){
  indicator.value=''
  range.value='all'
  selectedYear.value=props.study.year
  preview.value=null
  opened.value=true
  dialog.value?.showModal()
}

watch([opened,()=>props.study.region,()=>props.snapshotId,retry],async ([active,region,snapshot],_,cleanup)=>{
  data.value=undefined
  failed.value=false
  if(!active) return
  const controller=new AbortController()
  cleanup(()=>controller.abort())
  try {
    const signal=AbortSignal.any([controller.signal,AbortSignal.timeout(15000)])
    const result=await loadStates(region,snapshot,signal)
    if(!signal.aborted){
      changes.value=compareSnapshot(result)
      data.value=result
    }
  } catch {
    if(!controller.signal.aborted) failed.value=true
  }
})
</script>

<template>
  <button @click="open">经济评价</button>
  <Teleport to="body">
    <dialog ref="dialog" aria-label="经济评价" @close="opened=false"
      @keydown.left.prevent="pin(selectedYear-1)" @keydown.right.prevent="pin(selectedYear+1)">
      <div class="meta">
        <h2>{{ data?.name }}经济状态观察</h2>
        <button autofocus @click="dialog?.close()">关闭评价</button>
      </div>
      <p v-if="failed" role="alert">评价读取失败。<button @click="retry++">重试评价</button></p>
      <p v-else-if="!data" role="status">正在核对年度序列…</p>
      <div v-else-if="!data.series.some(r=>r.points.some(p=>p.value!=null))">
        <h2>暂无可用年度观测</h2>
        <p v-for="item in data.series" :key="item.indicator">{{ item.title }} · {{ label(item,active) }}</p>
      </div>
      <template v-else-if="row">
        <div class="meta">
          <p>当前快照回看历史 · 示例分档 {{ data.rule_version }}</p>
          <div><button v-for="size in ranges" :key="size" :aria-pressed="range===size" @click="zoom(size)">
            {{ size==='all'?`全部 ${years.at(-1)!-1999} 年`:`近 ${size} 年` }}
          </button></div>
        </div>
        <div class="tabs">
          <button v-for="item in data.series" :key="item.indicator" :aria-pressed="row===item"
            @click="indicator=item.indicator">{{ item.title }}</button>
        </div>
        <div class="meta">
          <h2>{{ row.title }} · 年度同比</h2>
          <div class="switch">
            <button aria-label="上一年" :disabled="selectedYear===years[0]" @click="pin(selectedYear-1)">‹</button>
            {{ active }} 年
            <button aria-label="下一年" :disabled="selectedYear===years.at(-1)" @click="pin(selectedYear+1)">›</button>
          </div>
        </div>
        <div class="reading">
          <strong v-if="point?.value!=null">{{ numberText(point.value,row.cuts) }}%</strong>
          <b>{{ label(row,active) }}</b>
          <template v-if="point?.since">
            {{ point.since }} 年起 · 连续 {{ point.years_in_state }} 年
            <span v-if="point.delta_pp!=null">较上年 {{ numberText(point.delta_pp) }} 个百分点</span>
            <span v-else>上年不可比，方向未知</span>
          </template>
        </div>
        <StateChart v-if="row.cuts.length" :series="row" :years="years" :active-year="active"
          @preview="preview=$event" @pin="pin"/>
        <div class="meta">
          <p>移动预览 · 点击锁年 · ← → 逐年回看</p>
          <button @click="pin(years.at(-1)!)">回到末年 {{ years.at(-1) }} ↗</button>
        </div>
        <div class="meta compare"><h2>同年对照</h2><p>每格一年 · 颜色只表示本行区间，不代表优劣</p></div>
        <div class="timeline" @mouseleave="preview=null">
          <div class="strip" v-for="item in data.series" :key="item.indicator">
            <span>{{ item.title }}</span>
            <div class="cells">
              <button v-for="y in years" :key="y" :aria-label="`${item.title} ${y} ${reading(item,y)}`"
                :style="{backgroundColor:colors[Number(at(item,y)?.state_code??-1)]??'#dce4e6'}"
                :aria-current="active===y" @mouseenter="preview=y"
                @click="indicator=item.indicator;pin(y)"/>
            </div>
            <span>{{ reading(item,active) }}</span>
          </div>
          <div class="axis"><span>{{ years[0] }}</span><span>{{ years[Math.floor(years.length/2)] }}</span><span>{{ years.at(-1) }}</span></div>
        </div>
        <div class="explain">
          <b>{{ describeYear(data,row.indicator,active) }}</b>
          <p v-for="topic in topics" :key="topic.id">{{ topic.point?.label??'证据不足' }}</p>
        </div>
        <details>
          <summary>判断依据</summary>
          <article v-for="topic in topics" :key="topic.id">
            <b>{{ topic.title }}</b>
            <p>{{ topic.point?.label??'证据不足' }}
              <template v-if="topic.point?.years_in_state"> · 连续 {{ topic.point.years_in_state }} 年</template>
            </p>
            <button v-for="e in topic.point?.evidence" :key="e.indicator"
              @click="indicator=e.indicator;pin(active)">
              {{ e.role }} {{ e.value==null?'缺值':`${e.value}%` }} · {{ e.source }} {{ e.batch }}
            </button>
            <p>规则：{{ topic.basis }}</p>
            <p v-if="topic.point?.contribution!=null">价格贡献 {{ numberText(topic.point.contribution) }} 个百分点 ·
              重构本币名义增速 {{ numberText(topic.point.nominal!) }}%</p>
            <template v-if="topic.point?.residual!=null">
              <p>按本币 GDP 原值复算同比 {{ numberText(topic.point.observed_nominal!) }}% ·
                复算值减重构值：残差 {{ numberText(topic.point.residual) }} 个百分点</p>
              <p v-for="v in topic.point.nominal_inputs" :key="v.period">
                {{ v.period }} 年 {{ v.value }} {{ v.unit }} · {{ v.source }}
                <a :href="`/api/v2/lineage/${v.indicator}/${data.economy}/${v.period}?batch=${encodeURIComponent(v.batch)}&snapshot_id=${data.snapshot_id}`"
                  target="_blank" rel="noopener">批次 {{ v.batch }}</a>
              </p>
            </template>
            <p v-else-if="topic.point?.nominal!=null">缺少可比的相邻年度本币 GDP，未核对残差。</p>
            <p>限制：{{ topic.limits }} 下一步：{{ topic.next }}</p>
          </article>
        </details>
        <details class="history">
          <summary>阶段记录</summary>
          <p>截至锁定年 {{ selectedYear }} · 点击阶段回到起点</p>
          <article v-for="item in histories" :key="item.title">
            <b>{{ item.title }}</b>
            <p v-if="!item.runs.length">暂缺可比阶段</p>
            <div v-for="run in item.runs" :key="run.start">
              <button @click="jump(run.start)">{{ run.label }} · {{ run.start }}—{{ run.end }} · {{ run.count }} 年 · {{ run.end_reason }}</button>
            </div>
          </article>
        </details>
        <details>
          <summary>区间如何划分？查看阈值、口径与局限</summary>
          <p>{{ row.basis }} · {{ row.limits }}</p>
          <p v-for="(name,i) in row.labels" :key="name">{{ name }}：{{ interval(row.cuts,i) }}</p>
          <p>观测原值 {{ point?.value??'—' }} {{ row.unit }} · 样本 2000—{{ years.at(-1) }} · 快照 {{ data.snapshot_id }}</p>
        </details>
        <StateSource :key="`${row.indicator}:${active}`" :indicator="row.indicator" :economy="data.economy"
          :snapshot="data.snapshot_id" :point="point"/>
      </template>
      <template v-if="data">
        <details v-if="changes.length>1">
          <summary>更新复核 · {{ changes.length }} 项变化</summary>
          <p v-for="change in changes" :key="change">{{ change }}</p>
        </details>
        <p v-else>{{ changes[0] }}</p>
      </template>
    </dialog>
  </Teleport>
</template>

<style scoped>
dialog{width:min(1170px,96vw);padding:clamp(12px,2vw,30px);max-height:95vh}
dialog h2{font-size:17px}
dialog>.meta:first-child h2{font-size:22px}
.reading,.switch{display:flex;align-items:center;gap:12px;flex-wrap:wrap;font-size:14px}
.reading{color:#435f73;min-height:58px}
.reading strong{font-size:34px;color:#132e3e}
.reading b{padding:4px 10px;background:#e2f0fb;border-radius:5px;color:#20577e}
.switch button{padding:4px 10px;font-size:18px}
button:disabled{opacity:.4;cursor:default}
.tabs,.compare{border-bottom:1px solid #dde7e8;margin:12px 0;display:flex;flex-wrap:wrap}
.tabs button{background:#f2f6f6;border-radius:8px 8px 0 0}
.tabs button[aria-pressed=true]{background:#105956}
details,article{margin-top:12px;font-size:14px}
.explain{margin-top:14px;background:#f1f7f6;border-left:3px solid #238677;padding:12px 16px;font-size:14px}
article{padding:12px;background:#f4f9f8;border-radius:8px}
article button{margin:6px 6px 6px 0;font-size:12px;overflow-wrap:anywhere;max-width:100%}
.strip{display:grid;grid-template-columns:145px 1fr 140px;align-items:center;gap:5px 10px;font-size:13px;margin-bottom:5px}
.cells,.axis{display:flex;gap:2px}
.cells button{height:25px;padding:0;min-width:0;flex:1;border-radius:3px}
.cells button[aria-current=true]{outline:2px solid #12394b;box-shadow:inset 0 0 0 1px white}
.cells+span{text-align:right}
.axis{margin:0 150px 0 155px;justify-content:space-between;color:#526b76;font-size:11px}
@media(max-width:750px){
  .strip{grid-template-columns:1fr 1fr}
  .axis{margin:0}
  .cells{grid-column:1/-1;grid-row:2;height:30px}
  .tabs button,button{font-size:12px;padding:8px}
}
</style>
