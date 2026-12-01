# v1_parts.py を作る: ねこの v1_parts.py の道具（材質・grid・box・stube・catmull・quad_decal・shell_decal・clip_shell・仕上げ）を行の範囲で写し、
# うさぎの部品（parts_body.py）をはさむ。ねこの台本は書きかえない。使い方: python3 scripts/make_parts.py
import os, re
H = os.path.dirname(os.path.abspath(__file__))
N = open(os.path.join(H, '../../05-ichigo-milk-neko/scripts/v1_parts.py')).read().split('\n')
L = lambda a, b: N[a - 1:b]   # 1 始まりの行 a〜b
head = '''# うさぎ v1（2026-12-01）: 新しい手順の D・E「手で作る部品・平らな色」。parts.md の 3・9・15〜33 を Blender の形で作る（このファイルは scripts/make_parts.py が作る）。
# 道具はねこの v1_parts.py を写した。色は parts.md の hex（パレット 1 マス = 1 色、投影しない）。しま・肉球・星・ファスナーの歯・つやはデカール（work/decal-atlas.png）。
# 重み: リュック一式 = pack 100%、ベルト・だんご・串 = chest 100%、リボン = head 100%、体の上の殻（耳のピンク・肉球）= いちばん近い体の面の重み。
# 入力 = work/stage4-face.blend。出力 = work/stage4.blend（この後 stage5.py）。使い方: blender -b -P scripts/v1_parts.py -- config.json'''
out = [head] + L(7, 24)
out += ['bm.normal_update()', 'bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update(); bm.faces.index_update()']
out += open(os.path.join(H, 'body_fix.py')).read().split('\n')   # 2026-12-01 修正: 体の形をその場だけ直す（体の点を読む前）
out += L(187, 194)
out += ['# 胴だけ（腕・頭をのぞく）の面: ベルトの道を胴の面に寄せるため',
        'def _arm(p): return (p.x < -0.15 and p.y < 0.0 and 0.27 < p.z < 0.47) or (abs(p.x) > 0.152 and 0.18 < p.z < 0.43)',
        'TORSO = [fv for fv in NOHEAD if not any(_arm(BV[i]) for i in fv)]',
        'BVH_T = BVHTree.FromPolygons(BV, TORSO)']
mat = L(195, 219)
mat[1] = "HEX = dict(pink='faabb7', pink_d='eb9ba8', purple='c191ba', waist='e08fb5', gold='e2af74', gold_d='a07664', mochi='f5e8dc', sauce='782e0e',"
mat[2] = "           amber='c69164', stick='dca986', ribbon='b06743', ribbon_d='8a4a2b', earpink='f2b8b6', chain='a8a0aa', star='fddc9c', cream='f9f5f0')"
out += mat + L(220, 326)
clip = L(644, 698)
clip = [l.replace("def clip_shell(sfun, OFF, name, seg=NI['fur'], uvc=UVP):", "def clip_shell(sfun, OFF, name, seg=NI['fur'], uvc=None):")
         .replace("        g.material_index = 0; g[segL] = seg; g.smooth = True", "        g.material_index = MI; g[segL] = seg; g.smooth = True")
         .replace("    cand = [f for f in bm.faces if f.material_index == 0 and f[segL] in (NI['fur'], NI['white'])]", "    cand = [f for f in bm.faces if f.material_index == 0]")
         for l in clip]
out += clip
out += open(os.path.join(H, 'parts_body.py')).read().split('\n')
out += L(722, 747)
txt = '\n'.join(out) + '\n'
txt = txt.replace("# ねこ v1（2026-12-01）", "# （ねこから写した道具）")
open(os.path.join(H, 'v1_parts.py'), 'w').write(txt)
print('wrote', len(txt.split(chr(10))), 'lines')
