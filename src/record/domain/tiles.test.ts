import { expect, test } from 'vitest'
import type { VisitEntry } from './timeline.ts'
import { countUpValue, tileValues } from './tiles.ts'

const jst = (s: string) => Date.parse(`${s.replace(' ', 'T')}:00+09:00`)
const v = (shopId: string, when: string, o: Partial<VisitEntry> = {}): VisitEntry => ({
  shopId, name: `店${shopId}`, kind: 'ramen', photoUrl: null, day: when.slice(0, 10), at: jst(when),
  lat: 35, lng: 139, wasHint: false, mysteryHint: false, ...o,
})

test('countUpValue: 0 から目標まで 300ms で数え上がる（最後はぴったり）', () => {
  expect(countUpValue(0, 10, 0, 300)).toBe(0)
  expect(countUpValue(0, 10, 150, 300)).toBeGreaterThan(5) // ゆっくり止まる曲線
  expect(countUpValue(0, 10, 300, 300)).toBe(10)
  expect(countUpValue(4, 2, 300, 300)).toBe(2)
})

test('tileValues: 町の数・実績の数・その日のチェックイン数', () => {
  const list = [v('A', '2026-11-06 09:00'), v('A', '2026-11-06 10:00'), v('B', '2026-11-05 09:00')]
  expect(tileValues({ clearedTowns: 4, badges: 1, visits: list, at: jst('2026-11-06 12:00') })).toEqual({ towns: 4, badges: 1, visits: 2 })
  expect(tileValues({ clearedTowns: 4, badges: 1, visits: list, at: jst('2026-11-07 12:00') }).visits).toBe(0)
})
