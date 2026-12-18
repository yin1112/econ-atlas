export type Unit = keyof typeof display
export type Point = { year: number; value: number | null; fallback?:boolean; source?:string; batch?:string }
export type Region = { code: string; name: string; note?: string; parent?: string }
export type Metric = { indicator: string; title: string; note: string; source: string; unit: Unit;
  economy_only?: boolean; upstream_date?: string | null }
export type Catalog = { regions: Region[]; indicators: Metric[]; snapshot_id?:string; refresh_required?:string[]; update_available?: boolean; sync_failed?: boolean; synced_at?: string | null }
export type Study = {
  policy?: string; window?: string
  region: string; year: number; base: number; reference: string
  peers: string[]; metric?: string; start?: number; end?: number
}
export type Series = Metric & { region: Region; synced_at: string | null; points: Point[]; status?: string }

const unscaled = (label: string) => ({ label, divisor: 1, digits: 2, color: '#3861ad' })

export const display = {
  '月': unscaled('月'),
  USD: { label: '万亿美元', divisor: 1e12, digits: 3, color: '#008774' },
  '%': { label: '%', divisor: 1, digits: 2, color: '#3861ad' },
  '人': { label: '百万人', divisor: 1e6, digits: 3, color: '#976221' },
  '现价美元/人': unscaled('现价美元/人'),
  '2015年不变美元/人': unscaled('2015年不变美元/人'),
  '2021年不变国际元/人': unscaled('2021年不变国际元/人'),
  '现价本币': { label: '万亿现价本币', divisor: 1e12, digits: 3, color: '#008774' },
  '不变价本币': { label: '万亿不变价本币', divisor: 1e12, digits: 3, color: '#3861ad' },
  '指数（基年各异）': unscaled('指数（基年各异）'),
  '指数（2010=100）': unscaled('指数（2010=100）'),
  '本币/美元': unscaled('本币/美元'),
  '基期=100': unscaled('基期=100'),
}

export async function fetchSeries(pairs: [string, string][], signal: AbortSignal, snapshot?: string | null): Promise<Series[]> {
  const data = await Promise.all(pairs.map(async ([indicator, code]) => {
    const response = await fetch(`/api/v2/series/${indicator}/${code}`, { signal })
    if (!response.ok) throw new Error('序列请求失败')
    return await response.json() as Series
  }))
  if (data.some(s => s.status !== 'not_applicable' &&
    s.synced_at !== (snapshot === undefined ? data[0].synced_at : snapshot))) throw new Error('数据快照不一致')
  return data
}

export function matches(region: Region, query: string) {
  return region.name.includes(query.trim()) || region.code.includes(query.trim().toUpperCase())
}

export function formatValue(value: number | null, unit: Unit) {
  if (value === null) return '—'
  const { divisor, digits } = display[unit]
  const scaled = value / divisor
  const rounded = scaled.toFixed(digits)
  return scaled !== 0 && Number(rounded) === 0 ? scaled.toPrecision(2) : rounded
}
