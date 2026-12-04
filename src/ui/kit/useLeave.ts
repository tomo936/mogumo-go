import { useCallback, useEffect, useRef, useState } from 'react'

/** 退場してから閉じる（閉じる要求 → 退場アニメ → 本当に閉じる）。leaving が true のあいだ is-leaving を付ける。 */
export function useLeave(onClose: () => void, ms = 180) {
  const [leaving, setLeaving] = useState(false)
  const timer = useRef<number | undefined>(undefined)
  useEffect(() => () => window.clearTimeout(timer.current), [])
  const close = useCallback(() => {
    if (leaving) return
    setLeaving(true)
    timer.current = window.setTimeout(onClose, ms)
  }, [leaving, onClose, ms])
  return { leaving, close }
}
