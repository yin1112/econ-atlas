import { ref, watch } from 'vue'

export type Clock = {phase:string;growth:number|null;inflation:number|null;momentum:number|null;pressure:number|null}
type Score = {value:number|null;coverage:number;gaps:string[];inputs:Record<string,{weight:number;z:number;contribution:number;percentile:number}>}
type Evidence = {indicator:string;title?:string;period:string;value:number;unit:string;source:string;batch:string;url:string}
export type CycleResult = {
  quarter:string;clock:Clock;model_version:string;snapshot_id:string;mode:string;as_of:string|null
  basis:string;indices:Record<string,Score>;dimensions:Record<string,{indicator:string;value:number;delta:number|null;phase?:string|null}|null>
  gaps:string[];support:string[];conflicts:string[];reliability:string;evidence:Evidence[]
}
export const fmt = (v:number|null,unit='')=>v==null?'—':v.toLocaleString('zh-CN',{maximumFractionDigits:2,minimumFractionDigits:2})+unit
export function useCycle<T>(url:()=>string){
  const data=ref<T>()
  const error=ref('')
  const retry=ref(0)
  watch([url,retry],async ([path],_,cleanup)=>{
    data.value=undefined
    error.value=''
    if(!path) return
    const ctrl=new AbortController()
    cleanup(()=>ctrl.abort())
    try{
      const response=await fetch(`/api/v2/${path}`,{signal:AbortSignal.any([ctrl.signal,AbortSignal.timeout(15000)])})
      if(response.status===422) {
        const detail=(await response.json()).detail
        throw new Error(typeof detail==='string'?detail:'周期查询参数无效')
      }
      if(!response.ok) throw new Error(response.status===409?'快照已变化，请刷新页面':'周期数据读取失败')
      const json=await response.json()
      const params=new URL(path,location.origin).searchParams
      const expected=params.get('snapshot_id')
      if(params.get('mode')==='as_of' && !expected &&
        (json.mode!=='as_of'|| Date.parse(json.as_of)!==Date.parse(params.get('as_of')??'')))
        throw new Error('无法核对历史版本，请检查截止时间')
      if(!json.snapshot_id || (expected && json.snapshot_id!==expected))
        throw new Error('快照已变化，请刷新页面')
      if(!ctrl.signal.aborted) data.value=json
    }catch(e){
      if(!ctrl.signal.aborted) error.value=e instanceof Error?e.message:'读取失败'
    }
  },{immediate:true})
  return {data,error,retry}
}
