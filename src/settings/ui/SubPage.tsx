// 設定から開く全画面（規約・お問い合わせ・退会）の枠。設定と同じ「明るい昼の手帳」で、設定の上に重なる
import type { ReactNode } from 'react'
import './settings.css'

import { BackButton } from '../../ui/kit/NavButtons.tsx'

export function SubPage({ title, onBack, children }: { title: string; onBack: () => void; children: ReactNode }) {
  return (
    <section className="st st--sub" aria-label={title}>
      <header className="st__bar">
        <BackButton className="st__back" onClick={onBack} />
        <h2>{title}</h2>
      </header>
      {children}
    </section>
  )
}
