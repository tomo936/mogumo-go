import { act, renderHook } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { useCountUp } from './useCountUp.ts'

const media = (reduce: boolean) =>
  vi.stubGlobal('matchMedia', (q: string) => ({ matches: reduce && q.includes('reduce'), addEventListener() {}, removeEventListener() {} }))
afterEach(() => vi.unstubAllGlobals())

test('視差効果を減らす: 目標の値にすぐ変わる（数え上がらない）', () => {
  media(true)
  const { result, rerender } = renderHook(({ n }) => useCountUp(n), { initialProps: { n: 0 } })
  rerender({ n: 7 })
  expect(result.current).toBe(7)
})

test('ふつう: 日付を変えた直後は途中の値で、300ms 後に目標へ着く', async () => {
  media(false)
  vi.useFakeTimers()
  let now = 0
  vi.spyOn(performance, 'now').mockImplementation(() => now)
  vi.stubGlobal('requestAnimationFrame', (cb: (t: number) => void) => setTimeout(() => cb(now), 16) as unknown as number)
  vi.stubGlobal('cancelAnimationFrame', (id: number) => clearTimeout(id))
  const { result, rerender } = renderHook(({ n, d }) => useCountUp(n, d), { initialProps: { n: 0, d: 1 } })
  rerender({ n: 100, d: 2 })
  expect(result.current).toBe(0)
  await act(async () => { now = 100; vi.advanceTimersByTime(20) })
  expect(result.current).toBeGreaterThan(0)
  expect(result.current).toBeLessThan(100)
  await act(async () => { now = 400; vi.advanceTimersByTime(20) })
  expect(result.current).toBe(100)
  vi.useRealTimers()
})

test('読み込みで値が入っただけ（日付は同じ）なら、0 から数え上がらずにすぐ出す', () => {
  media(false)
  const { result, rerender } = renderHook(({ n, d }) => useCountUp(n, d), { initialProps: { n: 0, d: 1 } })
  rerender({ n: 22, d: 1 })
  expect(result.current).toBe(22)
})
