// 地図の絞り込みのシート（F-2）。下から出る。選ぶとすぐ地図に効く（決定ボタンは無い）。
import './mapfilter.css'
import { KIND_LABEL } from '../../shops/domain/kindLabel.ts'
import type { ShopKind } from '../../shops/domain/shop.ts'
import { kindIcon } from '../../zukan/ui/cardArt.ts'
import { CloseButton } from '../../ui/kit/NavButtons.tsx'
import { Segmented } from '../../ui/kit/Buttons.tsx'
import type { SegOption } from '../../ui/kit/Buttons.tsx'
import { WANT_TO_GO_ENABLED } from '../config.ts'
import { filterActive, toggleKind } from '../domain/filter.ts'
import type { MapFilter, VisitFilter } from '../domain/filter.ts'

const KINDS = Object.keys(KIND_LABEL) as ShopKind[]
const VISIT_OPTIONS: SegOption<VisitFilter>[] = [
  { value: 'all', label: 'すべて' },
  { value: 'unvisited', label: 'まだ' },
  { value: 'visited', label: '行った' },
  ...(WANT_TO_GO_ENABLED ? [{ value: 'want' as const, label: '行きたい' }] : []),
]

type Props = { filter: MapFilter; onChange: (next: MapFilter) => void; onReset: () => void; onClose: () => void }

export function FilterSheet({ filter, onChange, onReset, onClose }: Props) {
  return (
    <>
      <div className="mf-scrim" onClick={onClose} aria-hidden="true" />
      <section className="mf-sheet kit-panel kit-panel--sheet" role="dialog" aria-label="地図の絞り込み">
        <header className="mf-sheet__head">
          <h2 className="kit-heading">絞り込み</h2>
          <button type="button" className="mf-reset" disabled={!filterActive(filter)} onClick={onReset}>
            リセット
          </button>
          <CloseButton className="mf-sheet__close" onClick={onClose} />
        </header>

        <h3 className="mf-label">お店の種類（いくつでも）</h3>
        <div className="mf-kinds" role="group" aria-label="お店の種類">
          {KINDS.map((k) => (
            <button key={k} type="button" className="mf-kind" aria-pressed={filter.kinds.includes(k)} onClick={() => onChange(toggleKind(filter, k))}>
              <img src={kindIcon(k)} alt="" />
              <span>{KIND_LABEL[k]}</span>
            </button>
          ))}
        </div>

        <h3 className="mf-label">行ったかどうか</h3>
        <Segmented label="行ったかどうか" options={VISIT_OPTIONS} value={filter.visit} onChange={(visit) => onChange({ ...filter, visit })} />

        <h3 className="mf-label">営業時間</h3>
        <button type="button" className="mf-open" aria-pressed={filter.openNow} onClick={() => onChange({ ...filter, openNow: !filter.openNow })}>
          <span className="mf-open__box" aria-hidden="true">{filter.openNow ? '✓' : ''}</span>
          いま営業中のお店だけ
        </button>
        <p className="kit-note">営業時間が分からないお店（地図だけのお店など）は、営業中の絞り込みでは出ません。</p>
      </section>
    </>
  )
}
