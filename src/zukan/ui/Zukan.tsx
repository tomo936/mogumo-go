// 図鑑の一覧（v3: ギルベルトの絵の部品・2 列。2026-11-30）。行ったお店はクリームの紙のカード（回数の段 1〜2・3〜9・10〜 で色が少し変わる）、
// 見つけたけど行っていないお店はむらさきの雲のカード（影絵と「？」・鍵・方角と距離）。出す情報は前の案 B と同じ。
// 仕様: docs/superpowers/specs/2026-11-25-zukan-v3-design.md（前: 2026-11-12-zukan-b-reviews-design.md）
import { useContext, useEffect, useMemo, useRef, useState } from 'react'
import type { CSSProperties } from 'react'
import './zukan.css'
import type { Shop, ShopKind } from '../../shops/domain/shop.ts'
import { frameTier } from '../../checkin/domain/visits.ts'
import type { FrameTier } from '../../checkin/domain/visits.ts'
import { KIND_ORDER, PAGE_SIZE, buildZukan, cardNo, filledCount, pageCount, type ZukanShop } from '../domain/zukan.ts'
import { loadZukan } from '../infra/zukanApi.ts'
import { ZukanDetail } from './ZukanDetail.tsx'
import { kindIcon, listArt } from './cardArt.ts'
import { hintShort, newlyFilled, visitLabel } from '../domain/cardText.ts'
import { readSeen, writeSeen } from '../infra/seenState.ts'
import { loadAllMine } from '../../reviews/infra/reviewsApi.ts'
import { AuthContext } from '../../auth/AuthContext.ts'
import closeIcon from '../../assets/ui/icon-close.webp'
import crownIcon from '../../assets/zukan-v3/crown.webp'
import doneIcon from '../../assets/zukan-v3/mark-done.webp'
import lockIcon from '../../assets/zukan-v3/mark-lock.webp'
import visitIcon from '../../assets/zukan-v3/visit.webp'
import hintIcon from '../../assets/zukan-v3/hint.webp'
import nextIcon from '../../assets/zukan-v3/tab-next.webp'
import newBadge from '../../assets/zukan-v3/badge-new.webp'
import { whereText } from '../domain/hintText.ts'
import type { HintOrigin } from '../domain/hintText.ts'
import { expFromCounts, levelFor } from '../domain/level.ts'
import { KIND_LABEL } from '../../shops/domain/kindLabel.ts'

const KIND_NAME = KIND_LABEL


// カードの名前の札: 18 字を超えたら字を小さく
const nameClass = (name: string) => {
  const n = [...name].length
  return n > 18 ? 'zukan__name--long' : ''
}

// 回数の段 → カードの色（1〜2 回 銅・3〜9 回 銀・10 回〜 金。印の小旗は 1 種類で、段はカードの色で見せる。2026-11-30 オーナー）
const METAL: Record<FrameTier, 'bronze' | 'silver' | 'gold'> = { normal: 'bronze', silver: 'silver', gold: 'gold' }

// 感想の星（字の ★ ではなく、絵の部品に合わせた金の星。縁は濃い茶）
function StarIcon({ on }: { on: boolean }) {
  return (
    <svg viewBox="0 0 20 20" width="12" height="12" aria-hidden="true">
      <path
        d="M10 1.6l2.5 5.3 5.8.7-4.3 4 1.1 5.7L10 14.5l-5.1 2.8 1.1-5.7-4.3-4 5.8-.7z"
        fill={on ? '#ffc23a' : '#f3e2c4'}
        stroke={on ? '#a35a12' : '#c9a77c'}
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
    </svg>
  )
}

type Props = {
  onLocate: (shop: ZukanShop) => void // 詳細の「地図で見る」
  onClose: () => void
  mapShops?: readonly Shop[] // 今の地図のお店（shops に書く前でもすぐ「？」を出す）
  cleared?: ReadonlySet<string> // 地図の晴れたマス（自宅のまわり・町のクリアも入る）
  origin?: HintOrigin | null // 「？」のヒントをどこから測るか（今いる場所・無ければ自宅）。無ければヒントは出さない
  initialShopId?: string | null // 開いたらこのお店のカードの詳細を出す（お店のシートの「図鑑のカードを見る」。2026-11-24 B-19）
}

