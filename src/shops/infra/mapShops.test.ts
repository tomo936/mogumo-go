import { describe, expect, it } from 'vitest'
import type { FeatureSource } from './mapFeatures.ts'
import { readFileSync } from 'node:fs'
import { extractMapShops, shopsFromExtraRows } from './mapShops.ts'
import type { Landmark } from './mapShops.ts'

const center = { lat: 35, lng: 139 }
// 北へ m メートル（緯度 1 度 ≒ 111.2km）
const north = (m: number) => ({ lat: 35 + m / 111200, lng: 139 })

type F = { geometry: { type: 'Point'; coordinates: number[] }; properties: Record<string, unknown>; id?: number | string }
const poi = (id: number | undefined, subclass: string, name: string | undefined, m: number, cls?: string): F => {
  const at = north(m)
  return { id, geometry: { type: 'Point', coordinates: [at.lng, at.lat] }, properties: { subclass, name, class: cls } }
}
const source = (fs: F[]): FeatureSource => ({ querySourceFeatures: () => fs as never })

describe('extractMapShops', () => {
  it('returns a restaurant 100 m away with osm id and kind', () => {
    const r = extractMapShops(source([poi(1, 'restaurant', 'ラーメン太郎', 100)]), center, 1000)
    expect(r).toHaveLength(1)
    expect(r[0].id).toBe('osm:1')
    expect(r[0].name).toBe('ラーメン太郎')
    expect(r[0].details).toBeNull()
    expect(typeof r[0].kind).toBe('string')
  })
  it('ignores non-food subclass', () => {
    expect(extractMapShops(source([poi(1, 'parking', 'P', 100)]), center, 1000)).toEqual([])
  })
  it('ignores nameless POIs', () => {
    expect(extractMapShops(source([poi(1, 'cafe', undefined, 100), poi(2, 'cafe', '', 100)]), center, 1000)).toEqual([])
  })
  it('dedupes by id', () => {
    const r = extractMapShops(source([poi(1, 'cafe', 'A', 100), poi(1, 'cafe', 'A', 100)]), center, 1000)
    expect(r).toHaveLength(1)
  })
  it('excludes shops beyond the radius', () => {
    expect(extractMapShops(source([poi(1, 'cafe', 'A', 1200)]), center, 1000)).toEqual([])
  })
  it('skips features without id', () => {
    expect(extractMapShops(source([poi(undefined, 'cafe', 'A', 100)]), center, 1000)).toEqual([])
  })
  it('鉄道の駅の点（地下鉄は除く）を stationsOut に集める', () => {
    const out: Landmark[] = []
    extractMapShops(source([poi(1, 'station', '経堂', 100, 'railway'), poi(2, 'subway', '新宿', 200, 'railway'), poi(3, 'halt', '小駅', 300, 'railway'), poi(4, 'tram_stop', '停留所', 400, 'railway')]), center, 1000, out)
    expect(out.map((p) => Math.round((p.lat - 35) * 111200))).toEqual([100, 300])
    expect(out.map((p) => p.kind)).toEqual(['station', 'station'])
  })
  it('施設の点（mall・department_store）も名前つきで集め、日本語名を優先する', () => {
    const out: { name: string; kind: string }[] = []
    const mall = poi(5, 'mall', 'Kyodo Corty', 100, 'shop')
    mall.properties['name:ja'] = '経堂コルティ'
    extractMapShops(source([mall, poi(6, 'department_store', '京王百貨店', 200, 'shop')]), center, 1000, out as never)
    expect(out.map((p) => [p.kind, p.name])).toEqual([['facility', '経堂コルティ'], ['facility', '京王百貨店']])
  })
})

describe('shopsFromExtraRows（表 extra_shops）', () => {
  const row = (o: Record<string, unknown> = {}) => ({ shop_id: 'osmx:n1', name: '亀屋', lat: 35.6, lng: 139.6, osm_tag: 'pastry', ...o })
  it('pastry は cake の osmx: の店になる', () => {
    expect(shopsFromExtraRows([row()])).toEqual([{ id: 'osmx:n1', name: '亀屋', lat: 35.6, lng: 139.6, kind: 'cake', details: null, mapId: null }])
  })
  it('形の違う行・知らない種類・名前なし・重複は捨てる', () => {
    const rows = [row({ shop_id: 'osm:1' }), row({ osm_tag: 'tea' }), row({ osm_tag: 'chocolate' }), row({ name: ' ' }), row({ lat: 'x' }), null, row({ shop_id: 'osmx:w2' }), row({ shop_id: 'osmx:w2' })]
    expect(shopsFromExtraRows(rows).map((s) => s.id)).toEqual(['osmx:w2'])
    expect(shopsFromExtraRows(null)).toEqual([])
  })
})

describe('追加の種類の一覧は 5 か所で同じ', () => {
  const line = (path: string) => readFileSync(path, 'utf8').split('\n').find((l) => l.startsWith('const EXTRA_KINDS = '))
  it('EXTRA_KINDS は地図の画面・checkin・towns・daily-hints・shops-osm と台本で同じ', () => {
    const app = line('src/shops/infra/mapShops.ts')
    expect(app).toBe("const EXTRA_KINDS = new Set(['pastry'])")
    for (const f of ['checkin', 'towns', 'daily-hints', 'shops-osm']) expect(line(`supabase/functions/${f}/core.ts`)).toBe(app)
    expect(readFileSync('scripts/extra-shops/lib.ts', 'utf8')).toContain("export const OSM_TAGS = ['pastry'] as const")
  })
})
