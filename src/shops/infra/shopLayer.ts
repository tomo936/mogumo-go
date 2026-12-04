// お店の建物（19種の glb）。種類ごとに初めて要るときに読み、同じ種類はインスタンス描画で使い回す
import * as THREE from 'three'
import { gltfLoader } from '../../lib/gltf.ts'
import type { CustomLayerInterface, Map as MapLibreMap } from 'maplibre-gl'
import { localFrame } from '../../map/domain/geo.ts'
import type { LatLng } from '../../map/domain/geo.ts'
import type { ShopKind } from '../domain/shop.ts'
import { addSeeThrough, resetSeeVariants, seeEpoch, seeHits, setSeeThrough, threeLayer } from '../../lib/threeLayer.ts'
import { pickShop } from './pickShop.ts'
import { MODEL_SCALE } from '../config.ts'
import { isNight, onPhase } from '../../daynight/infra/phase.ts'
import { GLOW_SCALE, glowMesh, lightUp, makeLights } from '../../daynight/infra/nightLook.ts'
import { cull } from './instanceCull.ts'
import type { CullGroup } from './instanceCull.ts'

// 地図に置く建物1つ。1軒の店は model がその種類・shopIds が [id]。
// ビル（同じ建物の複数の店）は model 'building'・id 'bldg:<先頭の店 id>'・shopIds に全員
// light: 遠くの店は軽い模型（assets/shops/lod/）で描く
export type ModelName = ShopKind | 'building'
export type PlacedShop = { id: string; model: ModelName; shopIds: string[]; lat: number; lng: number; facingDeg: number; sizeM: number; light?: boolean }

const URLS = import.meta.glob<string>('../../assets/shops/*.glb', { query: '?url', import: 'default' })
const LOD_URLS = import.meta.glob<string>('../../assets/shops/lod/*.glb', { query: '?url', import: 'default' })
// 読み込む模型の見分け（詳しい版は種類の名前、軽い版は 'lod:' を付ける）
type ModelKey = ModelName | `lod:${ModelName}`
const keyOf = (s: PlacedShop): ModelKey => (s.light ? `lod:${s.model}` : s.model)
const urlOf = (key: ModelKey) => (key.startsWith('lod:') ? LOD_URLS[`../../assets/shops/lod/${key.slice(4)}.glb`] : URLS[`../../assets/shops/${key}.glb`])

// 読み込んだ模型: 部品ごとの形・材質と、模型の根元からの行列
type Part = { geo: THREE.BufferGeometry; mat: THREE.Material | THREE.Material[]; local: THREE.Matrix4 }
type Model = { parts: Part[]; unit: number; bound: THREE.Sphere } // unit: 模型の幅（東西・南北の大きい方）。bound: 模型が収まる球

