import { describe, expect, it } from 'vitest'
import { WantFullError, addWant, loadWants, removeWants } from './wantApi.ts'
import type { WantClient } from './wantApi.ts'
import type { WantItem } from '../domain/wantToGo.ts'

type Res = { data: unknown; error: unknown }
type Op = [string, unknown[]]

function fake(respond: (ops: Op[]) => Res) {
  const calls: { table: string; ops: Op[] }[] = []
  const client = {
    from(table: string) {
      const ops: Op[] = []
      calls.push({ table, ops })
      const b: Record<string, unknown> = {}
      for (const m of ['select', 'insert', 'delete', 'eq', 'in', 'order', 'limit']) b[m] = (...a: unknown[]) => (ops.push([m, a]), b)
      b.then = (ok: (r: Res) => unknown, ng: (e: unknown) => unknown) => Promise.resolve(respond(ops)).then(ok, ng)
      return b
    },
  }
  return { client: client as unknown as WantClient, calls }
}

const item: WantItem = { shopId: 'hp:A', name: '店', kind: 'ramen', lat: 35.6, lng: 139.6, createdAt: '2026-12-03T00:00:00.000Z' }
const row = { shop_id: 'hp:A', name: '店', kind: 'ramen', lat: 35.6, lng: 139.6, created_at: '2026-12-03T00:00:00.000Z' }

describe('loadWants', () => {
  it('want_to_go を新しい順に読み、壊れた行は捨てる', async () => {
    const { client, calls } = fake(() => ({ data: [row, { shop_id: 1 }], error: null }))
    expect(await loadWants(client)).toEqual([item])
    expect(calls[0].table).toBe('want_to_go')
    expect(calls[0].ops.some(([m]) => m === 'order')).toBe(true)
  })
  it('読めなければ例外', async () => {
    const { client } = fake(() => ({ data: null, error: { message: 'x' } }))
    await expect(loadWants(client)).rejects.toThrow()
  })
})

describe('addWant', () => {
  it('1 行を入れる（user_id は送らない。サーバーの既定値が本人）', async () => {
    const { client, calls } = fake(() => ({ data: null, error: null }))
    await addWant(item, client)
    const ins = calls[0].ops.find(([m]) => m === 'insert')!
    expect(ins[1][0]).toEqual({ shop_id: 'hp:A', name: '店', kind: 'ramen', lat: 35.6, lng: 139.6 })
  })
  it('入っている店の入れ直し（重複）は成功として扱う', async () => {
    const { client } = fake(() => ({ data: null, error: { code: '23505' } }))
    await expect(addWant(item, client)).resolves.toBeUndefined()
  })
  it('上限なら WantFullError', async () => {
    const { client } = fake(() => ({ data: null, error: { code: 'P0001', message: 'want_to_go_full' } }))
    await expect(addWant(item, client)).rejects.toBeInstanceOf(WantFullError)
  })
  it('そのほかの失敗は例外', async () => {
    const { client } = fake(() => ({ data: null, error: { code: '500', message: 'boom' } }))
    await expect(addWant(item, client)).rejects.toThrow('want_add')
  })
})

describe('removeWants', () => {
  it('id の一覧で消す。空なら何も呼ばない', async () => {
    const { client, calls } = fake(() => ({ data: null, error: null }))
    await removeWants([], client)
    expect(calls).toHaveLength(0)
    await removeWants(['hp:A', 'osm:1'], client)
    expect(calls[0].ops).toContainEqual(['in', ['shop_id', ['hp:A', 'osm:1']]])
    expect(calls[0].ops.some(([m]) => m === 'delete')).toBe(true)
  })
  it('失敗は例外', async () => {
    const { client } = fake(() => ({ data: null, error: { message: 'x' } }))
    await expect(removeWants(['hp:A'], client)).rejects.toThrow('want_remove')
  })
})
