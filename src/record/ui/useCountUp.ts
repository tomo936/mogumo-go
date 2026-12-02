// 数字を 300ms で数え上がらせる（日付を変えたとき）。「視差効果を減らす」がオンなら、すぐ目標の値にする。
import { useEffect, useRef, useState } from 'react'
import { countUpValue } from '../domain/tiles.ts'

export const COUNT_MS = 300
export const reduceMotion = () => typeof window !== 'undefined' && typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

export function useCountUp(target: number): number {
  const [shown, setShown] = useState(target)
  const from = useRef(target)
  useEffect(() => {
    if (reduceMotion() || from.current === target) {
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
  }, [target])
  return shown
}
