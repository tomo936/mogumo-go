// キャラ一覧（A15。地図の左上のキャラを押すと開く）。図鑑とは違う形: 上半分に選んでいるキャラを大きく、下半分に全身の原画の一覧。
// 設計 docs/superpowers/specs/2026-11-17-gacha-design.md の 5。3D を回して見るのは 3D が届いてから
import { useCallback, useState } from 'react'
import './charList.css'
import { CHARACTERS } from '../domain/characters.ts'
import type { Rarity } from '../domain/characters.ts'
import { FRIENDSHIP_MAX, friendshipHearts } from '../domain/gacha.ts'
import { standArtUrl } from '../infra/gachaApi.ts'

import { Stars } from './GachaScreen.tsx'
import { AvatarViewer } from './AvatarViewer.tsx'
import pedestalUrl from '../../assets/gacha/ui/03-stage.webp'
import { BackButton } from '../../ui/kit/NavButtons.tsx'
import { KitIcon } from '../../ui/kit/Icons.tsx'
import { Spinner, Toast, useDelayed } from '../../ui/kit/Feedback.tsx'

type Props = {
  owned: ReadonlyMap<number, number> // 持っているガチャのキャラ → ダブった数
  currentId: number
  onPick: (id: number) => Promise<boolean>
  onClose: () => void
}
type Filter = 'all' | Rarity

const isStarter = (id: number) => id === 101 || id === 102

export function CharacterList({ owned, currentId, onPick, onClose }: Props) {
  const using = currentId // 使っているキャラは持ち主（MapPage の profile）の 1 か所だけ。ここで写しを持たない（ZUKAN-6: 写しが食い違う元になる）
  const [sel, setSel] = useState(currentId)
  const [filter, setFilter] = useState<Filter>('all')
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)
  const spin = useDelayed(busy, 150)
  const clearFailed = useCallback(() => setFailed(false), [])
  const has = (id: number) => isStarter(id) || owned.has(id)
  const c = CHARACTERS.find((x) => x.id === sel) ?? CHARACTERS[0]
  const hearts = isStarter(c.id) ? null : friendshipHearts(owned.get(c.id) ?? 0)
  const shown = CHARACTERS.filter((x) => filter === 'all' || x.rarity === filter)
  const count = CHARACTERS.filter((x) => has(x.id)).length

  const pick = async () => {
    setBusy(true)
    setFailed(false)
    const ok = await onPick(sel)
    setBusy(false)
    if (!ok) setFailed(true) // 使うキャラは、持ち主が変えたあと currentId で渡ってくる
  }

  return (
    <section className="cl" aria-label="キャラ">
      <header className="cl__bar">
        <BackButton className="cl__back" onClick={onClose} />
        <h1>キャラ</h1>
        <span className="cl__count">{`${count} / ${CHARACTERS.length}`}</span>
      </header>

      <section className={hearts === FRIENDSHIP_MAX ? 'cl__big is-max' : 'cl__big'} aria-label="選んでいるキャラ">
        {/* 台は動かさず、上のキャラだけ替える（光の柱は 2026-11-17 オーナー「光いらない」で外した）。足は台の上面（高さの 78%）に乗る（AvatarViewer の FEET と同じ） */}
        <div className="cl__stage">
          <img className="cl__pedestal" src={pedestalUrl} alt="" />
          <div className="cl__who" key={c.id}>
            {/* 3D があるキャラは 3D（回して見られる）、無ければ原画 */}
            <AvatarViewer id={c.id} fallback={<img className="cl__art" src={standArtUrl(c.id)} alt="" />} />
          </div>
        </div>
        <div className="cl__info">
          <div className="cl__meta">
            {c.rarity ? <Stars n={c.rarity} /> : <span className="cl__first">はじめのなかま</span>}
            <b className="cl__name">{c.name}</b>
            {hearts !== null && (
              <span className="cl__hearts" aria-label={`なかよし度 ${hearts}`}>
                {Array.from({ length: hearts }, (_, i) => <KitIcon key={i} name="heart" size={14} />)}
                <span className="cl__hearts-off">{Array.from({ length: FRIENDSHIP_MAX - hearts }, (_, i) => <KitIcon key={i} name="heart" size={14} tone="mono" />)}</span>
              </span>
            )}
          </div>
          <button type="button" className="cl__use" disabled={busy || sel === using} onClick={() => void pick()}>
            {busy && spin && <Spinner size={14} />}
            {sel === using ? '使っています' : busy ? '少し待ってね…' : 'このキャラにする'}
          </button>
        </div>
      </section>

      {failed && <Toast tone="error" message="キャラを変えられませんでした。通信のよい所で、もう一度お試しください" onDone={clearFailed} />}

      <div className="cl__tabs" role="tablist">
        {(['all', 5, 4, 3] as Filter[]).map((f) => (
          <button key={f} type="button" role="tab" aria-label={f === 'all' ? undefined : `星${f}`} aria-selected={filter === f} className={filter === f ? 'is-on' : ''} onClick={() => setFilter(f)}>
            {f === 'all' ? '全部' : (<><KitIcon name="star" size={14} />{f}</>)}
          </button>
        ))}
      </div>

      <ul className="cl__list">
        {shown.map((x) => {
          const mine = has(x.id)
          const max = !isStarter(x.id) && friendshipHearts(owned.get(x.id) ?? 0) === FRIENDSHIP_MAX
          return (
            <li key={x.id}>
              <button
                type="button"
                className={['cl__cell', sel === x.id && 'is-sel', !mine && 'is-locked', max && 'is-max'].filter(Boolean).join(' ')}
                disabled={!mine}
                aria-label={mine ? x.name : `${x.name}（まだ出会っていない）`}
                aria-pressed={sel === x.id}
                onClick={() => {
                  setSel(x.id)
                  setFailed(false)
                }}
              >
                <img src={standArtUrl(x.id)} alt="" />
                {x.id === using && <span className="cl__using">使用中</span>}
                {x.rarity && (
                  <span className={`cl__r cl__r--${x.rarity}`} aria-label={`星${x.rarity}`}>
                    <KitIcon name="star" size={12} />
                    {x.rarity}
                  </span>
                )}
              </button>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
