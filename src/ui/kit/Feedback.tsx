// 送信中の小さな待ちの印と、失敗などを知らせるトースト（2026-12-04 画面別の穴 SHOP-4・ZUKAN-5）。
// 待ちの印は「150ms 以上かかったときだけ」出す（一瞬で終わる通信でちらつかせない）。
import { useEffect, useState } from 'react'
import './kit.css'

// flag が true になってから ms 後に true になる（false に戻ったらすぐ false）
export function useDelayed(flag: boolean, ms = 150): boolean {
  const [on, setOn] = useState(false)
  useEffect(() => {
    if (!flag) {
      setOn(false)
      return
    }
    const t = setTimeout(() => setOn(true), ms)
    return () => clearTimeout(t)
  }, [flag, ms])
  return on
}

// ボタンの中に置く小さな輪（文字色に合わせる）。意味は隣の文字が伝える（動きだけで伝えない）
export function Spinner({ size = 16 }: { size?: number }) {
  return <span className="kit-spinner" style={{ width: size, height: size }} aria-hidden="true" />
}

// トースト: 画面の下に出て、3.5 秒で消える（messageが変わるたびに出し直す）。押せない表示なので平らな札
export function Toast({ message, tone = 'info', onDone, ms = 3500 }: { message: string; tone?: 'info' | 'error'; onDone: () => void; ms?: number }) {
  useEffect(() => {
    const t = setTimeout(onDone, ms)
    return () => clearTimeout(t)
  }, [message, ms, onDone])
  return (
    <div className={`kit-toast kit-toast--${tone}`} role={tone === 'error' ? 'alert' : 'status'}>
      {message}
    </div>
  )
}
