import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { fakeControl, isFakeWalkEnabled, saveFakePos, startFakeWalk, storedFakePos } from './fakeWalk.ts'

beforeEach(() => {
  vi.stubEnv('VITE_DEVTOOLS', '1')
  vi.useFakeTimers()
  sessionStorage.clear()
})
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllEnvs()
})

test('遊び場の場所が無ければ今までどおり（?fake が無ければ使わない）', () => {
  expect(storedFakePos()).toBeNull()
  expect(isFakeWalkEnabled('', false, 'mogumo-go.vercel.app')).toBe(false)
  expect(fakeControl()).toBeNull()
})

test('場所を選ぶと歩いたふりが入り、そこから始まり、外から飛べて、十字で動く', () => {
  saveFakePos({ lat: 35, lng: 139 })
  expect(isFakeWalkEnabled('', false, 'mogumo-go.vercel.app')).toBe(true)
  const fixes: { lat: number; lng: number }[] = []
  const stop = startFakeWalk((f) => fixes.push(f), { lat: 0, lng: 0 })
  vi.advanceTimersByTime(1000)
  expect(fixes.at(-1)).toMatchObject({ lat: 35, lng: 139 }) // 動かないでその場にいる
  fakeControl()!.teleport({ lat: 43, lng: 141 })
  vi.advanceTimersByTime(1000)
  expect(fixes.at(-1)).toMatchObject({ lat: 43, lng: 141 })
  fakeControl()!.setMove([1, 0], true)
  vi.advanceTimersByTime(1000)
  expect(fixes.at(-1)!.lat).toBeGreaterThan(43)
  expect(storedFakePos()!.lat).toBeGreaterThan(43) // 読み直しても同じ場所
  stop()
  expect(fakeControl()).toBeNull()
})

test('VITE_DEVTOOLS が 1 でなければ、保存してあっても使わない', () => {
  saveFakePos({ lat: 35, lng: 139 })
  vi.stubEnv('VITE_DEVTOOLS', '')
  expect(storedFakePos()).toBeNull()
})
