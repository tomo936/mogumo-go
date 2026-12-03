import { describe, expect, it } from 'vitest'
import { OSM_TAGS, USER_AGENT, buildQuery, rowsFromOverpass, tileOf, toSql } from './lib.ts'

describe('buildQuery', () => {
  it('日本全体を 1 回で、shop=pastry・名前ありの点と建物（中心つき）。tea・chocolate は聞かない', () => {
    const q = buildQuery()
    expect(q).toContain('"ISO3166-1"="JP"')
    expect(q).toContain('node["shop"="pastry"]["name"](area.jp);')
    expect(q).toContain('way["shop"="pastry"]["name"](area.jp);')
    expect(q).toContain('out center tags;')
    expect(q).not.toMatch(/tea|chocolate/)
    expect(OSM_TAGS).toEqual(['pastry'])
  })
  it('User-Agent に個人の情報を入れない', () => {
    expect(USER_AGENT).toMatch(/^mogumo-go-extra-shops\/[\d.]+ \([a-z ]+\)$/)
    expect(USER_AGENT).not.toMatch(/@|http/)
  })
})

describe('rowsFromOverpass', () => {
  const json = {
    elements: [
      { type: 'node', id: 12818712643, lat: 35.6477, lon: 139.6325, tags: { shop: 'pastry', name: '亀屋' } },
      { type: 'way', id: 77, center: { lat: 35.7147, lon: 139.7966 }, tags: { shop: 'pastry', name: ' 九重 ' } },
      { type: 'node', id: 1, lat: 35, lon: 139, tags: { shop: 'pastry' } }, // 名前なし
      { type: 'node', id: 2, lat: 35, lon: 139, tags: { shop: 'tea', name: '茶' } }, // 種類違い
      { type: 'way', id: 3, tags: { shop: 'pastry', name: '位置なし' } },
      { type: 'relation', id: 4, tags: { shop: 'pastry', name: 'x' } },
      { type: 'node', id: 12818712643, lat: 35.6477, lon: 139.6325, tags: { shop: 'pastry', name: '亀屋' } }, // 重複
    ],
  }
  it('点は osmx:n、建物は osmx:w（中心）。名前なし・種類違い・位置なし・重複は捨て、タイル番号を付ける', () => {
    const rows = rowsFromOverpass(json)
    expect(rows.map((r) => r.shop_id)).toEqual(['osmx:n12818712643', 'osmx:w77'])
    expect(rows[1]).toMatchObject({ name: '九重', lat: 35.7147, lng: 139.7966, osm_tag: 'pastry' })
    expect(rows[0].tile14).toBe(tileOf(35.6477, 139.6325))
    expect(rows[0].tile14).toMatch(/^\d+\/\d+$/)
  })
  it('返事の形が違えば例外', () => {
    expect(() => rowsFromOverpass({ remark: 'runtime error' })).toThrow()
  })
})

describe('tileOf', () => {
  it('アプリ・関数と同じタイルの出し方（経堂 14546/6453、tileXY と同じ式）', () => {
    expect(tileOf(35.6477, 139.6325)).toBe('14546/6453')
  })
})

describe('toSql', () => {
  it('入れ替えの SQL: 入れて、触れなかった行を消す。引用符は 2 つに', () => {
    const sql = toSql([{ shop_id: 'osmx:n1', name: "O'亀屋", lat: 35.6, lng: 139.6, osm_tag: 'pastry', tile14: '1/2' }], '2026-12-03T00:00:00.000Z')
    expect(sql).toContain("('osmx:n1', 'O''亀屋', 35.6, 139.6, 'pastry', '1/2', '2026-12-03T00:00:00.000Z')")
    expect(sql).toContain("delete from public.extra_shops where updated_at < '2026-12-03T00:00:00.000Z';")
    expect(sql).toMatch(/^-- .*\nbegin;/)
    expect(sql).not.toMatch(/service_role|SERVICE_ROLE/i)
  })
})
