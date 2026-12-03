import { expect, test, vi } from 'vitest'
import type { Map as MapLibreMap } from 'maplibre-gl'
import { iconSizeAt, liftOffsetAt, createShopPins, pinLayerFeatures, PIN_BACK_LAYER, PIN_LAYER, PIN_SOURCE } from './shopPins.ts'
import type { ClusterFeature } from '../domain/cluster.ts'
import { pinFeatures } from '../domain/pinFeatures.ts'

vi.mock('./checkBadge.ts', () => ({ checkBadgeImage: () => ({ width: 1, height: 1 }), revealBadgeImage: () => ({ width: 1, height: 1 }), wantBadgeImage: () => ({ width: 1, height: 1 }) }))
vi.mock('./shopClusters.ts', () => ({ createClusterImages: () => ({ dispose: vi.fn() }) }))
const me = { lat: 35, lng: 139 }
const shop = { id: 'a', model: 'ramen', lat: 35, lng: 139 }

function fake(zoom = 17.5) {
  const setData = vi.fn()
  const images = new Set<string>()
  const handlers: Record<string, (() => void)[]> = {}
  const map = {
    zoom,
    getZoom: () => map.zoom,
    on: (ev: string, fn: () => void) => { (handlers[ev] ??= []).push(fn) },
    off: vi.fn(),
    easeTo: vi.fn(),
    addSource: vi.fn(), addLayer: vi.fn(), removeLayer: vi.fn(), removeSource: vi.fn(), removeImage: vi.fn(),
    getLayer: vi.fn(() => ({})), getSource: vi.fn(() => ({ setData })),
    hasImage: (id: string) => images.has(id),
    addImage: vi.fn((id: string) => { images.add(id) }),
    loadImage: vi.fn(() => Promise.resolve({ data: {} })),
    queryRenderedFeatures: vi.fn(() => [] as unknown[]), setLayoutProperty: vi.fn(), setFeatureState: vi.fn(),
    project: vi.fn(([lng, lat]: [number, number]) => ({ x: (lng - 139) * 1e5, y: (35.66 - lat) * 1e5 })),
  }
  return { map, setData, handlers, m: map as unknown as MapLibreMap }
}
const lastData = (setData: ReturnType<typeof vi.fn>) => (setData.mock.calls.at(-1)?.[0] as { features: { properties: Record<string, unknown> }[] } | undefined)?.features ?? []

// 経堂のまわりに近いお店を並べる（引きでまとまる近さ）
const cf = (id: string, dLng: number): ClusterFeature => ({
  type: 'Feature', geometry: { type: 'Point', coordinates: [139.6363 + dLng, 35.6513] },
  properties: { id, kind: 'ramen', n: 1, done: id === 'c' ? 1 : 0, ids: id, liftTier: 'mid', lt: id === 'c' ? 2 : 1 },
})
const near = [cf('a', 0), cf('b', 0.0001), cf('c', 0.0002)]
const far = cf('far', 0.05) // 遠く離れた 1 軒

test('attach で source と 1 つの層をいちばん上に入れ、18 種＋気配の絵を登録する', async () => {
  const { map, m } = fake()
  const pins = createShopPins(m)
  pins.attach()
  expect(map.addSource).toHaveBeenCalledWith(PIN_SOURCE, expect.objectContaining({ type: 'geojson' }))
  expect(map.addLayer.mock.calls.map((c) => [(c[0] as { id: string }).id, c[1]])).toEqual([[PIN_BACK_LAYER, undefined], [PIN_LAYER, undefined]]) // before なし＝いちばん上
  await Promise.resolve()
  await Promise.resolve()
  expect(map.addImage).toHaveBeenCalledWith('pin-ramen', expect.anything())
  expect(map.addImage).toHaveBeenCalledWith('pin-ramen-done', expect.anything())
  expect(map.addImage).toHaveBeenCalledWith('pin-ramen-want', expect.anything())
  expect(map.addImage).toHaveBeenCalledWith('hint', expect.anything())
  expect(map.addImage).toHaveBeenCalledWith('hint-revealed', expect.anything())
  pins.attach() // 2回目は何もしない
  expect(map.addLayer).toHaveBeenCalledTimes(2)
})

test('引き（倍率 17 未満）: 近いお店はまとめのピン 1 つ（数と済みと高さの段）、離れた 1 軒はそのお店のピン', () => {
  const f = pinLayerFeatures(16.5, [], [...near, far], [])
  const cluster = f.find((x) => x.properties.t === 'cluster')!
  expect(cluster.properties).toMatchObject({ n: 3, lt: 2 })
  expect(f.filter((x) => x.properties.t === 'shop').map((x) => x.properties.id)).toEqual(['far'])
})