export function Zukan({ onLocate, onClose, mapShops, cleared, origin = null, initialShopId = null }: Props) {
  const [detail, setDetail] = useState<{ shop: ZukanShop; no: string } | null>(null)
  const [state, setState] = useState<{ status: 'loading' } | { status: 'error' } | { status: 'ready'; shops: ZukanShop[] }>({ status: 'loading' })
  // 'all' = すべての種類（2026-11-24 図鑑の充実）
  const [kind, setKind] = useState<ShopKind | 'all'>('all') // 開いたら「すべて」（2026-11-24 オーナー「必ずラーメン始まりになっている」）
  // 行った / まだ の絞り込み（2026-11-24 図鑑の充実）
  const [filter, setFilter] = useState<'all' | 'done' | 'yet'>('all')
  const [page, setPage] = useState(0)
  const [hint, setHint] = useState<{ id: string; at: { lat: number; lng: number } } | null>(null) // 押した「？」のカード（文は今の位置から毎回測る）
  const [opened] = useState({ mapShops, cleared }) // 開いたときの地図のお店と晴れたマス（開いている間は読み直さない）
  const auth = useContext(AuthContext)
  const [userId] = useState(() => auth?.session?.user.id ?? null) // 開いたときの人（NEW の記録の持ち主）
  const [stars, setStars] = useState<Map<string, number>>(new Map()) // お店 → わたしのいちばん新しい感想の星
  const [fresh, setFresh] = useState<Set<string>>(new Set()) // NEW の帯を出すお店（初めて埋まった。次に開くと消える）
  const tabsRef = useRef<HTMLElement>(null)
  const [tabsEnd, setTabsEnd] = useState(false) // 種類のタブを右の端までずらした（「›」を隠す）
  const [intro, setIntro] = useState(true) // 開いたときだけカードが下から順に出る

  useEffect(() => {
    let alive = true
    ;(async () => loadAllMine())()
      .then((list) => {
        if (!alive) return
        const m = new Map<string, number>()
        for (const r of list) if (!m.has(r.shopId)) m.set(r.shopId, r.stars) // 新しい順なので最初が最新
        setStars(m)
      })
      .catch(() => {}) // 星が読めなくても一覧は出す
    return () => {
      alive = false
    }
  }, [])

  useEffect(() => {
    let alive = true
    loadZukan(undefined, opened)
      .then((shops) => {
        if (!alive) return
        setState({ status: 'ready', shops })
        // NEW: 前に開いたときに見た「行ったお店」と比べ、今の分を覚える（次に開くと消える）
        if (userId) {
          const visited = [...buildZukan(shops).values()].flat().filter((s) => s.visits).map((s) => s.id)
          setFresh(newlyFilled(visited, readSeen(userId)))
          writeSeen(userId, visited)
        }
        setTimeout(() => alive && setIntro(false), 900) // 順に出る動きは開いたときだけ
      })
      .catch(() => alive && setState({ status: 'error' }))
    return () => {
      alive = false
    }
  }, [opened, userId])

  const byKind = useMemo(() => (state.status === 'ready' ? buildZukan(state.shops) : null), [state])
  // お店のシートから来たときは、読み込めたらそのお店の種類を選び、カードの詳細を開く（1 回だけ）
  const [jumped, setJumped] = useState(false)
  const [missing, setMissing] = useState(false) // お店のシートから来たのに、図鑑にそのお店が見つからなかった
  useEffect(() => {
    if (jumped || !initialShopId || !byKind) return
    setJumped(true)
    // 地図のお店（osm:）とホットペッパーのお店が 1 枚にまとまっていると id が違うので、地図の番号でも探す
    for (const [k, list] of byKind) {
      const i = list.findIndex((s) => s.id === initialShopId || s.mapId === initialShopId)
      if (i < 0) continue
      setKind(k)
      setPage(Math.floor(i / PAGE_SIZE))
      setDetail({ shop: list[i], no: cardNo([...byKind.values()].flat().findIndex((x) => x.id === list[i].id)) }) // 図鑑全体の通し番号
      return
    }
    setMissing(true)
  }, [jumped, initialShopId, byKind])
  const all = useMemo(() => (byKind ? [...byKind.values()].flat() : []), [byKind])
  // カードの No. は図鑑全体の通し番号（種類の順に並べた位置）。1 軒に 1 つで、どのタブ・絞り込みでも同じ
  // （2026-11-24 オーナー「すべてで No.001 がいくつもあるのはおかしい」。前は種類ごとの番号だった）
  const noOf = useMemo(() => {
    const m = new Map<string, string>()
    all.forEach((s, i) => m.set(s.id, cardNo(i)))
    return m
  }, [all])
  const kindList = kind === 'all' ? all : byKind?.get(kind) ?? []
  const list = filter === 'all' ? kindList : kindList.filter((s) => (filter === 'done') === (s.visits !== null))
  const pages = pageCount(list.length)
  const current = Math.min(page, Math.max(0, pages - 1))
  const shown = list.slice(current * PAGE_SIZE, (current + 1) * PAGE_SIZE)
  const total = all.length
  const filledAll = filledCount(all)
  const percent = total === 0 ? 0 : Math.round((filledAll / total) * 100)
  const kindFilled = filledCount(kindList)
  // 札の題（5 字以上の種類は「の」を抜いて 375px でも切れないように）
  const kindName = kind === 'all' ? 'すべて' : KIND_NAME[kind]
  const countLabel = [...kindName].length >= 5 ? `${kindName}コレクション` : `${kindName}のコレクション`
  const kindPercent = kindList.length === 0 ? 0 : Math.round((kindFilled / kindList.length) * 100)
  const lv = levelFor(expFromCounts(all.map((s) => s.visits?.count ?? 0)))
  // カードの下の段: ホットペッパーのひと言だけ。無いお店は空（2026-11-12 オーナー）
  const feature = (s: ZukanShop) => s.catch ?? ''

  if (detail) {
    return <ZukanDetail shop={detail.shop} no={detail.no} onBack={() => setDetail(null)} onLocate={() => onLocate(detail.shop)} />
  }

  return (
    <section className="zukan" aria-label="図鑑">
      <header className="zukan__banner">
        <h2 className="zukan__title">
          <span>お店図鑑</span>
        </h2>
        <button type="button" className="zukan__close" aria-label="閉じる" onClick={onClose}>
          <img src={closeIcon} alt="" />
        </button>
      </header>

      {state.status === 'loading' && <p className="zukan__note">図鑑を開いています…</p>}
      {missing && (
        <p className="zukan__note" role="status">
          このお店のカードは、まだ図鑑に入っていません。少しあとで開き直してください
        </p>
      )}
      {state.status === 'error' && <p className="zukan__note" role="alert">図鑑を読み込めませんでした</p>}

      {byKind && (
        <>
          <div className={`zukan__tabs-wrap${tabsEnd ? '' : ' zukan__tabs-wrap--more'}`}>
          <nav className="zukan__tabs" aria-label="ジャンル" ref={tabsRef} onScroll={(e) => {
            const t = e.currentTarget
            setTabsEnd(t.scrollLeft + t.clientWidth >= t.scrollWidth - 4)
          }}>
            <button
              type="button"
              className={`zukan__tab zukan__tab--all${kind === 'all' ? ' zukan__tab--on' : ''}`}
              aria-pressed={kind === 'all'}
              onClick={() => {
                setKind('all')
                setPage(0)
                setHint(null)
              }}
            >
              すべて
            </button>
            {KIND_ORDER.map((k) => (
              <button
                key={k}
                type="button"
                className={`zukan__tab${k === kind ? ' zukan__tab--on' : ''}`}
                aria-pressed={k === kind}
                onClick={() => {
                  setKind(k)
                  setPage(0)
                  setHint(null)
                }}
              >
                <img src={kindIcon(k)} alt="" />
                {KIND_NAME[k]}
              </button>
            ))}
          </nav>
          {!tabsEnd && (
            <button type="button" className="zukan__tabs-next" aria-label="ほかの種類を見る" onClick={() => tabsRef.current?.scrollBy?.({ left: tabsRef.current.clientWidth * 0.8, behavior: 'smooth' })}>
              <img src={nextIcon} alt="" />
            </button>
          )}
          </div>

          {/* 選んだ種類の集めた数と % の札（見本の「ラーメンのコレクション数 6 / 42」と円グラフ） */}
          <div className="zukan__summary">
            <div className="zukan__count">
              <span className="zukan__count-label">{countLabel}</span>
              <b aria-label={`${kindFilled}/${kindList.length} 訪問済み`}>
                <span className="zukan__num" style={{ '--n': kindFilled } as CSSProperties} key={`${kind}-${kindFilled}`}>
                  <span className="zukan__num-text">{kindFilled}</span>
                </span>
                <small>{` / ${kindList.length}`}</small>
              </b>
              {kind !== 'all' && <span className="zukan__all">{`全体 ${filledAll}/${total}`}</span>}
            </div>
            <div className="zukan__ring" role="img" aria-label={`コレクション率 ${kindPercent}%`}>
              <svg viewBox="0 0 40 40" aria-hidden="true">
                <circle cx="20" cy="20" r="16" pathLength={100} className="zukan__ring-bg" />
                <circle key={`${kind}-${kindPercent}`} cx="20" cy="20" r="16" pathLength={100} className="zukan__ring-fg" style={{ '--p': kindPercent } as CSSProperties} />
              </svg>
              <b>
                {kindPercent}
                <small>%</small>
              </b>
            </div>
            <div className="zukan__lv" role="img" aria-label={`Lv ${lv.level} 次の Lv まで あと ${lv.toNext} EXP コレクション ${filledAll} / ${total}（${percent}%）`}>
              <b>{`Lv ${lv.level}`}</b>
              <span>{`次まで ${lv.toNext}EXP`}</span>
            </div>
          </div>

          {/* 行った / まだ の絞り込み（2026-11-24） */}
          <div className="zukan__filter" role="group" aria-label="絞り込み">
            {(['all', 'done', 'yet'] as const).map((f) => (
              <button
                key={f}
                type="button"
                aria-pressed={filter === f}
                className={filter === f ? 'is-on' : ''}
                onClick={() => {
                  setFilter(f)
                  setPage(0)
                  setHint(null)
                }}
              >
                {/* 図鑑の言葉（カードの「訪問済み」の札）にそろえ、件数も出す（2026-11-24 オーナー「雑すぎ」） */}
                {f === 'all' ? '全部' : f === 'done' ? '訪問済み' : '未訪問'}
                <small>{f === 'all' ? kindList.length : f === 'done' ? kindFilled : kindList.length - kindFilled}</small>
              </button>
            ))}
          </div>

          {list.length === 0 ? (
            <p className="zukan__note">
              {kindList.length > 0 && filter === 'done' ? '訪問済みのお店はまだありません' : kindList.length > 0 && filter === 'yet' ? '未訪問のお店はありません。ぜんぶ訪問しました！' : 'まだ見つけたお店がありません。街を歩いて探してみてね'}
            </p>
          ) : (
            <>
              <ul className={`zukan__grid${intro ? ' zukan__grid--intro' : ''}`}>
                {shown.map((s, i) => {
                  const no = noOf.get(s.id) ?? cardNo(current * PAGE_SIZE + i)
                  const order = { '--i': i } as CSSProperties
                  const noRow = (stars: number | null) => (
                    <span className="zukan__no-row">
                      <img src={crownIcon} alt="" className="zukan__crown" />
                      <span className="zukan__no">{no}</span>
                      {stars !== null && (
                        <span className="zukan__stars" role="img" aria-label={`わたしの感想 星${stars}`}>
                          {[1, 2, 3, 4, 5].map((n) => (
                            <StarIcon key={n} on={n <= stars} />
                          ))}
                        </span>
                      )}
                    </span>
                  )
                  if (!s.visits) {
                    const back = (
                      <>
                        <span className="zukan__art">
                          <span className="zukan__shadow" style={{ '--art': `url(${listArt(s.kind)})` } as CSSProperties} />
                          <span className="zukan__q">？</span>
                        </span>
                        <img src={lockIcon} alt="" className="zukan__mark zukan__mark--lock" />
                        {noRow(null)}
                        <span className="zukan__name">？？？</span>
                        <span className="zukan__foot">
                          <span className="zukan__feat">
                            <img src={kindIcon(s.kind)} alt="" />
                            <span>{s.catch ?? ''}</span>
                          </span>
                          <span className="zukan__pill zukan__pill--locked">
                            <img src={hintIcon} alt="" />
                            <span>{origin ? hintShort(origin.pos, { lat: s.lat, lng: s.lng }) : `ヒント：${KIND_NAME[s.kind]}…？`}</span>
                          </span>
                        </span>
                      </>
                    )
                    return (
                      <li key={s.id} style={order}>
                        {origin ? (
                          <button
                            type="button"
                            className={`zukan__card zukan__card--unknown${hint?.id === s.id ? ' zukan__card--hinted' : ''}`}
                            aria-label="まだ行っていないお店のヒント"
                            onClick={() => setHint(hint?.id === s.id ? null : { id: s.id, at: { lat: s.lat, lng: s.lng } })}
                          >
                            {back}
                          </button>
                        ) : (
                          <div className="zukan__card zukan__card--unknown" aria-label="まだ行っていないお店">
                            {back}
                          </div>
                        )}
                      </li>
                    )
                  }
                  return (
                    <li key={s.id} style={order}>
                      <button
                        type="button"
                        className={`zukan__card zukan__card--visited zukan__card--${METAL[frameTier(s.visits.count)]}`}
                        onClick={() => setDetail({ shop: s, no })}
                        aria-label={`${s.name} ${s.visits.count}回行った`}
                      >
                        <span className="zukan__art">
                          {s.photoUrl ? <img src={s.photoUrl} alt="" className="zukan__photo" /> : <img src={listArt(s.kind)} alt="" className="zukan__model" />}
                        </span>
                        <img src={doneIcon} alt="" className="zukan__mark" />
                        {fresh.has(s.id) && (
                          <span className="zukan__new">
                            <img src={newBadge} alt="NEW!" />
                          </span>
                        )}
                        {noRow(stars.get(s.id) ?? (s.mapId ? stars.get(s.mapId) : undefined) ?? null)}
                        <span className={`zukan__name ${nameClass(s.name)}`}>
                          <span className="zukan__name-text">{s.name}</span>
                        </span>
                        <span className="zukan__foot">
                          <span className="zukan__feat">
                            <img src={kindIcon(s.kind)} alt="" />
                            <span>{feature(s)}</span>
                          </span>
                          <span className="zukan__pill">
                            <img src={visitIcon} alt="" />
                            <span className="zukan__cnt">{visitLabel(s.visits.count)}</span>
                          </span>
                        </span>
                      </button>
                    </li>
                  )
                })}
              </ul>
              {pages > 1 && (
                <div className="zukan__pager">
                  <button type="button" disabled={current === 0} onClick={() => { setPage(current - 1); setHint(null) }} aria-label="前のページ">
                    <img src={nextIcon} alt="" className="zukan__prev" />
                  </button>
                  <span>{`${current + 1} / ${pages}`}</span>
                  <button type="button" disabled={current >= pages - 1} onClick={() => { setPage(current + 1); setHint(null) }} aria-label="次のページ">
                    <img src={nextIcon} alt="" />
                  </button>
                </div>
              )}
            </>
          )}
        </>
      )}
      {hint && origin && (
        <div className="zukan__hintbar" role="status">
          <img src={hintIcon} alt="" />
          <span>{`このお店は ${whereText(origin, hint.at)}`}</span>
          <button type="button" aria-label="ヒントを閉じる" onClick={() => setHint(null)}>
            <img src={closeIcon} alt="" />
          </button>
        </div>
      )}
    </section>
  )
}
