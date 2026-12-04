import { screen } from '@testing-library/react'

/** 文字が複数の要素に分かれていても（数字の専用表示 Num など）、いちばん内側の要素の文字全体で探す。 */
export const byWholeText = (text: string) => (_: string, el: Element | null) =>
  !!el && el.textContent === text && ![...el.children].some((c) => c.textContent === text)
export const getWhole = (text: string) => screen.getByText(byWholeText(text))
export const findWhole = (text: string) => screen.findByText(byWholeText(text))
export const queryWhole = (text: string) => screen.queryByText(byWholeText(text))
