// 戻る・閉じるは、アプリ中この 2 つだけを使う（2026-12-03 段 0）。
// キットの丸いアイコンボタン（44px・つや・厚み）。置き場所の決まりは各画面の CSS が受け持つ（全画面は左上、シートは右上）。
import type { ButtonHTMLAttributes } from 'react'
import { RoundButton } from './Buttons.tsx'
import { KitIcon } from './Icons.tsx'

type Props = Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'aria-label' | 'children'> & { label?: string }
const join = (a: string, b?: string) => (b ? `${a} ${b}` : a)

// 戻る ‹（1 つ前の画面へ）
export function BackButton({ label = '戻る', className, ...rest }: Props) {
  return (
    <RoundButton label={label} className={join('kit-nav', className)} {...rest}>
      <KitIcon name="chevronLeft" size={22} tone="mono" />
    </RoundButton>
  )
}

// 閉じる ×（シート・窓を閉じる）
export function CloseButton({ label = '閉じる', className, ...rest }: Props) {
  return (
    <RoundButton label={label} className={join('kit-nav', className)} {...rest}>
      <KitIcon name="close" size={20} tone="mono" />
    </RoundButton>
  )
}
