// 「クリアした町」の光（新しくクリアした町だけ 1 回）のために、前に見せたクリアの町の番号を端末に覚える。
// 保存できない端末では、覚えない（毎回「初めて」として光らせない）。
const KEY = 'mogumo.world.clearSeen'

export function readSeen(): string[] | null {
  try {
    const v = JSON.parse(localStorage.getItem(KEY) ?? 'null')
    return Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string') : null
  } catch {
    return null
  }
}

export function writeSeen(ids: readonly string[]): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(ids))
  } catch {
    /* 保存できなければ覚えない */
  }
}
