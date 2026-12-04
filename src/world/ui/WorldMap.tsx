// ワールドマップ（全画面）。海の上に日本の県を塗り分け、行った町ごとに旗を立てる（数字にはまとめない。2026-11-12 オーナー）。
// 見本は art/reference/record-v2/worldmap-1201.png（背景だけ空→海。全国達成率・地方の % は置かない。2026-12-01 の決め）。
// 上に看板と「？」・検索、「日本全体｜エリア別」、地図（旗は右下のボタンで出す・隠す）、行った町の帯、クリアした町。
import { useEffect, useMemo, useRef, useState } from 'react'
import type { CSSProperties } from 'react'
import { Map as MapLibreMap, Marker } from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import '../../map/infra/maplibreWorker.ts'
import type { LatLng } from '../../map/domain/geo.ts'
import type { TownProgress } from '../../towns/domain/progress.ts'
import { boxCenter, zoomForBox } from '../domain/box.ts'
import type { Box } from '../domain/box.ts'
import { loadTownBoxes } from '../infra/townBoxes.ts'
import { PlaceSearch } from './PlaceSearch.tsx'
import { ClearBadge } from './ClearBadge.tsx'
import { SeaDecor, SeaWaves } from './SeaBackdrop.tsx'
import { TownRows } from './TownRows.tsx'
import { REGION_COLOR, paleOf } from './palette.ts'
import { readSeen, writeSeen } from '../infra/clearSeen.ts'
import { clearedTowns, groupTownsByPref, newlyCleared, prefBoxes, prefName, prefOfTown, regionOf, visitedPrefCodes } from '../domain/prefectures.ts'
import './world.css'
import './worldmap.css'
import { CloseButton } from '../../ui/kit/NavButtons.tsx'

const WORLD_MIN_ZOOM = 3
const WORLD_MAX_ZOOM = 11
const JAPAN_BOUNDS: [[number, number], [number, number]] = [[128.8, 30.0], [146.0, 45.7]] // 本州・四国・九州・北海道（沖縄・離島は全体図では外す。動かせば見える）
const OKINAWA_BOUNDS: [[number, number], [number, number]] = [[126.55, 25.95], [128.45, 27.15]] // 小さい枠（インセット）に出す沖縄県（本島と周りの島。読める大きさにするため、遠い宮古・八重山と小笠原は出さない）
// 地図は画面いっぱい（2026-12-03 オーナー「枠無くして全部マップに」）。上の看板・検索・切り替えと、下の帯・クリアした町に日本がかからないよう余白を取る
const FIT = { padding: { top: 190, bottom: 230, left: 12, right: 12 } }
const FLY_MS = 400 // 県へ寄る（動きの決まり: 400ms）
const easeOut = (t: number) => 1 - Math.pow(1 - t, 4) // ゆっくり止まる（曲線は 1 種類）
const reduceMotion = () => typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
const EMPTY_STYLE = { version: 8 as const, sources: {}, layers: [] } // 地図の下絵は無し。海の絵が見える
const PREF_URL = '/geo/prefectures.json'
const PREF_CODES = Array.from({ length: 47 }, (_, i) => String(i + 1).padStart(2, '0'))
// 行った県は地方の色、まだの県はその色をうすく
const fillExpr = (visited: readonly string[]) => [
  'match', ['get', 'code'],
  ...PREF_CODES.flatMap((c) => [c, visited.includes(c) ? REGION_COLOR[regionOf(c)] : paleOf(REGION_COLOR[regionOf(c)])]),
  '#f7f3e8',
]
const NAME_ZOOM = 7 // これより寄ったら町名の札を出す（引いたときは旗だけ）
// 地面に立てた旗（クリア＝橙、途中＝クリーム）。下の端が町の位置
const flagSvg = (fill: string) =>
  `<svg width="36" height="43" viewBox="0 0 30 36" aria-hidden="true"><ellipse cx="9" cy="33" rx="6" ry="2.2" fill="rgba(90,60,30,.25)"/><path d="M9 33V5" stroke="#7a4a26" stroke-width="2.6" stroke-linecap="round"/><path d="M10 5.5h15.5l-4 5.2 4 5.2H10z" fill="${fill}" stroke="#7a4a26" stroke-width="2" stroke-linejoin="round"/><circle cx="9" cy="4" r="2.4" fill="#f6c453" stroke="#7a4a26" stroke-width="1.4"/></svg>`
