import { describe, expect, it } from 'vitest'
import { DEFAULT_FILTER, chipLabel, filterActive, matchesFilter, parseFilter, toggleKind } from './filter.ts'
import type { MapFilter } from './filter.ts'

// 2026-12-03（木）12:00 日本時間 = 03:00 UTC
const NOON = new Date('2026-12-03T03:00:00Z')
const base = { kind: 'ramen' as const, open: null as string | null, done: false, want: false }
const f = (p: Partial<MapFilter>): MapFilter => ({ ...DEFAULT_FILTER, ...p })

describe('filterActive', () => {
  it('何も選んでいなければ絞り込み中ではない', () => {
    expect(filterActive(DEFAULT_FILTER)).toBe(false)
    expect(filterActive(f({ kinds: ['ramen'] }))).toBe(true)
    expect(filterActive(f({ visit: 'unvisited' }))).toBe(true)
    expect(filterActive(f({ openNow: true }))).toBe(true)
  })
})

describe('matchesFilter', () => {
  it('絞り込みなしなら全部通る', () => {
    expect(matchesFilter(DEFAULT_FILTER, base, NOON)).toBe(true)
  })
  it('種類は選んだものだけ（複数可）', () => {
    expect(matchesFilter(f({ kinds: ['ramen', 'sushi'] }), base, NOON)).toBe(true)
    expect(matchesFilter(f({ kinds: ['sushi'] }), base, NOON)).toBe(false)
  })
  it('済み・まだ', () => {
    expect(matchesFilter(f({ visit: 'visited' }), { ...base, done: true }, NOON)).toBe(true)
    expect(matchesFilter(f({ visit: 'visited' }), base, NOON)).toBe(false)
    expect(matchesFilter(f({ visit: 'unvisited' }), base, NOON)).toBe(true)
    expect(matchesFilter(f({ visit: 'unvisited' }), { ...base, done: true }, NOON)).toBe(false)
  })
  it('行きたい', () => {
    expect(matchesFilter(f({ visit: 'want' }), { ...base, want: true }, NOON)).toBe(true)
    expect(matchesFilter(f({ visit: 'want' }), base, NOON)).toBe(false)
  })
  it('営業中: 読めて営業中の店だけ。営業時間が無い・読めない店は除く', () => {
    const on = f({ openNow: true })
    expect(matchesFilter(on, { ...base, open: '月～日 11:00～22:00' }, NOON)).toBe(true)
    expect(matchesFilter(on, { ...base, open: '月～日 17:00～23:00' }, NOON)).toBe(false) // 閉まっている
    expect(matchesFilter(on, { ...base, open: null }, NOON)).toBe(false)
    expect(matchesFilter(on, { ...base, open: 'ご予約ください' }, NOON)).toBe(false)
  })
  it('条件は全部そろった店だけ（かつ）', () => {
    const x = f({ kinds: ['ramen'], visit: 'unvisited', openNow: true })
    expect(matchesFilter(x, { ...base, open: '月～日 11:00～22:00' }, NOON)).toBe(true)
    expect(matchesFilter(x, { ...base, done: true, open: '月～日 11:00～22:00' }, NOON)).toBe(false)
  })
})

describe('toggleKind', () => {
  it('入れる・外す', () => {
    expect(toggleKind(DEFAULT_FILTER, 'ramen').kinds).toEqual(['ramen'])
    expect(toggleKind(f({ kinds: ['ramen'] }), 'sushi').kinds).toEqual(['ramen', 'sushi'])
    expect(toggleKind(f({ kinds: ['ramen'] }), 'ramen').kinds).toEqual([])
  })
})

describe('parseFilter', () => {
  it('壊れた保存は初期値に', () => {
    expect(parseFilter(null, true)).toEqual(DEFAULT_FILTER)
    expect(parseFilter('{', true)).toEqual(DEFAULT_FILTER)
    expect(parseFilter('42', true)).toEqual(DEFAULT_FILTER)
  })
  it('正しい保存はそのまま読む。知らない種類は捨てる', () => {
    const s = JSON.stringify({ kinds: ['ramen', 'nope'], visit: 'unvisited', openNow: true })
    expect(parseFilter(s, true)).toEqual({ kinds: ['ramen'], visit: 'unvisited', openNow: true })
  })
  it('行きたいが使えない間は すべて に直す', () => {
    const s = JSON.stringify({ kinds: [], visit: 'want', openNow: false })
    expect(parseFilter(s, false).visit).toBe('all')
    expect(parseFilter(s, true).visit).toBe('want')
  })
})

describe('chipLabel', () => {
  it('条件と軒数', () => {
    expect(chipLabel(f({ kinds: ['ramen'], visit: 'unvisited' }), 12)).toBe('ラーメン・まだ行っていない・12軒')
    expect(chipLabel(f({ kinds: ['ramen', 'sushi', 'soba'] }), 3)).toBe('3種類・3軒')
    expect(chipLabel(f({ openNow: true }), 0)).toBe('営業中・0軒')
  })
})
