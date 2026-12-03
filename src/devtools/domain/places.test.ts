import { expect, test } from 'vitest'
import { DIR_VECTOR, PLACES, devtoolsEnabled, placesWithHome, showsPanel } from './places.ts'

test('VITE_DEVTOOLS が 1 のときだけ出してよい', () => {
  expect(devtoolsEnabled('1')).toBe(true)
  expect(devtoolsEnabled(undefined)).toBe(false)
  expect(devtoolsEnabled('0')).toBe(false)
  expect(devtoolsEnabled('')).toBe(false)
})

test('自宅があれば先頭に足す', () => {
  expect(placesWithHome(null)).toHaveLength(PLACES.length)
  expect(placesWithHome({ lat: 35, lng: 139 })[0].id).toBe('home')
})

test('場所は日本の中・十字は北が緯度の増える向き', () => {
  for (const p of PLACES) expect(p.pos.lat > 24 && p.pos.lat < 46 && p.pos.lng > 122 && p.pos.lng < 146).toBe(true)
  expect(DIR_VECTOR.n[0]).toBe(1)
  expect(DIR_VECTOR.e[1]).toBe(1)
})

test('パネルは地図の画面だけ', () => {
  expect(showsPanel('/')).toBe(true)
  expect(showsPanel('/dev/gallery')).toBe(false)
})