test('引きでも、霧の中の近いお店は単独で出す。晴れた所の 1 軒ピン（singles）はまとめ側に任せて出さない', () => {
  const singles = pinFeatures([shop, { ...shop, id: 'fog1' }], new Set(['fog1']), me)
  const f = pinLayerFeatures(16.5, singles, [], [])
  expect(f.map((x) => x.properties.id)).toEqual(['fog1'])
})

test('まとめた結果が 2 軒なら、数字ではなく 2 本のピン（それぞれの場所）', () => {
  const pair = [cf('p', 0), cf('q', 0.0002)]
  const f = pinLayerFeatures(16.5, [], pair, [])
  expect(f.map((x) => [x.properties.t, x.properties.id]).sort()).toEqual([['shop', 'p'], ['shop', 'q']])
})

test('2 軒入りのビルがぽつんとあるときは、ビルの所に 2 本を左右に並べる（中のお店の種類）', () => {
  const b = cf('bld', 0.05)
  const lone2 = { ...b, properties: { ...b.properties, id: 'bld', n: 2, ids: 'x,y', done: 0, kinds: 'sushi,cafe', dones: '1,0' } }
  const f = pinLayerFeatures(17.3, [], [lone2], [])
  expect(f.map((x) => [x.properties.t, x.properties.id, x.properties.kind, x.properties.done, x.properties.side])).toEqual([
    ['shop', 'x', 'sushi', true, 'l'], ['shop', 'y', 'cafe', false, 'r'],
  ])
})

test('近くに何もないビル（3 軒以上の 1 つの点）は、そのビルの数のまとめのピン', () => {
  const lone = { ...cf('bld', 0.05), properties: { ...cf('bld', 0.05).properties, id: 'bld', n: 6, ids: 'a,b,c,d,e,f', done: 0 } }
  const f = pinLayerFeatures(17.3, [], [lone], [])
  expect(f.map((x) => [x.properties.t, x.properties.n])).toEqual([['cluster', 6]])
})

test('倍率 17〜17.7 は小さくまとめる（16 の段ではまとまる少し離れた 3 軒が、17 の段では別々）', () => {
  const pair = [cf('p', 0), cf('q', 0.0006), cf('r', 0.0012)] // 約 55m おき（倍率 16 で約 56px、17 で約 112px）
  expect(pinLayerFeatures(16.5, [], pair, []).filter((x) => x.properties.t === 'cluster')).toHaveLength(1)
  expect(pinLayerFeatures(17.3, [], pair, []).filter((x) => x.properties.t === 'cluster')).toHaveLength(0)
})

test('施設・駅は倍率 17 から前の表記（HTML のピンの列と「6/6」）なので、まとめに入れない。16〜17 はまとめに入る（2026-11-16 オーナー）', () => {
  const fac = { ...cf('fac', 0.00005), properties: { ...cf('fac', 0.00005).properties, id: 'fac', n: 6, ids: 'f1,f2,f3,f4,f5,f6', fac: 1 } }
  const at16 = pinLayerFeatures(16.5, [], [...near, fac], [])
  expect(at16.filter((x) => x.properties.t === 'cluster').map((x) => x.properties.n)).toEqual([9])
  const at17 = pinLayerFeatures(17.3, [], [...near, fac], [])
  expect(at17.some((x) => String(x.properties.ids ?? x.properties.id).includes('f1'))).toBe(false)
  expect(at17.filter((x) => x.properties.t === 'cluster').map((x) => x.properties.n)).toEqual([3])
})

test('寄り（17.7 以上）: まとめず、1 軒ずつ（晴れた所も霧の中も）', () => {
  const singles = pinFeatures([shop, { ...shop, id: 'fog1' }], new Set(['fog1']), me)
  const f = pinLayerFeatures(17.8, singles, near, [])
  expect(f.map((x) => [x.properties.t, x.properties.id])).toEqual([['shop', 'a'], ['shop', 'fog1']])
})

test('気配のピンは、どの倍率でも同じ層に単独で入る（正体が分かった印・弾み）', () => {
  const hints = [{ id: 'h1', lat: 35.65, lng: 139.63, revealed: false }, { id: 'h2', lat: 35.66, lng: 139.64, revealed: true }]
  for (const z of [16.5, 17.5]) {
    const f = pinLayerFeatures(z, [], near, hints, new Map([['h1', 1.2]]))
    expect(f.filter((x) => x.properties.t === 'hint').map((x) => [x.properties.id, x.properties.revealed, x.properties.b])).toEqual([['h1', false, 1.2], ['h2', true, 1]])
  }
})

