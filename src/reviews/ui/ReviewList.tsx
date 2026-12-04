// 図鑑の詳細の「みんなの感想」。他人の公開の感想だけ（RLS が守る）。10 件ずつ、写真は押すと大きく、「⋯」から通報。
import { useContext, useEffect, useState } from 'react'
import { AuthContext, isGuest } from '../../auth/AuthContext.ts'
import './reviews.css'
import { EmptyState, ErrorState, LoadingList } from '../../ui/kit/States.tsx'
import type { Review } from '../domain/review.ts'
import { loadOthers, loadSummary, photoUrls, reportReview } from '../infra/reviewsApi.ts'
import { CloseButton } from '../../ui/kit/NavButtons.tsx'
import { KitIcon, StarRow } from '../../ui/kit/Icons.tsx'
import { DangerButton, SecondaryButton, TextLink } from '../../ui/kit/Buttons.tsx'

type Props = {
  shopId: string
  load?: typeof loadOthers
  summary?: typeof loadSummary
  report?: typeof reportReview
  photos?: typeof photoUrls
}

const AV_COLORS = ['#e8782f', '#7fb8e6', '#d98a4e', '#c79be0', '#f2a93b']
const avColor = (userId: string) => AV_COLORS[[...userId].reduce((s, c) => s + c.charCodeAt(0), 0) % AV_COLORS.length]

function Item({ r, url, onZoom, report, canReport }: { r: Review; url: string | undefined; onZoom: (u: string) => void; report: typeof reportReview; canReport: boolean }) {
  const name = r.nickname ?? 'だれか'
  const [menu, setMenu] = useState<'closed' | 'confirm' | 'sending' | 'done' | 'error'>('closed')
  async function send() {
    setMenu('sending')
    try {
      await report(r.id)
      setMenu('done')
    } catch {
      setMenu('error')
    }
  }
  return (
    <li className="rv-item">
      <span className="rv-item__av" style={{ background: avColor(r.userId) }} aria-hidden="true">
        {[...name][0]}
      </span>
      <div className="rv-item__body">
        <div className="rv-item__name">
          {name}
          <StarRow value={r.stars} size={14} />
        </div>
        {r.body && <p>{r.body}</p>}
        {r.photoPath && url && (
          <button type="button" className="rv-item__photo" aria-label="写真を大きく見る" onClick={() => onZoom(url)}>
            <img src={url} alt="" />
          </button>
        )}
        {menu === 'confirm' && (
          <div className="rv-item__confirm">
            <span>この感想を通報しますか？</span>
            <DangerButton size="sm" onClick={send}>
              通報する
            </DangerButton>
            <SecondaryButton size="sm" onClick={() => setMenu('closed')}>
              やめる
            </SecondaryButton>
          </div>
        )}
        {menu === 'sending' && <p className="rv-item__msg">送っています…</p>}
        {menu === 'done' && <p className="rv-item__msg">通報しました</p>}
        {menu === 'error' && <p className="rv-item__msg">通報できませんでした</p>}
      </div>
      {canReport && (
        <button type="button" className="rv-item__more" aria-label={`${name} さんの感想のメニュー`} onClick={() => setMenu(menu === 'confirm' ? 'closed' : 'confirm')} disabled={menu === 'done' || menu === 'sending'}>
          ⋯
        </button>
      )}
    </li>
  )
}

export function ReviewList({ shopId, load = loadOthers, summary = loadSummary, report = reportReview, photos = photoUrls }: Props) {
  const canReport = !isGuest(useContext(AuthContext)?.session ?? null) // 通報はゲストにはできない（A3。サーバーの決まりも同じ）
  const [items, setItems] = useState<Review[]>([])
  const [state, setState] = useState<'loading' | 'ready' | 'error'>('loading')
  const [page, setPage] = useState(0)
  const [hasMore, setHasMore] = useState(false)
  const [sum, setSum] = useState<{ avg: number; count: number } | null>(null)
  const [urls, setUrls] = useState<Map<string, string>>(new Map())
  const [zoom, setZoom] = useState<string | null>(null)
  const [tries, setTries] = useState(0) // 「もう一度」を押した回数

  useEffect(() => {
    let alive = true
    summary(shopId).then((s) => alive && setSum(s)).catch(() => {})
    return () => {
      alive = false
    }
  }, [shopId, summary])

  useEffect(() => {
    let alive = true
    load(shopId, page)
      .then((res) => {
        if (!alive) return
        setItems((prev) => (page === 0 ? res.items : [...prev, ...res.items]))
        setHasMore(res.hasMore)
        setState('ready')
        const paths = res.items.flatMap((r) => (r.photoPath ? [r.photoPath] : []))
        photos(paths).then((m) => alive && setUrls((prev) => new Map([...prev, ...m]))).catch(() => {})
      })
      .catch(() => alive && setState('error'))
    return () => {
      alive = false
    }
  }, [shopId, page, load, photos, tries])

  return (
    <div className="zd-box kit-panel">
      <h3 className="zd-box__title">
        みんなの感想
        {sum && sum.count > 0 && <small>{`${sum.count}件`}</small>}
        {sum && sum.count > 0 && (
          <span className="zd-box__avg">
            <KitIcon name="star" size={16} />
            {sum.avg.toFixed(1)}
          </span>
        )}
      </h3>
      {state === 'loading' && items.length === 0 && <LoadingList rows={2} />}
      {state === 'error' && items.length === 0 && (
        <ErrorState
          compact
          title="感想を読み込めませんでした"
          onRetry={() => {
            setState('loading')
            setTries((n) => n + 1)
          }}
        >
          電波のよい所で、もう一度お試しください。
        </ErrorState>
      )}
      {state === 'ready' && items.length === 0 && (
        <EmptyState compact title="まだ感想がありません">
          行ったことがあるお店なら、最初の感想を書けます。
        </EmptyState>
      )}
      {items.length > 0 && (
        <ul className="rv-list">
          {items.map((r) => (
            <Item key={r.id} r={r} url={r.photoPath ? urls.get(r.photoPath) : undefined} onZoom={setZoom} report={report} canReport={canReport} />
          ))}
        </ul>
      )}
      {hasMore && (
        <TextLink className="zd-box__more" onClick={() => setPage(page + 1)}>
          もっと見る
        </TextLink>
      )}
      {zoom && (
        <div className="rv-zoom" role="dialog" aria-label="写真">
          <img src={zoom} alt="" />
          <CloseButton className="rv-zoom__close" label="写真を閉じる" onClick={() => setZoom(null)} />
        </div>
      )}
    </div>
  )
}