const CLEAR_FLAG = flagSvg('#e8782f')
const NOT_YET_FLAG = flagSvg('#fff4dc')

type TownMark = { id: string; name: string; cleared: boolean; lat: number; lng: number }

type Props = {
  towns: TownProgress[]
  onClose: () => void
  onOpen: (t: { name: string; center: LatLng; zoom: number; townId?: string }) => void // townId: 旗から開いたとき（町の進み具合の札を出す）
  loadBoxes?: (ids: string[]) => Promise<Map<string, Box>>
}

const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c] as string)

const GlobeIcon = () => (
  <svg viewBox="0 0 40 40" aria-hidden="true">
    <circle cx="20" cy="20" r="18" fill="#f9c64a" stroke="#c98a1c" strokeWidth="2.5" />
    <circle cx="20" cy="20" r="12.5" fill="#fff3c2" stroke="#8a5a32" strokeWidth="2" />
    <ellipse cx="20" cy="20" rx="5.5" ry="12.5" fill="none" stroke="#8a5a32" strokeWidth="1.8" />
    <path d="M7.5 20h25M9.5 13.5h21M9.5 26.5h21" fill="none" stroke="#8a5a32" strokeWidth="1.8" />
  </svg>
)
const JapanIcon = () => (
  <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M15 2.5l3 1.8-.8 3.2 2 2.2-2.2 1.3-1.1 3-2.8 1.2-1.6 3.3-2.7 1.4.5-3.4-2.6 1.1-.9-2.4 3-1.7 1.6-2.7 3.7-1.2-.9-2.6z" fill="currentColor" /></svg>
)
const PinIcon = () => (
  <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 21.5s-6.5-5.5-6.5-11a6.5 6.5 0 1 1 13 0c0 5.5-6.5 11-6.5 11z" /><circle cx="12" cy="10.5" r="2.3" /></svg>
)
const CrownIcon = () => (
  <svg viewBox="0 0 28 22" width="26" height="20" aria-hidden="true"><path d="M3 18L1.5 6l7 5L14 2l5.5 9 7-5L25 18z" fill="#f9c64a" stroke="#c98a1c" strokeWidth="2" strokeLinejoin="round" /><circle cx="14" cy="13" r="1.8" fill="#fff3c2" /></svg>
)

async function loadPrefData(): Promise<unknown> {
  try {
    const r = await fetch(PREF_URL)
    return r.ok ? await r.json() : PREF_URL
  } catch {
    return PREF_URL // 読めなければ、地図に URL を渡して任せる
  }
}

