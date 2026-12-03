import type { LatLng } from '../../map/domain/geo.ts'

// 決まった場所（遊び場のパネルの「場所」）。自宅は設定してあれば足す
export type Place = { id: string; label: string; pos: LatLng }

export const PLACES: readonly Place[] = [
  { id: 'kyodo', label: '経堂駅', pos: { lat: 35.6485, lng: 139.6366 } },
  { id: 'shinjuku', label: '新宿駅', pos: { lat: 35.6896, lng: 139.7006 } },
  { id: 'shibuya', label: '渋谷駅', pos: { lat: 35.658, lng: 139.7016 } },
  { id: 'sapporo', label: '札幌駅', pos: { lat: 43.0687, lng: 141.3508 } },
  { id: 'osaka', label: '大阪駅', pos: { lat: 34.7025, lng: 135.4959 } },
]

export const placesWithHome = (home: LatLng | null): Place[] => (home ? [{ id: 'home', label: '自宅', pos: home }, ...PLACES] : [...PLACES])

export type Dir = 'n' | 's' | 'e' | 'w'
// 十字の向き（緯度, 経度）。北が上
export const DIR_VECTOR: Record<Dir, [number, number]> = { n: [1, 0], s: [-1, 0], e: [0, 1], w: [0, -1] }

// 組み立ての切り替え（VITE_DEVTOOLS）が '1' のときだけ遊び場を出してよい
export const devtoolsEnabled = (flag: string | undefined): boolean => flag === '1'

// 地図の画面（'/'）にだけパネルのボタンを出す
export const showsPanel = (pathname: string): boolean => pathname === '/'
