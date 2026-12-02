// 記録の「この日のルート」と、下の 3 つの数字の計算（2026-12-02。新しい記録は増やさない。チェックインの時刻と場所だけ使う）。
import { visitsOnDay } from './dayPins.ts'
import type { VisitEntry } from './timeline.ts'

export type LngLat = [number, number]

// t の日に行ったお店を、チェックインの時刻の順につないだ点（位置の無い訪問は飛ばす。続けて同じ場所は 1 点）
export function routeOf(visits: VisitEntry[], t: number): LngLat[] {
  const pts: LngLat[] = []
  for (const x of visitsOnDay(visits, t)) {
    if (x.lat === null || x.lng === null) continue
    const last = pts[pts.length - 1]
    if (last && last[0] === x.lng && last[1] === x.lat) continue
    pts.push([x.lng, x.lat])
  }
  return pts
}

// 線を 0〜1 の分だけ引いた形（点の間は直線の長さの比で補う）。線の「引かれる」動きに使う
export function routeUpTo(pts: LngLat[], p: number): LngLat[] {
  if (pts.length === 0) return []
  if (p >= 1) return pts
  const segs = pts.slice(1).map((b, i) => Math.hypot(b[0] - pts[i][0], b[1] - pts[i][1]))
  let left = segs.reduce((s, x) => s + x, 0) * Math.max(0, p)
  const out: LngLat[] = [pts[0]]
  for (let i = 0; i < segs.length; i++) {
    if (left >= segs[i]) {
      out.push(pts[i + 1])
      left -= segs[i]
      continue
    }
    const r = segs[i] === 0 ? 0 : left / segs[i]
    if (r > 0) out.push([pts[i][0] + (pts[i + 1][0] - pts[i][0]) * r, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * r])
    break
  }
  return out
}

const easeOut = (t: number) => 1 - Math.pow(1 - t, 3) // ゆっくり止まる
// 数え上がる途中の値（elapsed ms 経ったとき。dur ms で目標に着く）
export function countUpValue(from: number, to: number, elapsed: number, dur: number): number {
  if (elapsed >= dur) return to
  return Math.round(from + (to - from) * easeOut(Math.max(0, elapsed) / dur))
}

// 下の 3 つ: マップ達成数＝クリアした町の数、獲得バッジ＝実績の数、訪問回数＝その日のチェックイン数
export function tileValues(a: { clearedTowns: number; badges: number; visits: VisitEntry[]; at: number }) {
  return { towns: a.clearedTowns, badges: a.badges, visits: visitsOnDay(a.visits, a.at).length }
}
