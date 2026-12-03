// 行きたいリスト（記録・マイページに置く 1 つの部品）。新しく入れた順、いまの場所からの距離つき。
// 行を押すとその店へ（onPick）。「外す」で外し、直後 4 秒だけ「元に戻す」を出す（押し間違い対策）。
import { useEffect, useRef, useState } from 'react'
import './wantlist.css'
import type { LatLng } from '../../map/domain/geo.ts'
import { KIND_LABEL } from '../../shops/domain/kindLabel.ts'
import { kindIcon } from '../../zukan/ui/cardArt.ts'
import { KitIcon } from '../../ui/kit/Icons.tsx'
import { distanceText, sortedWithDistance } from '../domain/wantToGo.ts'
import type { WantItem } from '../domain/wantToGo.ts'

const UNDO_MS = 4000

type Props = {
  items: readonly WantItem[]
  me: LatLng | null
  loading?: boolean // 読み込み中（まだ 0 件と決めない）
  failed?: boolean // 読めなかった
  onPick?: (item: WantItem) => void
  onRemove: (shopId: string) => Promise<boolean> | void
  onRestore: (item: WantItem) => Promise<unknown> | void // 元に戻す（入れ直す）
}

export function WantList({ items, me, loading = false, failed = false, onPick, onRemove, onRestore }: Props) {
  const [undo, setUndo] = useState<WantItem | null>(null)
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)
  useEffect(() => () => {
    if (timer.current) clearTimeout(timer.current)
  }, [])
  const remove = (item: WantItem) => {
    void onRemove(item.shopId)
    setUndo(item)
    if (timer.current) clearTimeout(timer.current)
    timer.current = setTimeout(() => setUndo(null), UNDO_MS)
  }
  const rows = sortedWithDistance(items, me)
  return (
    <div className="want-list">
      {failed ? (
        <p className="want-list__note" role="alert">行きたいリストを読み込めませんでした</p>
      ) : loading ? (
        <p className="want-list__note">読み込み中…</p>
      ) : rows.length === 0 ? (
        <p className="want-list__note">行きたいお店はまだありません。お店のシートの「行きたい」で入れられます</p>
      ) : (
        <ul className="want-list__rows">
          {rows.map(({ item, distanceM }) => (
            <li key={item.shopId} className="want-list__row">
              <button type="button" className="want-list__main" onClick={() => onPick?.(item)} aria-label={`${item.name} を地図で見る`}>
                <span className="want-list__thumb">
                  <img src={kindIcon(item.kind)} alt="" />
                </span>
                <span className="want-list__text">
                  <b>{item.name}</b>
                  <span>{[KIND_LABEL[item.kind], distanceM === null ? null : `ここから ${distanceText(distanceM)}`].filter(Boolean).join(' ・ ')}</span>
                </span>
              </button>
              <button type="button" className="want-list__off" aria-label={`${item.name} を行きたいから外す`} onClick={() => remove(item)}>
                <KitIcon name="flag" size={18} />
                外す
              </button>
            </li>
          ))}
        </ul>
      )}
      {undo && (
        <p className="want-list__undo" role="status">
          <span>{`「${undo.name}」を外しました`}</span>
          <button
            type="button"
            onClick={() => {
              void onRestore(undo)
              setUndo(null)
            }}
          >
            元に戻す
          </button>
        </p>
      )}
    </div>
  )
}
