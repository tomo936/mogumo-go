import { expect, test } from 'vitest'
import { clampStars, visitText, wrapLines } from './shareCard.ts'

const m = (s: string) => s.length * 10 // 1 字 10px

test('星の数は 0〜5 に収める', () => {
  expect(clampStars(3)).toBe(3)
  expect(clampStars(0)).toBe(0)
  expect(clampStars(9)).toBe(5)
})

test('幅で折り、行が多いときは最後を「…」で終える', () => {
  expect(wrapLines('あいうえおかきくけこ', 50, 3, m)).toEqual(['あいうえお', 'かきくけこ'])
  expect(wrapLines('あいうえおかきくけこさしすせそたち', 50, 2, m)).toEqual(['あいうえお', 'かきくけ…'])
})

test('来店の回数の言い方', () => {
  expect(visitText(1)).toBe('はじめての来店')
  expect(visitText(4)).toBe('4回目の来店')
})
