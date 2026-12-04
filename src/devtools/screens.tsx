// 画面の一覧。見本帳（ui/Gallery.tsx）とパネルの「画面を開く」が同じ表を使う。
// 本番の部品に見本データを渡すだけで、画面の作りは変えない。
import { useState } from 'react'
import type { ReactNode } from 'react'
import type { ApiMode } from './infra/apiStub.ts'
import * as S from './samples.ts'
import { BuildingSheet } from '../checkin/ui/BuildingSheet.tsx'
import { CheckinEffect } from '../checkin/ui/CheckinEffect.tsx'
import { ShopSheet } from '../checkin/ui/ShopSheet.tsx'
import { CharacterList } from '../gacha/ui/CharacterList.tsx'
import { GachaScreen } from '../gacha/ui/GachaScreen.tsx'
import { PullScreen } from '../gacha/ui/PullScreen.tsx'
import { CHARACTERS } from '../gacha/domain/characters.ts'
import { Guide } from '../guide/ui/Guide.tsx'
import { ExploreSheet } from '../hints/ui/ExploreSheet.tsx'
import { HintSheet } from '../hints/ui/HintSheet.tsx'
import { Inbox } from '../inbox/ui/Inbox.tsx'
import { LoginBonus } from '../loginbonus/ui/LoginBonus.tsx'
import { MaintenanceGate } from '../maintenance/ui/MaintenanceGate.tsx'
import { LocationOverlay } from '../map/ui/LocationOverlay.tsx'
import { DEFAULT_FILTER } from '../mapfilter/domain/filter.ts'
import { FilterSheet } from '../mapfilter/ui/FilterSheet.tsx'
import type { MapFilter } from '../mapfilter/domain/filter.ts'
import { MissionBanner } from '../missions/ui/MissionBanner.tsx'
import { MissionTickets } from '../missions/ui/MissionTickets.tsx'
import { MyPage } from '../mypage/ui/MyPage.tsx'
import { NearbyList } from '../nearby/ui/NearbyList.tsx'
import { Record } from '../record/ui/Record.tsx'
import { MyReviews } from '../reviews/ui/MyReviews.tsx'
import { ReviewEditor } from '../reviews/ui/ReviewEditor.tsx'
import { ReviewList } from '../reviews/ui/ReviewList.tsx'
import { NamePage } from '../setup/ui/NamePage.tsx'
import { Settings } from '../settings/ui/Settings.tsx'
import { TownBanner } from '../towns/ui/TownBanner.tsx'
import { TownList } from '../towns/ui/TownList.tsx'
import { WantList } from '../wanttogo/ui/WantList.tsx'
import { WorldMap } from '../world/ui/WorldMap.tsx'
import { Zukan } from '../zukan/ui/Zukan.tsx'

export type Pattern = {
  name: string
  mode?: ApiMode // 付いていれば、開いたときサーバーの返事をこの形に差し替える。'real' は本物（パネルだけ。見本帳には出さない）
  heavy?: boolean // 重い・全画面で動く部品は、押したときだけ出す
  render: (close: () => void) => ReactNode
}
export type ScreenDef = { id: string; title: string; patterns: Pattern[]; openInPanel?: boolean }

const noop = () => {}
const pull = CHARACTERS.filter((c) => c.inPool).map((c) => c.id)
const pid = (i: number) => pull[i % Math.max(1, pull.length)] ?? 101
const never = <T,>() => new Promise<T>(() => {})
const WORLD_LOAD = async () => new Map()
const origin = { pos: S.HOME, from: 'here' as const }

function FilterDemo() {
  const [f, setF] = useState<MapFilter>(DEFAULT_FILTER)
  return <FilterSheet filter={f} onChange={setF} onReset={() => setF(DEFAULT_FILTER)} onClose={noop} />
}

const shopSheet = (o: Partial<Parameters<typeof ShopSheet>[0]> = {}) => (close: () => void) => (
  <ShopSheet shop={S.SHOP} distanceM={32} busy={false} error={null} onCheckin={noop} onClose={close} recordReady onWant={noop} {...o} />
)

const explore = (o: Partial<Parameters<typeof ExploreSheet>[0]>) => (close: () => void) => (
  <ExploreSheet status="ready" set={S.HINTS} revealed={new Set()} distances={new Map([['h1', 120], ['h2', 480]])} directions={new Map([['h1', '北東']])}
    regenVisible fast={false} notice={null} guide={[{ shop: S.SHOP, distanceM: 80 }]} onPickHint={noop} onPickShop={noop} onRegen={noop} onRetry={noop}
    placement="top" onClose={close} extra={<MissionTickets state={{ status: 'ready', week: S.MISSION_WEEK }} onRetry={noop} />} {...o} />
)