// id: 地図の層の名前（晴れた所の店と、霧の中の近い店で2つ作る）
export function createShopLayer(id: string, sinkM = 0): CustomLayerInterface & {
  setShops(shops: PlacedShop[]): void
  pick(point: { x: number; y: number }, strict?: boolean): string[] | null
  rayPick(point: { x: number; y: number }): { distance: number; ids: string[]; at: LatLng } | null // 実際の模型に当たった手前の店（distance は m。層をまたいで比べる）
} {
  let scene: THREE.Scene | null = null
  let map: MapLibreMap | null = null
  const models = new Map<ModelKey, Model | null>() // null = 読み込み中か失敗
  let meshes: THREE.InstancedMesh[] = []
  let groups: CullGroup<PlacedShop>[] = [] // 種類ごと。描く直前に画面に入る軒だけに詰める
  let seenEpoch = -1 // 透けを最後に判定したときの seeEpoch と groups
  let seenGroups: CullGroup<PlacedShop>[] | null = null
  const frustum = new THREE.Frustum()
  const viewProj = new THREE.Matrix4()
  let shops: PlacedShop[] = []
  let origin: LatLng | null = null

  let lights: ReturnType<typeof makeLights> | null = null
  let stopPhase: (() => void) | null = null
  // 模型のまとまり（種類×部品）の器は使い回す。詳しい模型が 1 軒変わるたびに全部作り直していて、新宿で動かすとカクついた（2026-11-24）。
  // 足りなくなったときだけ 1.5 倍の大きさで作り直す
  const pool = new Map<string, THREE.InstancedMesh>()
  const meshFor = (key: string, part: Part, n: number): THREE.InstancedMesh => {
    const have = pool.get(key)
    if (have && have.instanceMatrix.count >= n) return have
    have?.dispose()
    const made = new THREE.InstancedMesh(part.geo, part.mat, Math.max(4, Math.ceil(n * 1.5)))
    pool.set(key, made)
    return made
  }
  const clear = () => {
    for (const m of meshes) {
      scene?.remove(m)
      if (!m.userData.pooled) m.dispose() // 使い回す器は捨てない（足元の光だけ毎回作る）
    }
    meshes = []
    groups = []
  }
  const allMats = () => [...models.values()].flatMap((md) => md?.parts.flatMap((p) => (Array.isArray(p.mat) ? p.mat : [p.mat])) ?? [])

  const load = (kind: ModelKey) => {
    const url = urlOf(kind)
    models.set(kind, null)
    if (!url) return
    url()
      .then((u) => gltfLoader().loadAsync(u))
      .then((gltf) => {
        const parts: Part[] = []
        gltf.scene.updateMatrixWorld(true)
        gltf.scene.traverse((o) => {
          const mesh = o as THREE.Mesh
          if (!mesh.isMesh) return
          const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material]
          for (const m of mats) {
            ;(m as THREE.MeshStandardMaterial).envMapIntensity = 0 // 試作どおりマット
            if (sinkM > 0) addSeeThrough(m, sinkM) // 霧の中の近い店は下を雲に沈める（いつも半透明。数軒だけ）
          }
          lightUp(mats, isNight()) // 夜は窓・提灯を強く光らせる（A14）
          parts.push({ geo: mesh.geometry, mat: mesh.material, local: mesh.matrixWorld.clone() })
        })
        const box = new THREE.Box3().setFromObject(gltf.scene)
        const unit = Math.max(box.max.x - box.min.x, box.max.z - box.min.z) || 1
        models.set(kind, { parts, unit, bound: box.getBoundingSphere(new THREE.Sphere()) })
        build()
      })
      .catch(() => {}) // 読めなかった種類は出さない
  }

  // 描く模型: 欲しい方（詳しい・軽い）がまだ読めていなければ、もう片方が読めていればそれで代わりに出す（空白にしない）
  const drawnKey = (s: PlacedShop): ModelKey | null => {
    const want = keyOf(s)
    if (models.get(want)) return want
    const other: ModelKey = s.light ? s.model : `lod:${s.model}`
    return models.get(other) ? other : null
  }
  // 大きさの基準の幅: 同じ種類なら詳しい版の幅を両方に使う（切りかえで大きさが跳ねないように）。まだ読めていなければ軽い版の幅
  const unitOf = (model: ModelName) => (models.get(model) ?? models.get(`lod:${model}`))!.unit

  const build = () => {
    clear()
    if (!scene || !origin) return
    const frame = localFrame(origin)
    const byKind = new Map<ModelKey, PlacedShop[]>()
    for (const s of shops) {
      if (!models.has(keyOf(s))) load(keyOf(s))
      const key = drawnKey(s)
      if (!key) continue
      const list = byKind.get(key)
      if (list) list.push(s)
      else byKind.set(key, [s])
    }
    const m = new THREE.Matrix4()
    const q = new THREE.Quaternion()
    const v = new THREE.Vector3()
    const sc = new THREE.Vector3()
    const up = new THREE.Vector3(0, 1, 0)
    for (const [kind, list] of byKind) {
      const model = models.get(kind)!
      // 1軒ずつの置き方（m）。正面（模型の +z）を facingDeg（北0・時計回り）へ向ける
      const place = list.map((s) => {
        const p = frame.to(s)
        const k = (s.sizeM * (MODEL_SCALE[s.model] ?? 1)) / unitOf(s.model) // 種類ごとの縮尺（バーは 78%。config.ts）
        return new THREE.Matrix4().compose(
          v.set(p.x, 0, -p.y),
          q.setFromAxisAngle(up, Math.PI - THREE.MathUtils.degToRad(s.facingDeg)),
          sc.set(k, k, k),
        )
      })
      const g: CullGroup<PlacedShop> = { meshes: [], full: [], spheres: place.map((pm) => model.bound.clone().applyMatrix4(pm)), items: list, shown: '' }
      for (const [pi, part] of model.parts.entries()) {
        const inst = meshFor(`${kind}#${pi}`, part, list.length)
        inst.userData.pooled = true
        inst.count = list.length
        const full = place.map((pm) => new THREE.Matrix4().multiplyMatrices(pm, part.local))
        full.forEach((fm, i) => inst.setMatrixAt(i, fm))
        inst.instanceMatrix.needsUpdate = true // 使い回した器は、書き換えたことを知らせる
        inst.userData.shops = list // 当たった instanceId から店を引く（描く直前に詰めたら詰めた並び）
        inst.computeBoundingSphere()
        scene.add(inst)
        meshes.push(inst)
        g.meshes.push(inst)
        g.full.push(full)
      }
      groups.push(g)
    }
    // 夜: お店の足元に暖かい光のたまり（A14。形と材質は使い回すので、外すときは InstancedMesh だけ捨てる）
    const lit = shops.filter((s) => drawnKey(s))
    if (isNight() && lit.length) {
      const glow = glowMesh(lit.length)
      lit.forEach((s, i) => {
        const p = frame.to(s)
        const k = s.sizeM * GLOW_SCALE
        glow.setMatrixAt(i, m.compose(v.set(p.x, 0.15, -p.y), q.identity(), sc.set(k, 1, k)))
      })
      glow.computeBoundingSphere()
      scene.add(glow)
      meshes.push(glow)
    }
    map?.triggerRepaint()
  }

  const layer = threeLayer({
    id,
    onAdd(sc, mp) {
      scene = sc
      map = mp
      // 試作どおりの光（空の光＋太陽）。夜は月明かり（A14）
      lights = makeLights(sc, isNight())
      stopPhase = onPhase((n) => {
        lights?.apply(n)
        lightUp(allMats(), n)
        resetSeeVariants() // 透けの写しは夜の光り方を持っていないので作り直す（lib/threeLayer.ts）
        build() // 足元の光を出す／消す
      })
      build()
    },
    onRemove() {
      stopPhase?.()
      stopPhase = null
      clear()
      for (const m of pool.values()) m.dispose()
      pool.clear()
      for (const md of models.values()) {
        for (const p of md?.parts ?? []) {
          p.geo.dispose()
          for (const mt of Array.isArray(p.mat) ? p.mat : [p.mat]) mt.dispose()
        }
      }
      models.clear()
      scene = null
      map = null
    },
    origin: () => (meshes.length ? origin : null),
    beforeRender(camera) {
      viewProj.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
      frustum.setFromProjectionMatrix(viewProj)
      // キャラの丸にかかる手前の店がある種類だけ、透けの材質にする（lib/threeLayer.ts）。丸かカメラか店が変わったときだけ判定する
      const judge = sinkM === 0 && (seeEpoch.n !== seenEpoch || groups !== seenGroups)
      seenEpoch = seeEpoch.n
      seenGroups = groups
      for (const g of groups) {
        cull(g, frustum)
        if (!judge) continue
        const hit = g.spheres.some((s) => seeHits(camera, s))
        for (const mesh of g.meshes) setSeeThrough(mesh, hit)
      }
    },
  })

  return {
    ...layer,
    setShops(next) {
      shops = next
      origin = next.length ? { lat: next[0].lat, lng: next[0].lng } : null
      build()
    },
    // 実際の模型の形に当たった店（手前にあるものが勝つ）。外れたら null
    rayPick(point) {
      const h = layer.hit(point)
      const list = h?.object.userData.shops as PlacedShop[] | undefined
      const s = h && list && h.instanceId !== undefined ? list[h.instanceId] : undefined
      return h && s ? { distance: h.distance, ids: s.shopIds, at: { lat: s.lat, lng: s.lng } } : null // at: その建物の模型の場所（カメラを寄せる先）
    },
    // 画面の点で押された建物の店の id（ビルなら全員。建物が出ているものだけ）
    pick(point, strict = false) {
      if (!map) return null
      const m = map
      const drawn = shops.filter((s) => drawnKey(s))
      return pickShop(drawn, point, (p) => m.project([p.lng, p.lat]), strict)?.shopIds ?? null
    },
  }
}
