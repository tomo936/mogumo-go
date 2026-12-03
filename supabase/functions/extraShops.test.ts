// 追加のお店（SQL 0020）のしくみ全体の確かめ。経堂の亀屋・浅草の九重（OSM の shop=pastry。地図のタイルには入っていない）が
// 地図・図鑑・チェックインの候補・町の数に入ること。座標は 2026-11-28 に Overpass で見た位置のおおよその値。
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { mergeShops } from '../../src/shops/domain/merge.ts'
import { dropExtrasInMap } from '../../src/shops/domain/merge.ts'
import { extraTileKeys } from '../../src/shops/domain/extraTiles.ts'
import { shopsFromExtraRows } from '../../src/shops/infra/mapShops.ts'
import { isMapShopId } from '../../src/shops/domain/mapShopId.ts'
import { kindFromMap } from '../../src/shops/domain/kind.ts'
import { rowsFromOverpass, tileOf } from '../../scripts/extra-shops/lib.ts'
import { poiFromExtraRow, closestM, CHECKIN_M } from './checkin/core.ts'
import { extraInTown, judge, progress } from './towns/core.ts'
import type { Geometry } from './towns/core.ts'
import { rowsFromExtra } from './shops-osm/core.ts'

const KAMEYA = { type: 'node', id: 12818712643, lat: 35.6477, lon: 139.6325, tags: { shop: 'pastry', name: '亀屋' } }
const KOKONOE = { type: 'node', id: 10314175806, lat: 35.7147, lon: 139.7966, tags: { shop: 'pastry', name: '九重' } }
// Overpass の返事 → 表の行（台本）→ 以降の 5 か所
const table = rowsFromOverpass({ elements: [KAMEYA, KOKONOE] })

describe('経堂の亀屋・浅草の九重', () => {
  it('台本の行: osmx:n<番号>・pastry・タイル番号つき', () => {
    expect(table.map((r) => r.shop_id)).toEqual(['osmx:n10314175806', 'osmx:n12818712643'])
    expect(table.every((r) => r.osm_tag === 'pastry')).toBe(true)
  })

  it('地図: RPC の返事（タイルで引く）から cake（スイーツ）のお店として出る', () => {
    const rpc = (tiles: string[]) => table.filter((r) => tiles.includes(r.tile14)).map(({ shop_id, name, lat, lng, osm_tag }) => ({ shop_id, name, lat, lng, osm_tag }))
    const kyodo = shopsFromExtraRows(rpc(extraTileKeys({ lat: 35.6477, lng: 139.6325 }, 1000)))
    expect(kyodo.map((s) => [s.id, s.name, s.kind])).toEqual([['osmx:n12818712643', '亀屋', 'cake']])
    const asakusa = shopsFromExtraRows(rpc(extraTileKeys({ lat: 35.7147, lng: 139.7966 }, 1000)))
    expect(asakusa.map((s) => [s.id, s.name, s.kind])).toEqual([['osmx:n10314175806', '九重', 'cake']])
    // タイルのお店（osm:）と合わせても 1 軒ずつ、ホットペッパーとも合体できる形（地図の店の id）
    const merged = mergeShops([...dropExtrasInMap(kyodo, []), { id: 'osm:5', name: 'ラーメン', lat: 35.6478, lng: 139.6326, kind: 'ramen', details: null, mapId: null }], [])
    expect(merged.map((s) => s.id)).toEqual(['osmx:n12818712643', 'osm:5'])
    expect(merged.every((s) => isMapShopId(s.id))).toBe(true)
  })

  it('図鑑: shops-osm が shops の行にし、図鑑は genre_name pastry から cake にする', () => {
    const rows = rowsFromExtra(table, '2026-12-03T00:00:00.000Z')
    expect(rows.map((r) => r.shop_id)).toEqual(['osmx:n10314175806', 'osmx:n12818712643'])
    expect(rows.map((r) => kindFromMap(r.genre_name, r.name))).toEqual(['cake', 'cake'])
    expect(rows.every((r) => isMapShopId(r.shop_id))).toBe(true)
  })

  it('チェックインの候補: 表の位置で 50m 以内なら通る（アプリの言う位置は使わない）', () => {
    const row = table[1]
    const poi = poiFromExtraRow(row, row.shop_id)
    expect(poi).not.toBeNull()
    const near = { lat: 35.6477 + 30 / 111195, lng: 139.6325 }
    const far = { lat: 35.6477 + 80 / 111195, lng: 139.6325 }
    expect(closestM(near, [poi!]) <= CHECKIN_M).toBe(true)
    expect(closestM(far, [poi!]) <= CHECKIN_M).toBe(false)
    expect(poiFromExtraRow(row, 'osmx:n1')).toBeNull() // 番号をすり替えても通らない
  })

  it('町の数: 経堂のあたりの町に亀屋が 1 軒増え、分母だけ増える', () => {
    const town: Geometry = { type: 'Polygon', coordinates: [[[139.62, 35.64], [139.64, 35.64], [139.64, 35.66], [139.62, 35.66], [139.62, 35.64]]] }
    const found = extraInTown(table, town)
    expect(found.map((s) => s.name)).toEqual(['亀屋']) // 浅草の九重は別の町
    const list = [{ id: 'osm:1', name: 'ラーメン', lat: 35.65, lng: 139.63 }]
    const visited = list
    expect(progress(list, visited)).toEqual({ visited: 1, total: 1 })
    expect(progress([...list, ...found], visited)).toEqual({ visited: 1, total: 2 })
    expect(judge(progress([...list, ...found], visited))).toEqual({ clear: true, complete: false })
    expect(tileOf(35.6477, 139.6325)).toBe(table[1].tile14)
  })
})

