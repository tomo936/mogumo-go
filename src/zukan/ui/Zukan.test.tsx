import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import type { ZukanShop } from '../domain/zukan.ts'

const mine = vi.fn(async (): Promise<unknown[]> => [])
const load = vi.fn<(c?: unknown, o?: unknown) => Promise<ZukanShop[]>>()
vi.mock('../infra/zukanApi.ts', () => ({ loadZukan: (c?: unknown, o?: unknown) => load(c, o) }))
vi.mock('../../reviews/infra/reviewsApi.ts', () => ({
  loadMine: async () => ({ visits: [], mine: [] }),
  loadOthers: async () => ({ items: [], hasMore: false }),
  loadSummary: async () => null,
  loadAllMine: async () => mine(),
  photoUrls: async () => new Map(),
  reportReview: async () => 'ok',
  saveReview: async () => { throw new Error('x') },
  deleteReview: async () => {},
}))

import { Zukan } from './Zukan.tsx'
import { AuthContext } from '../../auth/AuthContext.ts'
import type { AuthState } from '../../auth/AuthContext.ts'
import { cardNo } from '../domain/zukan.ts'

const base = { kind: 'ramen', photoUrl: null, genreName: 'ラーメン', budgetName: null, lat: 35, lng: 139, mapId: null, cleared: true } as const
const visited: ZukanShop = { ...base, id: 'hp:A', name: '麺屋A', catch: 'こだわり', visits: { count: 2, firstDay: '2026-11-03', lastDay: '2026-11-08' } }
const unknown: ZukanShop = { ...base, id: 'hp:B', name: '秘密のラーメン屋', catch: '濃厚とんこつ', visits: null }

test('読み込み中の文を出し、読めたら埋まり数を出す', async () => {
  load.mockResolvedValueOnce([visited, unknown])
  render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  expect(screen.getByRole('status', { name: '図鑑を開いています' })).toBeInTheDocument()
  expect(await screen.findByLabelText('1/2 訪問済み')).toBeInTheDocument()
})

test('集めた数は数え上がらず、すぐ本当の数字を出す（タブを替えても 0 から始めない）', async () => {
  load.mockResolvedValueOnce([visited, unknown])
  const { container } = render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  await screen.findByLabelText('1/2 訪問済み')
  const num = container.querySelector('.zukan__num')!
  expect(num.textContent).toBe('1')
  expect(num.children).toHaveLength(0)
  expect(num.getAttribute('style')).toBeNull()
})

test('行っていないお店は名前を出さず「？」と一言だけ', async () => {
  load.mockResolvedValueOnce([visited, unknown])
  render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  await screen.findByLabelText('1/2 訪問済み')
  expect(screen.queryByText('秘密のラーメン屋')).not.toBeInTheDocument()
  expect(screen.getByText('？？？')).toBeInTheDocument()
  expect(screen.getByText('濃厚とんこつ')).toBeInTheDocument()
})

test('行ったお店を押すと詳細が開き、地図で見るで onLocate に渡る', async () => {
  load.mockResolvedValueOnce([visited])
  const onLocate = vi.fn()
  render(<Zukan onLocate={onLocate} onClose={() => {}} />)
  await userEvent.click(await screen.findByRole('button', { name: '麺屋A 2回行った' }))
  const d = screen.getByRole('region', { name: '図鑑カード詳細' })
  expect(d).toHaveTextContent('No.001')
  expect(within(d).getByRole('img', { name: '2回 訪問' })).toBeInTheDocument() // 訪問のしおり
  expect(d).toHaveTextContent('2回行った')
  expect(d).toHaveTextContent('はじめて')
  expect(d).toHaveTextContent('この前')
  expect(screen.getByRole('heading', { name: /わたしの感想/ })).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: /みんなの感想/ })).toBeInTheDocument()
  expect(d).not.toHaveTextContent('準備中')
  await userEvent.click(screen.getByRole('button', { name: '地図で見る' }))
  expect(onLocate).toHaveBeenCalledWith(visited)
})

