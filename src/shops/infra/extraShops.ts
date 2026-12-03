// 追加のお店（SQL 0020 の表 extra_shops。洋菓子・甘味など、地図のタイルに入っていない種類）を RPC で読む。
// 同じタイルの組は一度読んだら覚える。読めなくても地図は止めない（空を返す）。
import type { LatLng } from '../../map/domain/geo.ts'
import { extraTileKeys } from '../domain/extraTiles.ts'
import type { Shop } from '../domain/shop.ts'
import { shopsFromExtraRows } from './mapShops.ts'

const cache = new Map<string, Shop[]>()

export async function loadExtraShops(center: LatLng, radiusM: number): Promise<Shop[]> {
  const tiles = extraTileKeys(center, radiusM)
  const key = tiles.join(',')
  const hit = cache.get(key)
  if (hit) return hit
  try {
    const { supabase } = await import('../../lib/supabase.ts')
    const { data, error } = await supabase.rpc('extra_shops_in_tiles', { tiles })
    if (error) return []
    const shops = shopsFromExtraRows(data)
    cache.set(key, shops)
    return shops
  } catch {
    return []
  }
}
