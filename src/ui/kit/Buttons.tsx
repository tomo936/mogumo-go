// 押せる部品（2026-12-02 案。まだ画面にはつないでいない）。形の決まりは kit.css の先頭。
// 押せる物は全部「半円の形・上に白いつや・下に厚み」。押すと厚みの分だけ沈む。
import type { ButtonHTMLAttributes, ReactNode } from 'react'
import './kit.css'
import { KitIcon } from './Icons.tsx'

type Size = 'lg' | 'md' | 'sm'
type BtnProps = ButtonHTMLAttributes<HTMLButtonElement> & { size?: Size; wide?: boolean; icon?: ReactNode }

const cls = (...xs: (string | false | undefined)[]) => xs.filter(Boolean).join(' ')

// 主（オレンジ）: 画面の中でいちばん大事な 1 つ（チェックイン・保存など）
export function PrimaryButton({ size = 'lg', wide, icon, className, children, ...rest }: BtnProps) {
  return (
    <button type="button" className={cls('kit-btn kit-btn--primary', `kit-btn--${size}`, wide && 'kit-btn--wide', className)} {...rest}>
      {icon}
      {children}
    </button>
  )
}

// 副（クリーム）: それ以外の操作（感想・カレンダー・ワールドマップなど）
export function SecondaryButton({ size = 'md', wide, icon, className, children, ...rest }: BtnProps) {
  return (
    <button type="button" className={cls('kit-btn kit-btn--secondary', `kit-btn--${size}`, wide && 'kit-btn--wide', className)} {...rest}>
      {icon}
      {children}
    </button>
  )
}

// 危険な操作の副ボタン（消す・退会など）。赤の輪郭だけで塗らない。主役は橙の「やめる」側に置く
export function DangerButton({ size = 'md', wide, icon, className, children, ...rest }: BtnProps) {
  return (
    <button type="button" className={cls('kit-btn kit-btn--danger', `kit-btn--${size}`, wide && 'kit-btn--wide', className)} {...rest}>
      {icon}
      {children}
    </button>
  )
}

// 丸いアイコンボタン（閉じる・戻る・送る・地図の上の丸）。label は読み上げ用で必須
type RoundProps = Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'aria-label'> & {
  label: string
  size?: 'sm' | 'md' | 'lg'
  on?: boolean // 出す/隠すの切り替えで「出している」
  badge?: ReactNode // 右上の数の札・赤い点
  children: ReactNode
}
export function RoundButton({ label, size = 'md', on, badge, className, children, ...rest }: RoundProps) {
  return (
    <button
      type="button"
      aria-label={label}
      aria-pressed={on === undefined ? undefined : on}
      className={cls('kit-round', size !== 'md' && `kit-round--${size}`, on && 'kit-round--on', className)}
      {...rest}
    >
      {children}
      {badge}
    </button>
  )
}

// 切り替え（2〜3 個から 1 つ）。溝の中で、選んだ所だけがふくらむ
export type SegOption<T extends string> = { value: T; label: ReactNode; icon?: ReactNode }
export function Segmented<T extends string>({ options, value, onChange, label }: { options: SegOption<T>[]; value: T; onChange: (v: T) => void; label: string }) {
  return (
    <div className="kit-seg" role="group" aria-label={label}>
      {options.map((o) => (
        <button key={o.value} type="button" aria-pressed={o.value === value} className={o.value === value ? 'is-on' : undefined} onClick={() => onChange(o.value)}>
          {o.icon}
          {o.label}
        </button>
      ))}
    </div>
  )
}

// 文字のリンク（もっと見る など）: 入れ物なし・橙の字・右に ›
export function TextLink({ className, children, ...rest }: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button type="button" className={cls('kit-link', className)} {...rest}>
      {children}
      <KitIcon name="chevronRight" size={14} tone="mono" />
    </button>
  )
}