export function WorldMap({ towns, onClose, onOpen, loadBoxes = loadTownBoxes }: Props) {
  const ref = useRef<HTMLDivElement>(null)
  const mapRef = useRef<MapLibreMap | null>(null)
  const [boxes, setBoxes] = useState<Map<string, Box>>(new Map())
  const onOpenRef = useRef(onOpen)
  onOpenRef.current = onOpen
  const redraw = useRef<() => void>(() => {})
  const [flags, setFlags] = useState(true) // 旗を出すか
  const flagsRef = useRef(flags)
  const popRef = useRef(false) // 旗を「出す」に切り替えた直後だけ、旗がポンと立つ（REC-7）
  flagsRef.current = flags
  const [far, setFar] = useState(true) // 引いて見ている（町名の札を隠す）
  const [overview, setOverview] = useState(true) // 日本全体の最初の見え方のまま（このときだけ沖縄の小さい枠を出す）
  const [listOpen, setListOpen] = useState(false) // 行った町の一覧
  const [mode, setMode] = useState<'japan' | 'area'>('japan') // 日本全体｜エリア別
  const [help, setHelp] = useState(false) // 「？」の見かた
  const insetRef = useRef<HTMLDivElement>(null)
  const insetMapRef = useRef<MapLibreMap | null>(null)
  const [prefTip, setPrefTip] = useState<{ name: string; towns: number; n: number } | null>(null) // 押した県の名前と行った町の数
  const prefBoxRef = useRef<Map<string, [number, number, number, number]>>(new Map())

  const marks = useMemo(
    () =>
      towns.flatMap((t) => {
        const b = boxes.get(t.id)
        if (!b) return [] // 四角が読めない町は旗を出さないだけ
        const c = boxCenter(b)
        return [{ id: t.id, name: t.name, cleared: t.clearedAt !== null, lat: c.lat, lng: c.lng } satisfies TownMark]
      }),
    [towns, boxes],
  )
  const marksRef = useRef(marks)
  marksRef.current = marks
  // 行った県のコード（濃く塗る）。町が増えたら塗り直す
  const prefs = useMemo(() => visitedPrefCodes(towns.map((t) => t.id)), [towns])
  const townIdsRef = useRef<string[]>([])
  townIdsRef.current = towns.map((t) => t.id)
  const prefRef = useRef(prefs)
  prefRef.current = prefs
  useEffect(() => {
    for (const m of [mapRef.current, insetMapRef.current]) if (m?.getLayer('pref-fill')) m.setPaintProperty('pref-fill', 'fill-color', fillExpr(prefs) as never)
  }, [prefs])

  const ids = towns.map((t) => t.id).join('|')
  useEffect(() => {
    if (ids === '') return
    let alive = true
    loadBoxes(ids.split('|'))
      .then((m) => alive && setBoxes(m))
      .catch(() => {}) // 読めなければ旗を出さないだけ
    return () => {
      alive = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ids])

  // 新しくクリアした町だけ、最初の 1 回、光が横切る（前に見せた一覧との差。初めて開いたときは光らせない）
  const seenRef = useRef<string[] | null | undefined>(undefined)
  if (seenRef.current === undefined) seenRef.current = readSeen()
  const [shine, setShine] = useState<string[]>(() => newlyCleared(towns, seenRef.current ?? null))
  useEffect(() => {
    const now = towns.filter((t) => t.clearedAt !== null).map((t) => t.id)
    const fresh = newlyCleared(towns, seenRef.current ?? null)
    if (fresh.length > 0) setShine((v) => [...new Set([...v, ...fresh])])
    if (seenRef.current === null && now.length === 0) return // まだ何も無い。あとで最初のクリアが来たら光らせたいので、覚えない
    seenRef.current = now
    writeSeen(now)
  }, [towns])

  useEffect(() => {
    const el = ref.current
    if (!el) return
    const map = new MapLibreMap({
      container: el,
      style: EMPTY_STYLE,
      bounds: JAPAN_BOUNDS,
      fitBoundsOptions: FIT,
      minZoom: WORLD_MIN_ZOOM,
      maxZoom: WORLD_MAX_ZOOM,
      pitch: 0,
      bearing: 0,
      dragRotate: false,
      touchPitch: false,
      pitchWithRotate: false,
      attributionControl: false,
    })
    map.touchZoomRotate.disableRotation()
    mapRef.current = map
    const inset = insetRef.current
      ? new MapLibreMap({
          container: insetRef.current,
          style: EMPTY_STYLE,
          bounds: OKINAWA_BOUNDS,
          fitBoundsOptions: { padding: 4 },
          minZoom: WORLD_MIN_ZOOM,
          maxZoom: WORLD_MAX_ZOOM,
          pitch: 0,
          bearing: 0,
          dragRotate: false,
          touchPitch: false,
          pitchWithRotate: false,
          attributionControl: false,
        })
      : null
    if (inset) {
      // 小さい枠は動かさない（見るだけ。押すと、ほかの県と同じ）
      inset.dragPan.disable()
      inset.scrollZoom.disable()
      inset.doubleClickZoom.disable()
      inset.touchZoomRotate.disable()
      inset.keyboard.disable()
      inset.boxZoom.disable()
    }
    insetMapRef.current = inset
    let markers: Marker[] = []
    const draw = () => {
      for (const m of markers) m.remove()
      markers = []
      if (!flagsRef.current) return
      const pop = popRef.current
      popRef.current = false
      for (const [i, mark] of marksRef.current.entries()) {
        {
        const target = inset && mark.id.startsWith('47') ? inset : map // 沖縄の町の旗は小さい枠の中に立てる
        const btn = document.createElement('button')
        btn.type = 'button'
        btn.className = `tw ${mark.cleared ? 'clear' : ''}${pop ? ' tw--pop' : ''}`
        if (pop) btn.style.setProperty('--tw-delay', `${Math.min(i, 8) * 25}ms`)
        btn.setAttribute('aria-label', mark.name)
        btn.innerHTML = (mark.cleared ? CLEAR_FLAG : NOT_YET_FLAG) + `<span>${esc(mark.name)}</span>`
        btn.addEventListener('click', () => {
          const b = boxesRef.current.get(mark.id)
          if (!b) return
          onOpenRef.current({
            townId: mark.id,
            name: mark.name,
            center: boxCenter(b),
            zoom: zoomForBox(b, el.clientWidth || 390, el.clientHeight || 844, 13, 17),
          })
        })
        // 旗の竿の根元（左下寄り）が町の位置。札は旗の下に出る
        markers.push(new Marker({ element: btn, anchor: 'top', offset: [7, -40] }).setLngLat([mark.lng, mark.lat]).addTo(target))
        }
      }
    }
    redraw.current = draw
    let tipTimer: ReturnType<typeof setTimeout> | undefined
    let alive = true
    const dataP = loadPrefData()
    // 県の塗り分け（2026-11-24 外のレビュー。形は国土数値情報を加工した public/geo/prefectures.json）。
    // 下から、やわらかい影・白い太いふち・地方ごとのパステルの塗り・白い県境。旗より下。本体と沖縄の小さい枠で同じ
    const addPrefLayers = (m: MapLibreMap, data: unknown) => {
      m.addSource('pref', { type: 'geojson', data: data as never })
      const w = ['interpolate', ['linear'], ['zoom']] as const
      m.addLayer({ id: 'pref-shadow', type: 'line', source: 'pref', layout: { 'line-join': 'round' }, paint: { 'line-color': 'rgba(18,84,130,.42)', 'line-width': [...w, 3, 6, 8, 12] as never, 'line-blur': 4, 'line-translate': [0, 2] } })
      m.addLayer({ id: 'pref-halo', type: 'line', source: 'pref', layout: { 'line-join': 'round' }, paint: { 'line-color': '#ffffff', 'line-width': [...w, 3, 3.5, 8, 8] as never, 'line-opacity': 0.9 } })
      m.addLayer({ id: 'pref-fill', type: 'fill', source: 'pref', paint: { 'fill-color': fillExpr(prefRef.current) as never } })
      m.addLayer({ id: 'pref-line', type: 'line', source: 'pref', layout: { 'line-join': 'round' }, paint: { 'line-color': '#ffffff', 'line-width': [...w, 3, 0.8, 8, 2] as never, 'line-opacity': 0.95 } })
      // 県を押すと、その県へ 400ms で寄り、名前とその県で行った町の数が吹き出しで出る（2026-11-24 外のレビュー「地域をタップで詳細」）。沖縄の小さい枠を押しても同じ（本体の地図が沖縄へ寄る）
      m.on('click', 'pref-fill', (e) => {
        const f = e.features?.[0]
        const code = f?.properties?.code as string | undefined
        if (!code) return
        clearTimeout(tipTimer)
        setPrefTip({ name: String(f?.properties?.name ?? ''), towns: townIdsRef.current.filter((id) => prefOfTown(id) === code).length, n: Date.now() })
        tipTimer = setTimeout(() => setPrefTip(null), 2600)
        const b = prefBoxRef.current.get(code)
        if (b) map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: { top: 220, bottom: 250, left: 24, right: 24 }, maxZoom: 7.5, duration: reduceMotion() ? 0 : FLY_MS, easing: easeOut })
      })
    }
    map.on('load', async () => {
      const data = await dataP
      if (!alive) return
      prefBoxRef.current = prefBoxes(typeof data === 'string' ? null : (data as never))
      addPrefLayers(map, data)
      draw()
    })
    inset?.on('load', async () => {
      const data = await dataP
      if (!alive) return
      addPrefLayers(inset, data)
      draw()
    })
    map.on('zoomend', () => setFar(map.getZoom() < NAME_ZOOM))
    // 沖縄の小さい枠は、日本全体を最初の大きさで見ているときだけ出す（2026-12-03 オーナー「ズーム・移動したら沖縄どうする」）。
    // 寄せたり動かしたりしたら消す（本当の沖縄は地図を南へ動かせば見える。二重に出さない）。「日本全体」を押し直すと戻る
    map.on('load', () => {
      const z0 = map.getZoom()
      const c0 = map.getCenter()
      const check = () => {
        const c = map.getCenter()
        const near = map.getZoom() <= z0 + 0.3 && Math.abs(c.lat - c0.lat) < 1.2 && Math.abs(c.lng - c0.lng) < 1.6
        const okinawaShown = map.getBounds().getSouth() < 27.2 // 本体に本当の沖縄が入ったら枠は要らない
        setOverview(near && !okinawaShown)
      }
      map.on('move', check)
    })
    return () => {
      alive = false
      clearTimeout(tipTimer)
      redraw.current = () => {}
      for (const m of markers) m.remove()
      mapRef.current = null
      insetMapRef.current = null
      map.remove()
      inset?.remove()
    }
  }, [])

  const boxesRef = useRef(boxes)
  boxesRef.current = boxes
  useEffect(() => {
    redraw.current()
  }, [marks, flags])

  const openTown = (t: TownProgress, b: Box) => {
    setListOpen(false)
    const el = ref.current
    onOpen({ townId: t.id, name: t.name, center: boxCenter(b), zoom: zoomForBox(b, el?.clientWidth || 390, el?.clientHeight || 844, 13, 17) })
  }
  const pickMode = (m: 'japan' | 'area') => {
    setMode(m)
    if (m === 'japan') mapRef.current?.fitBounds(JAPAN_BOUNDS, { ...FIT, duration: reduceMotion() ? 0 : FLY_MS, easing: easeOut }) // 日本全体を押すと、全体に戻る
  }

  const cleared = towns.filter((t) => t.clearedAt !== null).length
  const clears = useMemo(() => clearedTowns(towns), [towns])
  const areas = useMemo(() => groupTownsByPref(towns), [towns])
  return (
    <section className={`wm ${far ? 'wm--far' : ''}`} aria-label="ワールドマップ">
      <SeaWaves id="wm-waves-page" />
      <header className="wm-head wm-in" style={{ '--i': 0 } as CSSProperties}>
        <div className="wm-sign">
          <span className="wm-sign__globe"><GlobeIcon /></span>
          <h1>ワールドマップ</h1>
        </div>
        <button type="button" className="wm-help" aria-label="見かた" aria-expanded={help} onClick={() => setHelp((v) => !v)}>?</button>
      </header>
      {help && (
        <div className="wm-helpcard" role="note">
          <p><b>色の濃い県</b>は、行った県です。うすい県は、まだ行っていません。</p>
          <p><b>旗</b>は行った町です。押すと、その町へ飛びます。</p>
          <p>県を押すと、その県へ寄って、行った町の数が出ます。</p>
        </div>
      )}
      <div className="wm-in wm-searchbox" style={{ '--i': 0 } as CSSProperties}>
        <PlaceSearch
          onBack={onClose}
          onPick={(p) => onOpen({ name: p.title, center: { lat: p.lat, lng: p.lng }, zoom: 15 })}
        />
      </div>
      <div className="wm-switch wm-in" role="tablist" aria-label="表示" data-mode={mode} style={{ '--i': 1 } as CSSProperties}>
        <i className="wm-switch__thumb" aria-hidden="true" />
        <button type="button" role="tab" aria-selected={mode === 'japan'} onClick={() => pickMode('japan')}><JapanIcon />日本全体</button>
        <button type="button" role="tab" aria-selected={mode === 'area'} onClick={() => pickMode('area')}><PinIcon />エリア別</button>
      </div>
      <div className="wm-card wm-in" style={{ '--i': 2 } as CSSProperties}>
        <SeaWaves id="wm-waves-card" />
        {mode === 'japan' && <SeaDecor />}
        <div ref={ref} className={`wm-map ${mode === 'area' ? 'is-away' : ''}`} />
        {/* 沖縄県の小さい枠（日本地図の決まり。左上の日本海の上）。押すと、ほかの県と同じ */}
        <div ref={insetRef} className={`wm-inset ${mode === 'area' || !overview ? 'is-away' : ''}`} role="group" aria-label="沖縄県" />
        {mode === 'japan' && (
          <>
            <p className="wm-legend"><i aria-hidden="true" />行った県<i className="off" aria-hidden="true" />まだ</p>
            <button
              type="button"
              className={`wm-flags ${flags ? 'on' : ''}`}
              aria-label={flags ? '旗を隠す' : '旗を出す'}
              aria-pressed={flags}
              onClick={() => {
                popRef.current = !flags
                setFlags((v) => !v)
              }}
            >
              <span dangerouslySetInnerHTML={{ __html: flags ? CLEAR_FLAG : NOT_YET_FLAG }} />
              <small>{flags ? '旗 ON' : '旗 OFF'}</small>
            </button>
            {prefTip && (
              <p className="wm-bubble" role="status" key={prefTip.n}>
                <b>{prefTip.name}</b>
                <span>{prefTip.towns > 0 ? `行った町 ${prefTip.towns}` : 'まだ行っていません'}</span>
              </p>
            )}
          </>
        )}
        {mode === 'area' && (
          <div className="wm-areas" role="region" aria-label="エリア別">
            {areas.length === 0 ? (
              <p className="wm-note">まだ行った町がありません。お店に行くと、町の旗が立ちます。</p>
            ) : (
              areas.map((g) => (
                <section key={g.code} aria-label={g.name}>
                  <h2 style={{ '--region': REGION_COLOR[regionOf(g.code)] } as CSSProperties}>
                    <i aria-hidden="true" />{g.name}<small>{g.towns.length} 町</small>
                  </h2>
                  <TownRows towns={g.towns} boxes={boxes} onPick={openTown} />
                </section>
              ))
            )}
          </div>
        )}
      </div>
      {/* 下の札を押すと、行った町の一覧（2026-11-24 オーナー「行った町の一覧への遷移」） */}
      <button type="button" className="wm-band wm-in" style={{ '--i': 3 } as CSSProperties} aria-label={`行った町 ${towns.length} クリア ${cleared}。行った町の一覧`} onClick={() => setListOpen(true)}>
        <span className="wm-band__pin" aria-hidden="true"><PinIcon /></span>
        <span className="wm-band__text">
          <b>行った町 {towns.length}・クリア {cleared}</b>
          <small>県を押すと、行った町の数が見られます</small>
        </span>
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M9 5l7 7-7 7" /></svg>
      </button>
      <section className="wm-clear wm-in" style={{ '--i': 4 } as CSSProperties} role="region" aria-label="クリアした町">
        <div className="wm-clear__head">
          <h2><CrownIcon />クリアした町</h2>
          <button type="button" onClick={() => setListOpen(true)}>もっと見る<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M9 5l7 7-7 7" /></svg></button>
        </div>
        {clears.length === 0 ? (
          <p className="wm-note">まだクリアした町はありません。町のお店の半分に行くと、クリアです。</p>
        ) : (
          <ul className="wm-badges">
            {clears.map((t) => {
              const code = prefOfTown(t.id)
              const b = boxes.get(t.id)
              return (
                <li key={t.id} className={`wm-badge${shine.includes(t.id) ? ' is-new' : ''}`}>
                  <button type="button" disabled={!b} onClick={() => b && openTown(t, b)}>
                    <span className="wm-badge__art"><ClearBadge region={regionOf(code)} size={64} /></span>
                    <b>{t.name}</b>
                    <small>{prefName(code)}</small>
                  </button>
                </li>
              )
            })}
          </ul>
        )}
      </section>
      {listOpen && (
        <div className="wm-list-sheet" role="dialog" aria-label="行った町の一覧">
          <div className="wm-list-sheet__head">
            <b>行った町</b>
            <CloseButton className="wm-list-sheet__close" onClick={() => setListOpen(false)} />
          </div>
          {towns.length === 0 ? (
            <p className="wm-note">まだ行った町がありません。お店に行くと、町の旗が立ちます。</p>
          ) : (
            <TownRows towns={[...towns].sort((a, b) => b.lastAt - a.lastAt)} boxes={boxes} onPick={openTown} />
          )}
        </div>
      )}
    </section>
  )
}
