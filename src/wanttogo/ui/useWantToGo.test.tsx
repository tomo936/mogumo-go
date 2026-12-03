import { act, renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { Shop } from '../../shops/domain/shop.ts'

const api = vi.hoisted(() => ({ loadWants: vi.fn(), addWant: vi.fn(), removeWants: vi.fn() }))
vi.mock('../infra/wantApi.ts', () => ({
  ...api,
  WantFullError: class WantFullError extends Error {},
}))

import { WantFullError } from '../infra/wantApi.ts'
import { useWantToGo } from './useWantToGo.ts'

const shop = (id: string, extra: Partial<Shop> = {}): Shop => ({ id, name: id, lat: 35.6, lng: 139.6, kind: 'ramen', details: null, mapId: null, ...extra })

beforeEach(() => {
  api.loadWants.mockReset().mockResolvedValue([])
  api.addWant.mockReset().mockResolvedValue(undefined)
  api.removeWants.mockReset().mockResolvedValue(undefined)
})

describe('useWantToGo', () => {
  it('起動時に 1 回読む', async () => {
    api.loadWants.mockResolvedValue([{ shopId: 'hp:A', name: 'A', kind: 'ramen', lat: 1, lng: 2, createdAt: '2026-12-01T00:00:00Z' }])
    const { result } = renderHook(() => useWantToGo('u1'))
    expect(result.current.status).toBe('loading')
    await waitFor(() => expect(result.current.status).toBe('ready'))
    expect(result.current.has({ id: 'hp:A' })).toBe(true)
    expect(api.loadWants).toHaveBeenCalledTimes(1)
  })
  it('読めなければ error', async () => {
    api.loadWants.mockRejectedValue(new Error('x'))
    const { result } = renderHook(() => useWantToGo('u1'))
    await waitFor(() => expect(result.current.status).toBe('error'))
  })
  it('押すと先に入り、書けたら added。もう一度押すと外れる', async () => {
    const { result } = renderHook(() => useWantToGo('u1'))
    await waitFor(() => expect(result.current.status).toBe('ready'))
    let r: string = ''
    await act(async () => { r = await result.current.toggle(shop('hp:A')) })
    expect(r).toBe('added')
    expect(result.current.has({ id: 'hp:A' })).toBe(true)
    expect(api.addWant).toHaveBeenCalledTimes(1)
    await act(async () => { r = await result.current.toggle(shop('hp:A')) })
    expect(r).toBe('removed')
    expect(result.current.has({ id: 'hp:A' })).toBe(false)
    expect(api.removeWants).toHaveBeenCalledWith(['hp:A'])
  })
  it('書くのに失敗したら元に戻す', async () => {
    api.addWant.mockRejectedValue(new Error('net'))
    const { result } = renderHook(() => useWantToGo('u1'))
    await waitFor(() => expect(result.current.status).toBe('ready'))
    let r: string = ''
    await act(async () => { r = await result.current.toggle(shop('hp:A')) })
    expect(r).toBe('error')
    expect(result.current.has({ id: 'hp:A' })).toBe(false)
  })
  it('サーバーが上限と答えたら full で戻す', async () => {
    api.addWant.mockRejectedValue(new WantFullError())
    const { result } = renderHook(() => useWantToGo('u1'))
    await waitFor(() => expect(result.current.status).toBe('ready'))
    let r: string = ''
    await act(async () => { r = await result.current.toggle(shop('hp:A')) })
    expect(r).toBe('full')
    expect(result.current.items).toHaveLength(0)
  })
  it('合体した店は地図の id で入っていても「入っている」で、押すと外れる', async () => {
    api.loadWants.mockResolvedValue([{ shopId: 'osm:9', name: 'A', kind: 'ramen', lat: 1, lng: 2, createdAt: '2026-12-01T00:00:00Z' }])
    const { result } = renderHook(() => useWantToGo('u1'))
    await waitFor(() => expect(result.current.status).toBe('ready'))
    expect(result.current.has({ id: 'hp:J', mapId: 'osm:9' })).toBe(true)
    await act(async () => { await result.current.toggle(shop('hp:J', { mapId: 'osm:9' })) })
    expect(api.removeWants).toHaveBeenCalledWith(['osm:9'])
    expect(result.current.items).toHaveLength(0)
  })
  it('チェックインした店は外れる（サーバーからも）', async () => {
    api.loadWants.mockResolvedValue([
      { shopId: 'hp:A', name: 'A', kind: 'ramen', lat: 1, lng: 2, createdAt: '2026-12-01T00:00:00Z' },
      { shopId: 'hp:B', name: 'B', kind: 'ramen', lat: 1, lng: 2, createdAt: '2026-12-01T00:00:00Z' },
    ])
    const { result } = renderHook(() => useWantToGo('u1'))
    await waitFor(() => expect(result.current.status).toBe('ready'))
    act(() => result.current.dropVisited(new Set(['hp:A'])))
    expect(result.current.items.map((x) => x.shopId)).toEqual(['hp:B'])
    expect(api.removeWants).toHaveBeenCalledWith(['hp:A'])
  })
})
