import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { DEFAULT_FILTER } from '../domain/filter.ts'
import { FilterChip } from './FilterChip.tsx'
import { FilterSheet } from './FilterSheet.tsx'

describe('FilterChip', () => {
  it('絞り込んでいなければ何も出さない', () => {
    const { container } = render(<FilterChip filter={DEFAULT_FILTER} count={3} onOpen={() => {}} onReset={() => {}} />)
    expect(container.firstChild).toBeNull()
  })
  it('条件と軒数を出し、× で解除。0 軒なら案内', () => {
    const onReset = vi.fn()
    render(<FilterChip filter={{ ...DEFAULT_FILTER, kinds: ['ramen'], visit: 'unvisited' }} count={0} onOpen={() => {}} onReset={onReset} />)
    expect(screen.getByText('ラーメン・まだ行っていない・0軒')).toBeTruthy()
    expect(screen.getByText(/このあたりにありません/)).toBeTruthy()
    fireEvent.click(screen.getByLabelText('絞り込みを解除'))
    expect(onReset).toHaveBeenCalled()
  })
})

describe('FilterSheet', () => {
  it('種類を押すと入る。行きたいは出ない（F-1 まで）', () => {
    const onChange = vi.fn()
    render(<FilterSheet filter={DEFAULT_FILTER} onChange={onChange} onReset={() => {}} onClose={() => {}} />)
    fireEvent.click(screen.getByText('ラーメン'))
    expect(onChange).toHaveBeenCalledWith({ ...DEFAULT_FILTER, kinds: ['ramen'] })
    expect(screen.queryByText('行きたい')).toBeNull()
  })
  it('営業中・行ったかどうか', () => {
    const onChange = vi.fn()
    render(<FilterSheet filter={DEFAULT_FILTER} onChange={onChange} onReset={() => {}} onClose={() => {}} />)
    fireEvent.click(screen.getByText('いま営業中のお店だけ'))
    expect(onChange).toHaveBeenLastCalledWith({ ...DEFAULT_FILTER, openNow: true })
    fireEvent.click(screen.getByText('まだ'))
    expect(onChange).toHaveBeenLastCalledWith({ ...DEFAULT_FILTER, visit: 'unvisited' })
  })
})
