import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { EmptyState, ErrorState, LoadingList, LocationOffScreen } from './States.tsx'

test('空: 見出し・案内・主ボタン（あれば）。絵は飾りなので読み上げない', async () => {
  const onClick = vi.fn()
  const { container } = render(
    <EmptyState title="まだ感想がありません" action={{ label: '書く', onClick }}>
      行ったお店に、ひとこと残せます。
    </EmptyState>,
  )
  expect(screen.getByText('まだ感想がありません')).toBeInTheDocument()
  expect(screen.getByText('行ったお店に、ひとこと残せます。')).toBeInTheDocument()
  expect(container.querySelector('img')).toHaveAttribute('alt', '')
  const btn = screen.getByRole('button', { name: '書く' })
  expect(btn).toHaveClass('kit-btn--primary')
  await userEvent.click(btn)
  expect(onClick).toHaveBeenCalledTimes(1)
})

test('空: 行動が無いときはボタンを出さない', () => {
  render(<EmptyState title="お知らせはありません" />)
  expect(screen.queryByRole('button')).toBeNull()
})

test('失敗: 何が起きたか・直し方・もう一度。role=alert', async () => {
  const onRetry = vi.fn()
  render(
    <ErrorState title="感想を読み込めませんでした" onRetry={onRetry}>
      電波のよい所で、もう一度ためしてください。
    </ErrorState>,
  )
  expect(screen.getByRole('alert')).toHaveTextContent('感想を読み込めませんでした')
  expect(screen.getByText('電波のよい所で、もう一度ためしてください。')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'もう一度' }))
  expect(onRetry).toHaveBeenCalledTimes(1)
})

test('読み込み中: 骨組みは読み上げず、全体で「読み込んでいます」だけ伝える', () => {
  const { container } = render(<LoadingList rows={2} />)
  expect(screen.getByRole('status', { name: '読み込んでいます' })).toBeInTheDocument()
  expect(container.querySelectorAll('.kit-loading__card')).toHaveLength(2)
  for (const s of container.querySelectorAll('.kit-skel')) expect(s).toHaveAttribute('aria-hidden', 'true')
})

test('位置オフ: 見出し・番号つき手順・主ボタン', async () => {
  const onClick = vi.fn()
  render(<LocationOffScreen title="位置情報がオフです" steps={['a', 'b']} action={{ label: '再読み込み', onClick }} />)
  expect(screen.getAllByRole('listitem')).toHaveLength(2)
  await userEvent.click(screen.getByRole('button', { name: '再読み込み' }))
  expect(onClick).toHaveBeenCalledTimes(1)
})
