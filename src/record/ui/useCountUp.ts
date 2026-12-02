// 数字を 300ms で数え上がらせる（日付を変えたときだけ。読み込みで値が入ったときは数え上がらずにそのまま出す＝オーナー 2026-12-02「遅れて 0 から変わる」）。「視差効果を減らす」がオンなら、すぐ目標の値にする。
import { useEffect, useRef, useState } from 'react'
import { countUpValue } from '../domain/tiles.ts'

export const COUNT_MS = 300
export const reduceMotion = () => typeof window !== 'undefined' && typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

export function useCountUp(target: number, key?: unknown): number {
  const [shown, setShown] = useState(target)
  const from = useRef(target)
  const lastKey = useRef(key)
  useEffect(() => {
    const keyChanged = lastKey.current !== key
    lastKey.current = key
    if (reduceMotion() || from.current === target || !keyChanged) {
      from.current = target
      setShown(target)
      return
    }
    const start = from.current
    const t0 = performance.now()
    let raf = 0
    const tick = (now: number) => {
      const v = countUpValue(start, target, now - t0, COUNT_MS)
      from.current = v
      setShown(v)
      if (v !== target) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [target, key])
  return shown
}
