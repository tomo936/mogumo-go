// 見本のデータ（見本帳・パネルの「画面を開く」で本番の部品に渡す）。サーバーには何も書かない
import { cellKey, cellOf } from '../fog/domain/grid.ts'
import type { DailyHint, HintSet } from '../hints/domain/hint.ts'
import type { Draw } from '../gacha/domain/gacha.ts'
import type { Notice, Present } from '../inbox/domain/inbox.ts'
import type { Mission } from '../missions/domain/mission.ts'
import type { Shop, ShopDetails } from '../shops/domain/shop.ts'
import type { TownNews, TownProgress } from '../towns/domain/progress.ts'
import type { WantItem } from '../wanttogo/domain/wantToGo.ts'
import type { Review } from '../reviews/domain/review.ts'
import type { Visits } from '../checkin/domain/visits.ts'

export const HOME = { lat: 35.6485, lng: 139.6366 }
export const USER_ID = 'dev-user'

const details: ShopDetails = { genreCode: 'G013', genreName: 'ラーメン', catch: 'とろっとスープの一杯', budgetName: '～1000円', photoUrl: null, open: '11:00〜22:00' }
const mk = (i: number, name: string, kind: Shop['kind'], d: ShopDetails | null = details): Shop => ({
  id: `hp:S${i}`, name, kind, lat: HOME.lat + i * 0.0004, lng: HOME.lng + i * 0.0003, details: d, mapId: null,
})
export const SHOP = mk(1, '麺屋もぐも 経堂本店', 'ramen')
export const SHOP_NIGHT = mk(2, '居酒屋 月あかり', 'izakaya', { ...details, genreName: '居酒屋', open: '17:00〜翌2:00' })
export const SHOP_CLOSED = mk(3, '喫茶 くもり空', 'cafe', { ...details, genreName: 'カフェ', open: '8:00〜11:00' })
export const SHOPS: Shop[] = [SHOP, SHOP_NIGHT, SHOP_CLOSED, mk(4, 'パン工房 こむぎ', 'bakery', null), mk(5, '焼肉 ほしぞら', 'yakiniku'), mk(6, '寿司 なみ', 'sushi')]
export const CHECKED = new Set([SHOPS[0].id, SHOPS[3].id])
export const CLEARED = new Set(SHOPS.map((s) => cellKey(cellOf(s))))

export const VISITS: Visits = { count: 3, firstDay: '2026-11-01', lastDay: '2026-11-20' }
export const REVIEW: Review = { id: 'r1', checkinId: 'c1', shopId: SHOP.id, userId: USER_ID, stars: 4, body: 'スープがおいしかった。また行きたい。', photoPath: null, isPublic: true, createdAt: '2026-11-20T10:00:00Z', nickname: 'とも' }
export const OTHER_REVIEWS: Review[] = [
  { ...REVIEW, id: 'r2', userId: 'u2', stars: 5, body: '朝から並ぶ価値あり！', nickname: 'ゆう' },
  { ...REVIEW, id: 'r3', userId: 'u3', stars: 3, body: null, nickname: null },
]

const hint = (slot: number, shop: Shop, o: Partial<DailyHint> = {}): DailyHint => ({
  id: `h${slot}`, slot, shopId: shop.id, genre: shop.details?.genreName ?? null, catch: shop.details?.catch ?? null, budget: '～1000円',
  isMystery: false, completed: false, shop: { name: shop.name, lat: shop.lat, lng: shop.lng }, ...o,
})
export const HINT_MASKED = hint(1, SHOP, { isMystery: true })
export const HINTS: HintSet = { day: '2026-12-03', generation: 1, regenLeft: 1, hints: [HINT_MASKED, hint(2, SHOP_NIGHT), hint(3, SHOPS[4], { completed: true })] }

