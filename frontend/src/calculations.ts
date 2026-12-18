type Value = number | null

function finite(value: number): Value {
  return Number.isFinite(value) ? value : null
}

export function ratio100(value: Value, base: Value): Value {
  if (value == null || base == null || base <= 0) return null
  return finite(value / base * 100)
}

export function change(value: Value, base: Value): Value {
  const index = ratio100(value, base)
  return index == null ? null : index - 100
}

export function annualized(value: Value, base: Value, years: number): Value {
  const index = ratio100(value, base)
  if (index == null || index < 0 || years <= 0) return null
  return finite(((index / 100) ** (1 / years) - 1) * 100)
}

// Inputs and output are percentages. A rise in LCU/USD reduces the USD amount.
export function reconstruct(real: Value, prices: Value, exchange: Value): Value {
  if (real == null || prices == null || exchange == null || exchange <= -100) return null
  return finite(((1 + real / 100) * (1 + prices / 100) / (1 + exchange / 100) - 1) * 100)
}
