// 地図の絞り込み（F-2）の決まり。純粋な計算だけ（画面・地図・localStorage を知らない）。
import { openNow } from '../../checkin/domain/openNow.ts'
import { KIND_LABEL } from '../../shops/domain/kindLabel.ts'
import type { ShopKind } from '../../shops/domain/shop.ts'

export type VisitFilter = 'all' | 'visited' | 'unvisited' | 'want'
export type MapFilter = { kinds: ShopKind[]; visit: VisitFilter; openNow: boolean }
// ふるい分けにかける店の情報。open: ホットペッパーの営業時間の文（無ければ null）
export type FilterTarget = { kind: ShopKind; open: string | null; done: boolean; want: boolean }

export const DEFAULT_FILTER: MapFilter = { kinds: [], visit: 'all', openNow: false }

export const filterActive = (f: MapFilter): boolean => f.kinds.length > 0 || f.visit !== 'all' || f.openNow

// 条件は全部そろった店だけ通す。営業中は「読めて営業中」と分かった店だけ（営業時間が無い・読めない店は除く）
export function matchesFilter(f: MapFilter, s: FilterTarget, now: Date): boolean {
  if (f.kinds.length > 0 && !f.kinds.includes(s.kind)) return false
  if (f.visit === 'visited' && !s.done) return false
  if (f.visit === 'unvisited' && s.done) return false
  if (f.visit === 'want' && !s.want) return false
  if (f.openNow && !(s.open && openNow(s.open, now).state === 'open')) return false
  return true
}

export function toggleKind(f: MapFilter, kind: ShopKind): MapFilter {
  return { ...f, kinds: f.kinds.includes(kind) ? f.kinds.filter((k) => k !== kind) : [...f.kinds, kind] }
}

const VISITS: readonly VisitFilter[] = ['all', 'visited', 'unvisited', 'want']

// 保存された文字から読み直す。壊れていたら初期値。wantEnabled が false の間は「行きたい」を「すべて」に直す
export function parseFilter(raw: string | null, wantEnabled: boolean): MapFilter {
  if (!raw) return DEFAULT_FILTER
  try {
    const v: unknown = JSON.parse(raw)
    if (!v || typeof v !== 'object') return DEFAULT_FILTER
    const o = v as Record<string, unknown>
    const kinds = Array.isArray(o.kinds) ? o.kinds.filter((k): k is ShopKind => typeof k === 'string' && k in KIND_LABEL) : []
    let visit = VISITS.includes(o.visit as VisitFilter) ? (o.visit as VisitFilter) : 'all'
    if (visit === 'want' && !wantEnabled) visit = 'all'
    return { kinds: [...new Set(kinds)], visit, openNow: o.openNow === true }
  } catch {
    return DEFAULT_FILTER
  }
}

const VISIT_LABEL: Record<VisitFilter, string> = { all: '', visited: '行った', unvisited: 'まだ行っていない', want: '行きたい' }

// 地図の上の札の文。例「ラーメン・まだ行っていない・12軒」
export function chipLabel(f: MapFilter, count: number): string {
  const parts: string[] = []
  if (f.kinds.length === 1) parts.push(KIND_LABEL[f.kinds[0]])
  else if (f.kinds.length > 1) parts.push(`${f.kinds.length}種類`)
  if (f.visit !== 'all') parts.push(VISIT_LABEL[f.visit])
  if (f.openNow) parts.push('営業中')
  parts.push(`${count}軒`)
  return parts.join('・')
}
