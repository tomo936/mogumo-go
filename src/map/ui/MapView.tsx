import { setMapFog } from '../../lib/threeLayer.ts'
import { createHazeLayer } from '../infra/hazeLayer.ts'
import { PIN_BACK_LAYER, PIN_LAYERS, pinOpacity } from '../../shops/infra/shopPins.ts'
import { pitchForZoom } from '../domain/camera.ts'
import { useEffect, useImperativeHandle, useLayoutEffect, useRef } from 'react'
import type { Ref } from 'react'
import { Map as MapLibreMap } from 'maplibre-gl'
import '../infra/maplibreWorker.ts'
import type { GeoJSONSource } from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import './map.css'
import {
  CIRCLE_RADIUS_M, RIPPLE_COLOR, RIPPLE_COUNT, RIPPLE_FILL_COLOR, RIPPLE_FILL_OPACITY, RIPPLE_PERIOD_MS, FIRST_FIX_TIMEOUT_MS, INITIAL_ZOOM, MAP_THEME, MAX_ZOOM, MIN_ZOOM, STYLE_URL, PITCH_BY_ZOOM, MAX_PITCH, AVATAR_PAD_TOP, DRAW_DISTANCE_M,
  IDLE_FPS,
  MAP_MAX_PIXEL_RATIO,
  IDLE_SPEED_MPS,
} from '../config.ts'
import { recolor, themeStyle } from '../infra/theme.ts'
import { onPhase } from '../../daynight/infra/phase.ts'
import { THEMES, currentTheme } from '../infra/themes.ts'
import { fakeStart, isFakeWalkEnabled, startFakeWalk } from '../infra/fakeWalk.ts'
import { circlePolygon, distanceMeters, metersPerPixel } from '../domain/geo.ts'
import { ripplesAt } from '../domain/ripple.ts'
import type { LatLng } from '../domain/geo.ts'
import { watchLocation } from '../infra/location.ts'
import type { LocationEvent } from '../domain/locationStatus.ts'
import { fetchHotpepperShops } from '../../shops/infra/hotpepper.ts'
import { loadProgress } from '../../checkin/infra/checkinApi.ts'
import { loadClearedTowns } from '../../towns/infra/townsApi.ts'
import type { ClearedTown } from '../../towns/domain/shape.ts'
import type { Shop } from '../../shops/domain/shop.ts'
import type { Cell } from '../../fog/domain/grid.ts'
import { createAvatar } from '../infra/avatarMarker.ts'
import { createAvatarModel } from '../infra/avatarModel.ts'
import { standArtUrl } from '../../gacha/infra/gachaApi.ts'
import type { Expression } from '../infra/avatarModel.ts'
import { attachWorld } from './worldLayers.ts'
import { DEFAULT_FILTER } from '../../mapfilter/domain/filter.ts'
import type { MapFilter } from '../../mapfilter/domain/filter.ts'
import type { DailyHint } from '../../hints/domain/hint.ts'
import { CLUSTER_UNTIL_ZOOM } from '../../shops/domain/cluster.ts'
import type { Visits } from '../../checkin/domain/visits.ts'
import '../../hints/ui/hints.css'
import { nextBearing } from '../domain/rotate.ts'
import { isStale, judgeFix, shouldMoveCamera, stepToward } from '../domain/smoothing.ts'
import type { Fix } from '../domain/smoothing.ts'

export type MapViewHandle = {
  checkin(shop: Shop, newCells: Cell[]): void
  addTown(town: ClearedTown): void // 今クリアした町の霧を、今いる場所から波で晴らす
  unfocus(): void // シートを閉じたとき。お店・気配を押して寄せていたら自分に戻る（まとめのピンで寄せた分はそのまま）
  isCheckedToday(shop: Shop): boolean
  visitsFor(shop: Shop): Visits | null // わたしの記録（読み込み前・0回は null）
  progressReady(): boolean // 保存済みの記録を読み終えたか
  checked(): ReadonlySet<string>
  hintInputs(): ReturnType<ReturnType<typeof attachWorld>['hintInputs']> | null // 気配の候補集めの材料（地図ができる前は null）
  whenShopsReady(): Promise<void> // お店の読み込みがそろったら解ける
  setHints(hints: readonly DailyHint[], positions: ReadonlyMap<string, LatLng>, revealed: ReadonlySet<string>): void
  focusAt(p: LatLng): void // お店をタップしたときと同じカメラの寄せ。戻すのは unfocus
  bounceHint(hintId: string): void
  express(kind: Expression): void // 3D の男の子の表情（チェックイン・レベルが上がったとき 'happy'）。読めていなければ何もしない
  subscribeBearing(cb: (bearingDeg: number) => void): () => void // 地図の回転（北 0・時計回り）が変わるたびに呼ぶ。方位磁針用。返り値で止める
  intro(onDone?: (aborted?: boolean) => void, ready?: Promise<void>): void // 地図へ入るときの演出: 高い所の真上から、いつもの高さと角度へ降りてくる（2026-11-16 オーナー）。降り終わったら onDone を 1 回呼ぶ（降りている間は画面全体がさわれないので、途中で打ち切られない）
  resetNorth(): void // 北を上に戻し、自分の場所に戻る（右上の方位磁針。2026-11-16 オーナー「1 で」）
}

// 気配の「？」のピン（達成済みは出さない）。ほかのピンと同じ層に描く（2026-11-16 前後関係の直し）
const hintPinsOf = (hints: readonly DailyHint[], positions: ReadonlyMap<string, LatLng>, revealed: ReadonlySet<string>) =>
  hints.filter((h) => !h.completed && positions.has(h.id)).map((h) => ({ id: h.id, ...positions.get(h.id)!, revealed: revealed.has(h.id) }))
const hintedShopIds = (hints: readonly DailyHint[], positions: ReadonlyMap<string, LatLng>): Set<string> =>
  new Set(hints.filter((h) => !h.completed && positions.has(h.id)).map((h) => h.shopId))