test('段をまたぐと作り直す（またがなければ作り直さない）', () => {
  const { setData, handlers, map, m } = fake(17.9)
  const pins = createShopPins(m)
  pins.attach()
  pins.setClusterInput(near)
  const n = setData.mock.calls.length
  map.zoom = 17.8
  handlers.zoom.forEach((h) => h())
  expect(setData.mock.calls.length).toBe(n)
  map.zoom = 16.6
  handlers.zoom.forEach((h) => h())
  expect(setData.mock.calls.length).toBe(n + 1)
  expect(lastData(setData).some((x) => x.properties.t === 'cluster')).toBe(true)
})

test('pick: お店は店の id、気配は hint:<id>、まとめは cluster:<経度>,<緯度>（カメラはそこへ寄せる。動かすのは地図の画面）', () => {
  const { map, m } = fake(16.5)
  const pins = createShopPins(m)
  expect(pins.pick({ x: 10, y: 10 })).toBeNull() // attach 前
  pins.attach()
  expect(pins.pick({ x: 10, y: 10 })).toBeNull()
  map.queryRenderedFeatures.mockReturnValueOnce([{ properties: { t: 'shop', id: 'a' } }])
  expect(pins.pick({ x: 10, y: 10 })).toEqual(['a'])
  expect(map.queryRenderedFeatures).toHaveBeenLastCalledWith([[9, 9], [11, 11]], { layers: [PIN_BACK_LAYER, PIN_LAYER] }) // まず指の真下（1px）
  map.queryRenderedFeatures.mockReturnValueOnce([]).mockReturnValueOnce([{ properties: { t: 'shop', id: 'pad' } }])
  expect(pins.pick({ x: 10, y: 10 })).toEqual(['pad']) // 真下に無ければ余裕（8px）を足して探し直す
  expect(map.queryRenderedFeatures).toHaveBeenLastCalledWith([[2, 2], [18, 18]], { layers: [PIN_BACK_LAYER, PIN_LAYER] })
  map.queryRenderedFeatures.mockReturnValueOnce([{ properties: { t: 'shop', id: 'under' } }])
  expect(pins.pick({ x: 10, y: 10 })).toEqual(['under']) // 指の真下の絵を先に取る（近くの別のピンに取られない）
  map.queryRenderedFeatures.mockReturnValueOnce([{ properties: { t: 'hint', id: 'h1' } }])
  expect(pins.pick({ x: 10, y: 10 })).toEqual(['hint:h1'])
  map.queryRenderedFeatures.mockReturnValueOnce([{ properties: { t: 'cluster', id: 'cluster:1' }, geometry: { type: 'Point', coordinates: [139.63, 35.65] } }])
  expect(pins.pick({ x: 10, y: 10 })).toEqual(['cluster:139.63,35.65'])
  expect(map.easeTo).not.toHaveBeenCalled() // カメラは地図の画面（MapView）が自分の追いかけを止めてから動かす
})

test('dispose で層・source・絵を外す', () => {
  const { map, m } = fake()
  const pins = createShopPins(m)
  pins.attach()
  pins.dispose()
  expect(map.removeLayer).toHaveBeenCalledWith(PIN_LAYER)
  expect(map.removeSource).toHaveBeenCalledWith(PIN_SOURCE)
})

test('ピンは屋根の少し上へ: ズーム17.5 で 10m なら約30px、ズームが1上がると約2倍（icon-size 倍を考慮）', () => {
  const px = (z: number, m = 10) => -liftOffsetAt(z, m)[1] * iconSizeAt(z)
  expect(px(17.5)).toBeCloseTo(30, 0)
  expect(px(17.5, 19)).toBeGreaterThan(px(17.5, 9))
  expect(px(18.5) / px(17.5)).toBeCloseTo(2, 1)
  expect(px(16.5) / px(17.5)).toBeCloseTo(0.5, 1)
  expect(liftOffsetAt(17, 10)[0]).toBe(0) // 真上にだけずらす
})

