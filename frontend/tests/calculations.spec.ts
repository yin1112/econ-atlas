import { test, expect } from '@playwright/test'

test('端点增长按实际年距复合，比重与基期指数保留有效零值', async () => {
  const { change, annualized, ratio100 } = await import('../src/calculations')
  expect(change(121, 100)).toBeCloseTo(21)
  expect(annualized(121, 100, 2)).toBeCloseTo(10)
  expect(annualized(121, 100, 0)).toBeNull()
  expect(ratio100(30, 120)).toBe(25)
  expect(ratio100(120, 100)).toBe(120)
  expect(ratio100(0, 120)).toBe(0)
  expect(change(0, 100)).toBe(-100)
  expect(change(1, null)).toBeNull()
  expect(change(1, 0)).toBeNull()
})

test('本币每美元升高压低折算值，负通胀、缺失和零分母分别处理', async () => {
  const { reconstruct } = await import('../src/calculations')
  expect(reconstruct(0, 0, 25)).toBeCloseTo(-20)
  expect(reconstruct(10, -5, 0)).toBeCloseTo(4.5)
  expect(reconstruct(1, null, 10)).toBeNull()
  expect(reconstruct(2, 3, -100)).toBeNull()
})
