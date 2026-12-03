// 自分の位置に、3D の男の子（骨組みと動きのある GLB）を立てる。店の模型と同じ地図の3D層を使う。
// 大きさは地図の上で固定（引けば小さく、寄れば大きく）。動きは速さで 待機・歩き・走り、窓口 express('happy') でうれしい。
import * as THREE from 'three'
import { gltfLoader } from '../../lib/gltf.ts'
import type { Map as MapLibreMap } from 'maplibre-gl'
import { threeLayer } from '../../lib/threeLayer.ts'
import { AVATAR_FADE_S, AVATAR_JOY_PLAYS } from '../config.ts'
import {
  BLINK_TOTAL_MS, FACE_HAPPY, avatarHeightMeters, blinkFrame, initialMotion, joyDurationMs, nextBlinkDelay, playbackRate, stepMotion,
} from '../domain/avatar3d.ts'
import type { FaceFrame, MotionState } from '../domain/avatar3d.ts'
import { isNight, onPhase } from '../../daynight/infra/phase.ts'
import { makeLights } from '../../daynight/infra/nightLook.ts'
import { avatarLookMaterial } from './avatarLook.ts'
import type { LatLng } from '../domain/geo.ts'

// 使うキャラだけ遅れて読む（URL だけ持ち、ファイルは読み込むときに取りに行く）
const AVATARS = import.meta.glob<string>('../../assets/characters/*/avatar.glb', { query: '?url', import: 'default', eager: true }) as Record<string, string>
// 3D があるキャラ: src/assets/characters/<番号>/avatar.glb（2026-11-17 ガチャでキャラを替えられるようにした）
export const hasAvatarModel = (id: number) => `../../assets/characters/${id}/avatar.glb` in AVATARS
export const avatarModelUrl = (id: number): string | undefined => AVATARS[`../../assets/characters/${id}/avatar.glb`]

// 読んだ模型の材質を整える（地図とキャラ一覧の 3D で共通）。顔のテクスチャ（4 こまの横並び）を返す
export function prepareAvatarScene(scene: THREE.Object3D): THREE.Texture | null {
  let face: THREE.Texture | null = null
  scene.traverse((o) => {
    const mesh = o as THREE.Mesh
    if (!mesh.isMesh) return
    mesh.frustumCulled = false // 骨で動く形は、元の箱のままだと画面の端で消えることがある
    for (const m of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) {
      const std = m as THREE.MeshStandardMaterial
      std.envMapIntensity = 0 // 店の模型と同じマットな見た目
      // ファイルに金属っぽさの値が無いと、glTF の決まりで「金属（1）」になり、映す景色が無いので真っ黒になる。
      // 布や肌なので、金属っぽさ 0 にする（2026-11-10 黒く見えた原因）。粗さはファイルの値（0.9）のまま
      std.metalness = 0
      if (std.map) {
        std.map.colorSpace = THREE.SRGBColorSpace
        std.map.anisotropy = 8 // 撮影ページと同じ（端末の上限を超える分は three が抑える）
      }
      if (std.name === 'face') face = std.map
    }
    // ふんわりの見た目（材質の extras に mogumoLook があるキャラだけ。avatarLook.ts）
    const looks = (Array.isArray(mesh.material) ? mesh.material : [mesh.material]).map(
      (m) => avatarLookMaterial(m as THREE.MeshStandardMaterial) ?? m,
    )
    mesh.material = Array.isArray(mesh.material) ? looks : looks[0]!
  })
  return face
}

export type Expression = 'happy'

