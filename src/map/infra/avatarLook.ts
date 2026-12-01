// アバターの「ふんわり」の見た目（2026-12-01。docs/superpowers/specs/2026-12-01-avatar-pipeline-research.md の 5 節 A+B+C+D）。
// glb の材質の extras に mogumoLook（'fur' | 'face' | 'parts'）があるときだけ使う。無いキャラ（男の子・女の子・キリン）は今までどおり。
// - 毛（fur）: やわらかい 4 段のトゥーン＋かげをあたたかい色に＋ふちのふわっとした光（フレネル）＋こまかい毛の法線（弱く）
// - 顔（face）: 毛と同じ。ただし法線は入れない（目をきれいに保つ）
// - 手で作った部品（parts）: トゥーンの段だけ（にじませない）
import * as THREE from 'three'

export type AvatarLook = 'fur' | 'face' | 'parts'

export const FLUFFY = {
  ramp: [0.6, 0.78, 0.92, 1.0], // トゥーンの 4 段の明るさ（光の向きの −1〜1 を 4 つに分ける）
  warm: [1.04, 0.99, 0.96], // かげの色の寄せ方（parts.md の毛 #e6bca2 → かげ #c0957c の色の比を、明るさ 1 にそろえたもの）
  rim: 0.3, // ふちの光の強さ（オーナーに 0.20・0.30・0.40 を見せて選ぶ）
  rimPow: 2.5,
  rimColor: '#fff0e0',
  furRepeat: 6, // 毛の法線のタイルの数
  furScale: 0.15, // 毛の法線の強さ（小さい表示でざらつかないよう弱く）
  // 明るさの合わせ: 昼の光（空 2.2＋日 2.4）でいちばん明るい面が、絵の色（parts.md の毛 #e6bca2）になるように。
  // トゥーンはかげの面も明るいので、そのままだと白っぽく飛んだ（2026-12-01 測定: 毛の中央の明るさ 0.82、絵は 0.77）
  exposure: 0.79,
}

let rampTex: THREE.DataTexture | null = null
function ramp(): THREE.DataTexture {
  if (rampTex) return rampTex
  const d = new Uint8Array(FLUFFY.ramp.length * 4)
  FLUFFY.ramp.forEach((v, i) => d.set([Math.round(v * 255), Math.round(v * 255), Math.round(v * 255), 255], i * 4))
  const t = new THREE.DataTexture(d, FLUFFY.ramp.length, 1)
  t.magFilter = t.minFilter = THREE.NearestFilter // three の決まり: 段をぼかさない
  t.generateMipmaps = false
  t.needsUpdate = true
  return (rampTex = t)
}

let furTex: THREE.DataTexture | null = null
// こまかい毛の法線（256px、端がつながるタイル）。乱数の格子をならした高さ → 法線
function furNormal(): THREE.DataTexture {
  if (furTex) return furTex
  const N = 256
  let s = 12345
  const rnd = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296)
  let h = new Float32Array(N * N).map(() => rnd())
  const at = (a: Float32Array, x: number, y: number) => a[((y + N) % N) * N + ((x + N) % N)]!
  for (let pass = 0; pass < 2; pass++) {
    const b = new Float32Array(N * N)
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      // 縦に少し長いならし（毛の流れ）
      b[y * N + x] = (at(h, x, y) * 2 + at(h, x - 1, y) + at(h, x + 1, y) + at(h, x, y - 1) * 1.5 + at(h, x, y + 1) * 1.5) / 7
    }
    h = b
  }
  const d = new Uint8Array(N * N * 4)
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const dx = (at(h, x + 1, y) - at(h, x - 1, y)) * 6
    const dy = (at(h, x, y + 1) - at(h, x, y - 1)) * 6
    const l = Math.hypot(dx, dy, 1)
    d.set([((-dx / l) * 0.5 + 0.5) * 255, ((-dy / l) * 0.5 + 0.5) * 255, ((1 / l) * 0.5 + 0.5) * 255, 255], (y * N + x) * 4)
  }
  const t = new THREE.DataTexture(d, N, N)
  t.wrapS = t.wrapT = THREE.RepeatWrapping
  t.repeat.set(FLUFFY.furRepeat, FLUFFY.furRepeat)
  t.magFilter = THREE.LinearFilter
  t.minFilter = THREE.LinearMipmapLinearFilter
  t.generateMipmaps = true
  t.needsUpdate = true
  return (furTex = t)
}

// 材質の extras（GLTFLoader が userData に入れる）を見て、ふんわりの材質を作る。対象でなければ null
export function avatarLookMaterial(src: THREE.MeshStandardMaterial, rim = FLUFFY.rim): THREE.MeshToonMaterial | null {
  const look = (src.userData as { mogumoLook?: string }).mogumoLook
  if (look !== 'fur' && look !== 'face' && look !== 'parts') return null
  const m = new THREE.MeshToonMaterial({ name: src.name, map: src.map, color: src.color, gradientMap: ramp(), side: src.side, alphaTest: src.alphaTest }) // alphaTest: 切り抜きの絵（ねこのいちご柄・あみ）。ほかのキャラは 0 のまま
  if (look === 'fur') {
    m.normalMap = furNormal()
    m.normalScale.set(FLUFFY.furScale, FLUFFY.furScale)
  }
  const parts = look === 'parts' // 手で作った部品: 段と明るさの合わせだけ（かげの色・ふちの光は入れない）
  const warm = parts ? new THREE.Vector3(1, 1, 1) : new THREE.Vector3(...FLUFFY.warm)
  const rimColor = new THREE.Color(FLUFFY.rimColor)
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uWarm = { value: warm }
    sh.uniforms.uRimColor = { value: rimColor }
    sh.uniforms.uRim = { value: parts ? 0 : rim }
    sh.uniforms.uExposure = { value: FLUFFY.exposure }
    sh.uniforms.uRimPow = { value: FLUFFY.rimPow }
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 uWarm;\nuniform vec3 uRimColor;\nuniform float uRim;\nuniform float uRimPow;\nuniform float uExposure;')
      .replace(
        '#include <opaque_fragment>',
        `{
          const vec3 LUM = vec3(0.299, 0.587, 0.114);
          // いちばん明るい所の明るさ（空の光＋日の光）。昼も夜も、それに対する割合で「かげ」を決める
          float litMax = 0.0;
          #if NUM_HEMI_LIGHTS > 0
            litMax += dot(hemisphereLights[0].skyColor, LUM);
          #endif
          #if NUM_DIR_LIGHTS > 0
            litMax += dot(directionalLights[0].color, LUM);
          #endif
          litMax = max(litMax * RECIPROCAL_PI, 1e-4);
          float base = max(dot(diffuseColor.rgb, LUM), 1e-4);
          float rel = dot(outgoingLight, LUM) / (base * litMax);
          outgoingLight *= mix(uWarm, vec3(1.0), smoothstep(0.8, 0.97, rel)); // かげはあたたかい色に
          float fr = pow(1.0 - clamp(dot(normalize(normal), normalize(vViewPosition)), 0.0, 1.0), uRimPow);
          vec3 rimC = uRimColor / max(dot(uRimColor, LUM), 1e-4) * (base * litMax); // その所のいちばん明るい色にクリームを少し
          outgoingLight = mix(outgoingLight, rimC, uRim * fr); // ふちがふわっと明るい
          outgoingLight *= uExposure;
        }
        #include <opaque_fragment>`,
      )
  }
  m.customProgramCacheKey = () => `mogumo-${look}-${parts ? 0 : rim}`
  return m
}
