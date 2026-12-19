<script setup lang="ts">
import { ref, shallowRef, watch } from 'vue'
import type { Study } from './metrics'
import { loadStates, type StateResponse } from './indicatorStates'

const props=defineProps<{study:Study;snapshotId:string}>()
const dialog=ref<HTMLDialogElement>()
const opened=ref(false)
const retry=ref(0)
const failed=ref(false)
const data=shallowRef<StateResponse>()
const selectedYear=ref(props.study.year)

function open(){
  selectedYear.value=props.study.year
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
    <dialog ref="dialog" aria-label="经济评价" @close="opened=false">
      <div class="meta">
        <h2>{{ data?.name }}经济状态观察</h2>
        <button autofocus @click="dialog?.close()">关闭评价</button>
      </div>
      <p v-if="failed" role="alert">评价读取失败。<button @click="retry++">重试评价</button></p>
      <p v-else-if="!data" role="status">正在核对年度序列…</p>
      <template v-else>
        <p>{{ selectedYear }} 年 · 当前快照回看历史 · 示例分档 {{ data.rule_version }}</p>
      </template>
    </dialog>
  </Teleport>
</template>
