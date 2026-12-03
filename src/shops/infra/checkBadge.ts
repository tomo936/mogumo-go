// ピンの絵の右上に、金の丸に白い ✓ の印を重ねた絵を作る（済みの店のピン用）。
// canvas が使えない環境（テストなど）では null。

const GOLD = '#e2a80e'

export function checkBadgeImage(src: CanvasImageSource & { width: number; height: number }): ImageData | null {
  const w = src.width
  const h = src.height
  if (!w || !h || typeof document === 'undefined') return null
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  const ctx = canvas.getContext('2d', { willReadFrequently: true }) // 読み出し前提（shopClusters.ts と同じ理由）
  if (!ctx) return null
  ctx.drawImage(src, 0, 0)
  // 右上の角。丸の半径は絵の幅の 17%
  const r = w * 0.17
  const cx = w - r - w * 0.02
  const cy = r + h * 0.02
  ctx.beginPath()
  ctx.arc(cx, cy, r, 0, Math.PI * 2)
  ctx.fillStyle = '#fff'
  ctx.fill()
  ctx.beginPath()
  ctx.arc(cx, cy, r * 0.84, 0, Math.PI * 2)
  ctx.fillStyle = GOLD
  ctx.fill()
  ctx.strokeStyle = '#fff'
  ctx.lineWidth = r * 0.28
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  ctx.beginPath()
  ctx.moveTo(cx - r * 0.38, cy + r * 0.02)
  ctx.lineTo(cx - r * 0.08, cy + r * 0.32)
  ctx.lineTo(cx + r * 0.4, cy - r * 0.28)
  ctx.stroke()
  return ctx.getImageData(0, 0, w, h)
}

// ピンの絵の右上に、金の丸に白い「!」を重ねた絵（気配の正体が分かった印。前の HTML の印と同じ見た目）
export function revealBadgeImage(src: CanvasImageSource & { width: number; height: number }): ImageData | null {
  const w = src.width
  const h = src.height
  if (!w || !h || typeof document === 'undefined') return null
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  const ctx = canvas.getContext('2d', { willReadFrequently: true }) // 読み出し前提（shopClusters.ts と同じ理由）
  if (!ctx) return null
  ctx.drawImage(src, 0, 0)
  const r = w * 0.17
  const cx = w - r - w * 0.02
  const cy = r + h * 0.02
  ctx.beginPath()
  ctx.arc(cx, cy, r, 0, Math.PI * 2)
  ctx.fillStyle = '#fff'
  ctx.fill()
  ctx.beginPath()
  ctx.arc(cx, cy, r * 0.84, 0, Math.PI * 2)
  ctx.fillStyle = GOLD
  ctx.fill()
  ctx.fillStyle = '#fff'
  ctx.font = `bold ${Math.round(r * 1.3)}px sans-serif`
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText('!', cx, cy + r * 0.05)
  return ctx.getImageData(0, 0, w, h)
}

// ピンの絵の左上に、橙の丸に白い旗を重ねた絵（行きたいに入れた店のピン。F-1。右上の ✓・! とは反対の角で、小さめにしてひかえめに）
export function wantBadgeImage(src: CanvasImageSource & { width: number; height: number }): ImageData | null {
  const w = src.width
  const h = src.height
  if (!w || !h || typeof document === 'undefined') return null
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  const ctx = canvas.getContext('2d', { willReadFrequently: true }) // 読み出し前提（shopClusters.ts と同じ理由）
  if (!ctx) return null
  ctx.drawImage(src, 0, 0)
  const r = w * 0.17
  const cx = r + w * 0.02
  const cy = r + h * 0.02
  ctx.beginPath()
  ctx.arc(cx, cy, r, 0, Math.PI * 2)
  ctx.fillStyle = '#fff'
  ctx.fill()
  ctx.beginPath()
  ctx.arc(cx, cy, r * 0.84, 0, Math.PI * 2)
  ctx.fillStyle = '#ff8a3c'
  ctx.fill()
  // 白い旗（さお＋はためく三角）
  ctx.strokeStyle = '#fff'
  ctx.fillStyle = '#fff'
  ctx.lineWidth = r * 0.2
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  ctx.beginPath()
  ctx.moveTo(cx - r * 0.3, cy - r * 0.5)
  ctx.lineTo(cx - r * 0.3, cy + r * 0.5)
  ctx.stroke()
  ctx.beginPath()
  ctx.moveTo(cx - r * 0.3, cy - r * 0.5)
  ctx.lineTo(cx + r * 0.45, cy - r * 0.2)
  ctx.lineTo(cx - r * 0.3, cy + r * 0.1)
  ctx.closePath()
  ctx.fill()
  return ctx.getImageData(0, 0, w, h)
}
