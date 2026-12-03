// 遊び場の入口。src/main.tsx が VITE_DEVTOOLS=1 のときだけ動的に読む
import { createElement } from 'react'
import { createRoot } from 'react-dom/client'
import { AuthProvider } from '../auth/AuthProvider.tsx'
import { DEVTOOLS_MARK } from './mark.ts'
import { devtoolsEnabled } from './domain/places.ts'
import { Panel } from './ui/Panel.tsx'

export function mount(): void {
  if (!devtoolsEnabled(import.meta.env.VITE_DEVTOOLS)) return
  const el = document.createElement('div')
  el.id = 'devtools-root'
  el.dataset.mark = DEVTOOLS_MARK
  document.body.appendChild(el)
  createRoot(el).render(createElement(AuthProvider, null, createElement(Panel)))
}