test('層: 種類ごとの絵（まとめ・気配・済み）、持ち上げ、重なっても全部、画面の下ほど手前', () => {
  const { map, m } = fake()
  createShopPins(m).attach()
  const layout = (map.addLayer.mock.calls[0][0] as { layout: Record<string, unknown> }).layout
  expect(JSON.stringify(layout['icon-offset'])).toContain('liftTier')
  expect(JSON.stringify(layout['icon-image'])).toContain('-done')
  expect(JSON.stringify(layout['icon-image'])).toContain('cl-')
  expect(JSON.stringify(layout['icon-image'])).toContain('hint-revealed')
  expect(layout['icon-allow-overlap']).toBe(true)
  expect(layout['icon-ignore-placement']).toBe(true)
  expect(layout['symbol-z-order']).toBe('viewport-y')
})

test('setVisible・setMoving で層を切りかえ、隠している間は pick も null。attach 前の指定も効く', () => {
  const { map, m } = fake()
  const pins = createShopPins(m)
  pins.setVisible(false)
  pins.attach()
  expect((map.addLayer.mock.calls[0][0] as { layout: { visibility: string } }).layout.visibility).toBe('none')
  expect(pins.pick({ x: 1, y: 1 })).toBeNull()
  pins.setVisible(true)
  expect(map.setLayoutProperty).toHaveBeenLastCalledWith(PIN_LAYER, 'visibility', 'visible')
  pins.setMoving(true)
  expect(map.setLayoutProperty).toHaveBeenLastCalledWith(PIN_LAYER, 'visibility', 'none')
})

// ---- 行きたい（F-1） ----
test('寄り: 行きたいに入れた店は want が true、済みの店は（入れていても）false。update で渡す', () => {
  const { setData, m } = fake(17.9)
  const pins = createShopPins(m)
  pins.attach()
  pins.update([shop, { ...shop, id: 'b' }, { ...shop, id: 'c' }], new Set(), me, new Set(['c']), new Set(['a', 'c']))
  const f = lastData(setData).filter((x) => x.properties.t === 'shop')
  expect(Object.fromEntries(f.map((x) => [x.properties.id, x.properties.want]))).toEqual({ a: true, b: false, c: false })
})

test('引き: まとめの結果が 2 軒の 1 本ずつのピンにも旗（ビルの 2 本並びも）', () => {
  const pair = [cf('p', 0), cf('q', 0.0002)]
  const f = pinLayerFeatures(16.5, [], pair, [], new Map(), new Set(['q']))
  expect(f.map((x) => [x.properties.id, x.properties.want]).sort()).toEqual([['p', false], ['q', true]])
  const b = cf('bld', 0.05)
  const lone2 = { ...b, properties: { ...b.properties, id: 'bld', n: 2, ids: 'x,y', done: 0, kinds: 'sushi,cafe', dones: '1,0' } }
  const g = pinLayerFeatures(17.3, [], [lone2], [], new Map(), new Set(['x', 'y']))
  expect(g.map((x) => [x.properties.id, x.properties.want])).toEqual([['x', false], ['y', true]]) // x は済みなので旗なし
})

test('奥のピンの層はキャラの層の直前に入れる（2026-12-03）', () => {
  const { map, m } = fake()
  createShopPins(m).attach('me-avatar-3d')
  expect(map.addLayer.mock.calls.map((c) => [(c[0] as { id: string }).id, c[1]])).toEqual([[PIN_BACK_LAYER, 'me-avatar-3d'], [PIN_LAYER, undefined]])
})

test('setOccluder: キャラより奥（画面の上）で四角に重なるピンだけ back にし、外れたら戻す', () => {
  const { map, m } = fake(18)
  const pins = createShopPins(m)
  pins.attach()
  // 画面の位置: x = (経度 − 139) × 1e5、y = (35.66 − 緯度) × 1e5
  const at = (id: string, x: number, y: number) => ({ id, model: 'ramen', lat: 35.66 - y / 1e5, lng: 139 + x / 1e5 })
  pins.update([at('behind', 100, 200), at('above', 100, 150), at('front', 100, 260), at('aside', 400, 200)], new Set(), me)
  const box = { x0: 80, x1: 120, y0: 160, y1: 240, feetY: 240 }
  pins.setOccluder(box)
  expect(map.setFeatureState.mock.calls).toEqual([[{ source: PIN_SOURCE, id: 'shop:behind' }, { back: true }]])
  map.setFeatureState.mockClear()
  pins.setOccluder(box) // 変わらなければ何もしない
  expect(map.setFeatureState).not.toHaveBeenCalled()
  pins.setOccluder(null)
  expect(map.setFeatureState.mock.calls).toEqual([[{ source: PIN_SOURCE, id: 'shop:behind' }, { back: false }]])
})
