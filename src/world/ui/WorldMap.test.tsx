import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import type { TownProgress } from '../../towns/domain/progress.ts'

const els: HTMLElement[] = []
const fitCalls: unknown[][] = []
const mapOpts: { bounds?: [[number, number], [number, number]] }[] = []
vi.mock('maplibre-gl', () => {
  class Map {
    private h: Record<string, (() => void)[]> = {}
    touchZoomRotate = { disableRotation() {}, disable() {} }
    constructor(o: { bounds?: [[number, number], [number, number]] }) { mapOpts.push(o); queueMicrotask(() => this.h.load?.forEach((f) => f())) }
    on(e: string, a: unknown, b?: unknown) { const f = (typeof a === 'function' ? a : b) as () => void; (this.h[e] ??= []).push(f); return this }
    getStyle() { return { layers: [] } }
    dragPan = { disable() {} }
    scrollZoom = { disable() {} }
    doubleClickZoom = { disable() {} }
    keyboard = { disable() {} }
    boxZoom = { disable() {} }
    setLayoutProperty() {}
    addSource() {}
    addLayer() {}
    getLayer() { return undefined }
    setPaintProperty() {}
    project([lng, lat]: number[]) { return { x: lng * 1000, y: lat * 1000 } }
    unproject([x, y]: number[]) { return { lng: x / 1000, lat: y / 1000 } }
    getZoom() { return 5 }
    easeTo() {}
    fitBounds(b: unknown, o: unknown) { fitCalls.push([b, o]) }
    resize() {}
    remove() {}
  }
  class Marker {
    constructor(o: { element: HTMLElement }) { this.el = o.element; els.push(o.element) }
    el: HTMLElement
    setLngLat() { return this }
    addTo() { return this }
    remove() { const i = els.indexOf(this.el); if (i >= 0) els.splice(i, 1) }
  }
  return { Map, Marker }
})
vi.mock('../../map/infra/maplibreWorker.ts', () => ({}))

import { WorldMap } from './WorldMap.tsx'

const town = (id: string, name: string, clearedAt: number | null): TownProgress =>
  ({ id, name, city: null, visited: 1, total: 5, clearedAt, completedAt: null, counting: false, lastAt: 0 })
const marker = (label: string) => els.find((e) => e.getAttribute('aria-label') === label)
const box = (lat: number, lng: number) => ({ minLat: lat, maxLat: lat + 0.01, minLng: lng, maxLng: lng + 0.01 })

beforeEach(() => { mapOpts.length = 0; els.length = 0; fitCalls.length = 0; localStorage.clear() })

test('町が 0 件でも落ちず、帯は 0 | 0', () => {
  render(<WorldMap towns={[]} onClose={() => {}} onOpen={() => {}} loadBoxes={async () => new Map()} />)
  expect(screen.getByRole('button', { name: /行った町 0 クリア 0/ })).toBeInTheDocument()
})

test('2 町（1 つクリア）で行った町 2・クリア 1', () => {
  render(<WorldMap towns={[town('a', '札幌', 1), town('b', '仙台', null)]} onClose={() => {}} onOpen={() => {}} loadBoxes={async () => new Map()} />)
  expect(screen.getByRole('button', { name: /行った町 2 クリア 1/ })).toBeInTheDocument()
})

test('旗を押すと町の四角に寄せて onOpen、四角が無い町は旗が出ない', async () => {
  const onOpen = vi.fn()
  render(<WorldMap towns={[town('a', '札幌', 1), town('x', '謎', null)]} onClose={() => {}} onOpen={onOpen} loadBoxes={async () => new Map([['a', box(43, 141)]])} />)
  await waitFor(() => expect(marker('札幌')).toBeDefined())
  expect(marker('謎')).toBeUndefined()
  fireEvent.click(marker('札幌')!)
  const arg = onOpen.mock.calls[0][0]
  expect(arg.name).toBe('札幌')
  expect(arg.center.lat).toBeCloseTo(43.005)
  expect(arg.zoom).toBeGreaterThanOrEqual(13)
})

test('近い町でも数字にまとめず、町ごとに旗を立てる', async () => {
  render(<WorldMap towns={[town('a', 'A', null), town('b', 'B', null)]} onClose={() => {}} onOpen={() => {}} loadBoxes={async () => new Map([['a', box(35, 139)], ['b', box(35, 139)]])} />)
  await waitFor(() => expect(marker('A')).toBeDefined())
  expect(marker('B')).toBeDefined()
})

