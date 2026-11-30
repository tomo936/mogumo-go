// 図鑑 v3 の一覧のカードに出す短い文と、NEW の決まり（純粋な計算）。仕様: docs/superpowers/specs/2026-11-25-zukan-v3-design.md
import { distanceMeters } from '../../map/domain/geo.ts'
import type { LatLng } from '../../map/domain/geo.ts'
import { directionName } from '../../hints/domain/sheetText.ts'

// 訪問の札の文（1 回だけなら「訪問済み (1回)」、2 回からは「N回訪問」）
export function visitLabel(count: number): string {
  return count <= 1 ? '訪問済み (1回)' : `${count}回訪問`
}

// 距離の文（1km 未満は 10m 単位、それより先は 0.1km 単位）
export function distanceText(m: number): string {
  return m < 1000 ? `${Math.round(m / 10) * 10}m` : `${(Math.round(m / 100) / 10).toFixed(1)}km`
}

// 「？」のカードの札の短いヒント（例「北東 320m」。近すぎて方角が出ないときは「すぐ近く」）
export function hintShort(from: LatLng, to: LatLng): string {
  const dir = directionName(from, to)
  return dir ? `${dir} ${distanceText(distanceMeters(from, to))}` : 'すぐ近く'
}

// 初めて埋まったカード（NEW の帯を出すもの）: 前に開いたときに見た「行ったお店」に無いもの。
// 前の記録が無い（初めて図鑑を開いた・端末を替えた）ときは全部が NEW にならないよう、何も出さない
export function newlyFilled(visitedIds: readonly string[], seen: readonly string[] | null): Set<string> {
  if (seen === null) return new Set()
  const before = new Set(seen)
  return new Set(visitedIds.filter((id) => !before.has(id)))
}
