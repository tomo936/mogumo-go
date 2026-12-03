import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { PrivacyPolicy } from './PrivacyPolicy.tsx'

test('行きたいリスト（F-1）で保存する情報と、自分だけが見られること・上限・退会で消えることを書く', () => {
  render(<PrivacyPolicy />)
  expect(screen.getByText('行きたいリスト')).toBeInTheDocument()
  expect(screen.getByText(/自分だけが見られ、ほかの利用者には見せません。1 人 500 軒まで/)).toBeInTheDocument()
  expect(screen.getByText(/遊んだ記録・行きたいリスト・感想・写真は、退会するまで保存/)).toBeInTheDocument()
})