test('旗のボタンで旗を隠す・また出す', async () => {
  render(<WorldMap towns={[town('a', 'A', 1)]} onClose={() => {}} onOpen={() => {}} loadBoxes={async () => new Map([['a', box(35, 139)]])} />)
  await waitFor(() => expect(marker('A')).toBeDefined())
  fireEvent.click(screen.getByRole('button', { name: '旗を隠す' }))
  expect(marker('A')).toBeUndefined()
  fireEvent.click(screen.getByRole('button', { name: '旗を出す' }))
  expect(marker('A')).toBeDefined()
})

test('検索の候補を押すと zoom 15 で onOpen、←で onClose', async () => {
  const onOpen = vi.fn()
  const onClose = vi.fn()
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => [{ geometry: { coordinates: [140.7, 41.7] }, properties: { title: '函館市' } }] })))
  render(<WorldMap towns={[]} onClose={onClose} onOpen={onOpen} loadBoxes={async () => new Map()} />)
  fireEvent.change(screen.getByLabelText('地名で探す'), { target: { value: '函館' } })
  fireEvent.click(await screen.findByText('函館市', undefined, { timeout: 2000 }))
  expect(onOpen).toHaveBeenCalledWith({ name: '函館市', center: { lat: 41.7, lng: 140.7 }, zoom: 15 })
  fireEvent.click(screen.getByLabelText('記録へ戻る'))
  expect(onClose).toHaveBeenCalled()
  vi.unstubAllGlobals()
})

test('下の札を押すと行った町の一覧。町を押すとその町へ（onOpen に townId）。2026-11-24', async () => {
  const onOpen = vi.fn()
  render(<WorldMap towns={[town('13112-a', '経堂', 1), town('13112-b', '赤堤', null)]} onClose={() => {}} onOpen={onOpen} loadBoxes={async () => new Map([['13112-a', box(35.65, 139.63)], ['13112-b', box(35.66, 139.64)]])} />)
  await waitFor(() => expect(marker('経堂')).toBeDefined())
  fireEvent.click(screen.getByRole('button', { name: /行った町の一覧/ }))
  const list = screen.getByRole('dialog', { name: '行った町の一覧' })
  expect(list).toHaveTextContent('経堂')
  expect(list).toHaveTextContent('クリア')
  expect(list).toHaveTextContent('赤堤')
  fireEvent.click(screen.getByRole('button', { name: /赤堤/ }))
  expect(onOpen.mock.calls[0][0].townId).toBe('13112-b')
  expect(screen.queryByRole('dialog', { name: '行った町の一覧' })).not.toBeInTheDocument()
})

const cleared = (id: string, name: string, city: string | null, at: number) => ({ ...town(id, name, at), city })

test('全国達成率の札は置かない。見出しの看板と「？」はある', () => {
  render(<WorldMap towns={[]} onClose={() => {}} onOpen={() => {}} loadBoxes={async () => new Map()} />)
  expect(screen.queryByText(/全国達成率/)).not.toBeInTheDocument()
  expect(screen.getByRole('heading', { name: 'ワールドマップ' })).toBeInTheDocument()
  const help = screen.getByRole('button', { name: '見かた' })
  expect(help).toHaveAttribute('aria-expanded', 'false')
  fireEvent.click(help)
  expect(help).toHaveAttribute('aria-expanded', 'true')
  expect(screen.getByRole('note')).toHaveTextContent('行った県')
})

test('日本全体｜エリア別 の切り替え。エリア別は行った町を県ごとに出す', () => {
  render(<WorldMap towns={[town('13112-a', '経堂', 1), town('27100-a', '梅田', null)]} onClose={() => {}} onOpen={() => {}} loadBoxes={async () => new Map()} />)
  expect(screen.getByRole('tab', { name: '日本全体' })).toHaveAttribute('aria-selected', 'true')
  expect(screen.queryByRole('region', { name: 'エリア別' })).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('tab', { name: 'エリア別' }))
  expect(screen.getByRole('tab', { name: 'エリア別' })).toHaveAttribute('aria-selected', 'true')
  const area = screen.getByRole('region', { name: 'エリア別' })
  expect(area).toHaveTextContent('東京都')
  expect(area).toHaveTextContent('経堂')
  expect(area).toHaveTextContent('大阪府')
  expect(area).toHaveTextContent('梅田')
  fireEvent.click(screen.getByRole('tab', { name: '日本全体' }))
  expect(screen.queryByRole('region', { name: 'エリア別' })).not.toBeInTheDocument()
})