const maint = (close: () => void) => (
  <MaintenanceGate load={async () => ({ on: true, message: 'サーバーの入れ替えをしています。', endsAt: new Date(Date.now() + 3600e3).toISOString() })}>
    <button type="button" onClick={close}>地図へ</button>
  </MaintenanceGate>
)

export const SCREENS: ScreenDef[] = [
  { id: 'zukan', title: '図鑑', openInPanel: true, patterns: [
    { name: '本物のデータ', mode: 'real', heavy: true, render: (c) => <Zukan onLocate={c} onClose={c} origin={origin} /> },
    { name: '何もない', mode: 'empty', heavy: true, render: (c) => <Zukan onLocate={c} onClose={c} origin={origin} /> },
    { name: '読み込めない', mode: 'error', heavy: true, render: (c) => <Zukan onLocate={c} onClose={c} origin={origin} /> },
    { name: '読み込み中', mode: 'loading', heavy: true, render: (c) => <Zukan onLocate={c} onClose={c} origin={origin} /> },
    { name: '地図のお店つき', mode: 'empty', heavy: true, render: (c) => <Zukan onLocate={c} onClose={c} origin={origin} mapShops={S.SHOPS} cleared={S.CLEARED} wantIds={new Set([S.SHOP_NIGHT.id])} /> },
  ] },
  { id: 'record', title: '記録・実績', openInPanel: true, patterns: [
    { name: '本物のデータ', mode: 'real', heavy: true, render: (c) => <Record home={S.HOME} onClose={c} me={S.HOME} /> },
    { name: '何もない', mode: 'empty', heavy: true, render: (c) => <Record home={S.HOME} onClose={c} me={S.HOME} /> },
    { name: '読み込めない', mode: 'error', heavy: true, render: (c) => <Record home={S.HOME} onClose={c} me={S.HOME} /> },
    { name: '読み込み中', mode: 'loading', heavy: true, render: (c) => <Record home={S.HOME} onClose={c} me={S.HOME} /> },
    { name: '実績のタブ', mode: 'empty', heavy: true, render: (c) => <Record home={S.HOME} initialTab="badges" onClose={c} me={S.HOME} /> },
  ] },
  { id: 'world', title: 'ワールドマップ', openInPanel: true, patterns: [
    { name: '旗あり', heavy: true, render: (c) => <WorldMap towns={S.TOWNS} onClose={c} onOpen={c} loadBoxes={WORLD_LOAD} /> },
    { name: '旗あり（見本の町）', heavy: true, render: (c) => <WorldMap towns={S.WORLD_TOWNS} onClose={c} onOpen={c} loadBoxes={async () => S.WORLD_BOXES} /> },
    { name: '行った町なし', heavy: true, render: (c) => <WorldMap towns={[]} onClose={c} onOpen={c} loadBoxes={WORLD_LOAD} /> },
  ] },
  { id: 'mypage', title: 'マイページ', openInPanel: true, patterns: [
    { name: '本物のデータ', mode: 'real', heavy: true, render: (c) => <MyPage userId={S.USER_ID} nickname="とも" characterId={101} home={S.HOME} onNicknameChanged={noop} onOpenBadges={noop} onOpenCharacters={noop} onClose={c} /> },
    { name: '何もない', mode: 'empty', heavy: true, render: (c) => <MyPage userId={S.USER_ID} nickname={null} characterId={101} home={null} onNicknameChanged={noop} onOpenBadges={noop} onOpenCharacters={noop} onClose={c} /> },
    { name: '読み込めない', mode: 'error', heavy: true, render: (c) => <MyPage userId={S.USER_ID} nickname="とも" characterId={102} home={S.HOME} onNicknameChanged={noop} onOpenBadges={noop} onOpenCharacters={noop} onClose={c} /> },
  ] },
  { id: 'settings', title: '設定', openInPanel: true, patterns: [
    { name: 'ふつう', heavy: true, render: (c) => <Settings userId={S.USER_ID} email="dev@example.com" isGuest={false} onLinkGoogle={noop} onDeleted={noop} pinsHidden={false} onTogglePins={noop} onSignOut={noop} onGuide={noop} onClose={c} /> },
    { name: 'ゲスト', heavy: true, render: (c) => <Settings userId={S.USER_ID} email={null} isGuest onLinkGoogle={noop} onDeleted={noop} pinsHidden onTogglePins={noop} onSignOut={noop} onGuide={noop} onClose={c} /> },
  ] },
  { id: 'inbox', title: 'お知らせ・プレゼント', openInPanel: true, patterns: [
    { name: 'ふつう', render: (c) => <Inbox notices={S.NOTICES} presents={S.PRESENTS} read={new Set([1])} onSeenNotices={noop} onClaim={async (id) => ({ coins: S.PRESENTS.find((p) => p.id === id)?.coins ?? 0, status: 'ok' })} onClose={c} /> },
    { name: '何もない', render: (c) => <Inbox notices={[]} presents={[]} read={new Set()} onSeenNotices={noop} onClaim={async () => null} onClose={c} /> },
    { name: '期限切れのプレゼント', render: (c) => <Inbox notices={S.NOTICES} presents={[S.PRESENT_EXPIRED, ...S.PRESENTS]} read={new Set([1, 2])} onSeenNotices={noop} onClaim={async () => null} onClose={c} /> },
    { name: '受け取れない', render: (c) => <Inbox notices={S.NOTICES} presents={S.PRESENTS} read={new Set()} onSeenNotices={noop} onClaim={async () => null} onClose={c} /> },
  ] },
  { id: 'nearby', title: '近くのお店', openInPanel: true, patterns: [
    { name: 'ふつう', render: (c) => <NearbyList shops={S.SHOPS} me={S.HOME} cleared={S.CLEARED} checked={S.CHECKED} hiddenIds={new Set([S.SHOP_NIGHT.id])} onPick={noop} onClose={c} /> },
    { name: '何もない', render: (c) => <NearbyList shops={[]} me={S.HOME} cleared={new Set()} checked={new Set()} hiddenIds={new Set()} onPick={noop} onClose={c} /> },
    { name: '位置が取れていない', render: (c) => <NearbyList shops={S.SHOPS} me={null} cleared={S.CLEARED} checked={new Set()} hiddenIds={new Set()} onPick={noop} onClose={c} /> },
  ] },
  { id: 'filter', title: '地図の絞り込み', openInPanel: true, patterns: [{ name: 'ふつう', render: () => <FilterDemo /> }] },
  { id: 'gacha', title: 'ガチャ', openInPanel: true, patterns: [
    { name: 'ふつう', render: (c) => <GachaScreen coins={1200} owned={S.OWNED} pullsSinceFive={12} busy={false} error={null} onDraw={noop} onClose={c} /> },
    { name: 'コインが足りない', render: (c) => <GachaScreen coins={0} owned={S.OWNED} pullsSinceFive={0} busy={false} error={null} onDraw={noop} onClose={c} /> },
    { name: 'コイン読み込み中', render: (c) => <GachaScreen coins={null} owned={S.OWNED} pullsSinceFive={0} busy={false} error={null} onDraw={noop} onClose={c} /> },
    { name: '失敗', render: (c) => <GachaScreen coins={300} owned={S.OWNED} pullsSinceFive={3} busy={false} error="引けませんでした" onDraw={noop} onClose={c} /> },
    { name: '引いている途中', render: (c) => <GachaScreen coins={300} owned={S.OWNED} pullsSinceFive={3} busy error={null} onDraw={noop} onClose={c} /> },
  ] },
  { id: 'pull', title: 'ガチャを引く画面', patterns: [
    { name: '★3 1 回', render: (c) => <PullScreen draws={[S.draw(3, pid(0))]} onDone={c} /> },
    { name: '★4 1 回', render: (c) => <PullScreen draws={[S.draw(4, pid(1))]} onDone={c} /> },
    { name: '★5 1 回', render: (c) => <PullScreen draws={[S.draw(5, pid(2))]} onDone={c} /> },
    { name: '10 連（★5 入り・ダブり入り）', render: (c) => <PullScreen draws={Array.from({ length: 10 }, (_, i) => S.draw(i === 9 ? 5 : i % 3 === 0 ? 4 : 3, pid(i), i % 4 !== 3, i + 1))} onDone={c} /> },
  ] },
  { id: 'charlist', title: 'キャラ一覧', openInPanel: true, patterns: [
    { name: 'ふつう', heavy: true, render: (c) => <CharacterList owned={S.OWNED} currentId={101} onPick={async () => true} onClose={c} /> },
    { name: '選べない（失敗）', heavy: true, render: (c) => <CharacterList owned={new Map([...S.OWNED, [pid(0), 2]])} currentId={102} onPick={async () => false} onClose={c} /> },
  ] },
  { id: 'guide', title: 'ポコタンの案内', openInPanel: true, patterns: [{ name: 'ふつう', heavy: true, render: (c) => <Guide onClose={c} /> }] },
  { id: 'loginbonus', title: 'ログインボーナス', openInPanel: true, patterns: [
    { name: '1 日目', render: (c) => <LoginBonus claim={{ stampNo: 1, coins: 10, claimedNow: true }} onClose={c} /> },
    { name: '4 日目', render: (c) => <LoginBonus claim={{ stampNo: 4, coins: 30, claimedNow: true }} onClose={c} /> },
    { name: '7 日目（1 周）', render: (c) => <LoginBonus claim={{ stampNo: 7, coins: 100, claimedNow: true }} onClose={c} /> },
  ] },
  { id: 'maintenance', title: 'メンテナンス', openInPanel: true, patterns: [{ name: 'メンテ中', render: maint }] },
  { id: 'location', title: '位置情報オフ', openInPanel: true, patterns: [
    { name: '探している', render: () => <LocationOverlay status="searching" onRetry={noop} onReload={noop} /> },
    { name: '許可されていない', render: () => <LocationOverlay status="denied" onRetry={noop} onReload={noop} /> },
    { name: '見つからない', render: () => <LocationOverlay status="notFound" onRetry={noop} onReload={noop} /> },
    { name: '待っています', render: () => <LocationOverlay status="waiting" onRetry={noop} onReload={noop} /> },
  ] },
  { id: 'shop', title: 'お店のシート', patterns: [
    { name: 'まだ行っていない', render: shopSheet() },
    { name: '行った（感想なし）', render: shopSheet({ visits: S.VISITS, onReview: noop, onZukan: noop }) },
    { name: '行った（感想あり）', render: shopSheet({ visits: S.VISITS, onReview: noop, onZukan: noop, reviews: { summary: { avg: 4.3, count: 12 }, latest: [S.REVIEW, ...S.OTHER_REVIEWS] } }) },
    { name: '行った（自分の感想あり）', render: shopSheet({ visits: S.VISITS, onReview: noop, onZukan: noop, myReview: S.REVIEW }) },
    { name: '通信エラー（記録を確かめる）', render: shopSheet({ visits: S.VISITS, error: 'network', onVerify: noop }) },
    { name: '確かめた（まだ記録なし）', render: shopSheet({ error: null, onVerify: noop, verifyNote: 'none' }) },
    { name: '確かめた（記録されていた）', render: shopSheet({ visits: S.VISITS, doneToday: true, onVerify: noop, verifyNote: 'found' }) },
    { name: '行きたいに入っている', render: shopSheet({ onWant: noop, wanted: true }) },
    { name: '行きたい（入れられない）', render: shopSheet({ onWant: noop, wantNote: 'full' }) },
    { name: '気配（伏せた）', render: shopSheet({ hint: S.HINT_MASKED, masked: true }) },
    { name: '気配（明かした）', render: shopSheet({ hint: S.HINT_MASKED }) },
    { name: '営業中', render: shopSheet({ shop: S.SHOP_NIGHT }) },
    { name: '時間外', render: shopSheet({ shop: S.SHOP_CLOSED }) },
    { name: '詳細なし', render: shopSheet({ shop: S.SHOPS[3] }) },
    { name: '今日はもう済み', render: shopSheet({ visits: S.VISITS, doneToday: true }) },
    { name: '遠い（50m 超）', render: shopSheet({ distanceM: 320, error: 'too_far' }) },
    { name: '通信エラー', render: shopSheet({ error: 'network' }) },
    { name: 'チェックイン中', render: shopSheet({ busy: true }) },
    { name: '見るだけ', render: shopSheet({ viewOnly: true }) },
    { name: 'ビルから開いた', render: shopSheet({ backLabel: '経堂ビル', onBack: noop }) },
  ] },
  { id: 'building', title: 'ビルの一覧', patterns: [
    { name: 'ふつう', render: (c) => <BuildingSheet shops={S.SHOPS} checkedIds={S.CHECKED} wantIds={new Set([S.SHOP.id])} hintIds={new Set([S.SHOP_NIGHT.id])} maskedIds={new Set([S.SHOPS[4].id])} onPick={noop} onClose={c} /> },
    { name: '駅・施設の名前つき', render: (c) => <BuildingSheet shops={S.SHOPS} title="経堂駅" checkedIds={new Set()} onPick={noop} onClose={c} /> },
  ] },
  { id: 'explore', title: '気配のシート・ミッション', patterns: [
    { name: 'ふつう', render: explore({}) },
    { name: '読み込み中', render: explore({ status: 'loading', set: null }) },
    { name: '降りたら出る', render: explore({ status: 'fast', set: null }) },
    { name: '位置が取れない', render: explore({ status: 'unavailable', set: null }) },
    { name: '読み込めない', render: explore({ status: 'error', set: null }) },
    { name: '全部達成', render: explore({ set: { ...S.HINTS, hints: S.HINTS.hints.map((h) => ({ ...h, completed: true })) } }) },
  ] },
  { id: 'mission', title: 'ミッションのチケット', patterns: [
    { name: 'ふつう', render: () => <MissionTickets state={{ status: 'ready', week: S.MISSION_WEEK }} onRetry={noop} /> },
    { name: '読み込み中', render: () => <MissionTickets state={{ status: 'loading' }} onRetry={noop} /> },
    { name: '読み込めない', render: () => <MissionTickets state={{ status: 'error' }} onRetry={noop} /> },
  ] },
  { id: 'hint', title: '気配のピンのシート', patterns: [
    { name: 'ふつう', render: (c) => <HintSheet hint={S.HINTS.hints[1]} distanceM={420} direction="北東" onClose={c} /> },
    { name: '店名を伏せた', render: (c) => <HintSheet hint={S.HINT_MASKED} distanceM={25} direction={null} onClose={c} /> },
  ] },
  { id: 'towns', title: '町の一覧', patterns: [
    { name: 'ふつう', render: () => <TownList state={{ status: 'ready', towns: S.TOWNS, more: false }} /> },
    { name: 'まだある', render: () => <TownList state={{ status: 'ready', towns: S.TOWNS, more: true }} /> },
    { name: '何もない', render: () => <TownList state={{ status: 'ready', towns: [], more: false }} /> },
    { name: '読み込み中', render: () => <TownList state={{ status: 'loading' }} /> },
    { name: '読み込めない', render: () => <TownList state={{ status: 'error' }} /> },
  ] },
  { id: 'want', title: '行きたいリスト', patterns: [
    { name: 'ふつう', render: () => <WantList items={S.WANTS} me={S.HOME} onRemove={noop} onRestore={noop} /> },
    { name: '何もない', render: () => <WantList items={[]} me={S.HOME} onRemove={noop} onRestore={noop} /> },
    { name: '読み込み中', render: () => <WantList items={[]} me={S.HOME} loading onRemove={noop} onRestore={noop} /> },
    { name: '読み込めない', render: () => <WantList items={[]} me={S.HOME} failed onRemove={noop} onRestore={noop} /> },
  ] },
  { id: 'review-edit', title: '感想を書く', patterns: [
    { name: '新しく書く', render: (c) => <ReviewEditor shopName={S.SHOP.name} shopId={S.SHOP.id} checkinId="c1" visitDay="2026-12-03" existing={null} existingPhotoUrl={null} onSaved={c} onDeleted={c} onClose={c} save={async () => { throw new Error('dev') }} remove={async () => {}} /> },
    { name: '書き直す', render: (c) => <ReviewEditor shopName={S.SHOP.name} shopId={S.SHOP.id} checkinId="c1" visitDay="2026-12-03" existing={S.REVIEW} existingPhotoUrl={null} onSaved={c} onDeleted={c} onClose={c} save={async () => { throw new Error('dev') }} remove={async () => {}} /> },
    { name: 'ゲスト（書けない）', render: (c) => <ReviewEditor shopName={S.SHOP.name} shopId={S.SHOP.id} checkinId="c1" visitDay="2026-12-03" existing={null} existingPhotoUrl={null} onSaved={c} onDeleted={c} onClose={c} guest onNeedLink={noop} /> },
  ] },
  { id: 'review-mine', title: 'わたしの感想', patterns: [
    { name: 'ふつう', render: () => <MyReviews shopId={S.SHOP.id} shopName={S.SHOP.name} load={async () => ({ visits: [{ checkinId: 'c1', checkedInAt: '2026-11-20T10:00:00Z' }], mine: [S.REVIEW] })} photos={async () => new Map()} /> },
    { name: '何もない', render: () => <MyReviews shopId={S.SHOP.id} shopName={S.SHOP.name} load={async () => ({ visits: [], mine: [] })} photos={async () => new Map()} /> },
    { name: '読み込めない', render: () => <MyReviews shopId={S.SHOP.id} shopName={S.SHOP.name} load={async () => { throw new Error('dev') }} photos={async () => new Map()} /> },
    { name: '読み込み中', render: () => <MyReviews shopId={S.SHOP.id} shopName={S.SHOP.name} load={() => never()} photos={async () => new Map()} /> },
  ] },
  { id: 'review-all', title: 'みんなの感想', patterns: [
    { name: 'ふつう', render: () => <ReviewList shopId={S.SHOP.id} load={async () => ({ items: S.OTHER_REVIEWS, hasMore: true })} summary={async () => ({ avg: 4.2, count: 12 })} photos={async () => new Map()} /> },
    { name: '何もない', render: () => <ReviewList shopId={S.SHOP.id} load={async () => ({ items: [], hasMore: false })} summary={async () => ({ avg: 0, count: 0 })} photos={async () => new Map()} /> },
    { name: '読み込めない', render: () => <ReviewList shopId={S.SHOP.id} load={async () => { throw new Error('dev') }} summary={async () => null} photos={async () => new Map()} /> },
    { name: '読み込み中', render: () => <ReviewList shopId={S.SHOP.id} load={() => never()} summary={() => never()} photos={async () => new Map()} /> },
  ] },
  { id: 'setup', title: '初回設定（① ニックネームだけ）', patterns: [
    { name: '① ニックネーム（「次へ」は本物の画面遷移）', mode: 'empty', heavy: true, render: () => <NamePage /> },
  ] },
]

