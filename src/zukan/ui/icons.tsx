// 図鑑の小さな部品の絵（ボタンの絵の切り抜きをやめて、SVG で描く。2026-12-02）。色は見本 art/reference/zukan-v3/list-2col-1130.png から測った値
import { useId } from 'react'
const useId2 = (p: string) => p + useId().replace(/:/g, '')

// ×（閉じる）
export function CloseX({ size = 18 }: { size?: number }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="3.4" strokeLinecap="round">
      <path d="M6 6l12 12M18 6L6 18" />
    </svg>
  )
}

// ›（次のタブ）
export function Chevron({ size = 18 }: { size?: number }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="3.6" strokeLinecap="round" strokeLinejoin="round">
      <path d="M9 4.5l7.5 7.5L9 19.5" />
    </svg>
  )
}

// まだのお店の印（むらさきの角丸に白い鍵）
export function LockBadge() {
  const g = useId2('lg')
  return (
    <svg viewBox="0 0 32 32" width="30" height="30" aria-hidden="true" className="zukan__mark zukan__mark--lock">
      <defs>
        <linearGradient id={g} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#a690dc" />
          <stop offset="1" stopColor="#7d66c0" />
        </linearGradient>
      </defs>
      <rect x="1.5" y="1.5" width="29" height="29" rx="9" fill={`url(#${g})`} stroke="#efe9fb" strokeWidth="2" />
      <path d="M11 14.5v-2.8a5 5 0 0110 0v2.8" fill="none" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" />
      <rect x="8.5" y="14" width="15" height="10.5" rx="3" fill="#fff" />
      <circle cx="16" cy="18.4" r="1.7" fill="#7d66c0" />
      <rect x="15.2" y="19" width="1.6" height="3" rx="0.8" fill="#7d66c0" />
    </svg>
  )
}

// ヒントの札の電球
export function BulbIcon({ size = 20 }: { size?: number }) {
  return (
    <svg viewBox="0 0 20 20" width={size} height={size} aria-hidden="true">
      <path d="M10 2a5.2 5.2 0 00-3 9.5c.5.4.8 1 .8 1.6V14h4.4v-.9c0-.6.3-1.2.8-1.6A5.2 5.2 0 0010 2z" fill="#ffd84a" stroke="#d99a12" strokeWidth="1.1" strokeLinejoin="round" />
      <path d="M8 16h4M8.6 17.9h2.8" stroke="#a9895e" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M7.6 6.2a3 3 0 011.9-1.4" stroke="#fff" strokeWidth="1.2" strokeLinecap="round" fill="none" />
    </svg>
  )
}
