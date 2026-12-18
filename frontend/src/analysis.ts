import { ref, watch, type Ref } from 'vue'
import type { Catalog, Study } from './metrics'

type Values = Record<string, number|null>
type Analysis = {
  synced_at?: string|null
  delta?:Values; yoy?:Values; rebased?:Record<string,Values>
  model?:number; converted?:number; residual?:number
  cagr?:number; five?:number; change?:number; world?:number; relative?:number
}

export function useAnalysis(study:Study, catalog:Catalog, retry:Ref<number>, supported:boolean) {
  const stats = ref<Analysis>({})
  const calculationFailed = ref(false)
  watch(()=>[study.region,study.year,study.base,study.reference,retry.value], async (_,__,cleanup)=>{
    stats.value = {}
    calculationFailed.value = false
    if (!supported || !study.region) return
    const controller = new AbortController()
    cleanup(()=>controller.abort())
    const {region,year,base,reference} = study
    try {
      const response = await fetch(`/api/v2/analysis/${region}/${year}/${base}/${reference}`, {
        signal:AbortSignal.any([controller.signal,AbortSignal.timeout(15000)])
      })
      if (!response.ok) throw new Error('计算失败')
      const data:Analysis = await response.json()
      if (data.synced_at !== catalog.synced_at) throw new Error('快照已变化')
      if (!controller.signal.aborted) stats.value = data
    } catch {
      if (!controller.signal.aborted) calculationFailed.value = true
    }
  },{immediate:true})
  return {stats,calculationFailed}
}
