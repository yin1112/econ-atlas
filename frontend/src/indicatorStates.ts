import { readSnapshot } from './snapshot'

export type StatePoint = {
  year:number; period:string; value:number|null; status:string; reason?:string
  state_code:string|null; previous_state:string|null; since:number|null; years_in_state:number|null
  delta_pp:number|null; direction:string|null; batch?:string; source?:string; fallback?:boolean
  break_before?:boolean
}
export type StateSeries = {
  indicator:string; title:string; unit:string; status:string; points:StatePoint[]
  cuts:number[]; labels:string[]; basis:string; limits:string; synced_at?:string
}
export type StateResponse = {
  name:string; economy:string; snapshot_id:string; rule_version:string; series:StateSeries[]
}

export async function loadStates(economy:string,snapshotId:string,signal:AbortSignal) {
  const data=await readSnapshot<StateResponse>(`/api/v2/indicator-states/${economy}`,snapshotId,signal)
  if(data.economy!==economy || !data.series.length) throw Error('评价对象或序列不符')
  return data
}
