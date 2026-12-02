// キリン v2 の検査シート（うさぎ v1 の sheet-page.ts を写した）（1 枚）を作るページ。アプリと同じ見た目（src の prepareAvatarScene・ふんわりの材質・昼の光）で撮り、
// 元の絵（ref/stand-*.png）と同じ大きさ・同じ枠で並べる。?glb=<パス>&check=<検査の結果の json>&info=<見出しの数字>
import * as THREE from 'three'
import { gltfLoader } from '../../../../../src/lib/gltf.ts'
import { prepareAvatarScene } from '../../../../../src/map/infra/avatarModel.ts'
import { avatarLookMaterial } from '../../../../../src/map/infra/avatarLook.ts'
import { makeLights } from '../../../../../src/daynight/infra/nightLook.ts'
const Q = new URLSearchParams(location.search)
const save = (window as any).save as (k: string, v: string) => Promise<void>
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true })
renderer.outputColorSpace = THREE.SRGBColorSpace
const scene = new THREE.Scene()
makeLights(scene, false)
const cam = new THREE.OrthographicCamera()
const D = Math.PI / 180
const PX = 1205 // 元の絵の 1 m（身長 1 = 頭の毛のてっぺん）あたりの画素
const FEET = 1501 // 元の絵の足の裏の y

