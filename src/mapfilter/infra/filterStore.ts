// 絞り込みの保存（その端末・そのユーザーだけ。読み書きできなくても動く）
import { WANT_TO_GO_ENABLED } from '../config.ts'
import { DEFAULT_FILTER, parseFilter } from '../domain/filter.ts'
import type { MapFilter } from '../domain/filter.ts'

const key = (userId: string) => `mogumo.mapFilter.${userId}`

export function loadFilter(userId: string): MapFilter {
  try {
    return parseFilter(localStorage.getItem(key(userId)), WANT_TO_GO_ENABLED)
  } catch {
    return DEFAULT_FILTER
  }
}

export function saveFilter(userId: string, f: MapFilter): void {
  try {
    localStorage.setItem(key(userId), JSON.stringify(f))
  } catch {
    // 保存できなくても、この画面の間は効く
  }
}
