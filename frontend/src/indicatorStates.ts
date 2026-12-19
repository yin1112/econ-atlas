import { readSnapshot } from './snapshot'

export type StatePoint = {
  year:number; period:string; value:number|null; status:string; reason?:string
  state_code:string|null; previous_state:string|null; since:number|null; years_in_state:number|null
  delta_pp:number|null; direction:string|null; batch?:string; source?:string; fallback?:boolean
  break_before?:boolean
}
type Segment={start:number;end:number;count:number;label:string;end_reason:string}
export type StateSeries = {
  snapshot_id?:string; economy?:string
  segments:Segment[]
  indicator:string; title:string; unit:string; status:string; points:StatePoint[]
  cuts:number[]; labels:string[]; basis:string; limits:string; synced_at?:string
}
type TopicPoint = StatePoint & {
  observed_nominal?:number|null; residual?:number|null
  nominal_inputs?:{period:string;value:number;unit:string;source:string;batch:string;indicator:string}[]
  label:string; contribution:number|null; nominal:number|null
  evidence:{indicator:string;role:string;value:number|null;source?:string;batch?:string;direction?:string}[]
}
export type Topic = {
  segments:Segment[]
  id:string;title:string;basis:string;limits:string;next:string;points:TopicPoint[]
}
export type StateResponse = {
  topics:Topic[]
  name:string; economy:string; snapshot_id:string; rule_version:string; series:StateSeries[]
}

export function asSelected(segments:Segment[],year:number){
  return segments.filter(s=>s.start<=year).map(s=>s.end<year?s:{
    ...s,end:year,count:year-s.start+1,end_reason:'观察截止'
  }).reverse()
}

type Summary=Pick<StatePoint,'value'|'batch'|'state_code'|'year'> & {title:string}
type Baseline={version:string;snapshot:string;points:Map<string,Summary>;changes:string[]}
// Page memory only: never used to fill a new observation or extend a run.
const history=new Map<string,Baseline>()
export function compareSnapshot(data:StateResponse){
  const old=history.get(data.economy)
  const points=new Map<string,Summary>()
  const changes:string[]=[]
  const version=data.rule_version
  if(old && old.version!==version) changes.push(`评价口径变化：${old.version} → ${version}`)
  for(const row of data.series){
    for(const {year,value,batch,state_code} of row.points){
      const id=`${row.indicator}:${year}`
      points.set(id,{value,batch,state_code,year,title:row.title})
      if(!old || old.version!==version) continue
      const before=old.points.get(id)
      const name=`${row.title} ${year}`
      if(before?.value==null && value!=null) changes.push(`${name} 新增观测 ${value}%`)
      else if(before?.value!=null && value==null) changes.push(`${name} 证据中断`)
      else if(value!=null && before && before.value!==value)
        changes.push(`${name} 历史修订 ${before.value}% → ${value}%`)
    }
  }
  if(old?.version===version){
    for(const [id,previous] of old.points){
      if(previous.value!=null && !points.has(id)) changes.push(`${previous.title} ${previous.year} 证据中断`)
    }
  }
  if(!old) changes.push('仅当前快照')
  else if(!changes.length && old.snapshot===data.snapshot_id) return old.changes
  else if(!changes.length) changes.push('快照更新，原值无变化')
  history.set(data.economy,{version,snapshot:data.snapshot_id,points,changes})
  return changes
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

export function describeYear(response:StateResponse,indicator:string,year:number){
  const row=response.series.find(r=>r.indicator===indicator)!
  const p=at(row,year)
  if(!p?.since) return `${year} 年 · ${label(row,year)}`
  const start=p.previous_state==null ? `自 ${p.since} 年起有记录` :
    `${p.since} 年从「${row.labels[Number(p.previous_state)]}」转入「${row.labels[Number(p.state_code)]}」`
  return `${year} 年 · ${start} · ${label(row,year)}${p.direction?` · 指标较上年${p.direction}`:''}`
}

export function interval(cuts:number[],i:number){
  if(!i) return `< ${cuts[0]}%`
  if(i===cuts.length) return `≥ ${cuts[i-1]}%`
  return `[${cuts[i-1]}, ${cuts[i]})%`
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
  if(data.series.some(r=>(r.snapshot_id!=null && r.snapshot_id!==snapshotId) ||
    (r.economy!=null && r.economy!==economy))) throw Error('评价输入不一致')
  return data
}
