import { describe, expect, it } from 'vitest'
import * as THREE from 'three'
import { avatarLookMaterial } from './avatarLook.ts'

const std = (look?: string) => {
  const m = new THREE.MeshStandardMaterial({ name: 'x' })
  if (look) m.userData.mogumoLook = look
  return m
}

describe('avatarLookMaterial', () => {
  it('extras が無い材質はそのまま（ほかのキャラは変えない）', () => {
    expect(avatarLookMaterial(std())).toBeNull()
    expect(avatarLookMaterial(std('other'))).toBeNull()
  })
  it('毛はトゥーン＋4 段のならし（近い画素のまま）＋毛の法線＋ふちの光', () => {
    const m = avatarLookMaterial(std('fur'))!
    expect(m).toBeInstanceOf(THREE.MeshToonMaterial)
    expect(m.gradientMap!.image.width).toBe(4)
    expect(m.gradientMap!.magFilter).toBe(THREE.NearestFilter)
    expect(m.normalMap).not.toBeNull()
    expect(m.customProgramCacheKey()).toContain('fur')
  })
  it('顔は法線を入れない・手で作った部品は段だけ', () => {
    expect(avatarLookMaterial(std('face'))!.normalMap).toBeNull()
    const p = avatarLookMaterial(std('parts'))!
    expect(p.normalMap).toBeNull()
    const sh = { uniforms: {} as Record<string, { value: unknown }>, fragmentShader: '#include <common>\n#include <opaque_fragment>', vertexShader: '' }
    p.onBeforeCompile(sh as never, null as never)
    expect(sh.uniforms.uRim!.value).toBe(0)
  })
})