describe('SQL 0020', () => {
  const sql = readFileSync('supabase/migrations/0020_extra_shops.sql', 'utf8')
  it('表: 行レベルセキュリティ・shop_id の形・タイルの索引', () => {
    expect(sql).toMatch(/alter table public\.extra_shops enable row level security/)
    expect(sql).toContain("check (shop_id ~ '^osmx:[nw][0-9]+$')")
    expect(sql).toContain('create index if not exists extra_shops_tile14_idx')
    for (const col of ['name', 'lat', 'lng', 'osm_tag', 'tile14', 'updated_at']) expect(sql).toMatch(new RegExp(`\\n  ${col}\\s`))
  })
  it('読めるのはログインした人の select だけ、書けるのは service_role だけ', () => {
    expect(sql).toMatch(/create policy extra_shops_select on public\.extra_shops for select to authenticated/)
    expect(sql).toMatch(/revoke all on table public\.extra_shops from public, anon, authenticated;/)
    expect(sql).toMatch(/grant select on table public\.extra_shops to authenticated;/)
    expect(sql).toMatch(/grant select, insert, update, delete on table public\.extra_shops to service_role;/)
    expect(sql).not.toMatch(/for (insert|update|delete|all)/)
    expect(sql).not.toMatch(/to anon/)
  })
  it('RPC: security definer・search_path 空・authenticated だけ', () => {
    const fn = sql.slice(sql.indexOf('create or replace function public.extra_shops_in_tiles'))
    expect(fn).toMatch(/security definer/)
    expect(fn).toMatch(/set search_path = ''/)
    expect(fn).toMatch(/revoke all on function public\.extra_shops_in_tiles\(text\[\]\) from public, anon, authenticated;/)
    expect(fn).toMatch(/grant execute on function public\.extra_shops_in_tiles\(text\[\]\) to authenticated;/)
    expect(fn).not.toMatch(/to anon|to public|service_role/)
  })
  it('鍵を書いていない', () => {
    expect(sql).not.toMatch(/eyJ|service_role_key/i)
  })
})
