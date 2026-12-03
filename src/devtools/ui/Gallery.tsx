// 画面の見本帳（/dev/gallery）。ログイン前でも開ける。サーバーにはつながない（infra/apiStub.ts で差し替える）
import { useMemo, useState } from 'react'
import { AuthContext } from '../../auth/AuthContext.ts'
import type { AuthState } from '../../auth/AuthContext.ts'
import { setApiMode } from '../infra/apiStub.ts'
import type { Pattern } from '../screens.tsx'
import { EXCLUDED, SCREENS } from '../screens.tsx'
import { USER_ID } from '../samples.ts'
import '../../map/ui/map.css'
import './devtools.css'

const fakeAuth = {
  session: { user: { id: USER_ID, email: 'dev@example.com', is_anonymous: false } },
  loading: false,
  signInWithGoogle: async () => {},
  signInAsGuest: async () => true as const,
  linkGoogle: async () => false,
  signOut: async () => {},
} as unknown as AuthState

function Frame({ p, id, active, setActive }: { p: Pattern; id: string; active: string | null; setActive: (k: string | null) => void }) {
  const tap = !!p.mode || !!p.heavy
  const on = !tap || active === id
  return (
    <div className="dt-pat">
      <h3>{p.name}</h3>
      <div className="dt-frame">
        {on ? (
          p.render(() => setActive(null))
        ) : (
          <div className="dt-frame-load">
            <button
              type="button"
              className="dt-btn"
              onClick={() => {
                setApiMode(p.mode ?? 'empty')
                setActive(id)
              }}
            >
              表示する
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

export function Gallery() {
  const [active, setActive] = useState<string | null>(null)
  const screens = useMemo(() => SCREENS.map((s) => ({ ...s, patterns: s.patterns.filter((p) => p.mode !== 'real') })), [])
  return (
    <AuthContext.Provider value={fakeAuth}>
      <main className="dt-gal" data-testid="gallery">
        <h1>画面の見本帳（開発用）</h1>
        <p className="dt-note">見本のデータだけ。サーバーにはつながりません。重い画面は「表示する」を押すと出ます（同時に 1 つ）。</p>
        <nav className="dt-toc" aria-label="目次">
          {screens.map((s) => (
            <a key={s.id} href={`#${s.id}`}>
              {s.title}
            </a>
          ))}
          <a href="#excluded">入れなかった画面</a>
        </nav>
        {screens.map((s) => (
          <section key={s.id} id={s.id}>
            <h2>{s.title}</h2>
            <div className="dt-pats">
              {s.patterns.map((p) => (
                <Frame key={p.name} p={p} id={`${s.id}/${p.name}`} active={active} setActive={setActive} />
              ))}
            </div>
          </section>
        ))}
        <section id="excluded">
          <h2>入れなかった画面（理由）</h2>
          <ul className="dt-ex">
            {EXCLUDED.map((e) => (
              <li key={e.name}>
                <b>{e.name}</b>: {e.reason}
              </li>
            ))}
          </ul>
        </section>
      </main>
    </AuthContext.Provider>
  )
}
