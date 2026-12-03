import { beforeEach, describe, expect, it, vi } from 'vitest'
import { DEFAULT_FILTER } from '../domain/filter.ts'
import { loadFilter, saveFilter } from './filterStore.ts'

beforeEach(() => localStorage.clear())

describe('filterStore', () => {
  it('ユーザーごとに保存して読み戻す', () => {
    saveFilter('u1', { kinds: ['ramen'], visit: 'unvisited', openNow: true })
    expect(loadFilter('u1')).toEqual({ kinds: ['ramen'], visit: 'unvisited', openNow: true })
    expect(loadFilter('u2')).toEqual(DEFAULT_FILTER)
  })
  it('保存・読み込みが例外でも落ちない', () => {
    const get = vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('blocked')
    })
    const set = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('blocked')
    })
    expect(loadFilter('u1')).toEqual(DEFAULT_FILTER)
    expect(() => saveFilter('u1', DEFAULT_FILTER)).not.toThrow()
    get.mockRestore()
    set.mockRestore()
  })
})
