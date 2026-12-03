// 組み立て結果（dist）に遊び場が入っているかを確かめる。使い方: node scripts/devtools/check-dist.mjs <in|out>
//   out = 入っていないこと（VITE_DEVTOOLS なしの組み立て）／ in = 入っていること（VITE_DEVTOOLS=1）
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'

const MARK = 'mogumo-devtools-mark-7f3a' // src/devtools/mark.ts の DEVTOOLS_MARK
const want = process.argv[2]
if (want !== 'in' && want !== 'out') {
  console.error('使い方: node scripts/devtools/check-dist.mjs <in|out>')
  process.exit(2)
}
const walk = (d) => readdirSync(d).flatMap((n) => (statSync(join(d, n)).isDirectory() ? walk(join(d, n)) : [join(d, n)]))
const hits = walk('dist').filter((f) => /\.(js|css|html)$/.test(f) && readFileSync(f, 'utf8').includes(MARK) || /\.(js|html)$/.test(f) && readFileSync(f, 'utf8').includes('/dev/gallery'))
if (want === 'out' && hits.length) {
  console.error('遊び場が dist に入っています:', hits)
  process.exit(1)
}
if (want === 'in' && !hits.length) {
  console.error('遊び場が dist に入っていません')
  process.exit(1)
}
console.log(`dist の確認 OK（${want === 'out' ? '遊び場なし' : '遊び場あり'}）`)
