import { describe, expect, it } from 'vitest'
import { cellsInCircle } from '../../../src/fog/domain/grid.ts'
import { distanceMeters } from '../../../src/map/domain/geo.ts'
import { CHECKIN_M, CLEAR_M, MATCH_M, activeHints, altForMapId, altHpFor, cellsAround, acceptHpCheckin, closestM, distanceM, findPoi, parseMapId, poiFromExtraRow, jstDay, tileXY, tilesToTry } from './core.ts'
import type { ActiveHintRow } from './core.ts'

const sortCells = (c: [number, number][]) => [...c].sort((a, b) => a[0] - b[0] || a[1] - b[1])

describe('cellsAround', () => {
  it('クライアントの cellsInCircle と同じセル', () => {
    for (const [lat, lng] of [[35.6909, 139.7003], [34.7, 135.5], [43.06, 141.35]]) {
      const client = cellsInCircle({ lat, lng }, 200).map((c): [number, number] => [c.x, c.y])
      expect(sortCells(cellsAround(lat, lng, CLEAR_M))).toEqual(sortCells(client))
    }
  })
})

describe('distanceM / CHECKIN_M', () => {
  const o = { lat: 35.6909, lng: 139.7003 }
  const north = (m: number) => ({ lat: o.lat + m / 111195, lng: o.lng })
  it('geo.ts と同じ距離', () => {
    expect(distanceM(o, north(300))).toBeCloseTo(distanceMeters(o, north(300)), 6)
  })
  it('49.9m は範囲内、50.1m は範囲外', () => {
    expect(distanceM(o, north(49.9)) <= CHECKIN_M).toBe(true)
    expect(distanceM(o, north(50.1)) <= CHECKIN_M).toBe(false)
  })
})

describe('jstDay', () => {
  it('JST 0時で切る', () => {
    expect(jstDay(new Date('2026-11-06T14:59:59Z'))).toBe('2026-11-06')
    expect(jstDay(new Date('2026-11-06T15:00:00Z'))).toBe('2026-11-07')
  })
})

describe('tileXY', () => {
  it('標準のスリッピーマップ式', () => {
    expect(tileXY(35.6909, 139.7003, 14)).toEqual({ x: 14549, y: 6451 })
  })
})

describe('tilesToTry', () => {
  it('タイルの真ん中なら1枚だけ', () => {
    // 14549,6451 の中心付近
    const t = tileXY(35.6909, 139.7003, 14)
    const r = tilesToTry(35.6909, 139.7003, 14, 60)
    expect(r).toHaveLength(1)
    expect(r[0]).toEqual(t)
  })
  it('西端から 60m 以内なら西隣も試す', () => {
    const lng = (14549 / 2 ** 14) * 360 - 180 // 西端
    const r = tilesToTry(35.6909, lng + 30 / (111195 * Math.cos((35.6909 * Math.PI) / 180)), 14, 60)
    expect(r[0]).toEqual({ x: 14549, y: expect.any(Number) })
    expect(r.some((t) => t.x === 14548)).toBe(true)
    expect(r.some((t) => t.x === 14550)).toBe(false)
  })
  it('四隅なら斜めも含む', () => {
    const lng = (14549 / 2 ** 14) * 360 - 180
    const n = Math.PI - (2 * Math.PI * 6451) / 2 ** 14
    const lat = (Math.atan(Math.sinh(n)) * 180) / Math.PI
    const r = tilesToTry(lat - 0.0001, lng + 0.0001, 14, 60)
    expect(r).toHaveLength(4)
  })
})

describe('findPoi', () => {
  const fs = [
    { id: 123, name: 'カフェA', subclass: 'cafe', lng: 139.7, lat: 35.69 },
    { id: 456, name: 'P', subclass: 'parking', lng: 139.7, lat: 35.69 },
    { id: '789', name: 'ラーメン', subclass: 'restaurant', lng: 139.71, lat: 35.7 },
    { id: 55, name: '', subclass: 'cafe', lng: 1, lat: 1 },
  ]
  it('osm:123 を見つける', () => {
    expect(findPoi(fs, 'osm:123')).toEqual({ name: 'カフェA', subclass: 'cafe', lng: 139.7, lat: 35.69 })
    expect(findPoi(fs, 'osm:789')?.name).toBe('ラーメン')
  })
  it('飲食店でないものは無視', () => {
    expect(findPoi(fs, 'osm:456')).toBeNull()
  })
  it('同じ id の parking は飛ばし、後ろの飲食店を返す', () => {
    const dup = [
      { id: 7, name: 'P', subclass: 'parking', lng: 1, lat: 1 },
      { id: 7, name: '店', subclass: 'cafe', lng: 2, lat: 3 },
    ]
    expect(findPoi(dup, 'osm:7')).toEqual({ name: '店', subclass: 'cafe', lng: 2, lat: 3 })
  })
  it('名前なし・未知の id・osm: でない id は null', () => {
    expect(findPoi(fs, 'osm:55')).toBeNull()
    expect(findPoi(fs, 'osm:999')).toBeNull()
    expect(findPoi(fs, 'hp:123')).toBeNull()
  })
})

