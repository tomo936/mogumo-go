import { expect, test } from 'vitest'
import { checkBadgeImage } from './checkBadge.ts'

test('canvas が使えない環境では null（jsdom）', () => {
  expect(checkBadgeImage({ width: 128, height: 128 } as never)).toBeNull()
})

test('大きさが 0 の絵は null', () => {
  expect(checkBadgeImage({ width: 0, height: 0 } as never)).toBeNull()
})

test('行きたいの旗の絵も、canvas が使えない環境・大きさ 0 では null', async () => {
  const { wantBadgeImage } = await import('./checkBadge.ts')
  expect(wantBadgeImage({ width: 128, height: 128 } as never)).toBeNull()
  expect(wantBadgeImage({ width: 0, height: 0 } as never)).toBeNull()
})
