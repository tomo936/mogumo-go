// 追加のお店（洋菓子・甘味。OSM の shop=pastry）を日本全体で集めて、表 extra_shops（SQL 0020）に入れる。月 1 回、手で流す。
//   node scripts/extra-shops/build.ts --dry-run                 Overpass に 1 回だけ聞いて、件数を出す（何も書かない）
//   node scripts/extra-shops/build.ts                           聞いて、.extra-shops-out/ に JSON と SQL を書く（表には触れない）
//   node scripts/extra-shops/build.ts --from <extra-shops.json> 聞かずに、前に作った JSON を使う（--apply のやり直し用）
//   node scripts/extra-shops/build.ts --apply                   聞いて（または --from）、表を入れ替える。
//        環境変数 SUPABASE_URL と SUPABASE_SERVICE_ROLE_KEY が要る。鍵はここでは出力しない・保存しない
//        （ソースにも .env にも書かない。流すときにその場で渡す）。--apply と --dry-run を一緒に付けると、送らずに計画だけ出す。
// 手順の説明: docs/superpowers/plans/2026-12-03-extra-shops-monthly.md
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { MIN_ROWS_TO_APPLY, OVERPASS_URL, USER_AGENT, buildQuery, rowsFromOverpass, toSql } from './lib.ts'
import type { ExtraRow } from './lib.ts'

const OUT = '.extra-shops-out' // コミットしない（.gitignore）
const BATCH = 500

function arg(name: string): string | undefined {
  const i = process.argv.indexOf(`--${name}`)
  return i >= 0 ? process.argv[i + 1] : undefined
}
const flag = (name: string) => process.argv.includes(`--${name}`)

async function fetchRows(): Promise<ExtraRow[]> {
  // Overpass は共用。1 回だけ・決まった名前で。失敗しても自動でやり直さない（混んでいたら時間をおいて手で流し直す）
  const res = await fetch(OVERPASS_URL, {
    method: 'POST',
    headers: { 'User-Agent': USER_AGENT, 'Content-Type': 'application/x-www-form-urlencoded' },
    body: `data=${encodeURIComponent(buildQuery())}`,
    signal: AbortSignal.timeout(330_000),
  })
  if (!res.ok) throw new Error(`Overpass: ${res.status}（混んでいるときは 10 分以上あけてもう一度）`)
  return rowsFromOverpass(await res.json())
}

async function apply(rows: ExtraRow[], runIso: string): Promise<void> {
  const url = process.env.SUPABASE_URL
  const key = process.env.SUPABASE_SERVICE_ROLE_KEY
  if (!url || !key) throw new Error('SUPABASE_URL と SUPABASE_SERVICE_ROLE_KEY を環境変数で渡してください（鍵は表示も保存もしません）')
  const headers = { apikey: key, Authorization: `Bearer ${key}`, 'Content-Type': 'application/json' }
  for (let i = 0; i < rows.length; i += BATCH) {
    const body = rows.slice(i, i + BATCH).map((r) => ({ ...r, updated_at: runIso }))
    const res = await fetch(`${url}/rest/v1/extra_shops?on_conflict=shop_id`, {
      method: 'POST',
      headers: { ...headers, Prefer: 'resolution=merge-duplicates,return=minimal' },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(60_000),
    })
    if (!res.ok) throw new Error(`入れ替えに失敗（${i} 件目あたり）: HTTP ${res.status}`) // 返事の本文は出さない
  }
  // 今回の入れ替えで触れなかった行（OSM から消えた店）を消す
  const del = await fetch(`${url}/rest/v1/extra_shops?updated_at=lt.${encodeURIComponent(runIso)}`, { method: 'DELETE', headers: { ...headers, Prefer: 'return=minimal' }, signal: AbortSignal.timeout(60_000) })
  if (!del.ok) throw new Error(`古い行の削除に失敗: HTTP ${del.status}`)
}

async function main(): Promise<void> {
  const from = arg('from')
  const dry = flag('dry-run')
  const rows: ExtraRow[] = from ? (JSON.parse(readFileSync(from, 'utf8')) as ExtraRow[]) : await fetchRows()
  const byTag = new Map<string, number>()
  for (const r of rows) byTag.set(r.osm_tag, (byTag.get(r.osm_tag) ?? 0) + 1)
  console.log(`件数: ${rows.length}（${[...byTag].map(([t, n]) => `${t} ${n}`).join('、')}）`)
  console.log(`例: ${rows.slice(0, 3).map((r) => `${r.shop_id} ${r.name}`).join(' / ')}`)
  if (flag('apply') && rows.length < MIN_ROWS_TO_APPLY) throw new Error(`件数が ${MIN_ROWS_TO_APPLY} 件に満たないので入れ替えません（問い合わせの失敗かもしれません）`)
  const runIso = new Date().toISOString()
  if (!dry && !from) {
    mkdirSync(OUT, { recursive: true })
    writeFileSync(join(OUT, 'extra-shops.json'), JSON.stringify(rows))
    writeFileSync(join(OUT, 'extra-shops.sql'), toSql(rows, runIso))
    console.log(`書いた: ${OUT}/extra-shops.json と extra-shops.sql`)
  }
  if (flag('apply')) {
    if (dry) console.log(`[dry-run] ${rows.length} 件を表 extra_shops に入れ替える予定（送っていません）`)
    else {
      await apply(rows, runIso)
      console.log(`入れ替えました: ${rows.length} 件`)
    }
  }
}

main().catch((e: unknown) => {
  console.error(e instanceof Error ? e.message : 'エラー')
  process.exit(1)
})
