import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { evaluate } from '../domain/evaluate.ts'
import { BadgeMedal } from './BadgeMedal.tsx'

const state = evaluate({ visits: [], cellTimes: [], home: null })[0]

test('小さいメダルは、名前を絵の中（5〜7px）ではなく下の 11px 以上の字で出す', () => {
  const { container } = render(<BadgeMedal state={state} size={64} />)
  expect(container.querySelector('svg text')).toBeNull()
  expect(container.querySelector('.bd-medal__label')).toHaveTextContent(state.def.name)
})

test('大きいメダル（詳細）は絵の中のリボンに名前を書く', () => {
  const { container } = render(<BadgeMedal state={state} size={150} />)
  expect(container.querySelector('.bd-medal__label')).toBeNull()
  expect(screen.getByRole('img')).toBeInTheDocument()
  expect(container.querySelector('svg text')).toHaveTextContent(state.def.name)
})
