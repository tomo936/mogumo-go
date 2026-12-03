// 行きたいリストの読み書き（Supabase の want_to_go）。本人の行だけ RLS が通す。
// 上限（500）は SQL の trigger が断る（want_to_go_full）。
import { WANT_LIMIT, fromRow } from '../domain/wantToGo.ts'
import type { WantItem } from '../domain/wantToGo.ts'

type Res = { data: unknown; error: unknown }
type Query = PromiseLike<Res> & {
  select(c: string): Query
  insert(row: Record<string, unknown>): Query
  delete(): Query
  in(c: string, v: readonly unknown[]): Query
  order(c: string, o?: { ascending: boolean }): Query
  limit(n: number): Query
}
export type WantClient = { from(table: string): Query }

export class WantFullError extends Error {
  constructor() {
    super('want_to_go_full')
  }
}

const COLS = 'shop_id, name, kind, lat, lng, created_at'

// supabase は読み込み時に環境変数を要求するので、使う時に読む
const getClient = async (c?: WantClient): Promise<WantClient> => c ?? ((await import('../../lib/supabase.ts')).supabase as unknown as WantClient)

// 新しい順に全部（最大 500 行。起動時に 1 回読んで手元に持つ）
export async function loadWants(client?: WantClient): Promise<WantItem[]> {
  const c = await getClient(client)
  const r = await c.from('want_to_go').select(COLS).order('created_at', { ascending: false }).limit(WANT_LIMIT)
  if (r.error || !Array.isArray(r.data)) throw new Error('want_load')
  return r.data.map(fromRow).filter((x): x is WantItem => x !== null)
}

export async function addWant(item: WantItem, client?: WantClient): Promise<void> {
  const c = await getClient(client)
  const { error } = (await c.from('want_to_go').insert({ shop_id: item.shopId, name: item.name, kind: item.kind, lat: item.lat, lng: item.lng })) as { error: { code?: string; message?: string } | null }
  if (!error) return
  if (error.code === '23505') return // もう入っている（別の端末で押した）。同じ結果なので成功
  if (error.code === 'P0001' && error.message?.includes('want_to_go_full')) throw new WantFullError()
  throw new Error('want_add')
}

export async function removeWants(shopIds: readonly string[], client?: WantClient): Promise<void> {
  if (shopIds.length === 0) return
  const c = await getClient(client)
  const { error } = await c.from('want_to_go').delete().in('shop_id', shopIds)
  if (error) throw new Error('want_remove')
}
