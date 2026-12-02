import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { DangerButton, PrimaryButton } from './Buttons.tsx'

test('危険な操作の副ボタンは赤の輪郭の形（主ボタンとは別の class）で、押すと onClick', async () => {
  const onClick = vi.fn()
  render(
    <>
      <PrimaryButton>やめない</PrimaryButton>
      <DangerButton onClick={onClick}>消す</DangerButton>
    </>,
  )
  const danger = screen.getByRole('button', { name: '消す' })
  expect(danger).toHaveClass('kit-btn', 'kit-btn--danger', 'kit-btn--md')
  expect(danger).not.toHaveClass('kit-btn--primary')
  await userEvent.click(danger)
  expect(onClick).toHaveBeenCalledTimes(1)
})
