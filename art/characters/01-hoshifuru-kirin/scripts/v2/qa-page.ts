// キリン v2 の検査の撮影ページ（くま v2 の qa-page.ts を写して、枠をキリンの背の高さ（角の星まで 1.2）に合わせた）。くま v2 の検査の撮影ページ（アプリと同じ見た目: src の prepareAvatarScene（ふんわりの材質）と、地図と同じ昼の光 makeLights）。
// ?glb=<パス>&what=shots|video&s=名前:yaw:elev:px:見える高さ:x:y:z[:動き:時刻[:顔]]（three の座標: y 上、z 前 +）
// &mode=look（既定、アプリと同じ）|flat（光なしの色だけ）|wire（線）|normals（裏の面をオレンジ）&rim=0.3&bg=%23ffffff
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
makeLights(scene, Q.has('night'))
const cam = new THREE.OrthographicCamera()
const D = Math.PI / 180
let mixer: THREE.AnimationMixer | null = null
const clips: Record<string, THREE.AnimationClip> = {}
let face: THREE.Texture | null = null
let root: THREE.Object3D
let cur: THREE.AnimationAction | null = null
const MODE = Q.get('mode') ?? 'look'

async function load(url: string) {
  const g = await gltfLoader().loadAsync(url)
  root = g.scene
  const rim = Q.get('rim')
  root.traverse((o) => {
    const m = o as THREE.Mesh
    if (!m.isMesh) return
    const s = m.material as THREE.MeshStandardMaterial
    if (Q.get('plain')) s.userData = {} // ふんわり無し（今までの見た目）で比べる
    if (rim) { const l = avatarLookMaterial(s, Number(rim)); if (l) { s.userData = {}; (m as any)._rim = l } } // ふちの光の強さだけ替えて比べる
  })
  face = prepareAvatarScene(root)
  root.traverse((o) => {
    const m = o as any
    if (m._rim) { m._rim.map = (m.material as THREE.MeshStandardMaterial).map; m.material = m._rim }
  })
  root.traverse((o) => {
    const m = o as THREE.Mesh
    if (!m.isMesh) return
    const old = m.material as THREE.MeshToonMaterial
    if (MODE === 'flat') m.material = new THREE.MeshBasicMaterial({ map: old.map, color: old.color, side: THREE.DoubleSide })
    if (MODE === 'wire') m.material = new THREE.MeshBasicMaterial({ color: '#5a4a6a', wireframe: true })
    if (MODE === 'normals') {
      const n = new THREE.MeshLambertMaterial({ color: '#cfcfcf', side: THREE.DoubleSide })
      n.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', 'if (!gl_FrontFacing) outgoingLight = vec3(1.0, 0.45, 0.0);\n#include <opaque_fragment>') }
      m.material = n
    }
  })
  if (MODE === 'wire' || MODE === 'normals') face = null
  scene.add(root)
  for (const c of g.animations) clips[c.name] = c
  mixer = g.animations.length ? new THREE.AnimationMixer(root) : null
}
function pose(anim: string, t: number) {
  if (!mixer || !clips[anim]) return
  const a = mixer.clipAction(clips[anim]!)
  if (cur !== a) { mixer.stopAllAction(); a.play(); cur = a }
  mixer.setTime(t + 1e-4); mixer.update(0); root.updateMatrixWorld(true)
}
function setFace(i: number) { if (face) face.offset.x = i / 4 }
function shot(w: number, h: number, yaw: number, elev: number, vh: number, tgt: THREE.Vector3, bg: string) {
  const dir = new THREE.Vector3(-Math.sin(yaw * D) * Math.cos(elev * D), Math.sin(elev * D), Math.cos(yaw * D) * Math.cos(elev * D))
  const upp = vh / h
  cam.left = -w / 2 * upp; cam.right = w / 2 * upp; cam.top = h / 2 * upp; cam.bottom = -h / 2 * upp; cam.near = -10; cam.far = 10
  cam.position.copy(tgt).add(dir); cam.up.set(0, 1, 0); cam.lookAt(tgt); cam.updateProjectionMatrix()
  renderer.setPixelRatio(1); renderer.setSize(w, h, false); renderer.setClearColor(bg, 1); renderer.render(scene, cam)
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h
  cv.getContext('2d')!.drawImage(renderer.domElement, 0, 0); return cv
}
const BG = Q.get('bg') ?? '#ffffff'
async function shots() {
  for (const spec of (Q.get('s') ?? '').split(';').filter(Boolean)) {
    const [name, yaw, elev, px, vh, x, y, z, anim, t, f] = spec.split(':')
    pose(anim || 'idle', Number(t ?? 0)); setFace(Number(f ?? 0))
    await save(name!, shot(Number(px), Number(px), Number(yaw), Number(elev), Number(vh), new THREE.Vector3(Number(x), Number(y), Number(z)), BG).toDataURL('image/png'))
  }
}
const PERIOD: Record<string, number> = { walk: 1.0, run: 0.6, idle: 3.0, joy: 0.8 }
function blink(t: number) { const d = (t % 3) - 1.5; return d < 0 || d >= 0.15 ? 0 : d < 0.04 ? 1 : d < 0.11 ? 2 : 1 }
// 動画のコマ（30 コマ/秒）: 斜め上の前から 待機・歩き・走り・うれしい、後ろの斜め上から 歩き、左横から 走り。左に 620px、右に実寸 40px・16px（と 4 倍）
async function video() {
  const seq: [string, number, number, number][] = [['idle', 3.0, 30, 40], ['walk', 2.0, 30, 40], ['run', 1.2, 30, 40], ['joy', 1.6, 30, 40], ['walk', 2.0, 150, 30], ['run', 1.2, 270, 10], ['idle', 3.0, 0, 5], ['joy', 1.6, 200, 20]]
  const C = new THREE.Vector3(0, 0.58, 0)
  let n = 0
  for (const [anim, dur, yaw, elev] of seq) {
    for (let i = 0; i < Math.round(dur * 30); i++) {
      const t = i / 30
      pose(anim, t % PERIOD[anim]!); setFace(anim === 'joy' ? 3 : blink(t + 1.4))
      const cv = document.createElement('canvas'); cv.width = 960; cv.height = 640; const g = cv.getContext('2d')!
      g.fillStyle = '#f4efe6'; g.fillRect(0, 0, 960, 640)
      g.drawImage(shot(620, 620, yaw, elev, 1.32, C, '#f4efe6'), 0, 20)
      g.imageSmoothingEnabled = false
      const s40 = shot(44, 44, 30, 40, 1.32, C, '#f4efe6'), s16 = shot(18, 18, 30, 40, 1.32, C, '#f4efe6')
      g.drawImage(s40, 650, 60, 176, 176); g.drawImage(s16, 850, 60, 72, 72); g.drawImage(s40, 670, 300); g.drawImage(s16, 730, 313)
      g.font = '18px sans-serif'; g.fillStyle = '#6b3f26'
      g.fillText(`${anim}  ${yaw === 30 ? '斜め上の前' : yaw === 150 || yaw === 200 ? '斜め上の後ろ（しっぽ）' : yaw === 0 ? '前（耳のぴくっ・まばたき）' : '左横'}`, 10, 22)
      g.font = '14px sans-serif'; g.fillText('40px・16px（4 倍）', 650, 50); g.fillText('実寸', 670, 290)
      await save(`v-${String(n++).padStart(4, '0')}`, cv.toDataURL('image/png'))
    }
  }
}
async function main() {
  await load(Q.get('glb')!)
  if ((Q.get('what') ?? 'shots') === 'video') await video(); else await shots()
  document.body.dataset.ready = '1'
}
main().catch((e) => { document.body.dataset.ready = '1'; console.error(String(e?.stack ?? e)) })
