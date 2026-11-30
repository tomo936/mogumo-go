// 図鑑を前に開いたときに「行ったお店」だったもの（端末ごと。localStorage `mogumo.zukanSeen.<userId>`）。
// NEW の帯は、ここに無いお店にだけ出す（次に開くと消える）。読めない・書けない端末では NEW を出さない
const key = (userId: string) => `mogumo.zukanSeen.${userId}`

export function readSeen(userId: string): string[] | null {
  try {
    const raw = localStorage.getItem(key(userId))
    if (raw === null) return null
    const v: unknown = JSON.parse(raw)
    return Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string') : null
  } catch {
    return null
  }
}

export function writeSeen(userId: string, ids: readonly string[]): void {
  try {
    localStorage.setItem(key(userId), JSON.stringify(ids))
  } catch {
    // 保存できなくても図鑑は使える
  }
}