test('エリア別で町を押すとその町へ（onOpen に townId）', async () => {
  const onOpen = vi.fn()
  render(<WorldMap towns={[town('13112-a', '経堂', 1)]} onClose={() => {}} onOpen={onOpen} loadBoxes={async () => new Map([['13112-a', box(35.65, 139.63)]])} />)
  fireEvent.click(screen.getByRole('tab', { name: 'エリア別' }))
  const btn = within(screen.getByRole('region', { name: 'エリア別' })).getByRole('button', { name: /経堂/ })
  await waitFor(() => expect(btn).toBeEnabled())
  fireEvent.click(btn)
  expect(onOpen.mock.calls[0][0].townId).toBe('13112-a')
})

test('クリアした町: クリアだけを、町の名前と県つきで丸い札に。新しい順', () => {
  render(<WorldMap towns={[cleared('13112-a', '経堂', '世田谷区', 10), town('27100-b', '梅田', null), cleared('01100-c', '札幌駅前', '札幌市', 20)]} onClose={() => {}} onOpen={() => {}} loadBoxes={async () => new Map()} />)
  const sec = screen.getByRole('region', { name: 'クリアした町' })
  const items = within(sec).getAllByRole('listitem')
  expect(items).toHaveLength(2)
  expect(items[0]).toHaveTextContent('札幌駅前')
  expect(items[0]).toHaveTextContent('北海道')
  expect(items[1]).toHaveTextContent('経堂')
  expect(items[1]).toHaveTextContent('東京都')
  expect(within(sec).queryByText('梅田')).not.toBeInTheDocument()
})

test('クリアした町が無いときは、その旨を出す', () => {
  render(<WorldMap towns={[town('13112-a', '経堂', null)]} onClose={() => {}} onOpen={() => {}} loadBoxes={async () => new Map()} />)
  expect(within(screen.getByRole('region', { name: 'クリアした町' })).getByText(/まだ/)).toBeInTheDocument()
})

test('もっと見る で、今の町の一覧が開く', () => {
  render(<WorldMap towns={[cleared('13112-a', '経堂', null, 10)]} onClose={() => {}} onOpen={() => {}} loadBoxes={async () => new Map()} />)
  fireEvent.click(screen.getByRole('button', { name: /もっと見る/ }))
  expect(screen.getByRole('dialog', { name: '行った町の一覧' })).toHaveTextContent('経堂')
})

test('新しくクリアした町だけ光る。初めて開いたときは光らせず、見せたあとは光らない', () => {
  const a = cleared('13112-a', '経堂', null, 10)
  const { unmount } = render(<WorldMap towns={[a]} onClose={() => {}} onOpen={() => {}} loadBoxes={async () => new Map()} />)
  expect(document.querySelectorAll('.wm-badge.is-new')).toHaveLength(0)
  unmount()
  const b = cleared('27100-b', '梅田', null, 20)
  const r2 = render(<WorldMap towns={[a, b]} onClose={() => {}} onOpen={() => {}} loadBoxes={async () => new Map()} />)
  const lit = [...document.querySelectorAll('.wm-badge.is-new')]
  expect(lit).toHaveLength(1)
  expect(lit[0]).toHaveTextContent('梅田')
  r2.unmount()
  render(<WorldMap towns={[a, b]} onClose={() => {}} onOpen={() => {}} loadBoxes={async () => new Map()} />)
  expect(document.querySelectorAll('.wm-badge.is-new')).toHaveLength(0)
})

test('沖縄県（47）が全体図の小さい枠に出る（日本全体の地図には沖縄が入らない）', () => {
  render(<WorldMap towns={[]} onClose={() => {}} onOpen={() => {}} loadBoxes={async () => new Map()} />)
  expect(screen.getByRole('group', { name: '沖縄県' })).toBeInTheDocument()
  const [main, inset] = mapOpts
  const has = (b: typeof main.bounds, lng: number, lat: number) => !!b && lng >= b[0][0] && lng <= b[1][0] && lat >= b[0][1] && lat <= b[1][1]
  expect(has(main.bounds, 127.7, 26.3)).toBe(false) // 本体は本州〜北海道
  expect(has(inset.bounds, 127.7, 26.3)).toBe(true) // 沖縄本島
  expect(has(inset.bounds, 127.0, 26.5)).toBe(true) // 本島の北
})