describe('closestM / parseMapId（合体した店の 50m 判定）', () => {
  const me = { lat: 35, lng: 139 }
  const north = (m: number) => ({ lat: 35 + m / 111195, lng: 139 })
  it('一番近い場所までの距離を返す', () => {
    // ホットペッパーの位置は 80m、地図の点は 20m → 20m で通る
    const d = closestM(me, [north(80), north(20)])
    expect(d).toBeCloseTo(20, 0)
    expect(d <= CHECKIN_M).toBe(true)
  })
  it('どちらも遠ければ近い方（丸めて返す値）が 50m を超える', () => {
    const d = closestM(me, [north(80), north(60)])
    expect(Math.round(d)).toBe(60)
    expect(d > CHECKIN_M).toBe(true)
  })
  it('場所が無ければ Infinity', () => {
    expect(closestM(me, [])).toBe(Infinity)
  })
  it('map_id は osm:<数字> だけ通す', () => {
    expect(parseMapId('osm:123')).toBe('osm:123')
    for (const v of ['osm:', 'osm:1a', 'hp:1', 'osm:1 ', 12, null, {}]) expect(parseMapId(v)).toBeNull()
  })
})

describe('acceptHpCheckin', () => {
  it('ホットペッパーの位置から 50m 以内ならそのまま通る', () => {
    expect(acceptHpCheckin({ dHp: 30, dPoi: null, poiToShop: null })).toEqual({ ok: true, distance: 30 })
  })
  it('点が店から遠い（別の店の点）なら、点のそばにいても断る', () => {
    const r = acceptHpCheckin({ dHp: 300, dPoi: 5, poiToShop: 295 })
    expect(r.ok).toBe(false)
    expect(r.distance).toBe(300)
  })
  it('点が店から 40m 以内で、点から 50m 以内なら通る', () => {
    expect(acceptHpCheckin({ dHp: 80, dPoi: 20, poiToShop: MATCH_M })).toEqual({ ok: true, distance: 20 })
  })
  it('どちらも外れたら、使える中で小さい方の距離で断る', () => {
    expect(acceptHpCheckin({ dHp: 90, dPoi: 70, poiToShop: 30 })).toEqual({ ok: false, distance: 70 })
    expect(acceptHpCheckin({ dHp: 90, dPoi: null, poiToShop: null })).toEqual({ ok: false, distance: 90 })
  })
})

describe('気配の店の照合（activeHints / altForMapId / altHpFor）', () => {
  const o = { lat: 35.6909, lng: 139.7003 }
  const north = (m: number) => ({ lat: o.lat + m / 111195, lng: o.lng })
  const row = (shop_id: string, generation: number, done: string | null = null, shop: ActiveHintRow['shop'] = null): ActiveHintRow =>
    ({ shop_id, generation, completed_checkin_id: done, shop })

  it('activeHints: 一番大きい generation の未達成の行だけ', () => {
    const rows = [row('hp:A', 1), row('osm:9', 1), row('hp:B', 2), row('hp:C', 2, 'c1')]
    expect(activeHints(rows).map((r) => r.shop_id)).toEqual(['hp:B'])
    expect(activeHints([])).toEqual([])
  })

  it('altForMapId: 今の組の未達成の osm:Y だけ true', () => {
    expect(altForMapId(activeHints([row('osm:9', 1), row('hp:B', 1)]), 'osm:9')).toBe(true)
    expect(altForMapId(activeHints([row('osm:9', 1), row('hp:B', 2)]), 'osm:9')).toBe(false) // 作り直す前の組
    expect(altForMapId(activeHints([row('osm:9', 1)]), null)).toBe(false)
  })

  it('altHpFor: hp の気配で、40m 以内かつ同じ名前のときだけ', () => {
    const hint = row('hp:X', 1, null, { name: 'ラーメン一郎 新宿店', ...o })
    expect(altHpFor([hint], { name: '一郎', ...north(30) })).toBe('hp:X')
    expect(altHpFor([hint], { name: '二郎', ...north(30) })).toBeNull()
    expect(altHpFor([hint], { name: '一郎', ...north(45) })).toBeNull()
    expect(altHpFor([row('osm:5', 1, null, { name: '一郎', ...o })], { name: '一郎', ...north(10) })).toBeNull()
    expect(altHpFor([row('hp:Y', 1, null, null)], { name: '一郎', ...o })).toBeNull()
  })
})

describe('追加のお店（osmx:）', () => {
  const row = { shop_id: 'osmx:n12818712643', name: '亀屋', lat: 35.6477, lng: 139.6325, osm_tag: 'pastry' }
  it('parseMapId は osmx:n・osmx:w も通し、形の違うものは通さない', () => {
    expect(parseMapId('osmx:n12818712643')).toBe('osmx:n12818712643')
    expect(parseMapId('osmx:w5')).toBe('osmx:w5')
    for (const v of ['osmx:5', 'osmx:x5', 'osmx:n', 'osm:n5', 'osmx:n5 ', 5, null]) expect(parseMapId(v)).toBeNull()
  })
  it('poiFromExtraRow は表の行から、タイルの点と同じ形の答えを返す', () => {
    expect(poiFromExtraRow(row, 'osmx:n12818712643')).toEqual({ name: '亀屋', subclass: 'pastry', lng: 139.6325, lat: 35.6477 })
  })
  it('番号が違う・知らない種類・名前なし・行なしは null（アプリの言う位置は使わない）', () => {
    expect(poiFromExtraRow(row, 'osmx:n1')).toBeNull()
    expect(poiFromExtraRow({ ...row, osm_tag: 'tea' }, row.shop_id)).toBeNull()
    expect(poiFromExtraRow({ ...row, name: '' }, row.shop_id)).toBeNull()
    expect(poiFromExtraRow(null, row.shop_id)).toBeNull()
    expect(poiFromExtraRow(row, 'osm:1')).toBeNull()
  })
})
