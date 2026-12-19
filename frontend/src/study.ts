import type { Region, Study } from './metrics'

export function initialStudy(): Study {
  return { region:'CHN', year:2024, policy:'fixed', base:2015, reference:'WLD', peers:[], window:'5' }
}

export function requiresEconomy(code:string, regions:Region[]):boolean {
  return !regions.some(r => r.code === code && r.parent && r.parent !== 'WLD')
}

export type EvidenceTarget = {
  indicator:string; economy:string; period:string; batch:string; snapshotId:string
}
