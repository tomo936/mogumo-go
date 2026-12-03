// checkin の純粋な部分（Deno・npm を import しない）。テストは vitest で core.ts だけを読む。
export const CHECKIN_M = 50 // チェックインできる距離
export const MATCH_M = 40 // 合体とみなす最大距離。src/shops/config.ts の MATCH_DISTANCE_M と同じにしておくこと（keep in sync）
export const CLEAR_M = 200 // 店のまわりを晴らす半径

const EARTH_RADIUS_M = 6371008.8 // src/map/domain/geo.ts と同じ
const M_PER_DEG_LAT = 111195 // src/fog/domain/grid.ts と同じ
const CELL_M = 25
const REF_LAT_DEG = 35
const D_LAT = CELL_M / M_PER_DEG_LAT
const D_LNG = CELL_M / (M_PER_DEG_LAT * Math.cos((REF_LAT_DEG * Math.PI) / 180))
const rad = (deg: number) => (deg * Math.PI) / 180

type LatLng = { lat: number; lng: number }

// ハバーサイン。distanceMeters と同じ式
export function distanceM(a: LatLng, b: LatLng): number {
  const dLat = rad(b.lat - a.lat)
  const dLng = rad(b.lng - a.lng)
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLng / 2) ** 2
  return 2 * EARTH_RADIUS_M * Math.asin(Math.min(1, Math.sqrt(h)))
}

// 現在地から、いくつかの場所のうち一番近いものまでの距離（m）。場所が無ければ Infinity
export function closestM(me: LatLng, places: LatLng[]): number {
  let best = Infinity
  for (const p of places) best = Math.min(best, distanceM(me, p))
  return best
}

// hp: の店のチェックインを通すか。dHp = 現在地とホットペッパーの位置、
// dPoi = 現在地とタイルで確かめた地図の点（無ければ null）、poiToShop = その点とホットペッパーの位置。
// 地図の点は、ホットペッパーの店から MATCH_M 以内（本当に同じ店とみなせる）ときだけ使う。
// 通らないときの distance は 403 に返す距離（使える中で近い方）
export function acceptHpCheckin(i: { dHp: number; dPoi: number | null; poiToShop: number | null }): { ok: boolean; distance: number } {
  const tied = i.dPoi !== null && i.poiToShop !== null && i.poiToShop <= MATCH_M
  const distance = tied ? Math.min(i.dHp, i.dPoi as number) : i.dHp
  return { ok: distance <= CHECKIN_M, distance }
}

// アプリが送る地図の点の番号（合体した店の osm:…）。形が合わなければ null
export function parseMapId(v: unknown): string | null {
  return typeof v === 'string' && /^(osm:\d+|osmx:[nw]\d+)$/.test(v) ? v : null
}

// 中心が円の中にあるセル（クライアントの cellsInCircle と同じ結果）
export function cellsAround(lat: number, lng: number, radiusM: number): [number, number][] {
  if (radiusM <= 0) return []
  const dLat = radiusM / M_PER_DEG_LAT
  const dLng = radiusM / (M_PER_DEG_LAT * Math.cos(rad(lat)))
  const minX = Math.floor((lng - dLng) / D_LNG)
  const maxX = Math.floor((lng + dLng) / D_LNG)
  const minY = Math.floor((lat - dLat) / D_LAT)
  const maxY = Math.floor((lat + dLat) / D_LAT)
  const cells: [number, number][] = []
  for (let x = minX; x <= maxX; x++) {
    for (let y = minY; y <= maxY; y++) {
      const c = { lat: (y + 0.5) * D_LAT, lng: (x + 0.5) * D_LNG }
      if (distanceM({ lat, lng }, c) <= radiusM) cells.push([x, y])
    }
  }
  return cells
}

// 日の区切り（N-08 未決定のため JST 0時）。変えるならここだけ
export function jstDay(now: Date): string {
  return new Date(now.getTime() + 9 * 3600 * 1000).toISOString().slice(0, 10)
}

export function tileXY(lat: number, lng: number, z: number): { x: number; y: number } {
  const n = 2 ** z
  const x = Math.floor(((lng + 180) / 360) * n)
  const latR = rad(lat)
  const y = Math.floor(((1 - Math.log(Math.tan(latR) + 1 / Math.cos(latR)) / Math.PI) / 2) * n)
  return { x, y }
}

// タイル (x,y) の西端の経度・北端の緯度
const tileLng = (x: number, z: number) => (x / 2 ** z) * 360 - 180
const tileLat = (y: number, z: number) => (Math.atan(Math.sinh(Math.PI - (2 * Math.PI * y) / 2 ** z)) * 180) / Math.PI

