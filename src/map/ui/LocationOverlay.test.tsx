import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { LocationOverlay } from './LocationOverlay.tsx'
import type { LocationStatus } from '../domain/locationStatus.ts'

const show = (status: LocationStatus) => {
  const onRetry = vi.fn()
  const onReload = vi.fn()
  const view = render(<LocationOverlay status={status} onRetry={onRetry} onReload={onReload} />)
  return { onRetry, onReload, view }
}

test('探索中', () => {
  show('searching')
  expect(screen.getByText('現在地を探しています…')).toBeInTheDocument()
})

test('途切れたときは小さな帯', () => {
  show('waiting')
  expect(screen.getByText('位置情報を待っています…')).toBeInTheDocument()
})

test('断られたときは番号つきの手順と再読み込み（青い既定のボタンではなくキットの主ボタン）', async () => {
  const { onReload } = show('denied')
  expect(screen.getByRole('heading', { name: '位置情報がオフです' })).toBeInTheDocument()
  expect(screen.getAllByRole('listitem')).toHaveLength(4)
  const btn = screen.getByRole('button', { name: '再読み込み' })
  expect(btn).toHaveClass('kit-btn--primary')
  await userEvent.click(btn)
  expect(onReload).toHaveBeenCalledTimes(1)
})

test('見つからないときは直し方の一文ともう一度さがす', async () => {
  const { onRetry } = show('notFound')
  expect(screen.getByText('現在地が見つかりません')).toBeInTheDocument()
  expect(screen.getByText('電波のよい所や、空の見える所でためしてください。')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'もう一度さがす' }))
  expect(onRetry).toHaveBeenCalledTimes(1)
})

test('追いかけ中は何も出さない', () => {
  const { view } = show('tracking')
  expect(view.container).toBeEmptyDOMElement()
})
