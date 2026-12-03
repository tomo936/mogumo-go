import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { WantList } from './WantList.tsx'
import type { WantItem } from '../domain/wantToGo.ts'

const item = (id: string, at: string, lat = 35.65): WantItem => ({ shopId: id, name: `店${id}`, kind: 'ramen', lat, lng: 139.63, createdAt: at })
const base = { me: { lat: 35.65, lng: 139.63 }, onRemove: vi.fn(), onRestore: vi.fn() }
afterEach(() => vi.useRealTimers())

test('新しく入れた順に、距離つきで並ぶ。行を押すと onPick', async () => {
  const onPick = vi.fn()
  const a = item('A', '2026-12-01T00:00:00Z')
  const b = item('B', '2026-12-02T00:00:00Z', 35.659)
  render(<WantList {...base} items={[a, b]} onPick={onPick} />)
  const rows = screen.getAllByRole('listitem')
  expect(rows[0]).toHaveTextContent('店B')
  expect(rows[0]).toHaveTextContent('ここから 1.0km')
  expect(rows[1]).toHaveTextContent('ここから 0m')
  await userEvent.click(screen.getByRole('button', { name: '店A を地図で見る' }))
  expect(onPick).toHaveBeenCalledWith(a)
})

test('現在地が無ければ距離を出さない', () => {
  render(<WantList {...base} me={null} items={[item('A', '2026-12-01T00:00:00Z')]} />)
  expect(screen.getByRole('listitem')).not.toHaveTextContent('ここから')
})

test('空・読み込み中・読めない の文', () => {
  const { rerender } = render(<WantList {...base} items={[]} />)
  expect(screen.getByText(/行きたいお店はまだありません/)).toBeInTheDocument()
  rerender(<WantList {...base} items={[]} loading />)
  expect(screen.getByText('読み込み中…')).toBeInTheDocument()
  rerender(<WantList {...base} items={[]} failed />)
  expect(screen.getByRole('alert')).toHaveTextContent('読み込めませんでした')
})

test('外すと onRemove、4 秒だけ「元に戻す」が出て、押すと onRestore', async () => {
  const onRemove = vi.fn()
  const onRestore = vi.fn()
  const a = item('A', '2026-12-01T00:00:00Z')
  render(<WantList {...base} items={[a]} onRemove={onRemove} onRestore={onRestore} />)
  await userEvent.click(screen.getByRole('button', { name: '店A を行きたいから外す' }))
  expect(onRemove).toHaveBeenCalledWith('A')
  await userEvent.click(screen.getByRole('button', { name: '元に戻す' }))
  expect(onRestore).toHaveBeenCalledWith(a)
  expect(screen.queryByRole('button', { name: '元に戻す' })).not.toBeInTheDocument()
})

test('「元に戻す」は 4 秒で消える', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  render(<WantList {...base} items={[item('A', '2026-12-01T00:00:00Z')]} />)
  await userEvent.click(screen.getByRole('button', { name: '店A を行きたいから外す' }))
  expect(screen.getByRole('status')).toBeInTheDocument()
  await act(async () => { vi.advanceTimersByTime(4100) })
  expect(screen.queryByRole('status')).not.toBeInTheDocument()
})
