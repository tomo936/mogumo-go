// 記録の下の 3 つの数字と、数え上がる動きの計算（2026-12-02。新しい記録は増やさない。チェックインの時刻だけ使う）。
// 「この日のルート」は 2026-12-02 オーナー「この日のルート いらない」でやめた。
import type { VisitEntry } from './timeline.ts'

const easeOut = (t: number) => 1 - Math.pow(1 - t, 3) // ゆっくり止まる
// 数え上がる途中の値（elapsed ms 経ったとき。dur ms で目標に着く）
export function countUpValue(from: number, to: number, elapsed: number, dur: number): number {
  if (elapsed >= dur) return to
  return Math.round(from + (to - from) * easeOut(Math.max(0, elapsed) / dur))
}

// 下の 3 つ: マップ達成数＝クリアした町の数、獲得バッジ＝実績の数、訪問回数＝これまでのチェックインの合計（日付で変わらない。2026-12-03 オーナー「合計にして」）
export function tileValues(a: { clearedTowns: number; badges: number; visits: VisitEntry[] }) {
  return { towns: a.clearedTowns, badges: a.badges, visits: a.visits.length }
}
