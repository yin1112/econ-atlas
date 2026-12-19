<script setup lang="ts">
import { computed, ref, shallowRef, watch } from 'vue'
import StateChart from './StateChart.vue'
import type { Study } from './metrics'
import { at, label, numberText, loadStates, type StateResponse } from './indicatorStates'

const props=defineProps<{study:Study;snapshotId:string}>()
const dialog=ref<HTMLDialogElement>()
const opened=ref(false)
const retry=ref(0)
const failed=ref(false)
const data=shallowRef<StateResponse>()
const selectedYear=ref(props.study.year)
const preview=ref<number|null>(null)
const active= computed(()=>preview.value??selectedYear.value)
const row=computed(()=>data.value?.series[0])
const point=computed(()=>row.value && at(row.value,active.value))
const years=computed(()=>{
  const end=Math.max(props.study.year,...(data.value?.series.flatMap(r=>r.points.filter(p=>p.value!=null).map(p=>p.year))??[]))
  return Array.from({length:end-1999},(_,i)=>2000+i)
})
function pin(year:number){
  preview.value=null
  selectedYear.value=Math.max(years.value[0],Math.min(year,years.value.at(-1)!))
}

function open(){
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
    if(!signal.aborted) data.value=result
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
      <template v-else-if="row">
        <p>当前快照回看历史 · 示例分档 {{ data.rule_version }}</p>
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
</style>