// 位置を含むタイルを先頭に、端から edgeM 以内ならその側の隣のタイルも返す（角なら斜めも）
export function tilesToTry(lat: number, lng: number, z: number, edgeM: number): { x: number; y: number }[] {
  const t = tileXY(lat, lng, z)
  const mPerLng = M_PER_DEG_LAT * Math.cos(rad(lat))
  const west = (lng - tileLng(t.x, z)) * mPerLng
  const east = (tileLng(t.x + 1, z) - lng) * mPerLng
  const north = (tileLat(t.y, z) - lat) * M_PER_DEG_LAT
  const south = (lat - tileLat(t.y + 1, z)) * M_PER_DEG_LAT
  const dxs = [0]
  if (west <= edgeM) dxs.push(-1)
  if (east <= edgeM) dxs.push(1)
  const dys = [0]
  if (north <= edgeM) dys.push(-1)
  if (south <= edgeM) dys.push(1)
  const out: { x: number; y: number }[] = []
  for (const dy of dys) for (const dx of dxs) out.push({ x: t.x + dx, y: t.y + dy })
  return out
}

// 飲食店の種類。src/shops/infra/mapShops.ts の FOOD と同じにしておくこと（keep in sync）
const FOOD = new Set(['restaurant', 'cafe', 'fast_food', 'bar', 'pub', 'bakery', 'confectionery', 'ice_cream'])

// 地図のタイルに入っていない種類（表 extra_shops）。src/shops/infra/mapShops.ts・towns・daily-hints・shops-osm の core.ts と同じにしておくこと（keep in sync）
const EXTRA_KINDS = new Set(['pastry'])

// 表 extra_shops の行（shop_id = 'osmx:n<番号>'・'osmx:w<番号>'）。知らない種類・名前なし・形が違う行は null
export function poiFromExtraRow(row: unknown, shopId: string): { name: string; subclass: string; lng: number; lat: number } | null {
  if (!/^osmx:[nw]\d+$/.test(shopId) || typeof row !== 'object' || row === null) return null
  const r = row as Record<string, unknown>
  if (r.shop_id !== shopId || typeof r.name !== 'string' || r.name.trim() === '') return null
  if (typeof r.osm_tag !== 'string' || !EXTRA_KINDS.has(r.osm_tag)) return null
  if (typeof r.lat !== 'number' || typeof r.lng !== 'number' || !Number.isFinite(r.lat) || !Number.isFinite(r.lng)) return null
  return { name: r.name, subclass: r.osm_tag, lng: r.lng, lat: r.lat }
}

export type PoiFeature = { id?: number | string; name?: string; subclass?: string; lng: number; lat: number }

// osmId は 'osm:<番号>'。名前のある飲食店の点だけを返す
export function findPoi(features: PoiFeature[], osmId: string): { name: string; subclass: string; lng: number; lat: number } | null {
  if (!osmId.startsWith('osm:')) return null
  const id = osmId.slice(4)
  for (const f of features) {
    if (f.id === undefined || String(f.id) !== id) continue
    if (typeof f.subclass !== 'string' || !FOOD.has(f.subclass)) continue
    if (typeof f.name !== 'string' || f.name.trim() === '') continue
    return { name: f.name, subclass: f.subclass, lng: f.lng, lat: f.lat }
  }
  return null
}

// 店名のならし方。src/shops/domain/merge.ts の normalizeName と同じにしておくこと（keep in sync: src/shops/domain/merge.ts）
export function normalizeName(name: string): string {
  return name
    .normalize('NFKC')
    .toLowerCase()
    .replace(/\([^)]*\)|「[^」]*」|\[[^\]]*\]/g, '')
    .replace(/[\s・\-‐－]/g, '')
    .replace(/[ぁ-ゖ]/g, (c) => String.fromCharCode(c.charCodeAt(0) + 0x60))
    .replace(/(本店|支店|店)$/, '')
}

// ならした名前が互いを含めば同じ店とみなす（merge.ts の namesContain と同じ。keep in sync）
export function namesMatch(a: string, b: string): boolean {
  const x = normalizeName(a)
  const y = normalizeName(b)
  return x !== '' && y !== '' && (x.includes(y) || y.includes(x))
}

// 今日の気配の行（daily_hints に shops の名前・位置を付けたもの）
export type ActiveHintRow = { shop_id: string; generation: number; completed_checkin_id: string | null; shop: { name: string; lat: number; lng: number } | null }

// 今の組（一番大きい generation）の、未達成の行だけ。作り直す前の組・達成済みは +10 の対象外
export function activeHints(rows: readonly ActiveHintRow[]): ActiveHintRow[] {
  const gen = rows.reduce((g, r) => Math.max(g, r.generation), 0)
  return rows.filter((r) => r.generation === gen && r.completed_checkin_id === null)
}

// hp: のチェックインで、合体前の地図の点 mapId が今の組の未達成の気配か（このときだけタイルで確かめる）
export function altForMapId(active: readonly ActiveHintRow[], mapId: string | null): boolean {
  return mapId !== null && active.some((r) => r.shop_id === mapId)
}

// osm: のチェックインで、確かめた点と同じ店とみなせる hp: の気配（40m 以内かつ店名が互いを含む）
export function altHpFor(active: readonly ActiveHintRow[], poi: { name: string; lat: number; lng: number }): string | null {
  for (const r of active) {
    if (!r.shop_id.startsWith('hp:') || !r.shop) continue
    if (distanceM(poi, r.shop) <= MATCH_M && namesMatch(poi.name, r.shop.name)) return r.shop_id
  }
  return null
}
