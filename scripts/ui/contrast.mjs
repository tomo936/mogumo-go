// コントラスト計算の台本（UIUX 第 1 段）。文字色×地の組み合わせを計算し、docs/uiux/contrast-report.md に Markdown の表を書く。
// 使い方: npm run check:contrast（4.5:1 未満・3:1 未満を一覧にするだけ。落とさない）
// 読むもの: src/ui/kit/tokens.css（--kit-* の色）と src/ui/kit/kit.css（部品の color と background の組み合わせ）
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const read = (p) => fs.readFileSync(path.join(ROOT, p), 'utf8')
const stripComments = (s) => s.replace(/\/\*[\s\S]*?\*\//g, '')

const tokens = {}
for (const m of stripComments(read('src/ui/kit/tokens.css')).matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)) tokens[m[1]] = m[2].trim()

const HEX = /#([0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3})\b/gi
function toRgb(hex) {
  let h = hex.replace('#', '')
  if (h.length === 3) h = [...h].map((c) => c + c).join('')
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16))
}
const lum = ([r, g, b]) => {
  const f = (c) => ((c /= 255) <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
}
export function ratio(a, b) {
  const x = lum(toRgb(a)), y = lum(toRgb(b))
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)
}
// var(--kit-xxx) を値にする（tokens にあるものだけ。無ければ null）
function resolve(v, depth = 0) {
  v = v.trim()
  const m = v.match(/^var\((--[\w-]+)(?:\s*,\s*([^)]+))?\)$/)
  if (m && depth < 5) return tokens[m[1]] ? resolve(tokens[m[1]], depth + 1) : m[2] ? resolve(m[2], depth + 1) : null
  return v
}
const solidHexes = (v) => {
  const r = resolve(v)
  if (!r) return []
  // var() が途中に入るグラデーションも、色の並びごとに解く
  const inner = r.replace(/var\((--[\w-]+)[^)]*\)/g, (_, n) => tokens[n] ?? '')
  return [...inner.matchAll(HEX)].filter((m) => m[1].length !== 8).map((m) => m[0].toLowerCase())
}

const rows = [] // { kind, text, bg, ratio, where }

// 1. 文字トークン × 地トークン（表の本体）
const TEXTS = ['--kit-ink', '--kit-ink-soft', '--kit-ink-lav', '--kit-accent', '--kit-accent-text', '--kit-danger', '--kit-bronze-ink', '--kit-silver-ink', '--kit-gold-ink', '--kit-icon-line']
const BGS = ['--kit-paper', '--kit-tint', '--kit-tint-lav', '--kit-cream-hi', '--kit-cream-lo', '--kit-groove', '--kit-bronze-tint', '--kit-silver-tint', '--kit-gold-tint']
for (const t of TEXTS) for (const b of BGS) if (tokens[t] && tokens[b]) rows.push({ kind: 'token', text: `${t} ${tokens[t]}`, bg: `${b} ${tokens[b]}`, ratio: ratio(tokens[t], tokens[b]), where: 'トークン表' })
// 押せる物の白文字（橙の面）
for (const b of ['--kit-orange-hi', '--kit-orange-lo']) rows.push({ kind: 'token', text: `--kit-orange-text ${tokens['--kit-orange-text']}`, bg: `${b} ${tokens[b]}`, ratio: ratio(tokens['--kit-orange-text'], tokens[b]), where: 'ボタン（橙）' })
rows.push({ kind: 'token', text: '#ffffff', bg: `--kit-new ${tokens['--kit-new']}`, ratio: ratio('#ffffff', tokens['--kit-new']), where: 'NEW の旗' })
rows.push({ kind: 'token', text: '#ffffff', bg: `--kit-alert ${tokens['--kit-alert']}`, ratio: ratio('#ffffff', tokens['--kit-alert']), where: '赤い点の数字' })

