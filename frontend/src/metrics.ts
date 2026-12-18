export type Unit = 'USD' | '%'
export type Point = { year: number; value: number | null }

export const display = {
  USD: { label: '万亿美元', divisor: 1e12, digits: 3, color: '#008774' },
  '%': { label: '%', divisor: 1, digits: 2, color: '#3861ad' },
}

export function formatValue(value: number | null, unit: Unit) {
  if (value === null) return '—'
  const { divisor, digits } = display[unit]
  const scaled = value / divisor
  const rounded = scaled.toFixed(digits)
  return scaled !== 0 && Number(rounded) === 0 ? scaled.toPrecision(2) : rounded
}