// 演出（見せるだけ。パネルの「演出を出す」）
export type Effect = { id: string; label: string; render: (done: () => void) => ReactNode }
export const EFFECTS: Effect[] = [
  { id: 'checkin', label: 'チェックイン', render: (d) => <CheckinEffect coins={30} exp={10} onDone={d} /> },
  { id: 'checkin-hint', label: 'チェックイン（気配の店）', render: (d) => <CheckinEffect coins={40} exp={20} reveal="麺屋もぐも" onDone={d} /> },
  { id: 'levelup', label: 'Lv アップ', render: (d) => <CheckinEffect coins={30} exp={10} levelUp={7} onDone={d} /> },
  { id: 'town-clear', label: '町のクリア', render: (d) => <TownBanner news={S.TOWN_NEWS_CLEAR} onDone={d} /> },
  { id: 'town-complete', label: '町のコンプリート', render: (d) => <TownBanner news={S.TOWN_NEWS_COMPLETE} onDone={d} /> },
  { id: 'mission', label: 'ミッション達成', render: (d) => <MissionBanner mission={S.MISSIONS[0]} onDone={d} /> },
  { id: 'pull3', label: 'ガチャ ★3', render: (d) => <PullScreen draws={[S.draw(3, pid(0))]} onDone={d} /> },
  { id: 'pull4', label: 'ガチャ ★4', render: (d) => <PullScreen draws={[S.draw(4, pid(1))]} onDone={d} /> },
  { id: 'pull5', label: 'ガチャ ★5', render: (d) => <PullScreen draws={[S.draw(5, pid(2))]} onDone={d} /> },
]

