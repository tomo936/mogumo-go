// 行った町の 1 行ずつ（町の名前・クリアの印・軒数・あと何軒）。一覧のシートとエリア別が使う。
import { nextGoal, percent } from '../../towns/domain/progress.ts'
import type { TownProgress } from '../../towns/domain/progress.ts'
import type { Box } from '../domain/box.ts'

type Props = { towns: readonly TownProgress[]; boxes: Map<string, Box>; onPick: (t: TownProgress, b: Box) => void }

export function TownRows({ towns, boxes, onPick }: Props) {
  return (
    <ul className="wm-rows">
      {towns.map((t) => {
        const pct = percent(t)
        const goal = nextGoal(t)
        const mark = t.completedAt !== null ? 'コンプリート' : t.clearedAt !== null ? 'クリア' : null
        const b = boxes.get(t.id)
        return (
          <li key={t.id}>
            <button type="button" disabled={!b} onClick={() => b && onPick(t, b)}>
              <span className="wm-town__name">
                <b>{t.name}</b>
                {t.city && <small>{t.city}</small>}
                {mark && <em>{mark}</em>}
              </span>
              <span className="wm-town__num">{`${t.visited} / ${t.total} 軒・${pct}%`}</span>
              <i className="wm-town__bar" aria-hidden="true"><i style={{ width: `${pct}%` }} /></i>
              {goal && <small className="wm-town__goal">{goal.to === 'clear' ? 'クリアまで' : 'コンプリートまで'}あと {goal.left} 軒</small>}
            </button>
          </li>
        )
      })}
    </ul>
  )
}
