// 行きたいリストを持つ（地図の画面が 1 つ持って、シート・地図・図鑑・記録に配る）。
// 読むのは最初に 1 回。押したら先に画面を変え、書くのに失敗したら戻す。
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { Shop } from '../../shops/domain/shop.ts'
import { WantFullError, addWant, loadWants, removeWants } from '../infra/wantApi.ts'
import { addItem, idSet, isWanted, itemFromShop, removeItem, removeVisited } from '../domain/wantToGo.ts'
import type { WantItem } from '../domain/wantToGo.ts'

export type WantResult = 'added' | 'removed' | 'full' | 'error'
export type WantStatus = 'loading' | 'ready' | 'error'
export type WantApi = {
  status: WantStatus
  items: readonly WantItem[]
  ids: ReadonlySet<string>
  has: (shop: { id: string; mapId?: string | null }) => boolean
  toggle: (shop: Shop) => Promise<WantResult>
  remove: (shopId: string) => Promise<boolean>
  dropVisited: (checked: ReadonlySet<string>) => void // チェックインしたお店を、行きたいから外す
}

export function useWantToGo(userId: string | undefined): WantApi {
  const [status, setStatus] = useState<WantStatus>('loading')
  const [items, setItems] = useState<readonly WantItem[]>([])
  const itemsRef = useRef<readonly WantItem[]>([])
  const set = useCallback((next: readonly WantItem[]) => {
    itemsRef.current = next
    setItems(next)
  }, [])

  useEffect(() => {
    if (!userId) return
    let alive = true
    setStatus('loading')
    loadWants()
      .then((list) => {
        if (!alive) return
        set(list)
        setStatus('ready')
      })
      .catch(() => alive && setStatus('error'))
    return () => {
      alive = false
    }
  }, [userId, set])

  const ids = useMemo(() => idSet(items), [items])
  const has = useCallback((shop: { id: string; mapId?: string | null }) => isWanted(ids, shop), [ids])

  const toggle = useCallback(
    async (shop: Shop): Promise<WantResult> => {
      const before = itemsRef.current
      // 合体した店は、hp: でも osm: でも入っていれば「入っている」
      const have = before.find((x) => x.shopId === shop.id || (!!shop.mapId && x.shopId === shop.mapId))
      if (have) {
        set(removeItem(before, have.shopId))
        try {
          await removeWants([have.shopId])
          return 'removed'
        } catch {
          set(before)
          return 'error'
        }
      }
      const item = itemFromShop(shop, new Date())
      const next = addItem(before, item)
      if (!next) return 'full'
      set(next)
      try {
        await addWant(item)
        return 'added'
      } catch (e) {
        set(before)
        return e instanceof WantFullError ? 'full' : 'error'
      }
    },
    [set],
  )

  const remove = useCallback(
    async (shopId: string): Promise<boolean> => {
      const before = itemsRef.current
      set(removeItem(before, shopId))
      try {
        await removeWants([shopId])
        return true
      } catch {
        set(before)
        return false
      }
    },
    [set],
  )

  const dropVisited = useCallback(
    (checked: ReadonlySet<string>) => {
      const gone = removeVisited(itemsRef.current, checked)
      if (gone.length === 0) return
      set(itemsRef.current.filter((x) => !gone.includes(x.shopId)))
      removeWants(gone).catch(() => {}) // 失敗しても、次に開いたときまた外れる（行った店は一覧に出さない）
    },
    [set],
  )

  return { status, items, ids, has, toggle, remove, dropVisited }
}
