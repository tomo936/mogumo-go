import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { BackButton, CloseButton } from './NavButtons.tsx'

test('戻る・閉じるは、キットの丸いボタン（名前つき）で、押すと onClick', async () => {
  const onBack = vi.fn()
  const onClose = vi.fn()
  render(
    <>
      <BackButton onClick={onBack} />
      <CloseButton onClick={onClose} />
    </>,
  )
  const back = screen.getByRole('button', { name: '戻る' })
  const close = screen.getByRole('button', { name: '閉じる' })
  expect(back).toHaveClass('kit-round', 'kit-nav')
  expect(close).toHaveClass('kit-round', 'kit-nav')
  await userEvent.click(back)
  await userEvent.click(close)
  expect(onBack).toHaveBeenCalledTimes(1)
  expect(onClose).toHaveBeenCalledTimes(1)
})

test('名前は変えられ、置き場所の class を足せる', () => {
  render(<BackButton label="ビルへ戻る" className="shop-sheet__back" />)
  expect(screen.getByRole('button', { name: 'ビルへ戻る' })).toHaveClass('shop-sheet__back', 'kit-round')
})
