// 記録の中に重ねて出す画面（ワールドマップ・見るだけの地図・カレンダー）が、記録の CSS で画面いっぱいの重なりでなくならないか。
// 2026-12-02 オーナー「ワールドマップ遷移できなくなってる」: 記録 v2 の `.rc > :not(...)` が `.wm` の position: fixed を
// relative に上書きし、ワールドマップが記録の下の方に並んでいた（押しても開かないように見えた）。
/// <reference types="node" />
import { readFileSync } from 'node:fs'
import { afterEach, expect, test } from 'vitest'

// テストでは CSS の import が空になるので、ファイルを直接読む
const read = (p: string) => readFileSync(p, 'utf8')
const recordCss = read('src/record/ui/record.css')
const worldCss = read('src/world/ui/world.css')
const worldMapCss = read('src/world/ui/worldmap.css')

afterEach(() => {
  document.head.innerHTML = ''
  document.body.innerHTML = ''
})

test.each(['wm', 'vw', 'rcal'])('記録の中の .%s は画面いっぱいに重なる（position: fixed のまま）', (cls) => {
  // アプリと同じ順（Record が record.css、そのあと WorldMap が world.css・worldmap.css を読む）
  for (const css of [recordCss, worldCss, worldMapCss]) {
    const s = document.createElement('style')
    s.textContent = css
    document.head.appendChild(s)
  }
  document.body.innerHTML = `<section class="rc"><header class="rc__head"></header><section class="${cls}"></section></section>`
  const head = document.querySelector('.rc__head') as HTMLElement
  const overlay = document.querySelector(`.${cls}`) as HTMLElement
  expect(getComputedStyle(overlay).position).toBe('fixed')
  expect(getComputedStyle(head).position).toBe('relative') // 記録の中身はこれまでどおり町並みの絵の上
})
