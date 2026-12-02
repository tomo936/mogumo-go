// 図鑑の絞り込み・回数の札・集めた数の札は CSS だけで描く（2026-12-02 オーナー「切り取ったような絵がまだ見える」）。
// 原因: 元の規則の border-image（tab / tab-on / pill / pill-locked / panel-count の絵）を後ろの `border-image: none` で
// 消していたが、本番ビルドの縮める処理が `border-image: none` を `border-image:;`（無効な宣言）に変え、ブラウザが捨てて絵が残った。
/// <reference types="node" />
import { readFileSync } from 'node:fs'
import { expect, test } from 'vitest'

// テストでは CSS の import が空になるので、ファイルを直接読む
const css = readFileSync('src/zukan/ui/zukan.css', 'utf8')

test.each(['tab.webp', 'tab-on.webp', 'pill.webp', 'pill-locked.webp', 'panel-count.webp'])('zukan.css は %s を使わない', (name) => {
  expect(css).not.toMatch(new RegExp(`[/'"]${name.replace('.', '\\.')}`))
})

test('zukan.css に border-image: none を書かない（本番ビルドで無効な宣言になり、消したつもりの絵が残る）', () => {
  expect(css).not.toMatch(/border-image\s*:\s*none/)
})
