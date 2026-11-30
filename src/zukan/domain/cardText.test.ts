import { describe, expect, test } from 'vitest'
import { distanceText, hintShort, newlyFilled, visitLabel } from './cardText.ts'
import { frameTier } from '../../checkin/domain/visits.ts'

describe('visitLabel', () => {
  test('1 回は「訪問済み (1回)」、2 回からは「N回訪問」', () => {
    expect(visitLabel(1)).toBe('訪問済み (1回)')
    expect(visitLabel(2)).toBe('2回訪問')
    expect(visitLabel(12)).toBe('12回訪問')
  })
  test('カードの色の段は 1〜2 / 3〜9 / 10〜（frameTier）', () => {
    expect([1, 2, 3, 9, 10, 30].map(frameTier)).toEqual(['normal', 'normal', 'silver', 'silver', 'gold', 'gold'])
  })
})

describe('hintShort / distanceText', () => {
  test('方角と距離を短く', () => {
    expect(hintShort({ lat: 35.65, lng: 139.63 }, { lat: 35.65 + 350 / 111_320, lng: 139.63 })).toBe('北 350m')
  })
  test('近すぎると「すぐ近く」', () => {
    expect(hintShort({ lat: 35.65, lng: 139.63 }, { lat: 35.65, lng: 139.63 })).toBe('すぐ近く')
  })
  test('1km からは km', () => {
    expect(distanceText(1234)).toBe('1.2km')
    expect(distanceText(996)).toBe('1000m')
  })
})

describe('newlyFilled', () => {
  test('前に見ていない行ったお店だけ NEW', () => {
    expect([...newlyFilled(['a', 'b', 'c'], ['a'])]).toEqual(['b', 'c'])
  })
  test('前の記録が無ければ NEW は出さない', () => {
    expect(newlyFilled(['a'], null).size).toBe(0)
  })
})
