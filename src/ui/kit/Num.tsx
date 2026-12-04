import type { ReactNode } from 'react'

// 親が display:flex + gap の札（お店の小さい段など）の中でも、数字と単位のあいだが開かないようにする
const FLOW = { display: 'inline', gap: 0 } as const

/** 数字の専用表示（距離・コイン・経験値）。見た目は src/ui/phase2/num.css（kit-num）。 */
export function Num({ value, unit, inline = false }: { value: ReactNode; unit?: string; inline?: boolean }) {
  return (
    <span className={inline ? 'kit-num kit-num--inline' : 'kit-num'} style={FLOW}>
      {value}
      {unit && <span className="kit-num__u" style={FLOW}>{unit}</span>}
    </span>
  )
}
