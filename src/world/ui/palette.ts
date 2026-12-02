// ワールドマップの色。地方ごとのパステルは見本（art/reference/record-v2/worldmap-1201.png）から測った値。
import type { Region } from '../domain/prefectures.ts'

export const REGION_COLOR: Record<Region, string> = {
  hokkaido: '#c3eaa7',
  tohoku: '#aad0fd',
  kanto: '#fec0c4',
  chubu: '#fdc99a',
  kinki: '#fde582',
  chugoku: '#c3eaa6',
  shikoku: '#c6c3e1',
  kyushu: '#e2c5f4',
  okinawa: '#d6dcfd',
}

// 色を白っぽいクリームへ寄せる（まだ行っていない県。色は見えるが、行った県より淡い）
export function paleOf(hex: string, t = 0.4): string {
  const n = (i: number) => parseInt(hex.slice(1 + i * 2, 3 + i * 2), 16)
  const to = [0xf7, 0xf3, 0xe8]
  const c = [n(0), n(1), n(2)].map((v, i) => Math.round(v + (to[i] - v) * t))
  return '#' + c.map((v) => v.toString(16).padStart(2, '0')).join('')
}

// 縁の濃い色（バッジのふち・差し色）。地方色を暗くする
export function deepOf(hex: string, t = 0.28): string {
  const n = (i: number) => parseInt(hex.slice(1 + i * 2, 3 + i * 2), 16)
  const c = [n(0), n(1), n(2)].map((v) => Math.round(v * (1 - t)))
  return '#' + c.map((v) => v.toString(16).padStart(2, '0')).join('')
}
