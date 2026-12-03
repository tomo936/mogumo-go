// 絞り込み中に地図の上に出る小さな札と、1 回で解除する ×（F-2）。条件に合うお店が 0 軒のときは案内を出す。
import './mapfilter.css'
import { chipLabel, filterActive } from '../domain/filter.ts'
import type { MapFilter } from '../domain/filter.ts'

type Props = { filter: MapFilter; count: number | null; onOpen: () => void; onReset: () => void }

export function FilterChip({ filter, count, onOpen, onReset }: Props) {
  if (!filterActive(filter)) return null
  return (
    <div className="mf-chip" role="status">
      <button type="button" className="mf-chip__main" onClick={onOpen} aria-label="絞り込みを開く">
        {count === null ? '絞り込み中' : chipLabel(filter, count)}
      </button>
      <button type="button" className="mf-chip__x" onClick={onReset} aria-label="絞り込みを解除">
        ×
      </button>
      {count === 0 && <p className="mf-chip__empty">この条件のお店はこのあたりにありません。霧を晴らして探そう</p>}
    </div>
  )
}