type Props = {
  onStatus: (event: LocationEvent) => void
  home: LatLng | null
  onShopsError: () => void
  onSelectShop: (shop: Shop | null) => void
  onSelectBuilding: (shops: Shop[] | null, title?: string | null) => void // ビル・施設・駅（同じ建物の複数のお店）が押された。title は施設・駅の名前
  onPosition: (me: LatLng) => void // 1秒に4回まで
  onHintTap: (hintId: string) => void // 気配のピンが押された
  paused?: boolean // 記録・図鑑など全画面の画面で地図が隠れているあいだ、毎コマの動き（アバター・カメラ・お店の更新）を止めて描かない。位置は受け取り続ける
  pinsHidden?: boolean // 店のピン（1軒・ビル・施設）・名前の札・気配のピンを出さない（2026-11-10 オーナー: 気配のピンも消す）
  filter?: MapFilter // 地図の絞り込み（F-2）。ピンだけ絞る
  wantIds?: ReadonlySet<string> // 行きたいに入れた店（F-1。ピンに旗、絞り込みの「行きたい」）
  onFilterCount?: (shown: number) => void // 絞り込みで残ったお店の数
  characterId: number // 使っているキャラ（3D があれば 3D、無ければ立ち絵の 2D。2026-11-17 ガチャ）
  ref?: Ref<MapViewHandle>
}

// 3D が無いキャラは、背景を抜いた立ち絵を 2D で出す。男の子（101）は 3D が無くても歩く絵（null）
const stillFor = (id: number): string | null => (id === 101 ? null : standArtUrl(id))

const NO_WANT: ReadonlySet<string> = new Set()
const TAP_MAX_MOVE_PX = 10
const TAP_MAX_MS = 300
const POSITION_EVERY_MS = 250
const TAP_ZOOM_STEP = 0.6
const NIGHT_TOP = '#121a3d' // 夜空のいちばん上の色（map.css の .map-view[data-night] と同じ）
const HAZE_BAND_M = 280 // 地面の端の手前から霞に溶かす幅（m。端が近いときは端までの 58%）
const INTRO_RISE_ZOOM = 3 // 地図へ入る演出: いつもよりどれだけ高い所から始めるか（霧の雲の海の上空）
const INTRO_MS = 2400
const INTRO_MAX_STEP_MS = 40 // 重いコマでも、1 コマで進めるのはここまで（途中が飛ばないように）
const INTRO_HOLD_MS = 350 // タイトルの絵が消えるあいだ、高い所で待つ
const CHECKIN_WAVE_DELAY_MS = 900 // 紙吹雪のあと、霧の波が走り出すまで

