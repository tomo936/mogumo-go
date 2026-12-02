import { expect, test } from 'vitest'
import type { VisitEntry } from './timeline.ts'
import { countUpValue, routeOf, routeUpTo, tileValues } from './route.ts'

const jst = (s: string) => Date.parse(`${s.replace(' ', 'T')}:00+09:00`)
const v = (shopId: string, when: string, o: Partial<VisitEntry> = {}): VisitEntry => ({
  shopId, name: `店${shopId}`, kind: 'ramen', photoUrl: null, day: when.slice(0, 10), at: jst(when),
  lat: 35, lng: 139, wasHint: false, mysteryHint: false, ...o,
})

test('routeOf: その日のチェックインを時刻の順につなぐ（入力の順に関係なく。前後の日は入れない）', () => {
  const list = [
    v('C', '2026-11-06 15:40', { lat: 35.03, lng: 139.03 }),
    v('X', '2026-11-05 10:00', { lat: 9, lng: 9 }),
    v('A', '2026-11-06 09:00', { lat: 35.01, lng: 139.01 }),
    v('B', '2026-11-06 12:10', { lat: 35.02, lng: 139.02 }),
  ]
  expect(routeOf(list, jst('2026-11-06 20:00'))).toEqual([
    [139.01, 35.01],
    [139.02, 35.02],
    [139.03, 35.03],
  ])
})

test('routeOf: 位置の無い訪問は飛ばす。続けて同じ場所なら 1 点', () => {
  const list = [v('A', '2026-11-06 09:00'), v('A', '2026-11-06 10:00'), v('N', '2026-11-06 11:00', { lat: null, lng: null })]
  expect(routeOf(list, jst('2026-11-06 20:00'))).toEqual([[139, 35]])
})

test('routeUpTo: 線を 0〜1 の分だけ引く（途中の点は補う）', () => {
  const pts: [number, number][] = [[0, 0], [10, 0], [10, 10]]
  expect(routeUpTo(pts, 0)).toEqual([[0, 0]])
  expect(routeUpTo(pts, 0.25)).toEqual([[0, 0], [5, 0]])
  expect(routeUpTo(pts, 0.75)).toEqual([[0, 0], [10, 0], [10, 5]])
  expect(routeUpTo(pts, 1)).toEqual(pts)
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