test('読めなければ文言を出す', async () => {
  load.mockRejectedValueOnce(new Error('x'))
  render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('図鑑を読み込めませんでした'))
})

test('ジャンルが無いときは案内を出す', async () => {
  load.mockResolvedValueOnce([])
  render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  expect(await screen.findByText(/まだ見つけたお店がありません/)).toBeInTheDocument()
})

test('行ったカード: No.・名前・回数・お店の特徴（ホットペッパーのひと言。無ければ空）', async () => {
  const b: ZukanShop = { ...visited, id: 'hp:C', name: '麺屋C', catch: null, visits: { count: 6, firstDay: '2026-10-01', lastDay: '2026-11-01' } }
  load.mockResolvedValueOnce([visited, b])
  render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  const a = await screen.findByRole('button', { name: '麺屋A 2回行った' })
  expect(a).toHaveTextContent('No.001')
  expect(a).toHaveTextContent('こだわり')
  expect(a).not.toHaveTextContent('感想まだ')
  const c = screen.getByRole('button', { name: '麺屋C 6回行った' })
  expect(c).toHaveTextContent('No.002')
  expect(c).not.toHaveTextContent('はじめて')
  expect(c).not.toHaveTextContent('ラーメン')
  expect(c).toHaveTextContent('6回')
  expect(c).toHaveClass('zukan__card--silver')
})

test('10 回以上は金の枠', async () => {
  load.mockResolvedValueOnce([{ ...visited, visits: { count: 10, firstDay: '2026-10-01', lastDay: '2026-11-01' } }])
  render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  expect(await screen.findByRole('button', { name: '麺屋A 10回行った' })).toHaveClass('zukan__card--gold')
})

test('カードの下の段は、行ったカードも「？」のカードも同じ 1 行（ひと言が無くても行を置く）', async () => {
  load.mockResolvedValueOnce([visited, { ...unknown, catch: null }])
  const { container } = render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  await screen.findByText('？？？')
  expect(container.querySelectorAll('.zukan__card .zukan__foot')).toHaveLength(2)
})

test('行っていないカードを押すと、場所のヒント（方角と距離）が出る。詳細は開かない', async () => {
  load.mockResolvedValueOnce([{ ...unknown, lat: 35.65 + 350 / 111_320, lng: 139.63 }])
  render(<Zukan onLocate={() => {}} onClose={() => {}} origin={{ pos: { lat: 35.65, lng: 139.63 }, from: 'here' }} />)
  await userEvent.click(await screen.findByRole('button', { name: 'まだ行っていないお店のヒント' }))
  expect(screen.getByRole('status')).toHaveTextContent('ここから 北へ 350m')
  expect(screen.queryByRole('region', { name: '図鑑カード詳細' })).not.toBeInTheDocument()
  expect(screen.queryByText('秘密のラーメン屋')).not.toBeInTheDocument()
})

test('どこから測るか分からなければ、行っていないカードは押せない', async () => {
  load.mockResolvedValueOnce([unknown])
  render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  await screen.findByText('？？？')
  expect(screen.queryByRole('button', { name: 'まだ行っていないお店のヒント' })).not.toBeInTheDocument()
})

test('ページ送りは無く、カードは全部を 1 本のスクロールで出す（2026-11-30 オーナー）', async () => {
  load.mockResolvedValueOnce(Array.from({ length: 12 }, (_, i) => ({ ...unknown, id: `hp:U${String(i).padStart(2, '0')}` })))
  const { container } = render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  await screen.findAllByText('？？？')
  expect(screen.getAllByText('？？？')).toHaveLength(12)
  expect(screen.queryByText('1 / 2')).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: '次のページ' })).not.toBeInTheDocument()
  // カードはスクロールする箱の中、タブ・絞り込みはその外（止まっている）
  const scroll = container.querySelector('.zukan__scroll')
  expect(scroll?.querySelector('.zukan__grid')).not.toBeNull()
  expect(scroll?.querySelector('.zukan__tab')).toBeNull()
  expect(scroll?.querySelector('.zukan__filter')).toBeNull()
})

