// 行きたいリスト（F-1）の決まり。純粋な計算だけ（画面・Supabase を知らない）。
import { distanceMeters } from '../../map/domain/geo.ts'
import type { LatLng } from '../../map/domain/geo.ts'
import { KIND_LABEL } from '../../shops/domain/kindLabel.ts'
import type { Shop, ShopKind } from '../../shops/domain/shop.ts'

export const WANT_LIMIT = 500 // 1 人が入れられる数（SQL の want_to_go_cap と同じ）
const NAME_MAX = 80 // SQL の check と同じ

// 行きたい店 1 軒。お店の名前・位置・種類を写して持つ（地図だけの店は shops に無いことがあるため）
export type WantItem = { shopId: string; name: string; kind: ShopKind; lat: number; lng: number; createdAt: string }

// SQL の check と同じ形（hp:・osm:・osmx:）
export const isWantShopId = (id: string): boolean => /^(hp|osm|osmx):[A-Za-z0-9_-]{1,40}$/.test(id)

export function fromRow(r: unknown): WantItem | null {
  if (typeof r !== 'object' || r === null) return null
  const { shop_id, name, kind, lat, lng, created_at } = r as Record<string, unknown>
  if (typeof shop_id !== 'string' || typeof name !== 'string' || typeof kind !== 'string' || typeof created_at !== 'string') return null
  if (typeof lat !== 'number' || typeof lng !== 'number' || !(kind in KIND_LABEL)) return null
  return { shopId: shop_id, name, kind: kind as ShopKind, lat, lng, createdAt: created_at }
}

export const itemFromShop = (s: Shop, now: Date): WantItem => ({
  shopId: s.id,
  name: [...s.name].slice(0, NAME_MAX).join(''),
  kind: s.kind,
  lat: s.lat,
  lng: s.lng,
  createdAt: now.toISOString(),
})

// 一覧・地図の「お店のシート」へ渡せる形に戻す（詳細は無い店として開く。ホットペッパーの詳細は地図で読まれていれば別に載る）
export const itemToShop = (i: WantItem): Shop => ({ id: i.shopId, name: i.name, lat: i.lat, lng: i.lng, kind: i.kind, details: null, mapId: null })

// 新しい順で先頭へ。同じ店はそのまま（二重にしない）。上限なら null
export function addItem(items: readonly WantItem[], item: WantItem): WantItem[] | null {
  if (items.some((x) => x.shopId === item.shopId)) return [...items]
  if (items.length >= WANT_LIMIT) return null
  return [item, ...items]
}

export const removeItem = (items: readonly WantItem[], shopId: string): WantItem[] => items.filter((x) => x.shopId !== shopId)

export const idSet = (items: readonly WantItem[]): Set<string> => new Set(items.map((x) => x.shopId))

// 合体した店（hp: と osm: の 2 つの id を持つ）は、どちらで入れても当たる
export const isWanted = (ids: ReadonlySet<string>, shop: { id: string; mapId?: string | null }): boolean => ids.has(shop.id) || (!!shop.mapId && ids.has(shop.mapId))

// 行ったお店（済みの id の集まり）に入っている行の id。チェックインしたら外すのに使う
export const removeVisited = (items: readonly WantItem[], checked: ReadonlySet<string>): string[] => items.filter((x) => checked.has(x.shopId)).map((x) => x.shopId)

// 新しく入れた順。me があれば距離（m）を付ける
export function sortedWithDistance(items: readonly WantItem[], me: LatLng | null): { item: WantItem; distanceM: number | null }[] {
  return [...items]
    .sort((a, b) => b.createdAt.localeCompare(a.createdAt))
    .map((item) => ({ item, distanceM: me ? distanceMeters(me, item) : null }))
}

// 距離の文。1km 未満は m、それ以上は km（小数 1 桁）
export const distanceText = (m: number): string => (m < 1000 ? `${Math.max(0, Math.round(m))}m` : `${(m / 1000).toFixed(1)}km`)
