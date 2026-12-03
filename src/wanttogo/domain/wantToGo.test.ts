import { describe, expect, it } from 'vitest'
import type { Shop } from '../../shops/domain/shop.ts'
import {
  WANT_LIMIT, addItem, fromRow, idSet, isWanted, isWantShopId, itemFromShop, itemToShop, removeItem, removeVisited, sortedWithDistance,
} from './wantToGo.ts'
import type { WantItem } from './wantToGo.ts'

const shop = (extra: Partial<Shop> = {}): Shop => ({ id: 'hp:J001', name: 'らーめん太郎', lat: 35.65, lng: 139.63, kind: 'ramen', details: null, mapId: null, ...extra })
const item = (id: string, at: string, extra: Partial<WantItem> = {}): WantItem => ({ shopId: id, name: id, kind: 'ramen', lat: 35.65, lng: 139.63, createdAt: at, ...extra })

describe('isWantShopId', () => {
  it('hp / osm / osmx の id だけ通す（SQL の check と同じ）', () => {
    for (const id of ['hp:J001', 'osm:120197635761', 'osmx:n123', 'osmx:w9']) expect(isWantShopId(id)).toBe(true)
    for (const id of ['', 'hp:', 'x:1', 'hp:a b', `hp:${'a'.repeat(41)}`]) expect(isWantShopId(id)).toBe(false)
  })
})

describe('fromRow', () => {
  const ok = { shop_id: 'hp:J001', name: 'A', kind: 'ramen', lat: 35.6, lng: 139.6, created_at: '2026-12-01T00:00:00Z' }
  it('正しい行を読む', () => {
    expect(fromRow(ok)).toEqual({ shopId: 'hp:J001', name: 'A', kind: 'ramen', lat: 35.6, lng: 139.6, createdAt: '2026-12-01T00:00:00Z' })
  })
  it('壊れた行・知らない種類は捨てる（種類は「その他」に直さず null）', () => {
    expect(fromRow(null)).toBeNull()
    expect(fromRow({ ...ok, shop_id: 5 })).toBeNull()
    expect(fromRow({ ...ok, lat: 'x' })).toBeNull()
    expect(fromRow({ ...ok, kind: 'nazo' })).toBeNull()
  })
})

describe('itemFromShop / itemToShop', () => {
  it('お店から行を作り、お店に戻せる', () => {
    const i = itemFromShop(shop(), new Date('2026-12-03T00:00:00Z'))
    expect(i).toEqual({ shopId: 'hp:J001', name: 'らーめん太郎', kind: 'ramen', lat: 35.65, lng: 139.63, createdAt: '2026-12-03T00:00:00.000Z' })
    expect(itemToShop(i)).toEqual(shop())
  })
  it('名前は 80 文字までに切る', () => {
    expect(itemFromShop(shop({ name: 'あ'.repeat(100) }), new Date()).name).toHaveLength(80)
  })
})

describe('addItem / removeItem', () => {
  it('新しい順に先頭へ入れ、同じ店は 1 つのまま', () => {
    const a = item('hp:A', '2026-12-01T00:00:00Z')
    const b = item('hp:B', '2026-12-02T00:00:00Z')
    expect(addItem([a], b)!.map((x) => x.shopId)).toEqual(['hp:B', 'hp:A'])
    expect(addItem([a, b], a)).toHaveLength(2)
  })
  it('上限（500）を超える入れ方は断る（null）', () => {
    const full = Array.from({ length: WANT_LIMIT }, (_, i) => item(`hp:${i}`, '2026-12-01T00:00:00Z'))
    expect(addItem(full, item('hp:new', '2026-12-02T00:00:00Z'))).toBeNull()
    expect(addItem(full, full[0])).toHaveLength(WANT_LIMIT) // もう入っている店は断らない
  })
  it('外す', () => {
    const a = item('hp:A', '2026-12-01T00:00:00Z')
    expect(removeItem([a], 'hp:A')).toEqual([])
    expect(removeItem([a], 'hp:Z')).toEqual([a])
  })
})

describe('isWanted（合体した店は hp: でも osm: でも当たる）', () => {
  const ids = idSet([item('osm:1', '2026-12-01T00:00:00Z')])
  it('id か mapId が入っていれば当たり', () => {
    expect(isWanted(ids, { id: 'osm:1', mapId: null })).toBe(true)
    expect(isWanted(ids, { id: 'hp:J1', mapId: 'osm:1' })).toBe(true)
    expect(isWanted(ids, { id: 'hp:J2', mapId: null })).toBe(false)
  })
})

describe('removeVisited', () => {
  it('行った店（id でも mapId でも）の行を、外す id として返す', () => {
    const items = [item('hp:A', '2026-12-01T00:00:00Z'), item('osm:9', '2026-12-01T00:00:00Z'), item('hp:C', '2026-12-01T00:00:00Z')]
    expect(removeVisited(items, new Set(['hp:A', 'osm:9']))).toEqual(['hp:A', 'osm:9'])
    expect(removeVisited(items, new Set())).toEqual([])
  })
})

describe('sortedWithDistance', () => {
  it('新しく入れた順に、いまの場所からの距離を付ける（場所が無ければ null）', () => {
    const a = item('hp:A', '2026-12-01T00:00:00Z', { lat: 35.65, lng: 139.63 })
    const b = item('hp:B', '2026-12-02T00:00:00Z', { lat: 35.651, lng: 139.63 })
    const rows = sortedWithDistance([a, b], { lat: 35.65, lng: 139.63 })
    expect(rows.map((r) => r.item.shopId)).toEqual(['hp:B', 'hp:A'])
    expect(Math.round(rows[0].distanceM ?? -1)).toBe(111)
    expect(rows[1].distanceM).toBe(0)
    expect(sortedWithDistance([a], null)[0].distanceM).toBeNull()
  })
})

describe('distanceText', () => {
  it('1km 未満は m、以上は km', async () => {
    const { distanceText } = await import('./wantToGo.ts')
    expect(distanceText(0)).toBe('0m')
    expect(distanceText(320.4)).toBe('320m')
    expect(distanceText(999.6)).toBe('1000m')
    expect(distanceText(1250)).toBe('1.3km')
  })
})