test('cardNo は 3 桁', () => {
  expect(cardNo(0)).toBe('No.001')
  expect(cardNo(41)).toBe('No.042')
})

test('地図のお店と晴れたマスを読み込みに渡す', async () => {
  load.mockResolvedValueOnce([])
  const mapShops = [{ id: 'osm:5', name: 'たこ焼き', lat: 35, lng: 139, kind: 'takoyaki' as const, details: null, mapId: null }]
  const cleared = new Set(['1:2'])
  render(<Zukan onLocate={() => {}} onClose={() => {}} mapShops={mapShops} cleared={cleared} />)
  await screen.findByText(/まだ見つけたお店がありません/)
  expect(load).toHaveBeenLastCalledWith(undefined, { mapShops, cleared })
})

test('歩いて位置が変わると、出ているヒントも今の位置から測り直す', async () => {
  load.mockResolvedValueOnce([{ ...unknown, lat: 35.65 + 350 / 111_320, lng: 139.63 }])
  const { rerender } = render(<Zukan onLocate={() => {}} onClose={() => {}} origin={{ pos: { lat: 35.65, lng: 139.63 }, from: 'here' }} />)
  await userEvent.click(await screen.findByRole('button', { name: 'まだ行っていないお店のヒント' }))
  rerender(<Zukan onLocate={() => {}} onClose={() => {}} origin={{ pos: { lat: 35.65 + 200 / 111_320, lng: 139.63 }, from: 'here' }} />)
  expect(screen.getByRole('status')).toHaveTextContent('ここから 北へ 150m')
})

test('お店のシートから開いた（initialShopId）ときは、そのお店のカードの詳細が開く（2026-11-24 B-19）', async () => {
  load.mockResolvedValueOnce([unknown, visited])
  render(<Zukan onLocate={() => {}} onClose={() => {}} initialShopId="hp:A" />)
  expect(await screen.findByLabelText('図鑑カード詳細')).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: '麺屋A' })).toBeInTheDocument()
})

test('行ったお店の詳細には「共有する」。共有の画面が無い端末では文をコピーする（アプリのリンクつき）', async () => {
  const writeText = vi.fn().mockResolvedValue(undefined)
  Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true })
  load.mockResolvedValueOnce([visited])
  render(<Zukan onLocate={() => {}} onClose={() => {}} initialShopId="hp:A" />)
  await screen.findByLabelText('図鑑カード詳細')
  // 画像は詳細を開いたときに作る（テストの環境は canvas が無いので作れず、文の共有になる）
  await userEvent.click(await screen.findByRole('button', { name: '共有する' }))
  await waitFor(() => expect(writeText).toHaveBeenCalled())
  expect(writeText.mock.calls[0][0]).toContain('麺屋A（ラーメン）に2回目のチェックインをしたよ')
  expect(writeText.mock.calls[0][0]).toContain('https://mogumo-go.vercel.app')
  expect(screen.getByText('文をコピーしました')).toBeInTheDocument()
})

test('お店のシートの地図のお店（osm:）が、図鑑でホットペッパーのお店とまとまっていても、そのカードが開く', async () => {
  load.mockResolvedValueOnce([{ ...visited, mapId: 'osm:9' }])
  render(<Zukan onLocate={() => {}} onClose={() => {}} initialShopId="osm:9" />)
  expect(await screen.findByLabelText('図鑑カード詳細')).toBeInTheDocument()
})

test('図鑑にそのお店が無ければ、一覧のまま一言出す', async () => {
  load.mockResolvedValueOnce([visited])
  render(<Zukan onLocate={() => {}} onClose={() => {}} initialShopId="hp:NONE" />)
  expect(await screen.findByText(/まだ図鑑に入っていません/)).toBeInTheDocument()
  expect(screen.queryByLabelText('図鑑カード詳細')).not.toBeInTheDocument()
})

