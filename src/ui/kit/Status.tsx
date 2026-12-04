// 表示の部品（押せない）。2026-12-02 案。まだ画面にはつないでいない。
// 決まり: 厚み・影・つやを付けない。半円の形にしない（角 8px の札・丸い判子・旗・文字だけ）。button にしない。
import type { ReactNode } from 'react'
import './kit.css'
import { KitIcon } from './Icons.tsx'

export type Tier = 'bronze' | 'silver' | 'gold'

// 種類の札（ラーメンなど）。bare = 地なし（カードの中で文字と並べるとき）
export function KindLabel({ icon, children, bare }: { icon?: string; children: ReactNode; bare?: boolean }) {
  return (
    <span className={`kit-tag${bare ? ' kit-tag--bare' : ''}`}>
      {icon && <img src={icon} alt="" />}
      {children}
    </span>
  )
}

// ヒント（方角と距離）: 電球＋むらさきの文字
export function HintText({ children }: { children: ReactNode }) {
  return (
    <span className="kit-hint">
      <KitIcon name="bulb" size={18} />
      {children}
    </span>
  )
}

// 数の札。dot = 赤い点（新着）、soft = ボタンの中の数（地を薄く）
export function CountBadge({ n, tone = 'solid', label }: { n?: number; tone?: 'solid' | 'soft' | 'dot'; label?: string }) {
  if (tone === 'dot') return <span className="kit-count kit-count--dot" role="img" aria-label={label ?? '新着あり'} />
  return (
    <span className={`kit-count${tone === 'soft' ? ' kit-count--soft' : ''}`} {...(label ? { role: 'img', 'aria-label': label } : {})}>
      {n}
    </span>
  )
}

// NEW（初めて埋まったカードなど）
export function NewTag() {
  return <span className="kit-new">NEW</span>
}

// 訪問 案A: 判子。回数の段の色で押す
export function VisitStamp({ count, tier }: { count: number; tier: Tier }) {
  return (
    <span className={`kit-stamp kit-tier--${tier}`} role="img" aria-label={`${count}回 訪問`}>
      <span className="kit-stamp__label">訪問</span>
      <span className="kit-stamp__num">
        {count}
        <small>回</small>
      </span>
    </span>
  )
}

// 訪問 案B: 小旗＋文字（入れ物なし・上に点線）
export function VisitLine({ count, tier }: { count: number; tier: Tier }) {
  return (
    <span className={`kit-visitline kit-tier--${tier}`}>
      <KitIcon name="flag" size={18} />
      訪問
      <b>
        {count}
        <small>回</small>
      </b>
    </span>
  )
}

// 訪問 案C: しおりのリボン（済みの ✓ と回数をひとつに）。金・銀・銅の金属のつや
export function VisitRibbon({ count, tier }: { count: number; tier: Tier }) {
  return (
    <span className={`kit-ribbon kit-tier--${tier}`} role="img" aria-label={`${count}回 訪問`}>
      <svg className="kit-ribbon__check" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
        <circle cx="12" cy="12" r="10.5" fill="rgba(255,255,255,0.55)" stroke="var(--rb-ink)" strokeWidth="1.8" />
        <path d="M7.2 12.4l3.3 3.3 6.3-7" fill="none" stroke="var(--rb-ink)" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <span className="kit-ribbon__num">{`${count}回`}</span>
    </span>
  )
}
