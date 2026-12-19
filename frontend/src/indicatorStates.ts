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
type TopicPoint = StatePoint & {
  label:string; contribution:number|null; nominal:number|null
  evidence:{indicator:string;role:string;value:number|null;source?:string;batch?:string;direction?:string}[]
}
export type Topic = {
  id:string;title:string;basis:string;limits:string;next:string;points:TopicPoint[]
}
export type StateResponse = {
  topics:Topic[]
  name:string; economy:string; snapshot_id:string; rule_version:string; series:StateSeries[]
}

export const colors=['#9681cf','#64a5df','#4ab49d','#eab344','#e6795a']
export type WindowSize=10|15|'all'
export function visibleYears(rows:StateSeries[],studyYear:number,window:WindowSize){
  const end=Math.max(studyYear,...rows.flatMap(r=>r.points.filter(p=>p.value!=null).map(p=>p.year)))
  const start=window==='all'?2000:Math.max(2000,end-window+1)
  return Array.from({length:end-start+1},(_,i)=>start+i)
}

export function reading(row:StateSeries,year:number){
  const value=at(row,year)?.value
  return [value==null?'':`${numberText(value,row.cuts)}%`,label(row,year)].filter(Boolean).join(' ')
}
export function numberText(value:number,cuts:number[]=[]){
  const rounded=value.toFixed(2)
  return [0,...cuts].some(c=>Number(rounded)===c && value!==c) ? String(value) : rounded
}
export function at(row:StateSeries, year:number){
  return row.points.find(p=>p.year===year)
}
export function label(row:StateSeries, year:number){
  const p=at(row,year)
  if(p?.state_code!=null) return p.value===0?'持平':row.labels[Number(p.state_code)]
  const gaps:Record<string,string>={not_applicable:'不适用',uncovered:'未覆盖',not_synced:'未同步'}
  return gaps[row.status] ?? p?.reason ?? '当年缺值'
}

export async function loadStates(economy:string,snapshotId:string,signal:AbortSignal) {
  const data=await readSnapshot<StateResponse>(`/api/v2/indicator-states/${economy}`,snapshotId,signal)
  if(data.economy!==economy || !data.series.length) throw Error('评价对象或序列不符')
  return data
}