type V = { root: THREE.Object3D; mixer: THREE.AnimationMixer; clips: Record<string, THREE.AnimationClip>; face: THREE.Texture | null; cur?: THREE.AnimationAction }
async function variant(mode: string, rim?: number): Promise<V> {
  const g = await gltfLoader().loadAsync(Q.get('glb')!)
  const root = g.scene
  if (rim !== undefined) root.traverse((o) => {
    const m = o as THREE.Mesh
    if (!m.isMesh) return
    const s = m.material as THREE.MeshStandardMaterial; const l = avatarLookMaterial(s, rim)
    if (l) { s.userData = {}; (m as any)._rim = l }
  })
  let face = prepareAvatarScene(root)
  root.traverse((o) => {
    const m = o as any
    if (m._rim) { m._rim.map = m.material.map; m.material = m._rim }
    if (!m.isMesh) return
    const old = m.material as THREE.MeshToonMaterial
    if (mode === 'flat') m.material = new THREE.MeshBasicMaterial({ map: old.map, color: old.color, side: THREE.DoubleSide, alphaTest: old.alphaTest })
    if (mode === 'wire') m.material = new THREE.MeshBasicMaterial({ color: '#6a5a7a', wireframe: true })
    if (mode === 'normals') {
      const n = new THREE.MeshLambertMaterial({ color: '#d0d0d0', side: THREE.DoubleSide })
      n.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', 'if (!gl_FrontFacing) outgoingLight = vec3(1.0, 0.45, 0.0);\n#include <opaque_fragment>') }
      m.material = n
    }
  })
  if (mode === 'wire' || mode === 'normals') face = null
  root.visible = false
  scene.add(root)
  const clips: Record<string, THREE.AnimationClip> = {}
  for (const c of g.animations) clips[c.name] = c
  return { root, mixer: new THREE.AnimationMixer(root), clips, face }
}
function pose(v: V, anim: string, t: number, f = 0) {
  const a = v.mixer.clipAction(v.clips[anim]!)
  if (v.cur !== a) { v.mixer.stopAllAction(); a.play(); v.cur = a }
  v.mixer.setTime(t + 1e-4); v.mixer.update(0); v.root.updateMatrixWorld(true)
  if (v.face) v.face.offset.x = f / 4
}
// 撮る: yaw 0 = 正面・90 = 右横（キャラの右）・180 = 後ろ。tgt = three の座標（x、高さ、前 +）。vh = 見える高さ（m）
function shot(v: V, w: number, yaw: number, elev: number, vh: number, tgt: [number, number, number], bg = '#ffffff') {
  for (const c of scene.children) if ((c as any).isGroup || c.type === 'Object3D') c.visible = false
  v.root.visible = true
  const dir = new THREE.Vector3(-Math.sin(yaw * D) * Math.cos(elev * D), Math.sin(elev * D), Math.cos(yaw * D) * Math.cos(elev * D))
  const upp = vh / w; const t = new THREE.Vector3(...tgt)
  cam.left = -w / 2 * upp; cam.right = w / 2 * upp; cam.top = w / 2 * upp; cam.bottom = -w / 2 * upp; cam.near = -10; cam.far = 10
  cam.position.copy(t).add(dir); cam.up.set(0, 1, 0); cam.lookAt(t); cam.updateProjectionMatrix()
  renderer.setPixelRatio(1); renderer.setSize(w, w, false); renderer.setClearColor(bg, 1); renderer.render(scene, cam)
  const cv = document.createElement('canvas'); cv.width = w; cv.height = w; cv.getContext('2d')!.drawImage(renderer.domElement, 0, 0)
  v.root.visible = false
  return cv
}
const img = (src: string) => new Promise<HTMLImageElement>((ok, ng) => { const i = new Image(); i.onload = () => ok(i); i.onerror = ng; i.src = src })
// 元の絵の、モデルの箱（中心の横 c・高さ z・半分の大きさ hs、m）の所を切り出す。view: front（横 = x）・back（横 = x、左右逆）・side（横 = 前後 y、前が右）
function crop(im: HTMLImageElement, view: string, c: number, z: number, hs: number, w: number) {
  const cx = view === 'front' ? 801 + c * PX : view === 'back' ? 797 - c * PX : 832 - c * PX
  const cy = FEET - z * PX; const s = 2 * hs * PX
  const cv = document.createElement('canvas'); cv.width = w; cv.height = w; const g = cv.getContext('2d')!
  g.fillStyle = '#fff'; g.fillRect(0, 0, w, w); g.drawImage(im, cx - s / 2, cy - s / 2, s, s, 0, 0, w, w); return cv
}
// 3D を絵と同じ箱で撮る
function same(v: V, view: string, c: number, z: number, hs: number, w: number, elev = 0, yawOff = 0) {
  const yaw = (view === 'front' ? 0 : view === 'back' ? 180 : 90) + yawOff
  const tgt: [number, number, number] = view === 'side' ? [0, z, -c] : [c, z, 0]
  return shot(V0, w, yaw, elev, 2 * hs, tgt)
}
let V0: V
const W = 2400
async function main() {
  V0 = await variant('look')
  const VF = await variant('flat'), VW = await variant('wire'), VN = await variant('normals'), R2 = await variant('look', 0.2), R4 = await variant('look', 0.4)
  const ref = { front: await img('/art/characters/01-hoshifuru-kirin/ref/stand-front.png'), side: await img('/art/characters/01-hoshifuru-kirin/ref/stand-side.png'), back: await img('/art/characters/01-hoshifuru-kirin/ref/stand-back.png') }
  const check = Q.get('check') ? await (await fetch(Q.get('check')!)).json() as { title: string; items: [string, string, string][]; notes: string[] } : null
  for (const v of [V0, VF, VW, VN, R2, R4]) pose(v, 'idle', 0)
  const cv = document.createElement('canvas'); cv.width = W; cv.height = 7000; const g = cv.getContext('2d')!
  g.fillStyle = '#fffaf2'; g.fillRect(0, 0, W, cv.height)
  let y = 0
  const text = (s: string, x: number, yy: number, size = 22, col = '#5b3a24', bold = false) => { g.font = `${bold ? 'bold ' : ''}${size}px sans-serif`; g.fillStyle = col; g.fillText(s, x, yy) }
  const head = (s: string) => { y += 44; text(s, 24, y, 28, '#7a3e1d', true); y += 14 }
  const tile = (c: HTMLCanvasElement, x: number, lab: string, size: number) => { g.drawImage(c, x, y, size, size); g.strokeStyle = '#e4d6c4'; g.strokeRect(x + 0.5, y + 0.5, size - 1, size - 1); text(lab, x + 6, y + size + 20, 17) }
  text('星降るキリン v2（新しい手順: 顔・角・冠・首の輪・リュック・ベルト・しっぽを消した絵から毛の体、部品は手作りの平らな色、水彩のにじみは測った色をつなぐ頂点の色、きらきらはデカール、ふんわりの見た目）検査シート', 24, 48, 34, '#7a3e1d', true)
  text(Q.get('info') ?? '', 24, 86, 20)
  y = 96
  // 1. 8 方向＋斜め上
  head('1. まわり 8 方向（45° ごと、正面から右回り）＋斜め上（地図の見え方）。待機の最初の姿勢、アプリと同じ見た目')
  const T1 = 252
  ;[0, 45, 90, 135, 180, 225, 270, 315].forEach((a, i) => tile(shot(V0, T1, a, 0, 1.3, [0, 0.58, 0]), 24 + i * (T1 + 8), `${a}°`, T1))
  tile(shot(V0, T1, 30, 40, 1.32, [0, 0.58, 0]), 24 + 8 * (T1 + 8), '斜め上の前（30°・見下ろし 40°）', T1)
  y += T1 + 30
  // 2. 絵と並べる
  head('2. 元の絵と並べる（左 = 絵、まん中 = 3D、右 = 3D を 50% で重ねた形。同じ大きさ・同じ枠）')
  const T2 = 250
  ;(['front', 'side', 'back'] as const).forEach((vw, k) => {
    const x0 = 24 + k * (3 * T2 + 50)
    const a = crop(ref[vw], vw, 0, 0.6, 0.65, T2), b = same(V0, vw, 0, 0.6, 0.65, T2)
    const o = crop(ref[vw], vw, 0, 0.6, 0.65, T2); const og = o.getContext('2d')!; og.globalAlpha = 0.5; og.drawImage(b, 0, 0)
    const nm = { front: '前', side: 'よこ（右がわ）', back: 'うしろ' }[vw]
    tile(a, x0, `絵・${nm}`, T2); tile(b, x0 + T2 + 6, `3D・${nm}`, T2); tile(o, x0 + 2 * (T2 + 6), '重ね', T2)
  })
  y += T2 + 30
  // 3. 近づいた図
  head('3. 近づいた図（それぞれ 左 = 絵の同じ所、右 = 3D）')
  const T3 = 276
  const pairs: [string, HTMLCanvasElement, HTMLCanvasElement][] = [
    ['顔・前', crop(ref.front, 'front', 0, 0.72, 0.15, T3), same(V0, 'front', 0, 0.72, 0.15, T3)],
    ['顔・斜め 35°', crop(ref.front, 'front', 0, 0.72, 0.15, T3), shot(V0, T3, 35, 8, 0.3, [0, 0.72, 0])],
    ['角・星・冠・前', crop(ref.front, 'front', 0, 1.02, 0.15, T3), same(V0, 'front', 0, 1.02, 0.15, T3)],
    ['角・星・冠・よこ', crop(ref.side, 'side', 0, 1.02, 0.15, T3), same(V0, 'side', 0, 1.02, 0.15, T3)],
    ['耳・前（キャラの右）', crop(ref.front, 'front', -0.27, 0.92, 0.1, T3), same(V0, 'front', -0.27, 0.92, 0.1, T3)],
    ['耳・斜め上（キャラの左）', crop(ref.front, 'front', 0.27, 0.92, 0.1, T3), shot(V0, T3, 330, 30, 0.2, [0.28, 0.93, 0])],
    ['首の輪・星・前', crop(ref.front, 'front', 0, 0.56, 0.1, T3), same(V0, 'front', 0, 0.56, 0.1, T3)],
    ['首の輪・よこ', crop(ref.side, 'side', 0, 0.56, 0.12, T3), same(V0, 'side', 0, 0.56, 0.12, T3)],
    ['リュック・うしろ', crop(ref.back, 'back', 0, 0.41, 0.19, T3), same(V0, 'back', 0, 0.41, 0.19, T3)],
    ['リュック・よこ（右）', crop(ref.side, 'side', 0.2, 0.41, 0.19, T3), same(V0, 'side', 0.2, 0.41, 0.19, T3)],
    ['リュック・よこ（左）', crop(ref.back, 'back', 0.15, 0.41, 0.19, T3), shot(V0, T3, 270, 5, 0.38, [0, 0.41, -0.2])],
    ['月・コンパス・引き手', crop(ref.back, 'back', -0.12, 0.43, 0.07, T3), shot(V0, T3, 120, 10, 0.14, [-0.15, 0.43, -0.25])],
    ['ベルトの端 斜め後ろ 45°（右）', crop(ref.back, 'back', 0, 0.38, 0.2, T3), shot(V0, T3, 135, 12, 0.42, [0, 0.38, -0.1])],
    ['ベルトの端 斜め後ろ 45°（左）', crop(ref.back, 'back', 0, 0.38, 0.2, T3), shot(V0, T3, 225, 12, 0.42, [0, 0.38, -0.1])],
    ['ベルトの端・よこ（右）', crop(ref.side, 'side', 0.02, 0.36, 0.12, T3), same(V0, 'side', 0.02, 0.36, 0.12, T3)],
    ['ベルトの端・よこ（左）', crop(ref.side, 'side', 0.02, 0.36, 0.12, T3), shot(V0, T3, 270, 0, 0.24, [0, 0.36, -0.02])],
    ['肩ベルト・バックル・前', crop(ref.front, 'front', 0, 0.44, 0.14, T3), same(V0, 'front', 0, 0.44, 0.14, T3)],
    ['金の星（角）', crop(ref.front, 'front', 0.15, 1.1, 0.07, T3), same(V0, 'front', 0.15, 1.1, 0.07, T3)],
    ['金の星（ワッペン・リュックのよこ）', crop(ref.back, 'back', -0.05, 0.49, 0.06, T3), shot(V0, T3, 200, 10, 0.14, [-0.05, 0.48, -0.3])],
    ['手のひづめ・前', crop(ref.front, 'front', -0.27, 0.29, 0.07, T3), same(V0, 'front', -0.27, 0.29, 0.07, T3)],
    ['足のひづめ・前', crop(ref.front, 'front', 0, 0.06, 0.12, T3), same(V0, 'front', 0, 0.06, 0.12, T3)],
    ['しっぽ・よこ', crop(ref.side, 'side', 0.27, 0.22, 0.1, T3), same(V0, 'side', 0.27, 0.22, 0.1, T3)],
    ['しっぽ・うしろ', crop(ref.back, 'back', 0, 0.22, 0.1, T3), same(V0, 'back', 0, 0.22, 0.1, T3)],
    ['首の後ろ（見上げ）', crop(ref.back, 'back', 0, 0.58, 0.1, T3), shot(V0, T3, 180, -20, 0.22, [0, 0.58, -0.15])],
  ]
  pairs.forEach(([lab, a, b], i) => {
    if (i > 0 && i % 4 === 0) y += T3 + 34
    const x0 = 24 + (i % 4) * (2 * T3 + 30)
    tile(a, x0, '', T3); tile(b, x0 + T3 + 4, lab, T3)
  })
  y += T3 + 30
  // 4. 見え方の確認
  head('4. 見え方の確認（線・色だけ・面の向き（裏はオレンジ）・実際の大きさ・ふちの光の強さ 3 案）')
  const T4 = 252
  const small = (px: number) => { const s = shot(V0, px, 30, 40, 1.32, [0, 0.58, 0]); const c = document.createElement('canvas'); c.width = T4; c.height = T4; const cg = c.getContext('2d')!; cg.fillStyle = '#fff'; cg.fillRect(0, 0, T4, T4); cg.imageSmoothingEnabled = false; cg.drawImage(s, 0, 0, T4, T4); return c }
  const row4: [HTMLCanvasElement, string][] = [
    [shot(VW, T4, 30, 20, 1.3, [0, 0.58, 0]), '線（全体）'], [shot(VW, T4, 160, 15, 0.45, [0, 0.41, -0.15]), '線（リュック）'], [shot(VW, T4, 120, 10, 0.3, [0, 0.22, -0.25]), '線（しっぽ）'],
    [shot(VF, T4, 0, 0, 1.3, [0, 0.58, 0]), '色だけ（光なし）・前'], [shot(VF, T4, 180, 0, 1.3, [0, 0.58, 0]), '色だけ・うしろ'], [shot(VN, T4, 30, 20, 1.3, [0, 0.58, 0]), '面の向き・前'], [shot(VN, T4, 200, 20, 1.3, [0, 0.58, 0]), '面の向き・後ろ'],
    [small(40), '実寸 40px（拡大）'], [small(16), '実寸 16px（拡大）'],
  ]
  row4.forEach(([c, lab], i) => tile(c, 24 + i * (T4 + 8), lab, T4))
  y += T4 + 34
  ;([[R2, 'ふちの光 0.20'], [V0, 'ふちの光 0.30（今）'], [R4, 'ふちの光 0.40']] as [V, string][]).forEach(([v, lab], i) => tile(shot(v, T4, 30, 10, 0.8, [0, 0.72, 0]), 24 + i * (T4 + 8), lab, T4))
  y += T4 + 34
  // 5. 動き
  head('5. 動きの大きいコマ（斜め上の前・後ろ。しっぽ・耳の骨が動く）')
  const mv: [string, number, number, number, string][] = [['walk', 0, 30, 30, '歩き 0'], ['walk', 0.5, 30, 30, '歩き 1/2'], ['run', 0.15, 30, 30, '走り 1/4'], ['joy', 0.35, 30, 30, 'うれしい（耳が上）'], ['idle', 0.8, 0, 10, '待機（左耳ぴくっ）'], ['walk', 0.25, 160, 25, 'しっぽ 右へ'], ['walk', 0.75, 160, 25, 'しっぽ 左へ'], ['run', 0.3, 200, 25, '走り・後ろ（しっぽ下げ）'], ['run', 0.1, 90, 5, '走り・右横（耳が後ろ）']]
  mv.forEach(([an, t, yaw, el, lab], i) => { pose(V0, an, t, an === 'joy' ? 3 : 0); tile(shot(V0, T4, yaw, el, 1.35, [0, 0.6, 0]), 24 + i * (T4 + 8), lab, T4) })
  pose(V0, 'idle', 0)
  y += T4 + 34
  // 6. 欠陥のチェック
  if (check) {
    head(check.title)
    const col = (W - 72) / 2; const rows = Math.ceil(check.items.length / 2)
    check.items.forEach(([grp, q, a], i) => {
      const x = 24 + (i >= rows ? col + 24 : 0); const yy = y + 26 + (i % rows) * 30
      const ok = a.startsWith('なし') || a.startsWith('OK') || a.startsWith('合格')
      text(grp, x, yy, 18, '#8a6a50'); text(q, x + 120, yy, 19); text(a, x + 640, yy, 19, ok ? '#2f7a3a' : '#b5402a', true)
    })
    y += 26 + rows * 30 + 10
    for (const n of check.notes) { y += 28; text('・' + n, 24, y, 19) }
  }
  y += 30
  const out = document.createElement('canvas'); out.width = W; out.height = y; out.getContext('2d')!.drawImage(cv, 0, 0)
  await save('sheet', out.toDataURL('image/png'))
}
main().then(() => { document.body.dataset.ready = '1' }).catch((e) => { document.body.dataset.ready = '1'; console.error(String(e?.stack ?? e)) })