test('「すべて」のタブは全部の種類、行った/まだ で絞り込める（2026-11-24）', async () => {
  const cafe: ZukanShop = { ...base, kind: 'cafe', id: 'hp:C', name: 'カフェC', catch: null, visits: { count: 1, firstDay: '2026-11-03', lastDay: '2026-11-03' } }
  load.mockResolvedValueOnce([visited, unknown, cafe])
  render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  // 開いたら「すべて」（2026-11-24 オーナー）
  expect(await screen.findByLabelText('2/3 訪問済み')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: /ラーメン/ }))
  expect(screen.getByLabelText('1/2 訪問済み')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'すべて' }))
  expect(screen.getByText('カフェC')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: /^未訪問/ }))
  expect(screen.queryByText('カフェC')).not.toBeInTheDocument()
  expect(screen.getByText('？？？')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: /^訪問済み/ }))
  expect(screen.getByText('カフェC')).toBeInTheDocument()
  expect(screen.queryByText('？？？')).not.toBeInTheDocument()
  expect(screen.getByLabelText('2/3 訪問済み')).toBeInTheDocument() // 数は絞り込み前の種類の数
})

test('カードの No. は図鑑全体の通し番号（「すべて」で同じ番号が並ばない。2026-11-24）', async () => {
  const cafe: ZukanShop = { ...base, kind: 'cafe', id: 'hp:C', name: 'カフェC', catch: null, visits: { count: 1, firstDay: '2026-11-03', lastDay: '2026-11-03' } }
  load.mockResolvedValueOnce([visited, unknown, cafe])
  render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  await screen.findByLabelText('2/3 訪問済み')
  const nos = screen.getAllByText(/^No\.\d{3}$/).map((e) => e.textContent)
  expect(new Set(nos).size).toBe(nos.length)
})

// ---- 図鑑 v3 の一覧（2026-11-30） ----
test('v3: 行ったカードは訪問のしおり（回数つき）と自分の感想の星（いちばん新しいもの）', async () => {
  const one: ZukanShop = { ...visited, id: 'hp:D', name: '麺屋D', visits: { count: 1, firstDay: '2026-11-03', lastDay: '2026-11-03' } }
  mine.mockResolvedValueOnce([{ shopId: 'hp:A', stars: 4 }, { shopId: 'hp:A', stars: 2 }])
  load.mockResolvedValueOnce([visited, one])
  render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  const a = await screen.findByRole('button', { name: '麺屋A 2回行った' })
  expect(within(a).getByRole('img', { name: '2回 訪問' })).toBeInTheDocument()
  expect(await screen.findByRole('img', { name: 'わたしの感想 星4' })).toBeInTheDocument()
  expect(within(screen.getByRole('button', { name: '麺屋D 1回行った' })).getByRole('img', { name: '1回 訪問' })).toBeInTheDocument()
  expect(screen.queryByRole('img', { name: /わたしの感想 星2/ })).not.toBeInTheDocument()
})

test('v3: 「？」のカードの札に方角と距離（どこから測るか分からなければ種類のヒント）', async () => {
  load.mockResolvedValueOnce([{ ...unknown, lat: 35.65 + 350 / 111_320, lng: 139.63 }])
  const { unmount } = render(<Zukan onLocate={() => {}} onClose={() => {}} origin={{ pos: { lat: 35.65, lng: 139.63 }, from: 'here' }} />)
  expect(await screen.findByText('北 350m')).toBeInTheDocument()
  unmount()
  load.mockResolvedValueOnce([unknown])
  render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  expect(await screen.findByText('ヒント：ラーメン…？')).toBeInTheDocument()
})