// 単独では出せない画面（見本帳の末尾に名前と理由を書く）
export const EXCLUDED: { name: string; reason: string }[] = [
  { name: 'ログイン画面', reason: 'ログイン済みだと開けない。ログアウトして /login を見る' },
  { name: '利用規約・プライバシーポリシー', reason: '/terms・/privacy でそのまま開ける' },
  { name: '地図の画面そのもの・チェックインの紙ふぶき', reason: '地図の位置と描画に結びついている。パネルの演出ボタンで出す' },
  { name: 'ワールドマップの旗の見た目（町の四角）', reason: '町の形のデータ（非公開バケット）が要るため、旗は出ない' },
  { name: '初回設定の ② 最初のキャラ・③ 自宅', reason: '② は本物のログイン状態を見て /login へ移ってしまい、③ は初回設定の枠（SetupStatusProvider）の中でしか動かない。実際にログインして /setup を通す' },
  { name: 'お問い合わせ・退会の画面', reason: '設定の中から開く。送信・削除が本物になるため見本帳では実行しない' },
  { name: 'ゲストの「Google をつなぐ」窓', reason: '地図の画面の状態（節目）で決まる。ゲストでログインして出す' },
  { name: '図鑑・記録の「データありのふつう」', reason: '本物のデータはパネルで（本物のサーバー）。見本帳は何もない・エラー・読み込み中・一部だけ見本' },
]
