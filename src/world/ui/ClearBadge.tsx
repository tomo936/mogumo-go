// クリアした町の丸いバッジ（SVG。地方の色で、ぎざぎざのふち・丘・旗）。飾りの絵なので読み上げない。
import type { Region } from '../domain/prefectures.ts'
import { REGION_COLOR, deepOf, paleOf } from './palette.ts'

function scallop(r: number, amp: number, bumps: number): string {
  const n = bumps * 6
  const pts: string[] = []
  for (let i = 0; i < n; i++) {
    const t = (i / n) * Math.PI * 2
    const rr = r + amp * Math.cos(t * bumps)
    pts.push(`${(32 + rr * Math.sin(t)).toFixed(2)} ${(32 - rr * Math.cos(t)).toFixed(2)}`)
  }
  return `M${pts.join('L')}Z`
}
const EDGE = scallop(29, 1.6, 16)

export function ClearBadge({ region, size }: { region: Region; size: number }) {
  const main = REGION_COLOR[region]
  const deep = deepOf(main)
  const light = paleOf(main, 0.55)
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <path d={EDGE} fill="#f6d77a" />
      <circle cx="32" cy="32" r="26" fill="#fff6d8" />
      <circle cx="32" cy="32" r="23" fill={light} />
      <clipPath id={`wb-${region}`}><circle cx="32" cy="32" r="23" /></clipPath>
      <g clipPath={`url(#wb-${region})`}>
        <circle cx="42" cy="20" r="5" fill="#fff6d8" opacity=".9" />
        <path d="M4 50 Q16 30 30 44 Q42 26 62 48 V64 H4Z" fill={main} />
        <path d="M4 56 Q20 42 36 54 Q48 44 62 56 V64 H4Z" fill={deep} opacity=".55" />
      </g>
      <path d="M26 38V21" stroke="#7a4a26" strokeWidth="2" strokeLinecap="round" />
      <path d="M27 21.5h10l-2.4 3.4 2.4 3.4H27z" fill="#e8782f" stroke="#7a4a26" strokeWidth="1.4" strokeLinejoin="round" />
      <ellipse cx="32" cy="14" rx="9" ry="3.2" fill="#fff" opacity=".45" />
    </svg>
  )
}
