// 図鑑の詳細の「わたしの感想」。いちばん新しい訪問の感想を出し、前の感想はたたんで並べる。
import { useCallback, useEffect, useState } from 'react'
import './reviews.css'
import { jstDay } from '../../checkin/domain/day.ts'
import { myReviewsByVisit, targetCheckin } from '../domain/review.ts'
import type { Review, VisitRef } from '../domain/review.ts'
import { loadMine, photoUrls } from '../infra/reviewsApi.ts'
import { ReviewEditor } from './ReviewEditor.tsx'
import { EmptyState, ErrorState, LoadingList } from '../../ui/kit/States.tsx'
import { KitIcon, StarRow } from '../../ui/kit/Icons.tsx'
import { PrimaryButton, SecondaryButton } from '../../ui/kit/Buttons.tsx'

type Props = { shopId: string; shopName: string; load?: typeof loadMine; photos?: typeof photoUrls }


function MyReview({ r, url, visitDay, onEdit }: { r: Review; url: string | undefined; visitDay: string; onEdit: () => void }) {
  return (
    <div className="rv-mine kit-plate">
      <div className="rv-mine__row">
        <span className="rv-mine__stars"><StarRow value={r.stars} size={16} /></span>
        {!r.isPublic && <span className="rv-mine__private"><KitIcon name="lock" size={14} />自分だけ</span>}
        <span className="rv-mine__day">{visitDay.replaceAll('-', '.')}</span>
      </div>
      <SecondaryButton size="sm" className="rv-mine__edit" aria-label={`${visitDay.replaceAll('-', '.')} の感想を編集`} onClick={onEdit}>
        編集
      </SecondaryButton>
      {r.body && <p className="rv-mine__memo">{r.body}</p>}
      {r.photoPath && url && (
        <div className="rv-polaroid">
          <span className="rv-polaroid__tape" aria-hidden="true" />
          <img src={url} alt="自分の写真" />
        </div>
      )}
    </div>
  )
}

export function MyReviews({ shopId, shopName, load = loadMine, photos = photoUrls }: Props) {
  const [data, setData] = useState<{ visits: VisitRef[]; mine: Review[] } | 'loading' | 'error'>('loading')
  const [urls, setUrls] = useState<Map<string, string>>(new Map())
  // 開いているエディター: どの訪問の感想か（新しく書く・前の感想を直す）
  const [editing, setEditing] = useState<{ checkinId: string; day: string; existing: Review | null } | null>(null)

  const reload = useCallback(() => {
    let alive = true
    load(shopId)
      .then((d) => {
        if (!alive) return
        setData(d)
        const paths = d.mine.flatMap((r) => (r.photoPath ? [r.photoPath] : []))
        photos(paths).then((m) => alive && setUrls(m)).catch(() => {})
      })
      .catch(() => alive && setData('error'))
    return () => {
      alive = false
    }
  }, [shopId, load, photos])

  useEffect(() => reload(), [reload])

  const ordered = typeof data === 'object' ? myReviewsByVisit(data.visits, data.mine) : []
  const target = typeof data === 'object' ? targetCheckin(data.visits, data.mine) : null
  const dayOf = (checkinId: string) => {
    const v = typeof data === 'object' ? data.visits.find((x) => x.checkinId === checkinId) : undefined
    return v ? jstDay(new Date(v.checkedInAt)) : ''
  }
  const edit = (r: Review) => setEditing({ checkinId: r.checkinId, day: dayOf(r.checkinId), existing: r })
  const writeLatest = () => target && setEditing({ checkinId: target.checkinId, day: dayOf(target.checkinId), existing: target.existing })
  const [first, ...older] = ordered

  return (
    <div className="zd-box kit-panel">
      <h3 className="zd-box__title">
        わたしの感想
        {/* 「書く」= 新しい感想（いちばん新しい訪問の分）。書いた感想は、それぞれの「編集」で直す（2026-11-13 オーナー）。
            いちばん新しい訪問がもう書いてあるときは、押せないボタンは出さず「次の訪問で書けます」の札だけ（感想は訪問 1 回に 1 つ。2026-12-03 段 1 監査 #6） */}
        {target && !target.existing && (
          <PrimaryButton size="sm" className="rv-write" aria-label="書く" icon={<KitIcon name="pencil" size={16} tone="mono" />} onClick={writeLatest}>
            書く
          </PrimaryButton>
        )}
      </h3>
      {target?.existing && <p className="rv-write__note">次に行った日に、新しい感想を書けます</p>}
      {data === 'loading' && <LoadingList rows={1} />}
      {data === 'error' && (
        <ErrorState
          compact
          title="感想を読み込めませんでした"
          onRetry={() => {
            setData('loading')
            reload()
          }}
        >
          電波のよい所で、もう一度ためしてください。
        </ErrorState>
      )}
      {typeof data === 'object' && first && (
        <>
          <MyReview r={first} url={urls.get(first.photoPath ?? '')} visitDay={dayOf(first.checkinId)} onEdit={() => edit(first)} />
          {older.length > 0 && (
            <details className="rv-older">
              <summary>{`前の感想（${older.length}件）`}</summary>
              {older.map((r) => (
                <MyReview key={r.id} r={r} url={urls.get(r.photoPath ?? '')} visitDay={dayOf(r.checkinId)} onEdit={() => edit(r)} />
              ))}
            </details>
          )}
        </>
      )}
      {typeof data === 'object' && !first && (
        <EmptyState compact title="まだ感想がありません">
          {target ? '行った日のことを、星とひとことで残せます。' : 'このお店に行くと、感想を書けるようになります。'}
        </EmptyState>
      )}
      {editing && (
        <ReviewEditor
          shopName={shopName}
          shopId={shopId}
          checkinId={editing.checkinId}
          visitDay={editing.day}
          existing={editing.existing}
          existingPhotoUrl={editing.existing?.photoPath ? (urls.get(editing.existing.photoPath) ?? null) : null}
          onSaved={() => {
            setEditing(null)
            reload()
          }}
          onDeleted={() => {
            setEditing(null)
            reload()
          }}
          onClose={() => setEditing(null)}
        />
      )}
    </div>
  )
}
