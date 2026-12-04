// マイページ（全画面）。キャラ・ニックネーム（変更可）・Lv、数字のカード、最近とった実績、自宅の場所の変更。
// 仕様: docs/superpowers/specs/2026-11-10-record-pins-badges-mypage-settings-design.md §3、SPEC S15（ニックネームは後から変更可・自宅の変更はマイページから）
import { useEffect, useMemo, useState } from 'react'
import './mypage.css'
import { Icon } from '../../ui/Icon.tsx'
import { checkNickname, NICKNAME_MAX } from '../../setup/domain/nickname.ts'
import { profileRepo } from '../../setup/infra/profileRepo.ts'
import { expFromShopIds, levelFor } from '../../zukan/domain/level.ts'
import { loadRecord } from '../../record/infra/recordApi.ts'
import type { ClearedCell, VisitEntry } from '../../record/domain/timeline.ts'
import { areaKm2At, areaTimeline } from '../../towns/domain/area.ts'
import type { ClearedTown } from '../../towns/domain/shape.ts'
import { evaluate, recentEarned } from '../../badges/domain/evaluate.ts'
import { BadgeMedal } from '../../badges/ui/BadgeMedal.tsx'
import type { LatLng } from '../../map/domain/geo.ts'
import { loadCoins } from '../infra/coins.ts'
import { ChangeHome } from './ChangeHome.tsx'
import { BackButton } from '../../ui/kit/NavButtons.tsx'
import { KitIcon } from '../../ui/kit/Icons.tsx'
import { PrimaryButton, RoundButton, SecondaryButton } from '../../ui/kit/Buttons.tsx'
import { CoinIcon } from '../../ui/CoinIcon.tsx'
import { MedalIcon, ShopIcon, SneakerIcon } from '../../record/ui/recordArt.tsx'
import { standArtUrl } from '../../gacha/infra/gachaApi.ts'
import pedestalUrl from '../../assets/gacha/ui/03-stage.webp'
import { EmptyState, ErrorState, LoadingList } from '../../ui/kit/States.tsx'
import { Num } from '../../ui/kit/Num.tsx'

type Data = { cells: ClearedCell[]; visits: VisitEntry[]; towns: ClearedTown[]; coins: number | null }
type Props = {
  userId: string
  nickname: string | null
  characterId: number // いま使っているキャラ（無ければ最初のキャラ）
  home: LatLng | null
  onNicknameChanged: (nickname: string) => void
  onOpenBadges: () => void
  onOpenCharacters: () => void // キャラ一覧（左上のキャラを押したときと同じ画面）
  onClose: () => void
}

