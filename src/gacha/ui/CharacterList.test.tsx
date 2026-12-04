import { useState } from 'react'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { CharacterList } from './CharacterList.tsx'

// 使っているキャラは持ち主（MapPage）が持つので、テストでも成功したら currentId を替える
const setup = (onPick = vi.fn(async (_id: number) => true)) => {
  const Owner = () => {
    const [cur, setCur] = useState(101)
    return <CharacterList owned={new Map([[5, 2], [14, 0]])} currentId={cur} onPick={async (id) => { const ok = await onPick(id); if (ok) setCur(id); return ok }} onClose={() => {}} />
  }
  render(<Owner />)
  return onPick
}
const big = () => screen.getByRole('region', { name: '選んでいるキャラ' })

test('持っている数と、使っているキャラが上に出る', () => {
  setup()
  expect(screen.getByText('4 / 32')).toBeInTheDocument()
  expect(big()).toHaveTextContent('男の子')
  expect(screen.getByRole('button', { name: '使っています' })).toBeDisabled()
})

test('持っていないキャラは押せない', () => {
  setup()
  expect(screen.getByRole('button', { name: /星降るキリン/ })).toBeDisabled()
})

test('押すと上が替わり、このキャラにする で onPick', async () => {
  const onPick = setup()
  await userEvent.click(screen.getByRole('button', { name: /いちごミルクねこ/ }))
  expect(big()).toHaveTextContent('いちごミルクねこ')
  expect(within(big()).getByLabelText('なかよし度 2')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'このキャラにする' }))
  expect(onPick).toHaveBeenCalledWith(5)
  expect(await screen.findByRole('button', { name: '使っています' })).toBeInTheDocument()
})

test('変えられなかったら知らせる', async () => {
  setup(vi.fn(async (_id: number) => false))
  await userEvent.click(screen.getByRole('button', { name: /クッキーくま/ }))
  await userEvent.click(screen.getByRole('button', { name: 'このキャラにする' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('変えられませんでした')
})

test('星5 の切り替えで 星5 だけ', async () => {
  setup()
  await userEvent.click(screen.getByRole('tab', { name: '星5' }))
  const list = screen.getByRole('list')
  expect(list.querySelectorAll('li')).toHaveLength(4)
})
