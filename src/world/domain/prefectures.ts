// 行った県（2026-11-24 外のレビュー「行った地域を塗る・県境」）。町の番号の頭 2 桁が都道府県のコード（e-Stat の PREF）
export function visitedPrefCodes(townIds: readonly string[]): string[] {
  return [...new Set(townIds.map((id) => id.slice(0, 2)).filter((c) => /^\d{2}$/.test(c)))]
}

import type { TownProgress } from '../../towns/domain/progress.ts'

const NAMES =
  '北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県 茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県 新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県 三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県 鳥取県 島根県 岡山県 広島県 山口県 徳島県 香川県 愛媛県 高知県 福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県'.split(' ')
export const prefName = (code: string): string => NAMES[Number(code) - 1] ?? ''

export type Region = 'hokkaido' | 'tohoku' | 'kanto' | 'chubu' | 'kinki' | 'chugoku' | 'shikoku' | 'kyushu' | 'okinawa'
// 県のコード（01〜47）から地方。色の塗り分けとバッジの色に使う。読めないコードは中部
export function regionOf(code: string): Region {
  const n = Number(code)
  if (!Number.isInteger(n) || n < 1 || n > 47) return 'chubu'
  if (n === 1) return 'hokkaido'
  if (n <= 7) return 'tohoku'
  if (n <= 14) return 'kanto'
  if (n <= 23) return 'chubu'
  if (n <= 30) return 'kinki'
  if (n <= 35) return 'chugoku'
  if (n <= 39) return 'shikoku'
  if (n <= 46) return 'kyushu'
  return 'okinawa'
}

export const prefOfTown = (id: string): string => id.slice(0, 2)

// 「エリア別」: 行った町を県ごとに。県は番号順（北から南）、町は最近行った順
export function groupTownsByPref(towns: readonly TownProgress[]): { code: string; name: string; towns: TownProgress[] }[] {
  const by = new Map<string, TownProgress[]>()
  for (const t of towns) {
    const c = prefOfTown(t.id)
    by.set(c, [...(by.get(c) ?? []), t])
  }
  return [...by.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([code, ts]) => ({ code, name: prefName(code), towns: [...ts].sort((a, b) => b.lastAt - a.lastAt) }))
}

// 「クリアした町」の並び（新しくクリアした順）
export const clearedTowns = (towns: readonly TownProgress[]): TownProgress[] =>
  towns.filter((t) => t.clearedAt !== null).sort((a, b) => (b.clearedAt as number) - (a.clearedAt as number))

// 光を 1 回見せる町: 前に見せた一覧（seen）に無いクリア。一覧がまだ無い（初めて開いた）ときは、今あるものを光らせない
export function newlyCleared(towns: readonly TownProgress[], seen: readonly string[] | null): string[] {
  if (seen === null) return []
  return towns.filter((t) => t.clearedAt !== null && !seen.includes(t.id)).map((t) => t.id)
}

type Ring = number[][]
type GeoLike = { features?: { properties?: { code?: unknown }; geometry?: { type?: string; coordinates?: unknown } }[] } | null
// 県ごとの [西, 南, 東, 北]。飛び地（小笠原・離島）で寄りすぎないよう、いちばん大きい島の四角にする
export function prefBoxes(fc: GeoLike): Map<string, [number, number, number, number]> {
  const out = new Map<string, [number, number, number, number]>()
  for (const f of fc?.features ?? []) {
    const code = f.properties?.code
    const g = f.geometry
    if (typeof code !== 'string' || !g) continue
    const polys = (g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : []) as Ring[][]
    let best: [number, number, number, number] | null = null
    for (const poly of polys) {
      const ring = poly?.[0]
      if (!ring || ring.length === 0) continue
      const xs = ring.map((p) => p[0])
      const ys = ring.map((p) => p[1])
      const b: [number, number, number, number] = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]
      if (!best || (b[2] - b[0]) * (b[3] - b[1]) > (best[2] - best[0]) * (best[3] - best[1])) best = b
    }
    if (best) out.set(code, best)
  }
  return out
}