// 2. kit.css の規則ごとの color × background
const css = stripComments(read('src/ui/kit/kit.css'))
for (const m of css.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
  const sel = m[1].trim().replace(/\s+/g, ' ')
  const body = m[2]
  const col = body.match(/(?:^|[;\s])color\s*:\s*([^;]+)/)
  if (!col) continue
  const text = solidHexes(col[1])[0]
  if (!text) continue
  const bgDecl = body.match(/background(?:-color)?\s*:\s*([^;]+)/)
  const bgs = bgDecl ? solidHexes(bgDecl[1]) : []
  const list = bgs.length ? bgs : [tokens['--kit-paper']]
  const worst = list.map((b) => ({ b, r: ratio(text, b) })).sort((a, b) => a.r - b.r)[0]
  rows.push({ kind: 'rule', text, bg: worst.b + (bgs.length ? '' : '（規則に地が無いので紙と仮定）'), ratio: worst.r, where: sel.length > 60 ? sel.slice(0, 57) + '…' : sel })
}

const fail45 = rows.filter((r) => r.ratio < 4.5)
const fail3 = rows.filter((r) => r.ratio < 3)
const fmt = (n) => n.toFixed(2)
const table = (list) => ['| 文字 | 地 | 比 | 場所 |', '| --- | --- | --- | --- |', ...list.sort((a, b) => a.ratio - b.ratio).map((r) => `| ${r.text} | ${r.bg} | ${fmt(r.ratio)} | ${r.where.replace(/\|/g, '\\|')} |`)].join('\n')

const out = `# コントラスト報告（自動生成）

\`npm run check:contrast\` が \`scripts/ui/contrast.mjs\` で書く。読むのは \`src/ui/kit/tokens.css\`（--kit-* の色）と \`src/ui/kit/kit.css\`（部品の color と background）。画面側の CSS（旧い直書き）は含まない。
基準: 通常の文字 4.5:1（WCAG AA）、大きい文字・アイコン・枠線 3:1。

- 計算した組み合わせ: ${rows.length} 件（トークン表 ${rows.filter((r) => r.kind === 'token').length}・kit.css の規則 ${rows.filter((r) => r.kind === 'rule').length}）
- **4.5:1 未満: ${fail45.length} 件**／**3:1 未満: ${fail3.length} 件**
- うち kit.css の実際の組み合わせ（規則）: 4.5:1 未満 ${fail45.filter((r) => r.kind === 'rule').length} 件／3:1 未満 ${fail3.filter((r) => r.kind === 'rule').length} 件（トークン表は「この文字をこの地に置いたら」の総当たりなので、実際に使っていない組み合わせも入る）
- 文字用の濃い橙 \`--kit-accent-text\`（第 1 段で tokens に足しただけ。まだどこにも使っていない。使うのは第 2 段）

## 3:1 未満

${fail3.length ? table(fail3) : '（なし）'}

## 3:1 以上 4.5:1 未満

${table(fail45.filter((r) => r.ratio >= 3))}

## 全部（比の低い順）

${table([...rows])}
`
const reportPath = path.join(ROOT, 'docs/uiux/contrast-report.md')
// 下に手で書き足した節（Stylelint の警告件数など）を残す
const MARK = '<!-- 以下は手書き（台本は上だけを書き換える） -->'
let tail = ''
if (fs.existsSync(reportPath)) {
  const old = fs.readFileSync(reportPath, 'utf8')
  const i = old.indexOf(MARK)
  if (i >= 0) tail = '\n' + old.slice(i)
}
fs.writeFileSync(reportPath, out + (tail || `\n${MARK}\n`))
console.log(`組み合わせ ${rows.length} 件。4.5:1 未満 ${fail45.length} 件（規則 ${fail45.filter((r) => r.kind === 'rule').length}）、3:1 未満 ${fail3.length} 件（規則 ${fail3.filter((r) => r.kind === 'rule').length}） → docs/uiux/contrast-report.md`)