const mission = (id: string, difficulty: Mission['difficulty'], target: number, progress: number, reward: number): Mission => ({
  id, difficulty, type: 'visit', key: 'any', kinds: [], target, progress, reward, completed: progress >= target,
})
export const MISSIONS: Mission[] = [mission('m1', 'easy', 3, 3, 30), mission('m2', 'normal', 5, 2, 60), mission('m3', 'hard', 10, 0, 100)]
export const MISSION_WEEK = { weekEnd: '2026-12-07', missions: MISSIONS, newly: [] as string[] }

export const NOTICES: Notice[] = [
  { id: 2, title: '冬のイベントを始めました', body: 'ポコタンと一緒に、冬のお店を巡ろう。', at: '2026-12-01T09:00:00Z' },
  { id: 1, title: 'ごあいさつ', body: 'もぐもGO へようこそ。', at: '2026-11-20T09:00:00Z' },
]
export const PRESENTS: Present[] = [
  { id: 1, title: 'ログイン感謝', message: 'いつもありがとう', coins: 100, expiresAt: '2026-12-31T00:00:00Z', claimed: false },
  { id: 2, title: 'おわびのコイン', message: 'メンテのおわび', coins: 50, expiresAt: '2026-12-31T00:00:00Z', claimed: true },
]

const town = (i: number, name: string, visited: number, total: number, o: Partial<TownProgress> = {}): TownProgress => ({
  id: `t${i}`, name, city: '世田谷区', visited, total, clearedAt: null, completedAt: null, counting: false, lastAt: 0, ...o,
})
export const TOWNS: TownProgress[] = [town(1, '経堂', 12, 40, { clearedAt: 1 }), town(2, '千歳船橋', 3, 30), town(3, '下北沢', 30, 30, { clearedAt: 1, completedAt: 2 }), town(4, '宮坂', 0, 0, { counting: true })]
export const TOWN_NEWS_CLEAR: TownNews = { id: 't1', name: '経堂', kind: 'clear', coins: 100, town: null }
export const TOWN_NEWS_COMPLETE: TownNews = { id: 't3', name: '下北沢', kind: 'complete', coins: 300, town: null }

export const WANTS: WantItem[] = SHOPS.slice(0, 3).map((s, i) => ({ shopId: s.id, name: s.name, kind: s.kind, lat: s.lat, lng: s.lng, createdAt: `2026-11-0${i + 1}T00:00:00Z` }))

export const draw = (rarity: 3 | 4 | 5, characterId: number, isNew = true, pos = 1): Draw => ({ pos, characterId, rarity, guarantee: 'none', isNew, friendship: isNew ? 0 : 1 })
export const OWNED = new Map<number, number>([[101, 0], [102, 0]])

export const PRESENT_EXPIRED: Present = { id: 3, title: '夏のイベントのごほうび', message: '夏のイベントに参加してくれてありがとう', coins: 80, expiresAt: '2026-11-30T00:00:00Z', claimed: false }

// ワールドマップの見本の町（町の番号の頭 2 桁が県。13 = 東京、14 = 神奈川、27 = 大阪）
const wtown = (id: string, name: string, cleared: boolean): TownProgress => ({ id, name, city: '', visited: cleared ? 30 : 8, total: 30, clearedAt: cleared ? 1 : null, completedAt: null, counting: false, lastAt: 0 })
export const WORLD_TOWNS: TownProgress[] = [wtown('13112001', '経堂', true), wtown('13113001', '下北沢', false), wtown('14100001', '横浜駅前', true), wtown('27100001', '梅田', false)]
const wbox = (lat: number, lng: number) => ({ minLat: lat - 0.004, maxLat: lat + 0.004, minLng: lng - 0.005, maxLng: lng + 0.005 })
export const WORLD_BOXES = new Map([['13112001', wbox(35.6485, 139.6366)], ['13113001', wbox(35.6613, 139.6683)], ['14100001', wbox(35.4658, 139.6223)], ['27100001', wbox(34.7055, 135.4983)]])
