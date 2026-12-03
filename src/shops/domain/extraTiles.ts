// 中心のまわり radiusM が載っているズーム 14 のタイルの文字（'x/y'）。表 extra_shops の tile14 と同じ形
import type { LatLng } from '../../map/domain/geo.ts'
import { tileOf } from '../../zukan/domain/osmTiles.ts'

const M_PER_DEG_LAT = 111195
const MAX_TILES = 25 // SQL 関数 extra_shops_in_tiles の上限

export function extraTileKeys(center: LatLng, radiusM: number): string[] {
  const dLat = radiusM / M_PER_DEG_LAT
  const dLng = radiusM / (M_PER_DEG_LAT * Math.cos((center.lat * Math.PI) / 180))
  const nw = tileOf({ lat: center.lat + dLat, lng: center.lng - dLng })
  const se = tileOf({ lat: center.lat - dLat, lng: center.lng + dLng })
  const out: string[] = []
  for (let y = nw.y; y <= se.y; y++) for (let x = nw.x; x <= se.x; x++) out.push(`${x}/${y}`)
  return out.slice(0, MAX_TILES)
}