export function createAvatarModel(map: MapLibreMap, initialId: number) {
  let characterId = initialId
  let added = false
  let loadSeq = 0 // 途中でキャラを替えたら、前の読み込みの結果は捨てる
  const holder = new THREE.Group() // 位置・向き・大きさ（シーンの原点＝自分の位置、単位は m）。模型は身長 1
  holder.matrixAutoUpdate = false
  let ready = false
  let pose: { pos: LatLng } | null = null

  let mixer: THREE.AnimationMixer | null = null
  const actions = new Map<string, THREE.AnimationAction>()
  let face: THREE.Texture | null = null
  let motion: MotionState = initialMotion
  let playing: THREE.AnimationAction | null = null // 今いちばん前に出している動き
  let joyUntil: number | null = null // うれしいが終わる時刻（performance.now の ms）
  let joyWanted = false // 読み込み前に呼ばれた分は捨てる（遅れて喜ばない）
  let blinkAt: number | null = null // 次のまばたきを始める時刻
  let blinkStart: number | null = null

  const fadeTo = (next: THREE.AnimationAction | undefined) => {
    if (!next || next === playing) return
    next.reset().setEffectiveWeight(1).fadeIn(AVATAR_FADE_S).play()
    playing?.fadeOut(AVATAR_FADE_S)
    playing = next
  }

  const setFace = (f: FaceFrame) => {
    if (face && face.offset.x !== f / 4) face.offset.x = f / 4
  }


  const unload = () => {
    mixer?.stopAllAction()
    holder.clear()
    mixer = null
    actions.clear()
    face = null
    playing = null
    ready = false
    joyUntil = null
  }
  const load = () => {
    const seq = ++loadSeq
    unload()
    const url = AVATARS[`../../assets/characters/${characterId}/avatar.glb`]
    if (!url) return map.triggerRepaint()
      gltfLoader()
        .loadAsync(url)
        .then((gltf) => {
          if (seq !== loadSeq) return
          face = prepareAvatarScene(gltf.scene)
          holder.add(gltf.scene)
          mixer = new THREE.AnimationMixer(gltf.scene)
          for (const clip of gltf.animations) actions.set(clip.name, mixer.clipAction(clip))
          const joy = actions.get('joy')
          if (joy) {
            joy.setLoop(THREE.LoopRepeat, AVATAR_JOY_PLAYS)
            joy.clampWhenFinished = true // 2 回目の終わりの形のまま、戻りの混ぜを待つ
          }
          playing = actions.get('idle') ?? null
          playing?.play()
          ready = true
          map.triggerRepaint()
        })
        .catch(() => {}) // 読めなければ 2D の絵のまま
  }

  // 駅や大型施設の立体の中でも、足元はいつも地面の高さ。奥行きはふつうに比べ、屋根より下の部分は建物に隠れる
  // （2026-12-03 オーナー「普段と同じ高さでいい」「少しだけ中にあるような感じ」。前の「上に乗る」「全身を手前に描く」はやめた）
  // 足元の影（2026-12-03 オーナー「影の位置が物理的におかしい」）: 地図の 2D の丸は 3D の後から上に描かれ、
  // 建物の向こうでも建物の上に見え、キャラの足にもかぶっていた。3D の中で地面に寝かせた、ふちのぼけた丸にする
  // （建物や手前の雲に隠れるときは隠れる・いつも足の真下・キャラの大きさに合わせる）
  const shadow = makeFootShadow()
  const layer = threeLayer({
    id: 'me-avatar-3d',
    onAdd(scene) {
      const lights = makeLights(scene, isNight()) // 夜は月明かり。まわりと同じ暗さ（A14・2026-11-17 オーナー）
      onPhase((n) => lights.apply(n)) // 地図と同じだけ生きるので、外さない
      scene.add(holder)
      scene.add(shadow)
      added = true
      load()
    },
    onRemove() {
      loadSeq++
      added = false
      unload()
    },
    origin: () => pose?.pos ?? null,
  })

  const q = new THREE.Quaternion()
  const up = new THREE.Vector3(0, 1, 0)
  const zero = new THREE.Vector3()
  const noTurn = new THREE.Quaternion()
  const scale = new THREE.Vector3()
  return {
    layer,
    ready: () => ready,
    // 使うキャラを替える。3D が無いキャラなら ready() が false のまま（2D の絵が出る）
    setCharacter(id: number) {
      if (id === characterId) return
      characterId = id
      if (added) load()
    },
    // 毎コマ（止まっていても）。heading は進む向き（北0・時計回りの度）。正面は模型の +z。speed は m/秒、now は ms
    update(pos: LatLng, headingDeg: number, speedMps: number, dtMs: number, now: number) {
      pose = { pos }
      const h = avatarHeightMeters(map.getZoom(), pos.lat)
      q.setFromAxisAngle(up, Math.PI - (headingDeg * Math.PI) / 180)
      holder.matrix.compose(zero, q, scale.set(h, h, h))
      shadow.matrix.compose(zero, noTurn, scale)
      shadow.visible = ready
      motion = stepMotion(motion, speedMps, dtMs)
      if (mixer) {
        if (joyWanted) {
          joyWanted = false
          const joy = actions.get('joy')
          if (joy) {
            if (playing === joy) joy.reset().play() // 喜んでいる最中にもう一度: 頭から
            else fadeTo(joy)
            joyUntil = now + joyDurationMs(joy.getClip().duration, AVATAR_JOY_PLAYS)
          }
        }
        if (joyUntil !== null && now >= joyUntil) joyUntil = null
        if (joyUntil === null) fadeTo(actions.get(motion.shown))
        for (const m of ['walk', 'run'] as const) actions.get(m)?.setEffectiveTimeScale(playbackRate(m, speedMps))
        mixer.update(Math.min(dtMs, 100) / 1000) // 裏に回って戻った直後の大きな飛びは詰める
        // 顔: うれしいの間はうれしい顔（まばたきしない）。ほかは 2〜6 秒ごとに自動でまばたき
        if (joyUntil !== null) {
          setFace(FACE_HAPPY)
          blinkStart = null
          blinkAt = null
        } else {
          if (blinkAt === null) blinkAt = now + nextBlinkDelay(Math.random())
          if (blinkStart === null && now >= blinkAt) blinkStart = now
          if (blinkStart !== null && now - blinkStart >= BLINK_TOTAL_MS) {
            blinkStart = null
            blinkAt = now + nextBlinkDelay(Math.random())
          }
          setFace(blinkStart === null ? 0 : blinkFrame(now - blinkStart))
        }
      }
      map.triggerRepaint()
    },
    // 表情の窓口。'happy' = うれしいの動き（0.8 秒 × 2 回）＋うれしい顔。そのあと今の速さの動きへ戻る
    express(kind: Expression) {
      if (kind === 'happy' && ready) joyWanted = true
    },
  }
}