export function MyPage(p: Props) {
  const [data, setData] = useState<Data | null>(null)
  const [failed, setFailed] = useState(false)
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState('')
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)
  const [changingHome, setChangingHome] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let alive = true
    Promise.all([loadRecord(), loadCoins().catch(() => null)])
      .then(([r, coins]) => alive && setData({ cells: r.cells, visits: r.visits, towns: r.towns, coins }))
      .catch(() => alive && setFailed(true))
    return () => {
      alive = false
    }
  }, [attempt])

  const visited = data ? new Set(data.visits.map((v) => v.shopId)).size : 0
  const lv = levelFor(data ? expFromShopIds(data.visits.map((v) => v.shopId)) : 0)
  const progress = lv.span > 0 ? lv.into / lv.span : 0
  // 晴れた広さ = マス ＋ クリアした町（二重に数えない）
  const area = useMemo(() => (data ? areaTimeline(data.cells, data.towns) : null), [data])
  const badges = useMemo(
    () => (data && area ? evaluate({ visits: data.visits, cellTimes: area.cellTimes, townAreas: area.townAreas, home: p.home }) : []),
    [data, area, p.home],
  )
  const earnedCount = badges.filter((b) => b.earnedAt !== null).length
  const recent = recentEarned(badges, 3)

  const startEdit = () => {
    setDraft(p.nickname ?? '')
    setSaveError(null)
    setEditing(true)
  }
  const save = async () => {
    const c = checkNickname(draft)
    if (!c.ok) {
      setSaveError(c.reason === 'empty' ? 'ニックネームを入れてください' : `${NICKNAME_MAX}文字までです`)
      return
    }
    setSaving(true)
    try {
      await profileRepo.updateNickname(p.userId, c.value)
      p.onNicknameChanged(c.value)
      setEditing(false)
    } catch {
      setSaveError('保存できませんでした')
    } finally {
      setSaving(false)
    }
  }

  if (changingHome) return <ChangeHome userId={p.userId} onSaved={() => window.location.reload()} onCancel={() => setChangingHome(false)} />

  return (
    <section className="mp" aria-label="マイページ">
      <header className="mp__bar">
        <BackButton className="mp__back" onClick={p.onClose} />
        <h2>マイページ</h2>
      </header>

      <div className="mp__hero">
        <button type="button" className="mp__stage" aria-label="キャラ一覧を開く" onClick={p.onOpenCharacters}>
          <span className="mp__scene">
            <img className="mp__pedestal" src={pedestalUrl} alt="" />
            <img className="mp__char" src={standArtUrl(p.characterId)} alt="" />
          </span>
        </button>
        <div className="mp__who">
          {editing ? (
            <div className="mp__edit">
              <input aria-label="ニックネーム" value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={NICKNAME_MAX * 2} />
              <PrimaryButton size="sm" onClick={() => void save()} disabled={saving}>{saving ? '保存中…' : '保存'}</PrimaryButton>
              <SecondaryButton size="sm" onClick={() => setEditing(false)}>やめる</SecondaryButton>
            </div>
          ) : (
            <div className="mp__name">
              <b>{p.nickname ?? 'あなた'}</b>
              <RoundButton label="ニックネームを変える" onClick={startEdit}>
                <KitIcon name="pencil" size={22} />
              </RoundButton>
            </div>
          )}
          {saveError && <p className="mp__error" role="alert">{saveError}</p>}
          <div className="mp__lv">{`Lv ${lv.level}`}</div>
          <div className="mp__lvbar"><i style={{ width: `${Math.round(progress * 100)}%` }} /></div>
          <small>次の Lv まで あと <Num value={lv.toNext} unit=" EXP" inline /></small>
        </div>
      </div>

      {failed && (
        <ErrorState
          title="記録を読み込めませんでした"
          onRetry={() => {
            setFailed(false)
            setAttempt((n) => n + 1)
          }}
        >
          電波のよい所で、もう一度お試しください。
        </ErrorState>
      )}
      {!data && !failed && <LoadingList rows={2} />}

      {data && (
        <>
          <div className="mp__cards">
            <div className="mp__card"><ShopIcon /><span>行ったお店</span><b>{visited}</b></div>
            <div className="mp__card"><SneakerIcon /><span>晴れた広さ（km²）</span><b>{(area ? areaKm2At(area, Infinity) : 0).toFixed(2)}</b></div>
            <div className="mp__card"><MedalIcon /><span>実績</span><b>{earnedCount}</b></div>
            <div className="mp__card"><CoinIcon size={32} /><span>グルメコイン</span><b>{data.coins === null ? '—' : <Num value={data.coins} />}</b></div>
          </div>

          <div className="mp__head">
            <h3>最近とった実績</h3>
            <button type="button" onClick={p.onOpenBadges}>すべて見る<KitIcon name="chevronRight" size={14} tone="mono" /></button>
          </div>
          {recent.length === 0 ? (
            <EmptyState compact title="まだ実績がありません">お店に行くと、実績がもらえます。</EmptyState>
          ) : (
            <div className="mp__badges">
              {recent.map((b) => <BadgeMedal key={b.def.id} state={b} size={92} />)}
            </div>
          )}
        </>
      )}

      <button type="button" className="mp__row" onClick={() => setChangingHome(true)}>
        <span><Icon name="home" size={20} />自宅の場所を変える</span>
        <KitIcon name="chevronRight" size={16} tone="mono" />
      </button>
    </section>
  )
}
