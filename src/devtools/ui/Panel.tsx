// 地図の画面の左下の「開発」ボタン → 下から出るパネル。見せるだけ（サーバーには書かない）
import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import type { ReactNode } from 'react'
import { useAuth } from '../../auth/AuthContext.ts'
import type { LatLng } from '../../map/domain/geo.ts'
import { fakeControl, saveFakePos } from '../../map/infra/fakeWalk.ts'
import { router } from '../../routes/router.tsx'
import { loadHome } from '../../setup/infra/homeStore.ts'
import { DIR_VECTOR, placesWithHome, showsPanel } from '../domain/places.ts'
import type { Dir } from '../domain/places.ts'
import { EFFECTS, SCREENS } from '../screens.tsx'
import type { ScreenDef } from '../screens.tsx'
import * as S from '../samples.ts'
import { ShopSheet } from '../../checkin/ui/ShopSheet.tsx'
import './devtools.css'

const PHASE_KEY = 'mogumo.phase'
const LONG_PRESS_MS = 600
const DIRS: { d: Dir | null; label: string; col: number; row: number }[] = [
  { d: 'n', label: '北', col: 2, row: 1 },
  { d: 'w', label: '西', col: 1, row: 2 },
  { d: 'e', label: '東', col: 3, row: 2 },
  { d: 's', label: '南', col: 2, row: 3 },
]

const panelScreens = SCREENS.filter((s) => s.openInPanel)
const openOf = (s: ScreenDef) => (s.patterns.find((p) => p.mode === 'real') ?? s.patterns[0])

const SHOP_VIEWS: { label: string; props: Partial<Parameters<typeof ShopSheet>[0]> }[] = [
  { label: 'まだ行っていない', props: {} },
  { label: '行った（感想なし）', props: { visits: S.VISITS, onReview: () => {}, onZukan: () => {} } },
  { label: '行った（感想あり）', props: { visits: S.VISITS, onReview: () => {}, reviews: { summary: { avg: 4.3, count: 12 }, latest: [S.REVIEW, ...S.OTHER_REVIEWS] } } },
  { label: '行きたいに入っている', props: { onWant: () => {}, wanted: true } },
  { label: '気配（伏せた）', props: { hint: S.HINT_MASKED, masked: true } },
  { label: '営業中', props: { shop: S.SHOP_NIGHT } },
  { label: '時間外', props: { shop: S.SHOP_CLOSED } },
]

const readPhase = (): string => {
  try {
    return sessionStorage.getItem(PHASE_KEY) ?? 'auto'
  } catch {
    return 'auto'
  }
}

type MapLike = { unproject(p: [number, number]): { lat: number; lng: number } }