test('v3: NEW は初めて埋まったカードだけ。次に開くと消える。初めて図鑑を開いたときは出さない', async () => {
  localStorage.clear()
  const auth = { session: { user: { id: 'u1' } }, loading: false } as unknown as AuthState
  const open = () => render(<AuthContext.Provider value={auth}><Zukan onLocate={() => {}} onClose={() => {}} /></AuthContext.Provider>)
  load.mockResolvedValueOnce([visited])
  const first = open()
  await screen.findByRole('button', { name: '麺屋A 2回行った' })
  expect(screen.queryByAltText('NEW!')).not.toBeInTheDocument()
  first.unmount()
  const cafe: ZukanShop = { ...base, kind: 'cafe', id: 'hp:C', name: 'カフェC', catch: null, visits: { count: 1, firstDay: '2026-11-03', lastDay: '2026-11-03' } }
  load.mockResolvedValueOnce([visited, cafe])
  const second = open()
  const c = await screen.findByRole('button', { name: 'カフェC 1回行った' })
  await waitFor(() => expect(c.querySelector('img[alt="NEW!"]')).not.toBeNull())
  expect(screen.getByRole('button', { name: '麺屋A 2回行った' }).querySelector('img[alt="NEW!"]')).toBeNull()
  second.unmount()
  load.mockResolvedValueOnce([visited, cafe])
  open()
  await screen.findByRole('button', { name: 'カフェC 1回行った' })
  expect(screen.queryByAltText('NEW!')).not.toBeInTheDocument()
})

test('v3: カードの色の段は 1〜2 回 銅・3〜9 回 銀・10 回〜 金', async () => {
  const at = (id: string, count: number): ZukanShop => ({ ...visited, id, name: `店${count}`, visits: { count, firstDay: '2026-11-01', lastDay: '2026-11-01' } })
  load.mockResolvedValueOnce([at('hp:1', 1), at('hp:2', 2), at('hp:3', 3), at('hp:9', 9), at('hp:10', 10)])
  render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  expect(await screen.findByRole('button', { name: '店1 1回行った' })).toHaveClass('zukan__card--bronze')
  expect(screen.getByRole('button', { name: '店2 2回行った' })).toHaveClass('zukan__card--bronze')
  expect(screen.getByRole('button', { name: '店3 3回行った' })).toHaveClass('zukan__card--silver')
  expect(screen.getByRole('button', { name: '店9 9回行った' })).toHaveClass('zukan__card--silver')
  expect(screen.getByRole('button', { name: '店10 10回行った' })).toHaveClass('zukan__card--gold')
})

// ---- 行きたい（F-1） ----
test('行きたいの絞り込み: まだ行っていない行きたいの店だけ並び、名前と旗が出る。件数も出す', async () => {
  const other: ZukanShop = { ...unknown, id: 'hp:C', name: '別のラーメン屋', catch: null }
  load.mockResolvedValueOnce([visited, unknown, other])
  render(<Zukan onLocate={() => {}} onClose={() => {}} wantIds={new Set(['hp:B', 'hp:A'])} />) // A は行った店なので数えない
  await screen.findByLabelText('1/3 訪問済み')
  const tab = screen.getByRole('button', { name: /^行きたい/ })
  expect(tab).toHaveTextContent('1')
  expect(screen.getAllByRole('img', { name: '行きたい' })).toHaveLength(1) // 全部のタブでも「？」のカードに旗
  await userEvent.click(tab)
  expect(screen.getByText('秘密のラーメン屋')).toBeInTheDocument()
  expect(screen.queryByText('別のラーメン屋')).not.toBeInTheDocument()
  expect(screen.queryByText('？？？')).not.toBeInTheDocument()
})

test('行きたいが 0 なら案内。wantIds を渡さなければ絞り込みは 3 つのまま', async () => {
  load.mockResolvedValueOnce([visited, unknown])
  const { unmount } = render(<Zukan onLocate={() => {}} onClose={() => {}} wantIds={new Set()} />)
  await screen.findByLabelText('1/2 訪問済み')
  await userEvent.click(screen.getByRole('button', { name: /^行きたい/ }))
  expect(screen.getByText(/行きたいお店はまだありません/)).toBeInTheDocument()
  unmount()
  load.mockResolvedValueOnce([visited, unknown])
  render(<Zukan onLocate={() => {}} onClose={() => {}} />)
  await screen.findByLabelText('1/2 訪問済み')
  expect(screen.queryByRole('button', { name: /^行きたい/ })).not.toBeInTheDocument()
})
