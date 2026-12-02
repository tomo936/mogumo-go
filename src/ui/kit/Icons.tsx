// アプリ共通のアイコン 1 組（2026-12-02 案。まだ画面にはつないでいない）。
// 描き方の決まり（見本 art/reference/zukan-v3・record-v2 の印に合わせる）:
//   24×24 の升に 1.5 の余白。形は角を丸めた太めの線（1.8、端と角は丸）で縁取り、中をパステルで塗る。左上に白いつやを 1 本。
//   色の役: b = 塗り＋茶色の縁、l = 茶色の線だけ、f = 茶色の塗り（鍵穴など）、w/wf = 白の線・塗り、j = 縁なしの差し色、h = つや。
//   tone="mono" にすると同じ形を currentColor の線だけで描く（ボタンの中の小さな印に。つやと差し色は消える）。
// 「NEW」は 16〜24px では字が読めないので、アイコンにしない（Status.tsx の NewTag を使う）。
import type { ReactNode } from 'react'
import './kit.css'

import type { KitIconName } from './iconNames.ts'

const GOLD = '#ffcf4a'
const chevron = (rot: number) => <path className="lb" d="M9.5 5.5L16 12l-6.5 6.5" transform={`rotate(${rot} 12 12)`} />

const ICONS: Record<KitIconName, ReactNode> = {
  crown: (
    <>
      <path className="b" fill={GOLD} d="M4.2 9.8l3.6 3 4.2-6 4.2 6 3.6-3-1.3 8.6a1.4 1.4 0 01-1.4 1.2H6.9a1.4 1.4 0 01-1.4-1.2z" />
      <path className="l" d="M5.9 15.6h12.2" />
      <circle className="b" fill="#ffe58f" cx="4.2" cy="8.6" r="1.5" />
      <circle className="b" fill="#ffe58f" cx="12" cy="5.3" r="1.6" />
      <circle className="b" fill="#ffe58f" cx="19.8" cy="8.6" r="1.5" />
      <circle className="j" fill="#ff8fa3" cx="12" cy="12.9" r="1.3" />
      <path className="h" d="M7.6 17.6h2.4" />
    </>
  ),
  star: (
    <>
      <path className="b" fill="#ffc93a" d="M12 3.4l2.5 5.2 5.6.8-4.1 3.9 1 5.6L12 16.2l-5 2.7 1-5.6-4.1-3.9 5.6-.8z" />
      <path className="h" d="M8.9 10.1l1.6-.3" />
    </>
  ),
  starOff: <path className="b off" fill="#f5e6cc" d="M12 3.4l2.5 5.2 5.6.8-4.1 3.9 1 5.6L12 16.2l-5 2.7 1-5.6-4.1-3.9 5.6-.8z" />,
  check: (
    <>
      <circle className="b" fill="#ff9f3a" cx="12" cy="12" r="8.8" />
      <path className="w" d="M7.9 12.3l2.8 2.8 5.4-5.8" />
    </>
  ),
  pencil: (
    <>
      <path className="b" fill="#ffd36e" d="M15.4 5.2l3.4 3.4-9.9 9.9-3.4-3.4z" />
      <path className="b" fill="#f7a1a8" d="M15.4 5.2l1.3-1.3a1.7 1.7 0 012.4 0l1 1a1.7 1.7 0 010 2.4l-1.3 1.3z" />
      <path className="b" fill="#f8dcb8" d="M5.5 15.1l3.4 3.4-4.6 1.2z" />
      <path className="f" d="M4.3 19.7l.5-2 1.5 1.5z" />
      <path className="h" d="M14.4 8.1l-6 6" />
    </>
  ),
  flag: (
    <>
      <path className="b" fill="#ff9a3c" d="M6.4 4.6c3.2-1.6 5.6 1.4 9.4 0 .8-.3 1.6.2 1.6 1v6.7c0 .5-.3.9-.8 1.1-3.6 1.4-6.1-1.5-10.2 0z" />
      <path className="l" d="M6 3.6v16.8" />
      <path className="h" d="M8.6 6.6c1-.3 1.9-.1 2.8.3" />
    </>
  ),
  lock: (
    <>
      <path className="l" d="M8.2 10.6V8.3a3.8 3.8 0 017.6 0v2.3" />
      <rect className="b" fill="#b9a3ea" x="5" y="10.4" width="14" height="10" rx="3" />
      <circle className="f" cx="12" cy="14.6" r="1.5" />
      <path className="l" d="M12 15.4v2" />
      <path className="h" d="M7.6 13.2v3" />
    </>
  ),
  bulb: (
    <>
      <path className="b" fill="#ffd84a" d="M12 3.2a6 6 0 00-3.6 10.8c.6.5 1 1.2 1 2V17h5.2v-1c0-.8.4-1.5 1-2A6 6 0 0012 3.2z" />
      <path className="b" fill="#ead6b4" d="M9.4 17h5.2v1.5a1.6 1.6 0 01-1.6 1.6h-2a1.6 1.6 0 01-1.6-1.6z" />
      <path className="h" d="M8.8 8.4a3.4 3.4 0 012.2-2.4" />
    </>
  ),
  pin: (
    <>
      <path className="b" fill="#ff8a5c" d="M12 21s-6.6-5.8-6.6-11.1a6.6 6.6 0 1113.2 0C18.6 15.2 12 21 12 21z" />
      <circle className="wf" cx="12" cy="9.9" r="2.4" />
    </>
  ),
  calendar: (
    <>
      <rect className="b" fill="#fff6e8" x="3.8" y="5" width="16.4" height="15.2" rx="3" />
      <path className="b" fill="#ff9f5a" d="M3.8 8a3 3 0 013-3h10.4a3 3 0 013 3v1.6H3.8z" />
      <path className="l" d="M8.2 3.2v3.4M15.8 3.2v3.4M8.9 14.4l2.2 2.2 4.2-4.3" />
    </>
  ),
  globe: (
    <>
      <circle className="b" fill="#a3dcf5" cx="12" cy="12" r="8.6" />
      <path className="j" fill="#a9de8f" d="M6.4 8.4c1.4-1 3.4-.9 4 .2.5.9-.3 1.8-1.4 2.1-1 .3-1.1 1.6-2.2 1.6-.9 0-1.5-1-1.3-2 .1-.7.4-1.3.9-1.9zM13.6 13.3c1.3-.6 2.9-.2 3.5.8.5.9-.2 2.1-1.3 2.7-1.1.6-2.5.6-3-.4-.4-.9-.1-2.5.8-3.1z" />
      <path className="lt" d="M12 3.4c-2.4 2.3-3.6 5.2-3.6 8.6s1.2 6.3 3.6 8.6M12 3.4c2.4 2.3 3.6 5.2 3.6 8.6s-1.2 6.3-3.6 8.6M3.6 12h16.8" />
    </>
  ),
  heart: (
    <>
      <path className="b" fill="#ff8fa3" d="M12 19.8s-7.6-4.5-7.6-10.1A4.2 4.2 0 0112 7.2a4.2 4.2 0 017.6 2.5c0 5.6-7.6 10.1-7.6 10.1z" />
      <path className="h" d="M7.2 9.6a2.3 2.3 0 011.7-1.8" />
    </>
  ),
  sparkles: (
    <>
      <path className="b" fill="#ffd84a" d="M10 3.4c.6 3.4 2 4.8 5.4 5.4-3.4.6-4.8 2-5.4 5.4-.6-3.4-2-4.8-5.4-5.4 3.4-.6 4.8-2 5.4-5.4z" />
      <path className="b" fill="#ffe9a0" d="M17.4 12.8c.35 2 1.2 2.85 3.2 3.2-2 .35-2.85 1.2-3.2 3.2-.35-2-1.2-2.85-3.2-3.2 2-.35 2.85-1.2 3.2-3.2z" />
    </>
  ),
  close: <path className="lb" d="M6.6 6.6l10.8 10.8M17.4 6.6L6.6 17.4" />,
  chevronRight: chevron(0),
  chevronDown: chevron(90),
  chevronLeft: chevron(180),
  chevronUp: chevron(270),
  cloche: (
    <>
      <path className="b" fill="#fff1dc" d="M4.6 16.4a7.4 7.4 0 0114.8 0z" />
      <circle className="b" fill="#ffcf8f" cx="12" cy="7.6" r="1.4" />
      <rect className="b" fill="#ffcf8f" x="2.9" y="16.2" width="18.2" height="2.8" rx="1.4" />
      <path className="h" d="M7.6 13.6a4.8 4.8 0 012.3-2.7" />
    </>
  ),
  alert: (
    <>
      <circle className="b" fill="#ff9f3a" cx="12" cy="12" r="8.8" />
      <path className="w" d="M12 7.4v5.2" />
      <circle className="wf" cx="12" cy="16.3" r="1.35" />
    </>
  ),
}

type Props = { name: KitIconName; size?: number; tone?: 'color' | 'mono'; label?: string; className?: string }

export function KitIcon({ name, size = 24, tone = 'color', label, className }: Props) {
  return (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      className={`kit-icon${tone === 'mono' ? ' kit-icon--mono' : ''}${className ? ' ' + className : ''}`}
      role={label ? 'img' : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
    >
      {ICONS[name]}
    </svg>
  )
}

// 星の並び（感想の星・ガチャの★の数）。読み上げは「星 n」
export function StarRow({ value, max = 5, size = 14 }: { value: number; max?: number; size?: number }) {
  return (
    <span className="kit-stars" role="img" aria-label={`星 ${value}`}>
      {Array.from({ length: max }, (_, i) => (
        <KitIcon key={i} name={i < value ? 'star' : 'starOff'} size={size} />
      ))}
    </span>
  )
}
