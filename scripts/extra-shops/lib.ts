// 追加のお店（洋菓子・甘味）の台本の部品（ネットも鍵も使わない純粋な関数。テストあり）。
// 設計: docs/superpowers/specs/2026-11-28-sweets-shops-design.md
export const USER_AGENT = 'mogumo-go-extra-shops/1.0 (monthly batch)' // 個人の情報は入れない
export const OVERPASS_URL = 'https://overpass-api.de/api/interpreter'
export const TILE_Z = 14
// 入れる種類。supabase/functions/*/core.ts の EXTRA_KINDS と同じにしておくこと（keep in sync。テストで確かめる）。tea は入れない・chocolate も足さない（オーナー 2026-11-28）
export const OSM_TAGS = ['pastry'] as const
export const MIN_ROWS_TO_APPLY = 1000 // これより少ない結果は入れ替えない（問い合わせの失敗で表が空になるのを防ぐ。日本全体で約 1,800 件）

export type ExtraRow = { shop_id: string; name: string; lat: number; lng: number; osm_tag: string; tile14: string }

// 日本全体を 1 回で。名前のあるものだけ。建物の形（way）は中心を返す
export function buildQuery(): string {
  const parts = OSM_TAGS.flatMap((t) => [`node["shop"="${t}"]["name"](area.jp);`, `way["shop"="${t}"]["name"](area.jp);`])
  return `[out:json][timeout:300];\narea["ISO3166-1"="JP"][admin_level=2]->.jp;\n(\n  ${parts.join('\n  ')}\n);\nout center tags;`
}

export function tileOf(lat: number, lng: number, z = TILE_Z): string {
  const n = 2 ** z
  const latR = (lat * Math.PI) / 180
  const x = Math.floor(((lng + 180) / 360) * n)
  const y = Math.floor(((1 - Math.log(Math.tan(latR) + 1 / Math.cos(latR)) / Math.PI) / 2) * n)
  return `${x}/${y}`
}

type Element = { type?: unknown; id?: unknown; lat?: unknown; lon?: unknown; center?: { lat?: unknown; lon?: unknown }; tags?: Record<string, unknown> }

// Overpass の返事から行を作る。名前なし・種類違い・位置なし・重複は捨てる。並びは shop_id 順
export function rowsFromOverpass(json: unknown): ExtraRow[] {
  const els = (json as { elements?: unknown })?.elements
  if (!Array.isArray(els)) throw new Error('Overpass の返事の形が違う（elements が無い）')
  const out = new Map<string, ExtraRow>()
  for (const e of els as Element[]) {
    const letter = e.type === 'node' ? 'n' : e.type === 'way' ? 'w' : null
    if (!letter || typeof e.id !== 'number' || !Number.isInteger(e.id)) continue
    const tag = e.tags?.shop
    const name = e.tags?.name
    if (typeof tag !== 'string' || !(OSM_TAGS as readonly string[]).includes(tag)) continue
    if (typeof name !== 'string' || name.trim() === '') continue
    const lat = letter === 'n' ? e.lat : e.center?.lat
    const lng = letter === 'n' ? e.lon : e.center?.lon
    if (typeof lat !== 'number' || typeof lng !== 'number' || !Number.isFinite(lat) || !Number.isFinite(lng)) continue
    const shop_id = `osmx:${letter}${e.id}`
    out.set(shop_id, { shop_id, name: name.trim(), lat, lng, osm_tag: tag, tile14: tileOf(lat, lng) })
  }
  return [...out.values()].sort((a, b) => (a.shop_id < b.shop_id ? -1 : a.shop_id > b.shop_id ? 1 : 0))
}

const q = (s: string) => `'${s.replace(/'/g, "''")}'`

// 入れ替えの SQL（SQL Editor で流す用。service_role の鍵は要らない）。1 回の入れ替えで、無くなった店は消える
export function toSql(rows: readonly ExtraRow[], runIso: string): string {
  const lines = [
    '-- 追加のお店の入れ替え（scripts/extra-shops/build.ts が作った）。SQL Editor に貼って Run する。何度流しても同じ結果。',
    'begin;',
  ]
  for (let i = 0; i < rows.length; i += 200) {
    const vals = rows.slice(i, i + 200).map((r) => `(${q(r.shop_id)}, ${q(r.name)}, ${r.lat}, ${r.lng}, ${q(r.osm_tag)}, ${q(r.tile14)}, ${q(runIso)})`)
    lines.push(
      'insert into public.extra_shops (shop_id, name, lat, lng, osm_tag, tile14, updated_at) values',
      vals.join(',\n'),
      'on conflict (shop_id) do update set name = excluded.name, lat = excluded.lat, lng = excluded.lng, osm_tag = excluded.osm_tag, tile14 = excluded.tile14, updated_at = excluded.updated_at;',
    )
  }
  lines.push(`delete from public.extra_shops where updated_at < ${q(runIso)};`, 'commit;')
  return lines.join('\n') + '\n'
}