export function Panel() {
  const path = useSyncExternalStore(
    (cb) => router.subscribe(cb),
    () => router.state.location.pathname,
  )
  const { session } = useAuth()
  const [open, setOpen] = useState(false)
  const [overlay, setOverlay] = useState<ReactNode>(null)
  const [run, setRun] = useState(false)
  const [pick, setPick] = useState(false)
  const [note, setNote] = useState('')
  const home: LatLng | null = session ? loadHome(session.user.id) : null
  const ctl = fakeControl()

  const goTo = (p: LatLng) => {
    const c = fakeControl()
    if (c) {
      c.teleport(p)
      setNote('飛びました')
    } else {
      saveFakePos(p) // 歩いたふりに切り替えて読み直す（位置情報の許可は要らない）
      window.location.reload()
    }
  }
  const goRef = useRef(goTo)
  useEffect(() => {
    goRef.current = goTo
  })

  // 地図の長押しで飛ぶ
  useEffect(() => {
    if (!pick) return
    let timer = 0
    let start: { x: number; y: number } | null = null
    const down = (e: PointerEvent) => {
      const el = (e.target as Element | null)?.closest('.map-view')
      if (!el) return
      start = { x: e.clientX, y: e.clientY }
      const rect = el.getBoundingClientRect()
      timer = window.setTimeout(() => {
        const map = (window as unknown as { __mogumoMap?: MapLike }).__mogumoMap
        if (!map || !start) return
        const ll = map.unproject([start.x - rect.left, start.y - rect.top])
        setPick(false)
        goRef.current({ lat: ll.lat, lng: ll.lng })
      }, LONG_PRESS_MS)
    }
    const move = (e: PointerEvent) => {
      if (start && Math.hypot(e.clientX - start.x, e.clientY - start.y) > 10) {
        clearTimeout(timer)
        start = null
      }
    }
    const up = () => {
      clearTimeout(timer)
      start = null
    }
    window.addEventListener('pointerdown', down, true)
    window.addEventListener('pointermove', move, true)
    window.addEventListener('pointerup', up, true)
    window.addEventListener('pointercancel', up, true)
    return () => {
      clearTimeout(timer)
      window.removeEventListener('pointerdown', down, true)
      window.removeEventListener('pointermove', move, true)
      window.removeEventListener('pointerup', up, true)
      window.removeEventListener('pointercancel', up, true)
    }
  }, [pick])

  const show = (node: (close: () => void) => ReactNode) => {
    setOpen(false)
    setOverlay(node(() => setOverlay(null)))
  }
  const setPhase = (v: 'day' | 'night' | 'auto') => {
    try {
      if (v === 'auto') sessionStorage.removeItem(PHASE_KEY)
      else sessionStorage.setItem(PHASE_KEY, v)
    } catch {
      /* 保存できないときは変えられない */
    }
    window.location.reload()
  }
  const hold = (d: Dir) => ({
    onPointerDown: (e: React.PointerEvent) => {
      e.preventDefault()
      fakeControl()?.setMove(DIR_VECTOR[d], run)
    },
    onPointerUp: () => fakeControl()?.setMove(null, run),
    onPointerLeave: () => fakeControl()?.setMove(null, run),
    onPointerCancel: () => fakeControl()?.setMove(null, run),
    onContextMenu: (e: React.SyntheticEvent) => e.preventDefault(),
  })

  if (!showsPanel(path)) return null
  const phase = readPhase()
  return (
    <>
      {overlay && (
        <div className="dt-overlay">
          {overlay}
          <button type="button" className="dt-overlay-close" onClick={() => setOverlay(null)}>
            開発: とじる
          </button>
        </div>
      )}
      {pick && <p className="dt-lp">地図を長押しした所へ飛びます（600ms）</p>}
      {!open && (
        <button type="button" className="dt-fab" aria-label="開発パネルを開く" onClick={() => setOpen(true)}>
          開発
        </button>
      )}
      {open && (
        <section className="dt-panel" aria-label="開発パネル">
          <header>
            <h1>開発の遊び場</h1>
            <button type="button" className="dt-btn" onClick={() => setOpen(false)}>
              とじる
            </button>
          </header>
          <h2>場所（位置情報の許可は要りません）</h2>
          <div className="dt-row">
            {placesWithHome(home).map((p) => (
              <button key={p.id} type="button" className="dt-btn" onClick={() => goTo(p.pos)}>
                {p.label}
              </button>
            ))}
            <button
              type="button"
              className="dt-btn"
              aria-pressed={pick}
              onClick={() => {
                setPick((v) => !v)
                setOpen(false)
              }}
            >
              地図の長押しで飛ぶ
            </button>
            <button
              type="button"
              className="dt-btn"
              onClick={() => {
                saveFakePos(null)
                window.location.reload()
              }}
            >
              本当の位置に戻す
            </button>
          </div>
          <h2>歩く</h2>
          <div className="dt-row" style={{ alignItems: 'center' }}>
            <div className="dt-dpad">
              {DIRS.map((x) => (
                <button key={x.label} type="button" className="dt-btn" disabled={!ctl} style={{ gridColumn: x.col, gridRow: x.row }} {...hold(x.d!)}>
                  {x.label}
                </button>
              ))}
            </div>
            <button type="button" className="dt-btn" aria-pressed={run} onClick={() => setRun((v) => !v)}>
              {run ? '走り' : '歩き'}
            </button>
          </div>
          <p className="dt-note">{ctl ? `押している間、北を上にして動きます。${note}` : '十字は、上の場所を 1 つ選んだあとで使えます。'}</p>
          <h2>時間（押すと読み直します）</h2>
          <div className="dt-row">
            {(['day', 'night', 'auto'] as const).map((v) => (
              <button key={v} type="button" className="dt-btn" aria-pressed={phase === v || (v === 'auto' && phase !== 'day' && phase !== 'night')} onClick={() => setPhase(v)}>
                {v === 'day' ? '昼' : v === 'night' ? '夜' : '自動'}
              </button>
            ))}
          </div>
          <h2>画面を開く</h2>
          <div className="dt-row">
            {panelScreens.map((s) => (
              <button key={s.id} type="button" className="dt-btn" onClick={() => show(openOf(s).render)}>
                {s.title}
              </button>
            ))}
          </div>
          <p className="dt-note">図鑑・記録・マイページは本物のサーバーを読みます（書き込みはふつうの操作のとき）。</p>
          <h2>演出を出す（見せるだけ）</h2>
          <div className="dt-row">
            {EFFECTS.map((e) => (
              <button key={e.id} type="button" className="dt-btn" onClick={() => show(e.render)}>
                {e.label}
              </button>
            ))}
          </div>
          <h2>見本のお店のシート</h2>
          <div className="dt-row">
            {SHOP_VIEWS.map((v) => (
              <button
                key={v.label}
                type="button"
                className="dt-btn"
                onClick={() => show((close) => <ShopSheet shop={S.SHOP} distanceM={32} busy={false} error={null} onCheckin={() => {}} onClose={close} recordReady onWant={() => {}} {...v.props} />)}
              >
                {v.label}
              </button>
            ))}
          </div>
          <h2>見本帳</h2>
          <a className="dt-btn" href="/dev/gallery" style={{ display: 'inline-block', textDecoration: 'none' }}>
            画面の見本帳を開く
          </a>
        </section>
      )}
    </>
  )
}
