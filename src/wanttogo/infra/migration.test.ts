// SQL（0021_want_to_go.sql）の約束を文字で確かめる。本物の DB での確認は scripts/e2e/want-to-go-rls.mjs と、本番に流したあとの手順
/// <reference types="node" />
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { WANT_LIMIT, isWantShopId } from '../domain/wantToGo.ts'

const sql = readFileSync('supabase/migrations/0021_want_to_go.sql', 'utf8')
const code = sql.replace(/--.*$/gm, '') // コメントを除く

describe('0021_want_to_go.sql', () => {
  it('主キーは (user_id, shop_id)、created_at がある', () => {
    expect(code).toMatch(/primary key \(user_id, shop_id\)/)
    expect(code).toMatch(/created_at\s+timestamptz\s+not null default now\(\)/)
  })
  it('RLS は有効で、自分の行だけの select / insert / delete。update の許可は無い', () => {
    expect(code).toMatch(/alter table public\.want_to_go enable row level security/)
    expect(code).toMatch(/grant select, insert, delete on table public\.want_to_go to authenticated/)
    const policies = [...code.matchAll(/create policy (\w+) on public\.want_to_go\s+for (\w+)/g)].map((m) => m[2]).sort()
    expect(policies).toEqual(['delete', 'insert', 'select'])
    expect(code.match(/\(select auth\.uid\(\)\) = user_id/g)).toHaveLength(3)
    expect(code).not.toMatch(/for update/)
    expect(code).toMatch(/revoke all on table public\.want_to_go from public, anon, authenticated/)
  })
  it('上限は 500（アプリの WANT_LIMIT と同じ）で、trigger で数える', () => {
    expect(WANT_LIMIT).toBe(500)
    expect(code).toMatch(/>= 500 then/)
    expect(code).toMatch(/before insert on public\.want_to_go/)
    expect(code).toMatch(/want_to_go_full/)
  })
  it('ゲスト制限（restrictive）は付けない。私的な印なので感想と違い、ゲストも使える', () => {
    expect(code).not.toMatch(/restrictive/)
    expect(code).not.toMatch(/is_guest/)
  })
  it('shop_id の形の check がアプリの isWantShopId と同じ', () => {
    const m = code.match(/check \(shop_id ~ '([^']+)'\)/)
    expect(m).not.toBeNull()
    const re = new RegExp(m![1])
    for (const id of ['hp:J001', 'osm:1', 'osmx:n1', 'x:1', 'hp:', 'hp:a b']) expect(re.test(id)).toBe(isWantShopId(id))
  })
  it('退会で消える（profiles への cascade）', () => {
    expect(code).toMatch(/references public\.profiles \(user_id\) on delete cascade/)
  })
})
