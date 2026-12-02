import { expect, test } from 'vitest'
import { visitedPrefCodes } from './prefectures.ts'

test('町の番号の頭 2 桁を、重なりなしで返す', () => {
  expect(visitedPrefCodes(['13112-経堂', '13112-赤堤', '14100-x', 'bad'])).toEqual(['13', '14'])
})

import { clearedTowns, groupTownsByPref, newlyCleared, prefBoxes, prefName, regionOf } from './prefectures.ts'

const tp = (id: string, name: string, clearedAt: number | null, lastAt = 0) =>
  ({ id, name, city: null, visited: 1, total: 5, clearedAt, completedAt: null, counting: false, lastAt })

test('県の名前と地方', () => {
  expect(prefName('13')).toBe('東京都')
  expect(prefName('01')).toBe('北海道')
  expect(prefName('99')).toBe('')
  expect(regionOf('13')).toBe('kanto')
  expect(regionOf('27')).toBe('kinki')
  expect(regionOf('47')).toBe('okinawa')
  expect(regionOf('xx')).toBe('chubu')
})

test('行った町を県ごとにまとめる（県の番号順、町は最近行った順）', () => {
  const g = groupTownsByPref([tp('27100-a', '梅田', null, 1), tp('13112-a', '経堂', 1, 5), tp('13112-b', '赤堤', null, 9)])
  expect(g.map((x) => [x.code, x.name, x.towns.map((t) => t.name)])).toEqual([
    ['13', '東京都', ['赤堤', '経堂']],
    ['27', '大阪府', ['梅田']],
  ])
})

test('クリアした町だけを、新しくクリアした順に', () => {
  const r = clearedTowns([tp('a', 'A', 10), tp('b', 'B', null), tp('c', 'C', 30)])
  expect(r.map((t) => t.name)).toEqual(['C', 'A'])
})

test('光る町: 前に見せた一覧に無いクリアだけ。最初の 1 回（一覧が無い）は光らせない', () => {
  const towns = [tp('a', 'A', 10), tp('b', 'B', 20), tp('c', 'C', null)]
  expect(newlyCleared(towns, null)).toEqual([])
  expect(newlyCleared(towns, ['a'])).toEqual(['b'])
  expect(newlyCleared(towns, ['a', 'b'])).toEqual([])
})

test('県の四角: 飛び地があっても、いちばん大きい島の四角', () => {
  const sq = (x: number, y: number, s: number) => [[[x, y], [x + s, y], [x + s, y + s], [x, y + s], [x, y]]]
  const fc = {
    features: [
      { properties: { code: '13' }, geometry: { type: 'MultiPolygon', coordinates: [sq(139, 35, 1), sq(142, 27, 0.1)] } },
      { properties: { code: '01' }, geometry: { type: 'Polygon', coordinates: sq(141, 43, 2) } },
    ],
  }
  const m = prefBoxes(fc)
  expect(m.get('13')).toEqual([139, 35, 140, 36])
  expect(m.get('01')).toEqual([141, 43, 143, 45])
  expect(prefBoxes(null).size).toBe(0)
})