// 足元の影: 身長 1 の模型に合わせた半径 SHADOW_R の丸（中心が濃く、ふちへやわらかく消える）。地面からわずかに浮かせて、ちらつかせない。
// 大きいと、後ろ半分が体に隠れて前半分だけ見え「足の手前にずれた」ように見える（2026-12-03）。足の幅に近い大きさにする
const SHADOW_R = 0.2
function makeFootShadow(): THREE.Mesh {
  const c = document.createElement('canvas')
  c.width = c.height = 64
  const g = c.getContext('2d')
  if (g) {
    const grad = g.createRadialGradient(32, 32, 0, 32, 32, 32)
    grad.addColorStop(0, 'rgba(31,42,55,0.5)')
    grad.addColorStop(0.45, 'rgba(31,42,55,0.4)')
    grad.addColorStop(0.75, 'rgba(31,42,55,0.15)')
    grad.addColorStop(1, 'rgba(31,42,55,0)')
    g.fillStyle = grad
    g.fillRect(0, 0, 64, 64)
  }
  const geo = new THREE.PlaneGeometry(SHADOW_R * 2, SHADOW_R * 2)
  geo.rotateX(-Math.PI / 2)
  geo.translate(0, 0.004, 0)
  const mat = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false })
  const m = new THREE.Mesh(geo, mat)
  m.matrixAutoUpdate = false
  m.renderOrder = -1
  m.visible = false
  return m
}