// 地図・カメラ・位置は MapLibre と ref だけで持ち、React の再描画を起こさない。
// React に上げるのは位置情報の出来事（onStatus）だけ。
export function MapView({ onStatus, home, onShopsError, onSelectShop, onSelectBuilding, onPosition, onHintTap, paused = false, pinsHidden = false, filter = DEFAULT_FILTER, wantIds = NO_WANT, onFilterCount, characterId, ref }: Props) {
  const characterIdRef = useRef(characterId)
  const avatar2dRef = useRef<ReturnType<typeof createAvatar> | null>(null)
  const pausedRef = useRef(paused)
  pausedRef.current = paused
  const containerRef = useRef<HTMLDivElement>(null)
  const onStatusRef = useRef(onStatus)
  const onShopsErrorRef = useRef(onShopsError)
  const onSelectShopRef = useRef(onSelectShop)
  const onSelectBuildingRef = useRef(onSelectBuilding)
  const onPositionRef = useRef(onPosition)
  const onHintTapRef = useRef(onHintTap)
  const worldRef = useRef<ReturnType<typeof attachWorld> | null>(null)
  const filterRef = useRef(filter)
  const wantRef = useRef(wantIds)
  const filterCountRef = useRef(onFilterCount)
  useLayoutEffect(() => {
    filterCountRef.current = onFilterCount
  })
  const pinsHiddenRef = useRef(pinsHidden) // 世界ができる前に決まっていた分も、できたときに渡す
  const avatarModelRef = useRef<ReturnType<typeof createAvatarModel> | null>(null)
  const mapRef = useRef<MapLibreMap | null>(null)
  const bearingSubs = useRef(new Set<(b: number) => void>())
  // 使うキャラが替わったら、3D と 2D の両方に伝える
  useEffect(() => {
    characterIdRef.current = characterId
    avatarModelRef.current?.setCharacter(characterId)
    avatar2dRef.current?.setStill(stillFor(characterId))
  }, [characterId])
  useEffect(() => {
    filterRef.current = filter
    wantRef.current = wantIds
    worldRef.current?.setFilter(filter, wantIds)
  }, [filter, wantIds])
  useEffect(() => {
    pinsHiddenRef.current = pinsHidden
    worldRef.current?.setPinsVisible(!pinsHidden)
  }, [pinsHidden])
  useLayoutEffect(() => {
    onStatusRef.current = onStatus
    onShopsErrorRef.current = onShopsError
    onSelectShopRef.current = onSelectShop
    onSelectBuildingRef.current = onSelectBuilding
    onPositionRef.current = onPosition
    onHintTapRef.current = onHintTap
  })
  // チェックイン演出: 約0.9秒後に済みの印を付け、新しく晴れるセルを足して波を走らせる（外すときに取り消す）
  const checkinTimers = useRef(new Set<ReturnType<typeof setTimeout>>())
  // お店の板を開いている間は、カメラをそのお店に向けて、自分への追いかけを止める
  const focusRef = useRef<{ lat: number; lng: number } | null>(null)
  const resetNorthRef = useRef<() => void>(() => {})
  const introRef = useRef<(onDone?: (aborted?: boolean) => void, ready?: Promise<void>) => void>(() => {})
  const sheetFocusRef = useRef(false) // お店・ビル・気配を押して寄せた（シートを閉じたら自分に戻る。2026-11-16 オーナー「前と同じ動き」）
  const unfocusRef = useRef<() => void>(() => {})
  const tapRef = useRef<(ids: string[] | null, at?: LatLng | null) => void>(() => {})
  const focusAtRef = useRef<(p: LatLng) => void>(() => {})
  // 気配のピン。最後に渡された内容は覚えておき、地図を作り直したときに出し直す
  const lastHintsRef = useRef<Parameters<MapViewHandle['setHints']> | null>(null)
  // お店の読み込みがそろうのを待つ口。そろう前に地図を作り直しても、待っている人はそのまま待てる
  const readyRef = useRef<{ promise: Promise<void>; resolve: () => void; done: boolean } | null>(null)
  const newReady = () => {
    let resolve!: () => void
    const promise = new Promise<void>((r) => { resolve = r })
    readyRef.current = { promise, resolve, done: false }
  }
  if (!readyRef.current) newReady()
  useImperativeHandle(ref, () => ({
    unfocus: () => unfocusRef.current(),
    addTown: (town) => worldRef.current?.addTown(town, null),
    isCheckedToday: (shop) => worldRef.current?.checkedToday(shop) ?? false,
    visitsFor: (shop) => worldRef.current?.visitsFor(shop) ?? null,
    progressReady: () => worldRef.current?.progressReady() ?? false,
    checked: () => worldRef.current?.checked() ?? new Set<string>(),
    hintInputs: () => worldRef.current?.hintInputs() ?? null,
    whenShopsReady: () => readyRef.current!.promise,
    setHints: (hints, positions, revealed) => {
      lastHintsRef.current = [hints, positions, revealed]
      worldRef.current?.setHintPins(hintPinsOf(hints, positions, revealed))
      // 気配のピンが立つ店（まだ達成してない）は、店の1軒ピンを隠す（上に重なって見えるため）
      worldRef.current?.setHintedShops(hintedShopIds(hints, positions))
    },
    focusAt: (p) => focusAtRef.current(p),
    bounceHint: (id) => worldRef.current?.bounceHint(id),
    express: (kind) => avatarModelRef.current?.express(kind),
    subscribeBearing: (cb) => {
      bearingSubs.current.add(cb)
      cb(mapRef.current?.getBearing() ?? 0)
      return () => { bearingSubs.current.delete(cb) }
    },
    resetNorth: () => resetNorthRef.current(),
    intro: (onDone, ready) => introRef.current(onDone, ready),
    checkin: (shop, newCells) => {
      const t = setTimeout(() => {
        checkinTimers.current.delete(t)
        worldRef.current?.markChecked(shop.id, shop.mapId)
        worldRef.current?.addCleared(newCells, shop)
      }, CHECKIN_WAVE_DELAY_MS)
      checkinTimers.current.add(t)
    },
  }), [])
  useEffect(() => {
    const timers = checkinTimers.current
    return () => {
      for (const t of timers) clearTimeout(t)
      timers.clear()
    }
  }, [])

  useEffect(() => {
    const container = containerRef.current!
    // 色の案は標準（MAP_THEME）。見比べたいときだけ URL の ?theme= で選ぶ
    const theme = currentTheme(window.location.search, MAP_THEME) // 夜は夜の色（A14）
    container.style.visibility = 'hidden' // 最初の位置が取れるまで地図は見せない
    // 描画距離の先（何も描かない所）に見える色。昼は霧の雲の白、夜は夜の地面の色（2026-11-24）
    // 描画距離の先: 入れ物の地は地面の色（境目近くの建物の下に空が見えないように）、その上を空の幕で覆う
    // 空と地平線の霞（2026-11-24 オーナー「空が燃えていて終末感。昼は青空、夜は星空」）。境目の先の地も霞の色にそろえる
    // 画面のいちばん上（時計・電池の帯）の色。Safari はページの地の色（新しい版）か theme-color（前の版）で塗る。
    // 白のままだと夜の地図の上に白い帯が浮くので、夜は夜空のいちばん上の色にする（2026-11-24 オーナー「夜は浮く」）。昼は今までどおり白
    const themeMeta = document.querySelector<HTMLMetaElement>('meta[name="theme-color"]')
    const setChrome = (night: boolean) => {
      const c = night ? NIGHT_TOP : ''
      document.documentElement.style.backgroundColor = c
      document.body.style.backgroundColor = c
      themeMeta?.setAttribute('content', night ? NIGHT_TOP : '#ffffff')
    }
    const setSky = (t: typeof theme) => {
      const night = t === THEMES.illustNight
      container.dataset.night = night ? '1' : '0'
      container.style.background = '' // 空の色は CSS（.map-view と data-night）
      setChrome(night)
    }
    setSky(theme)
    // 描く細かさ: ?dpr=N で試せる。無ければ config の上限（null なら端末のまま）
    const dprParam = Number(new URLSearchParams(window.location.search).get('dpr')) || null
    const dprCap = dprParam ?? MAP_MAX_PIXEL_RATIO
    const map = new MapLibreMap({
      container,
      style: STYLE_URL,
      ...(dprCap ? { pixelRatio: Math.min(window.devicePixelRatio || 1, dprCap) } : {}),
      transformStyle: (_prev, next) => themeStyle(next, theme),
      pitch: pitchForZoom(INITIAL_ZOOM, PITCH_BY_ZOOM),
      maxPitch: MAX_PITCH,
      // 傾きは倍率で決まる（指でつまんでも、寄せる動きでも、降りる演出でも同じ。2026-11-24）
      transformCameraUpdate: ({ zoom }) => (zoom === undefined ? {} : { pitch: pitchForZoom(zoom, PITCH_BY_ZOOM) }),
      zoom: INITIAL_ZOOM,
      minZoom: MIN_ZOOM,
      maxZoom: MAX_ZOOM,
      dragPan: false,
      dragRotate: false,
      keyboard: false,
      doubleClickZoom: false,
      touchPitch: false,
      pitchWithRotate: false,
      scrollZoom: { around: 'center' },
      touchZoomRotate: { around: 'center' },
      attributionControl: false, // 出典は起動時のスプラッシュと「出典」ボタンで示す
    })
    map.touchZoomRotate.disableRotation()
    mapRef.current = map
    if (import.meta.env.VITE_DEVTOOLS === '1') (window as unknown as { __mogumoMap?: unknown }).__mogumoMap = map // DEVTOOLS: 遊び場の「長押しで飛ぶ」が座標を出すため
    // 昼と夜が切り替わったら、地図を作り直さずに色だけ替える（A14）
    const stopPhase = onPhase(() => {
      if (map.isStyleLoaded()) recolor(map, currentTheme(window.location.search, MAP_THEME))
      setSky(currentTheme(window.location.search, MAP_THEME))
      map.triggerRepaint() // 雲・3D の光も描き直す
    })
    // カメラが止まったら、自分から離れた所を見ているか世界に伝える（雲をそこのまわりに置くため）
    map.on('moveend', () => {
      const c = map.getCenter()
      s.world?.setView(focusRef.current ? { lat: c.lat, lng: c.lng } : null)
    })
    map.on('rotate', () => {
      const b = map.getBearing()
      for (const cb of bearingSubs.current) cb(b)
    })
    if (readyRef.current!.done) newReady()

    const avatar = createAvatar(map) // 自分のアバター（2D。3D が読めないときの代わり）
    avatar2dRef.current = avatar
    avatar.setStill(stillFor(characterIdRef.current))
    const avatarModel = createAvatarModel(map, characterIdRef.current) // 3D（読めたら 2D の絵の代わりに出す）
    avatarModelRef.current = avatarModel

    // 位置: target が最新の目標、current が画面に出している位置、drawn がサークルを描いた位置
    const s: {
      loaded: boolean; target: LatLng | null; current: LatLng | null; lastFix: Fix | null
      drawn: LatLng | null; shown: LatLng | null; acceptedAt: number; rejectedAt: number | null
      world: ReturnType<typeof attachWorld> | null
    } = { loaded: false, target: null, current: null, lastFix: null, drawn: null, shown: null, acceptedAt: 0, rejectedAt: null, world: null }
    // 主人公（地図の真ん中）を画面の少し下に置く。画面の大きさが変わったら合わせ直す（2026-11-24）
    // setPadding は中で jumpTo を呼び、寄せる動き（easeTo）を止めてしまうので、高さが変わったときだけ・動きの最中は終わってから
    let padTop = -1
    const pad = () => {
      const top = Math.round(container.clientHeight * (Number(new URLSearchParams(window.location.search).get('pad')) || AVATAR_PAD_TOP))
      if (top === padTop) return
      if (map.isMoving()) return void map.once('moveend', pad)
      padTop = top
      map.setPadding({ top, bottom: 0, left: 0, right: 0 })
    }
    pad()
    map.on('resize', pad)
    // 描画距離: カメラのいちばん遠い面を「主人公から DRAW_DISTANCE_M 先の地面」までにする。カメラが動くたびに合わせ直す。
    // 地図の仕組みが自分で決める遠さより近くするときだけ（真上に近いときは今までどおり）
    const drawM = Number(new URLSearchParams(window.location.search).get('draw')) || DRAW_DISTANCE_M
    type FarTransform = { cameraToCenterDistance: number; pixelsPerMeter: number; pitchInRadians: number; height: number; farZ: number; overrideNearFarZ: (n: number, f: number) => void; clearNearFarZOverride: () => void }
    // MapLibre 6 は、カメラの変換を内側の _camera に持つ（公開の型には無い口。上げたら確かめる。scripts/e2e/s36.mjs で効き目を測れる）
    const farTransform = () => (map as unknown as { _camera?: { transform?: FarTransform }; transform?: FarTransform })._camera?.transform ?? (map as unknown as { transform?: FarTransform }).transform
    // 空は地図の「後ろ」（入れ物の地）に描く。地図が何も描かない描画距離の先にだけ見え、手前の建物・札・ピンは覆わない
    // （2026-11-24 デグレ: 前は空を地図の上に重ねていて、手前の駅の名前やピンまで霞んでいた）。
    // 描画距離の先にあるピン・札は、空に浮かないよう隠す（ピンの層は描画距離で切れないため）
    let hazeOn = false // 地面の端が見えるとき、遠くの地面に霧を敷く
    let hazeColor = '#dff0f8'
    let hazeInner = 200 // 霧が始まる距離（m）
    let hazeOuter = 490 // 霧が地平線の色になる距離（m）
    const haze = createHazeLayer({ active: () => hazeOn, range: () => ({ inner: hazeInner, outer: hazeOuter }), color: () => hazeColor })
    map.on('load', () => map.addLayer(haze, map.getLayer(PIN_BACK_LAYER) ? PIN_BACK_LAYER : undefined))
    let pinsLimited = false
    const unlimitPins = () => {
      if (!pinsLimited) return
      pinsLimited = false
      for (const id of PIN_LAYERS) {
        if (!map.getLayer(id)) continue
        map.setFilter(id, null)
        map.setPaintProperty(id, 'icon-opacity', pinOpacity(id) as never)
      }
    }
    let pinCenter: { lat: number; lng: number } | null = null // ピンの円を最後に作った真ん中
    let pinM = 0 // そのときの描画距離
    const limitPins = (lim: number) => {
      // 1 軒のピン（地図の層）: 主人公から drawM の円の中だけ。円と濃さの式は、真ん中が 20m 動いたときだけ作り直す
      // （毎コマ作り直すと地図の仕組みが層を計算し直して重くなる。2026-11-24 テスト役の指摘）
      const c = map.getCenter()
      const moved = !pinCenter || !pinsLimited || distanceMeters(pinCenter, { lat: c.lat, lng: c.lng }) > 20 || Math.abs(lim - pinM) > pinM * 0.1
      if (moved) {
        pinCenter = { lat: c.lat, lng: c.lng }
        pinM = lim
      }
      const ring: [number, number][] = []
      for (let i = 0; i <= 32; i++) {
        const a = (i / 32) * Math.PI * 2
        ring.push([c.lng + (lim * Math.sin(a)) / (111_320 * Math.cos((c.lat * Math.PI) / 180)), c.lat + (lim * Math.cos(a)) / 111_320])
      }
      for (const id of PIN_LAYERS) {
        if (!moved || !map.getLayer(id)) continue
        map.setFilter(id, ['within', { type: 'Polygon', coordinates: [ring] }])
        // 霧と同じ距離でうすくしてから消す（主人公からの距離。描画距離の 60% から 95% で 1 → 0）。奥・手前の層の切り替え（pinOpacity）を掛ける
        try {
          map.setPaintProperty(id, 'icon-opacity', pinOpacity(id, ['interpolate', ['linear'], ['distance', { type: 'Point', coordinates: [c.lng, c.lat] }], lim * 0.6, 1, lim * 0.95, 0]) as never)
        } catch {
          /* 距離の式が使えない版では、うすくせず円の外で消すだけ */
        }
      }
      // ビル・施設の札（HTML）は buildingPins が --cut を見て隠す（地図の座標から計算するので、画面の作りを読まない）
      pinsLimited = true
    }
    // 地面の端（地図が描く地面のいちばん遠い所）に霧をかける。端が画面に入るのは、
    //  - 描画距離（倍率 18 で drawM、引くほど遠く）で切った所
    //  - それ以外: 地図の仕組みがもともと持っている遠さの限り（主人公を下に置いたので、倍率 17 でも端が見える。2026-11-24 デグレ）
    // どちらでも、端の手前 HAZE_BAND_M から霞に溶かし、端で空の地平線の色にする（地面・3D の模型の両方）
    const limitFar = () => {
      const t = farTransform()
      if (!t?.overrideNearFarZ) return
      t.clearNearFarZOverride()
      const sinP = Math.sin(t.pitchInRadians)
      if (sinP < 0.05) {
        container.style.removeProperty('--cut') // 真上からは地面の端が見えない（札も隠さない）
        hazeOn = false
        setMapFog(null)
        return unlimitPins()
      }
      const depthAt = (d: number) => t.cameraToCenterDistance + d * t.pixelsPerMeter * sinP
      // 地図の仕組みが決めた遠さ（farZ）から、地面の端までの距離（m）を逆算する（farZ ≒ (カメラから真ん中 + 端までの距離×sin(傾き))×1.01）
      const defaultEnd = (t.farZ / 1.01 - t.cameraToCenterDistance) / (t.pixelsPerMeter * sinP)
      // 描画距離は倍率でなめらかに変える（倍率 18 から寄ると drawM、1 段引くごとに 2 倍）。前は傾き 56 度で急に切り替わり、
      // そのさかいめで奥が出たり消えたりしていた（2026-11-24 オーナーの動画）
      const lim = drawM * Math.pow(2, Math.max(0, 18 - map.getZoom()))
      const limited = lim < defaultEnd
      const end = limited ? lim : defaultEnd
      if (limited) t.overrideNearFarZ(t.height / 50, depthAt(lim) * 1.01)
      hazeOn = true
      hazeColor = container.dataset.night === '1' ? '#3a4470' : '#dff0f8' // 空の地平線の色（map.css の .map-view と同じ）
      hazeOuter = end * 0.98
      hazeInner = end - Math.min(end * 0.58, HAZE_BAND_M)
      setMapFog({ color: hazeColor, near: depthAt(hazeInner), far: depthAt(hazeOuter) })
      // 地面の端の画面の高さ（空の地平線の高さ）: 地図の真ん中から、向いている方角へ end 進んだ地面の点
      const c = map.getCenter()
      const b = (map.getBearing() * Math.PI) / 180
      const dLat = (end * Math.cos(b)) / 111_320
      const dLng = (end * Math.sin(b)) / (111_320 * Math.cos((c.lat * Math.PI) / 180))
      const y = map.project([c.lng + dLng, c.lat + dLat]).y
      container.style.setProperty('--cut', `${Math.max(0, Math.round(y))}px`)
      if (limited) limitPins(lim)
      else unlimitPins()
    }
    // 測る口（?debug のときだけ）: 描画距離と霧が効いているか
    if (new URLSearchParams(window.location.search).has('debug')) {
      ;(window as unknown as { __mogumoFar?: () => unknown }).__mogumoFar = () => {
        const t = farTransform()
        return { hazeOn, pinsLimited, pitch: map.getPitch(), farZ: t?.farZ, override: (t as unknown as { nearFarZOverride?: unknown })?.nearFarZOverride ?? null, hasHaze: !!map.getLayer('haze') }
      }
    }
    map.on('move', limitFar)
    map.on('resize', limitFar)
    map.once('load', limitFar)
    map.on('load', () => {
      map.addSource('me-circle', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
      map.addSource('me-shadow', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
      map.addLayer({ id: 'me-circle-fill', type: 'fill', source: 'me-circle', paint: { 'fill-color': RIPPLE_FILL_COLOR, 'fill-opacity': RIPPLE_FILL_OPACITY } })
      // 波紋: 地面に寝た円（中は透明・ふちだけ）。大きさ・太さ・濃さは毎コマ tick で変える
      for (let i = 0; i < RIPPLE_COUNT; i++) {
        map.addLayer({
          id: `me-ripple-${i}`, type: 'circle', source: 'me-shadow',
          paint: {
            'circle-radius': 0, 'circle-opacity': 0, 'circle-stroke-color': RIPPLE_COLOR, 'circle-stroke-width': 0, 'circle-stroke-opacity': 0, 'circle-pitch-alignment': 'map',
            // 毎コマ値を替えるので、MapLibre の既定のなめらか変化（0.3 秒）は切る（遅れて見える）
            'circle-radius-transition': { duration: 0 }, 'circle-stroke-width-transition': { duration: 0 }, 'circle-stroke-opacity-transition': { duration: 0 },
          },
        })
      }
      map.addLayer(avatarModel.layer)
      map.addLayer({
        id: 'me-shadow', type: 'circle', source: 'me-shadow',
        paint: { 'circle-radius': 10, 'circle-color': '#1f2a37', 'circle-opacity': 0.25, 'circle-pitch-alignment': 'map' },
      })
      s.world = attachWorld(map, {
        home,
        fetchHotpepper: fetchHotpepperShops,
        shopsEnabled: true,
        onShopsError: () => onShopsErrorRef.current(),
        loadProgress,
        loadTowns: () => loadClearedTowns(),
        onPinTap: (ids) => tapRef.current(ids),
        onFilterCount: (n) => filterCountRef.current?.(n),
        onShopsReady: () => {
          const r = readyRef.current!
          r.done = true
          r.resolve()
        },
      })
      worldRef.current = s.world
      if (s.lastFix) s.world.setAccuracy(s.lastFix.accuracy) // 地図ができる前に届いた測位の誤差も渡す
      if (lastHintsRef.current) {
        s.world.setHintedShops(hintedShopIds(lastHintsRef.current[0], lastHintsRef.current[1]))
        s.world.setHintPins(hintPinsOf(...lastHintsRef.current))
      }
      s.world.setPinsVisible(!pinsHiddenRef.current)
      s.world.setFilter(filterRef.current, wantRef.current)
      if (s.current) s.world.onPosition(s.current)
      s.loaded = true
      s.drawn = null
    })

    const firstFixTimer = setTimeout(() => {
      if (!s.lastFix) onStatusRef.current({ type: 'firstFixTimeout' })
    }, FIRST_FIX_TIMEOUT_MS)
    // 精度の悪い測位ばかりで、使える測位が SNAP_GAP_MS 来なければ「待っています」の帯を出す
    const staleTimer = setInterval(() => {
      if (s.lastFix && isStale(s.acceptedAt, s.rejectedAt, Date.now())) onStatusRef.current({ type: 'failure', failure: 'timeout' })
    }, 1000)

    const onFix = (fix: Fix) => {
      const verdict = judgeFix(fix, s.lastFix)
      if (verdict === 'reject') {
        s.rejectedAt = Date.now()
        return
      }
      s.lastFix = fix
      s.world?.setAccuracy(fix.accuracy)
      s.acceptedAt = Date.now()
      s.target = { lat: fix.lat, lng: fix.lng }
      if (verdict === 'snap' || !s.current) s.current = s.target
      container.style.visibility = 'visible'
      onStatusRef.current({ type: 'fix' })
    }
    const stopWatch = isFakeWalkEnabled(window.location.search, import.meta.env.DEV, window.location.hostname)
      ? startFakeWalk(onFix, fakeStart(window.location.search) ?? home ?? undefined)
      : watchLocation(onFix, (failure) => onStatusRef.current({ type: 'failure', failure }))

    // 1本指の横なぞりで回す（2本指のときはピンチのズームに任せる）
    const pointers = new Map<number, number>()
    // タップの判定用: 押した位置・時刻と、途中で2本目が触れたか
    const downs = new Map<number, { x: number; y: number; t: number; multi: boolean }>()
    const onDown = (e: PointerEvent) => {
      pointers.set(e.pointerId, e.clientX)
      downs.set(e.pointerId, { x: e.clientX, y: e.clientY, t: performance.now(), multi: false })
      if (pointers.size >= 2) for (const d of downs.values()) d.multi = true
    }
    const onMove = (e: PointerEvent) => {
      const prevX = pointers.get(e.pointerId)
      if (prevX === undefined) return
      pointers.set(e.pointerId, e.clientX)
      if (pointers.size === 1) map.setBearing(nextBearing(map.getBearing(), e.clientX - prevX))
    }
    const onUp = (e: PointerEvent) => {
      const d = downs.get(e.pointerId)
      downs.delete(e.pointerId)
      pointers.delete(e.pointerId)
      if (e.type !== 'pointerup' || !d || d.multi || !s.world) return
      if (Math.hypot(e.clientX - d.x, e.clientY - d.y) > TAP_MAX_MOVE_PX || performance.now() - d.t > TAP_MAX_MS) return
      const rect = container.getBoundingClientRect()
      const t = s.world.pickTarget({ x: e.clientX - rect.left, y: e.clientY - rect.top })
      tapRef.current(t?.ids ?? null, t?.at)
    }
    // 建物かピンが押された: 1軒ならお店のシート、2軒以上ならビルの一覧。カメラはそのお店（ビルなら先頭の店）へ寄せる
    tapRef.current = (ids, tapAt) => {
      // 気配のピンを押した（ピンは 1 つの層。2026-11-16）
      const hint = ids?.[0]?.startsWith('hint:') ? ids[0].slice(5) : null
      if (hint) {
        onHintTapRef.current(hint)
        return
      }
      // まとめのピンを押した: その場所へ寄せ、まとめがなくなる倍率まで寄る。勝手には戻らない（戻すのは右上の方位磁針。2026-11-16 オーナー）
      const cluster = ids?.[0]?.startsWith('cluster:') ? ids[0].slice(8).split(',').map(Number) : null
      if (cluster && cluster.length === 2 && cluster.every(Number.isFinite)) {
        focusRef.current = { lat: cluster[1], lng: cluster[0] }
        sheetFocusRef.current = false
        map.easeTo({ center: [cluster[0], cluster[1]], zoom: Math.min(CLUSTER_UNTIL_ZOOM + 0.05, MAX_ZOOM), duration: 600 })
        return
      }
      const found = (ids ?? []).map((id) => s.world?.shopsNear().find((sh) => sh.id === id)).filter((sh): sh is Shop => !!sh)
      // 建物でもピンでもない所（道路など）を押したときは何もしない。押しまちがいでシートが閉じたり、
      // カメラが自分に戻ったりしないように（2026-11-09 本人）。閉じるのはシートの × で
      if (found.length === 0) return
      if (found.length > 1) {
        // お店のシートは一覧側で閉じる（ここで onSelectShop(null) を呼ぶとカメラの寄せが外れ、タップのたびにズームが進む）
        onSelectBuildingRef.current(found, s.world?.titleOf(found.map((sh) => sh.id)) ?? null)
      } else {
        onSelectBuildingRef.current(null)
        onSelectShopRef.current(found[0] ?? null)
      }
      // カメラを寄せる先: 押した建物の場所（大きな施設は指が当たった所）。分からないとき（ピンなど）は先頭の店
      // （前は常に先頭の店で、大きな施設を押すと離れた別の建物へ飛んでいた。2026-11-23 新宿で実測）
      const at = tapAt ?? found[0]
      if (at) {
        const zoom = focusRef.current ? map.getZoom() : Math.min(map.getZoom() + TAP_ZOOM_STEP, MAX_ZOOM)
        focusRef.current = { lat: at.lat, lng: at.lng }
        sheetFocusRef.current = true
        s.world?.focus(found.map((sh) => sh.id)) // 選んだ建物は遠くても詳しい模型に
        map.easeTo({ center: [at.lng, at.lat], zoom, duration: 500 })
      }
    }
    // 気配を押したとき: カメラをその場所へ寄せる（お店のシートを開くときと同じ動き）
    focusAtRef.current = (p) => {
      const zoom = focusRef.current ? map.getZoom() : Math.min(map.getZoom() + TAP_ZOOM_STEP, MAX_ZOOM)
      focusRef.current = { lat: p.lat, lng: p.lng }
      sheetFocusRef.current = true
      map.easeTo({ center: [p.lng, p.lat], zoom, duration: 500 })
    }
    // シート・一覧を閉じた: お店・気配を押して寄せていたら、カメラを自分に戻して追いかけを再開する（前と同じ動き。2026-11-16 オーナー）。
    // まとめのピンで寄せただけなら、その場所にとどめる（戻すのは右上の方位磁針）
    unfocusRef.current = () => {
      s.world?.focus(null)
      if (!focusRef.current || !sheetFocusRef.current) return
      focusRef.current = null
      sheetFocusRef.current = false
      s.shown = null
      if (s.current) map.easeTo({ center: [s.current.lng, s.current.lat], duration: 500 })
    }
    // 右上の方位磁針: 北を上にし、寄せていた場所から自分の場所へ戻って追いかけを再開する
    resetNorthRef.current = () => {
      if (focusRef.current) {
        focusRef.current = null
        sheetFocusRef.current = false
        s.shown = null
        s.world?.focus(null)
        if (s.current) {
          map.easeTo({ center: [s.current.lng, s.current.lat], bearing: 0, duration: 500 })
          return
        }
      }
      map.easeTo({ bearing: 0, duration: 400 })
    }
    // 地図へ入る演出: 3 段高い所（霧の雲の海の上空）から真上に見下ろした状態で始め、2.4 秒でいつもの高さ・角度へ降りる。
    // 高い所は描く量が多く、最初のコマが重い。MapLibre の easeTo は時間で進むので、重いコマのあいだに終わってしまい
    // 降りる途中が見えなかった（2026-11-16 実測: 1 コマ目で 4.7 秒 → いきなり到着）。そこで自分で 1 コマずつ進め、
    // 1 コマで進むのは最大 INTRO_MAX_STEP_MS 分にする。高い所へは、タイトルの絵が消えるあいだ（INTRO_HOLD_MS）に移っておく。
    // 降りているあいだは画面全体がさわれない（MapPage の inputLocked）ので、指で打ち切ることはない（2026-11-23 オーナー「ギュイーンの最中はタップ不可」）
    let introCancel: (() => void) | null = null
    // ready: 降り始めてよい合図（無ければすぐ）。空の上の姿勢にはすぐ移り、降り始めるのは ready のあと
    introRef.current = (onDone, ready) => {
      introCancel?.() // 前の演出が残っていたら終わらせる
      const zoom = map.getZoom()
      const from = Math.max(13, zoom - INTRO_RISE_ZOOM)
      map.setMinZoom(from)
      map.jumpTo({ zoom: from, pitch: 0, ...(s.current ? { center: [s.current.lng, s.current.lat] as [number, number] } : {}) })
      const ease = (t: number) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2)
      let progress = 0
      let prev = 0
      let ended = false
      // 地図が片付けられて演出が最後まで進めないときも、終わった合図は必ず出す（出ないと画面がさわれないまま固まる。2026-11-23 レビュー）
      introCancel = () => {
        progress = 1
        if (ended) return
        ended = true
        onDone?.(true) // 途中で終わった（地図の作り直し・片付け）
      }
      const finish = () => {
        introCancel = null
        progress = 1
        map.jumpTo({ zoom }) // 傾きは倍率で決まる（transformCameraUpdate）
        map.setMinZoom(MIN_ZOOM)
        if (!ended) {
          ended = true
          performance.mark('mogumo:intro-finish') // 測定用（降り終わりから案内が出るまでの間を測る。scripts/e2e/s15.mjs）
          onDone?.() // 降り終わった合図（初めての人のポコタンの案内を、間を空けずに出す。2026-11-23 オーナー）
        }
      }
      const step = (now: number) => {
        if (progress >= 1) return
        const dt = prev ? Math.min(now - prev, INTRO_MAX_STEP_MS) : 0
        prev = now
        progress = Math.min(1, progress + dt / INTRO_MS)
        if (progress >= 1) return finish()
        const e = ease(progress)
        map.jumpTo({ zoom: from + (zoom - from) * e }) // 傾きは倍率で決まる（14 で真上 → 17 で 55 度）
        requestAnimationFrame(step)
      }
      void Promise.resolve(ready).then(() => {
        if (progress < 1) setTimeout(() => requestAnimationFrame(step), INTRO_HOLD_MS)
      })
    }
    // 毎コマ、表示位置を目標へ寄せてカメラを動かす
    const loop = { frame: 0, prevTime: performance.now(), positionAt: 0, shadow2d: true }
    const idleFps = Number(new URLSearchParams(window.location.search).get('idlefps')) || IDLE_FPS
    const tick = (now: number) => {
      const dt = now - loop.prevTime
      // 立ち止まっているときは描き直しを idleFps までに間引く（電池のため）。間引いたコマは何もしない（時間は次のコマにまとめて進める）
      const still = avatar.speed() < IDLE_SPEED_MPS && pointers.size === 0 && !map.isMoving()
      if (still && dt < 1000 / idleFps - 2) {
        loop.frame = requestAnimationFrame(tick)
        return
      }
      loop.prevTime = now
      if (pausedRef.current) {
        // 隠れているあいだは何も動かさない（地図も描き直さない）。戻ったら目標の位置へ寄っていく
        loop.frame = requestAnimationFrame(tick)
        return
      }
      if (s.current && s.target) {
        const c = stepToward(s.current, s.target, dt)
        s.current = c
        s.world?.onPosition(c)
        avatar.update(c, dt)
        avatarModel.update(c, avatar.heading(), avatar.speed(), dt, now)
        avatar.setHidden(avatarModel.ready())
        // 3D のときは 3D の中の影を使う。2D の丸は 2D の絵のときだけ
        if (s.loaded && loop.shadow2d !== !avatarModel.ready()) {
          loop.shadow2d = !avatarModel.ready()
          map.setPaintProperty('me-shadow', 'circle-opacity', loop.shadow2d ? 0.25 : 0)
        }
        if (now - loop.positionAt >= POSITION_EVERY_MS) {
          loop.positionAt = now
          onPositionRef.current(c)
        }
        if (!focusRef.current && shouldMoveCamera(s.shown, c, pointers.size >= 2 || map.isZooming())) {
          map.jumpTo({ center: [c.lng, c.lat] })
          s.shown = c
        }
        if (s.loaded && (!s.drawn || distanceMeters(s.drawn, c) > 0.01)) {
          ;(map.getSource('me-circle') as GeoJSONSource).setData(circlePolygon(c, CIRCLE_RADIUS_M))
          ;(map.getSource('me-shadow') as GeoJSONSource).setData({ type: 'Point', coordinates: [c.lng, c.lat] })
          s.drawn = c
        }
        if (s.loaded) {
          // 半径は「ズーム 0 での px」を渡し、ズームに合わせた拡大は地図の側の式でする（拡大・縮小の途中でもずれない）
          const mpp0 = metersPerPixel(0, c.lat)
          ripplesAt(now, CIRCLE_RADIUS_M, RIPPLE_PERIOD_MS, RIPPLE_COUNT).forEach((r, i) => {
            const id = `me-ripple-${i}`
            const k = r.radiusM / mpp0
            map.setPaintProperty(id, 'circle-radius', ['interpolate', ['exponential', 2], ['zoom'], 0, k, 24, k * 2 ** 24])
            map.setPaintProperty(id, 'circle-stroke-width', r.widthPx)
            map.setPaintProperty(id, 'circle-stroke-opacity', r.opacity)
          })
        }
      }
      loop.frame = requestAnimationFrame(tick)
    }
    loop.frame = requestAnimationFrame(tick)

    container.addEventListener('pointerdown', onDown)
    container.addEventListener('pointermove', onMove)
    window.addEventListener('pointerup', onUp)
    window.addEventListener('pointercancel', onUp)

    // iPhone はアプリを裏に回すと、地図の絵（WebGL）を捨てることがある。捨てられたまま戻ると地図が真っ白になる
    // （2026-11-18 オーナー「再度開くと白くなる」）。three の層まで作り直すのは難しいので、戻ったときに読み込み直す。
    // 捨てられていなければ、描き直しだけを頼む
    const glState = { lost: false }
    const canvas = map.getCanvas()
    const onLost = () => {
      glState.lost = true
      if (!document.hidden) window.location.reload()
    }
    const onVisible = () => {
      if (document.hidden) return
      // 合図（webglcontextlost）が来ないまま捨てられていることもあるので、戻ったときに直接確かめる（同じ種類の getContext は今の絵を返す）
      const gl = (canvas.getContext('webgl2') ?? canvas.getContext('webgl')) as WebGLRenderingContext | null
      if (glState.lost || gl?.isContextLost()) return window.location.reload()
      map.resize()
      map.triggerRepaint()
    }
    canvas.addEventListener('webglcontextlost', onLost)
    document.addEventListener('visibilitychange', onVisible)
    window.addEventListener('pageshow', onVisible)

    return () => {
      introCancel?.() // 降りている途中で地図を片付けるときも、終わった合図を出す
      canvas.removeEventListener('webglcontextlost', onLost)
      document.removeEventListener('visibilitychange', onVisible)
      window.removeEventListener('pageshow', onVisible)
      cancelAnimationFrame(loop.frame)
      avatar.dispose()
      avatar2dRef.current = null
      clearTimeout(firstFixTimer)
      clearInterval(staleTimer)
      stopWatch()
      container.removeEventListener('pointerdown', onDown)
      container.removeEventListener('pointermove', onMove)
      window.removeEventListener('pointerup', onUp)
      window.removeEventListener('pointercancel', onUp)
      worldRef.current = null
      avatarModelRef.current = null
      s.world?.dispose()
      mapRef.current = null
      stopPhase()
      setChrome(false) // 地図を閉じたら白に戻す
      map.remove()
    }
  }, [home])

  return <div ref={containerRef} data-testid="map-view" className="map-view" />
}
