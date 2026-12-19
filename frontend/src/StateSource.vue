<script setup lang="ts">
import { onUnmounted, ref } from 'vue'
import type { StatePoint } from './indicatorStates'
import { readSnapshot } from './snapshot'

const props=defineProps<{indicator:string;economy:string;snapshot:string;point?:StatePoint}>()
type RecordRow={
  indicator:string;economy:string;period:string;batch:string;source:string;selected:boolean
  raw_value:number;unit:string;code:string;synced_at:string;url:string
}
const controller=new AbortController()
onUnmounted(()=>controller.abort())
const record=ref<RecordRow>()
const failed=ref(false)
const loading=ref(false)
async function check(){
  const {indicator,economy,snapshot,point}=props
  if(!point?.batch) return
  loading.value=true
  failed.value=false
  try{
    const path=`/api/v2/lineage/${indicator}/${economy}/${point.period}?batch=${encodeURIComponent(point.batch)}`
    const signal=AbortSignal.any([controller.signal,AbortSignal.timeout(15000)])
    const raw=await readSnapshot<RecordRow>(path,snapshot,signal)
    if(!raw.selected || raw.batch!==point.batch || raw.source!==point.source || raw.period!==point.period ||
      raw.indicator!==indicator || raw.economy!==economy || raw.unit!=='%') throw Error('来源不符')
    record.value=raw
  }catch{
    failed.value=true
  }finally{
    loading.value=false
  }
}
</script>

<template>
  <footer>
    <p v-if="point?.batch && point.state_code!=null">{{ point.period }} 年 · {{ point.source }}
      {{ point.fallback?'等价补位':'' }} · 批次 {{ point.batch }}</p>
    <p v-else>缺少有效观测或批次，无法追溯。</p>
    <button :disabled="loading || !point?.batch || point.state_code==null" @click="check">核对原始记录</button>
  </footer>
  <p v-if="record" role="status">原始记录 {{ record.code }} · {{ record.raw_value }}{{ record.unit }} · 同步 {{ record.synced_at }}
    <a v-if="/^https?:\/\//.test(record.url)" :href="record.url" target="_blank" rel="noopener">来源 ↗</a>
  </p>
  <p v-if="failed" role="alert">无法核对该观测，请检查来源与批次后重试。</p>
</template>
