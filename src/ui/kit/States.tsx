// 空・失敗・読み込み中・位置情報オフの共通部品（2026-12-03 段 2）。
// 空 = ポコタンの絵＋ 1 行の見出し＋ 1 行の案内（＋ 主ボタン 1 つ）。失敗 = 何が起きたか＋直し方＋「もう一度」。
// 読み込み中 = 中身と同じ形のうすい骨組み（光が横にゆっくり流れる。動きを減らす設定のときは止める）。
import type { ReactNode } from 'react'
import './kit.css'
import { PrimaryButton, SecondaryButton } from './Buttons.tsx'
import calm from '../../assets/poko/calm.webp'
import happy from '../../assets/poko/happy.webp'
import sleepy from '../../assets/poko/sleepy.webp'
import worried from '../../assets/poko/worried.webp'

export type PokoMood = 'calm' | 'sleepy' | 'worried' | 'happy'
const POKO: Record<PokoMood, string> = { calm, sleepy, worried, happy }

type Action = { label: string; onClick: () => void }

type EmptyProps = {
  mood?: PokoMood
  title: string
  children?: ReactNode // 次に何をすればいいかの短い 1 行
  action?: Action // あれば主ボタン 1 つ
  compact?: boolean // 小さな枠（感想の箱の中など）
  className?: string
}

// 空: 「まだ無い」ことと「どうすれば出るか」を 1 つの塊で
export function EmptyState({ mood = 'calm', title, children, action, compact, className }: EmptyProps) {
  return (
    <div className={['kit-state', compact && 'kit-state--compact', className].filter(Boolean).join(' ')}>
      <img className="kit-state__art" src={POKO[mood]} alt="" />
      <p className="kit-state__title">{title}</p>
      {children && <p className="kit-state__text">{children}</p>}
      {action && (
        <PrimaryButton size="md" onClick={action.onClick}>
          {action.label}
        </PrimaryButton>
      )}
    </div>
  )
}

type ErrorProps = {
  title: string // 何が起きたか（例: 感想を読み込めませんでした）
  children?: ReactNode // 直し方（例: 電波のよい所でもう一度ためしてください）
  onRetry?: () => void
  retryLabel?: string
  compact?: boolean
  className?: string
}

// 失敗: 困った顔のポコタン＋ 何が起きたか＋ 直し方＋ 「もう一度」。あやまる言い方にしない
export function ErrorState({ title, children, onRetry, retryLabel = 'もう一度', compact, className }: ErrorProps) {
  return (
    <div className={['kit-state', compact && 'kit-state--compact', className].filter(Boolean).join(' ')} role="alert">
      <img className="kit-state__art" src={POKO.worried} alt="" />
      <p className="kit-state__title">{title}</p>
      {children && <p className="kit-state__text">{children}</p>}
      {onRetry && (
        <SecondaryButton size="md" onClick={onRetry}>
          {retryLabel}
        </SecondaryButton>
      )}
    </div>
  )
}

// 骨組みの 1 つ。形は shape で（line = 文字の行、title = 見出し、card = 札、thumb = 丸い絵）
export function Skeleton({ shape = 'line', width, className }: { shape?: 'line' | 'title' | 'card' | 'thumb'; width?: string | number; className?: string }) {
  return <span className={['kit-skel', `kit-skel--${shape}`, className].filter(Boolean).join(' ')} style={width === undefined ? undefined : { width }} aria-hidden="true" />
}

// 読み込み中の一覧: 札の形の骨組みを rows 個。読み上げには「読み込んでいます」だけ伝える
export function LoadingList({ rows = 3, label = '読み込んでいます', shape = 'card' }: { rows?: number; label?: string; shape?: 'card' | 'row' }) {
  return (
    <div className="kit-loading" role="status" aria-label={label}>
      {Array.from({ length: rows }, (_, i) =>
        shape === 'card' ? (
          <div className="kit-loading__card" key={i}>
            <Skeleton shape="thumb" />
            <div className="kit-loading__lines">
              <Skeleton shape="title" width="55%" />
              <Skeleton width="90%" />
              <Skeleton width="70%" />
            </div>
          </div>
        ) : (
          <div className="kit-loading__row" key={i}>
            <Skeleton shape="thumb" />
            <Skeleton shape="title" width="60%" />
          </div>
        ),
      )}
    </div>
  )
}

// 位置情報オフ・現在地なしの全画面（白い画面に既定の青いボタンをやめた形）。
// steps があれば番号つきの手順にする。action は主ボタン
export function LocationOffScreen({ mood = 'sleepy', title, lead, steps, action }: { mood?: PokoMood; title: string; lead?: string; steps?: string[]; action: Action }) {
  return (
    <div className="kit-locoff" role="alert">
      <div className="kit-locoff__card kit-panel kit-panel--sheet">
        <img className="kit-state__art" src={POKO[mood]} alt="" />
        <h1 className="kit-locoff__title">{title}</h1>
        {lead && <p className="kit-state__text">{lead}</p>}
        {steps && (
          <ol className="kit-locoff__steps">
            {steps.map((s) => (
              <li key={s}>{s}</li>
            ))}
          </ol>
        )}
        <PrimaryButton wide onClick={action.onClick}>
          {action.label}
        </PrimaryButton>
      </div>
    </div>
  )
}
