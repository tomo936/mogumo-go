// 記録に出す、町の進み具合の一覧（最近行った町から）。半分でクリア、ぜんぶでコンプリート。
// 数はサーバーの関数 towns の返事（スライダーの日付とは関係なく、今の進み具合）。
import { percent, nextGoal } from '../domain/progress.ts'
import type { TownProgress } from '../domain/progress.ts'
import { TownIcon } from './TownIcon.tsx'
import './towns.css'
import { EmptyState, ErrorState, LoadingList } from '../../ui/kit/States.tsx'

export type TownListState =
  | { status: 'loading' }
  | { status: 'error' }
  | { status: 'ready'; towns: TownProgress[]; more: boolean }

export function TownList({ state }: { state: TownListState }) {
  if (state.status === 'loading') return <LoadingList rows={2} shape="row" label="町の進み具合を読み込んでいます" />
  if (state.status === 'error') {
    return (
      <ErrorState compact title="町の進み具合を読み込めませんでした">
        記録をいったん閉じて、もう一度開いてください。
      </ErrorState>
    )
  }
  if (state.towns.length === 0) {
    return state.more ? (
      <LoadingList rows={1} shape="row" label="町のお店を数えています" />
    ) : (
      <EmptyState compact title="町の進み具合はまだありません">お店に行くと、行った町がここに出ます。</EmptyState>
    )
  }
  return (
    <>
      <p className="town-list__rule">お店の半分でクリア、ぜんぶでコンプリート</p>
      <ul className="town-list" aria-label="町の進み具合">
        {state.towns.map((t) => {
          const pct = percent(t)
          const mark = t.completedAt !== null ? 'complete' : t.clearedAt !== null ? 'clear' : null
          return (
            <li key={t.id} className={`town-row${mark ? ` town-row--${mark}` : ''}`}>
              <span className="town-row__icon"><TownIcon kind={mark ?? 'none'} size={40} /></span>
              <div className="town-row__main">
                <div className="town-row__head">
                  <div className="town-row__name">
                    <b>{t.name}</b>
                    {t.city && <span>{t.city}</span>}
                  </div>
                  {mark && <span className="town-row__stamp">{mark === 'complete' ? 'コンプリート' : 'クリア'}</span>}
                </div>
                {t.counting ? (
                  <p className="town-row__counting">数えています…</p>
                ) : (
                  <>
                    <div className="town-row__bar" role="progressbar" aria-label={`${t.name}の進み具合`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}>
                      <i style={{ width: `${pct}%` }} />
                      <span className="town-row__half" aria-hidden="true" />
                    </div>
                    <Goal t={t} />
                  </>
                )}
              </div>
              {!t.counting && (
                <div className="town-row__num">
                  <span className="town-row__count">{`${t.visited} / ${t.total}`}</span>
                  <span className="town-row__pct">{`${pct}%`}</span>
                </div>
              )}
            </li>
          )
        })}
      </ul>
    </>
  )
}

// 次の目標の一言（2026-11-24 町のコンプリートの存在感を上げる）
function Goal({ t }: { t: { visited: number; total: number; clearedAt: number | null; completedAt: number | null } }) {
  const g = nextGoal(t)
  if (!g) return null
  return (
    <p className={`town-row__goal town-row__goal--${g.to}`}>
      {g.to === 'clear' ? 'クリアまで' : 'コンプリートまで'}あと <b>{g.left}</b> 軒
    </p>
  )
}
