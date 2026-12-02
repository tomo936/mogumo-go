# キリン v2: v2/parts.py を作る。うさぎの v1_parts.py の道具（材質・grid・box・stube・catmull・quad_decal・shell_decal・clip_shell・仕上げ）を行の範囲で写し、
# キリンの体の直し（body_fix.py）と部品（parts_body.py・straps_body.py・tail_body.py）をはさむ。うさぎの台本は書きかえない。使い方: python3 scripts/v2/make_parts.py
import os
H = os.path.dirname(os.path.abspath(__file__))
N = open(os.path.join(H, '../../../26-mitarashi-usagi/scripts/v1_parts.py')).read().split('\n')
L = lambda a, b: N[a - 1:b]
head = """# キリン v2（2026-12-02）: 新しい手順の D・E「手で作る部品・平らな色」。parts.md の 3・7〜13・15・21〜40 を Blender の形で作る（このファイルは scripts/v2/make_parts.py が作る）。
# 道具はうさぎの v1_parts.py を写した。色は parts.md の hex（パレット 1 マス = 1 色、投影しない）。ひづめ・しっぽはグラデーションの帯（UV で色の位置）。
# きらきら・われ目・ファスナー・縫い目・ワッペンの顔・コンパスの針はデカール（work/decal-atlas.png）。
# 重み: リュック一式 = pack 100%、ベルト・首の輪と星 = chest 100%、冠・角・星 = head 100%、しっぽ = tail1・tail2、体の上の殻（耳のピンク・ひづめ・きらきら）= いちばん近い体の面の重み。
# 入力 = work/stage4-face.blend。出力 = work/stage4.blend（この後 v2/stage5k.py）。使い方: blender -b -P scripts/v2/parts.py -- config.json"""
out = [head] + L(5, 23)
out += ['bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update(); bm.faces.index_update()']
out += open(os.path.join(H, 'body_fix.py')).read().split('\n')
out += L(210, 216)
out += ['# 胴だけ（腕・頭をのぞく）の面: ベルトの道を胴の面に寄せるため',
        'def _arm(p): return abs(p.x) > 0.205 and 0.24 < p.z < 0.53',
        'TORSO = [fv for fv in NOHEAD if not any(_arm(BV[i]) for i in fv)]',
        'BVH_T = BVHTree.FromPolygons(BV, TORSO)']
mat = L(222, 234)
mat[1] = "HEX = dict(crown='c89fd8', stalk='dabbd8', star='fcdc8f', earpink='f8afc3', ring='a08dc3', nstar='fdd884', pack='fcb7ca', patch='fde5af', patch_rim='a793ad',"
mat[2] = "           button='b397c0', strap='fdb4cb', waist='e094bc', buckle='9a70a8', gold='efbf77', gold_rim='d6a46b', dial='acb0d4', ball='c2c7db', gstar='fde19b', cream='f4f0ff')"
mat = [l.replace("CS = 32; T = np.ones((128, 128, 4), np.float32)", "CS = 32; T = np.ones((256, 256, 4), np.float32)")
        .replace("r_, c_ = divmod(i, 4); T[r_ * CS", "r_, c_ = divmod(i, 8); T[r_ * CS")
        .replace("img = bpy.data.images.new('parts', 128, 128)", "img = bpy.data.images.new('parts', 256, 256)")
        .replace("def cuv(n): i = CN.index(n); r_, c_ = divmod(i, 4); return ((c_ + 0.5) / 4, (r_ + 0.5) / 4)", "def cuv(n): i = CN.index(n); r_, c_ = divmod(i, 8); return ((c_ + 0.5) / 8, (r_ + 0.5) / 8)") for l in mat]
gi = [i for i, l in enumerate(mat) if l.startswith('img = bpy.data.images.new')][0]
mat[gi:gi] = ['# グラデーションの帯（行 4〜7、32px ずつ）: 0 手のひづめ・1 足のひづめ・2 しっぽのひも・3 しっぽの毛束',
              'def _hx(h): return np.array([int(h[k:k + 2], 16) for k in (0, 2, 4)], np.float32) / 255',
              "GRAD = [['d49acf', 'a382c7'], ['da99c2', 'b391d0'], ['c49cc2', '7465be'], ['eaa9cd', 'df83d1', '7465be']]",
              'for k_, st_ in enumerate(GRAD):',
              '    u_ = (np.arange(256) + 0.5) / 256; seg_ = np.clip(u_ * (len(st_) - 1), 0, len(st_) - 1 - 1e-6); i_ = seg_.astype(int); f_ = (seg_ - i_)[:, None]',
              '    C_ = np.array([_hx(h) for h in st_]); row_ = C_[i_] * (1 - f_) + C_[i_ + 1] * f_',
              '    T[(4 + k_) * CS:(5 + k_) * CS, :, :3] = row_[None]']
assert "CS = 32; T = np.ones((256, 256, 4), np.float32)" in '\n'.join(mat)
out += mat + L(235, 405)
txt_tools = '\n'.join(out)
txt_tools = txt_tools.replace("        for l in g.loops: l[uvL].uv = uvc\n", "        for l in g.loops: l[uvL].uv = uvc(l.vert.co) if callable(uvc) else uvc\n")
txt_tools = txt_tools.replace("bpy.ops.wm.open_mainfile(filepath=wpath('stage4-face.blend'))", "bpy.ops.wm.open_mainfile(filepath=wpath('stage4-face.blend'))")
assert "uvc(l.vert.co) if callable(uvc)" in txt_tools
# 2026-12-02（独立の検査: リュックの面に多角形のまだら）: e = 0.3 の丸い箱は角度を等分すると点が角に集まり、平らな面に点がほとんど無い
# （大きな三角の中で法線がのび、トゥーンの段が三角の形に出る）。→ rbox_rows に arc（0〜1）を足し、角度を「長さの等分」へ寄せる（リュックの箱だけ使う）
_old_rbox = """def rbox_rows(c, h, e=0.3, nu=32, nv=16, taper=0.0):
    c = np.asarray(c, float); h = np.asarray(h, float)
    th = np.linspace(-np.pi, np.pi, nu, endpoint=False); ph = np.linspace(-np.pi / 2, np.pi / 2, nv + 1)[1:-1]"""
_new_rbox = """def arc_angles(e, a, b, n, lo, hi, endpoint, arc):
    t = np.linspace(lo, hi, 4097); P = np.c_[a * sgnpow(np.cos(t), e), b * sgnpow(np.sin(t), e)]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; F = arc * L / L[-1] + (1 - arc) * (t - lo) / (hi - lo)
    u = np.linspace(0, 1, n, endpoint=endpoint); return np.interp(u, F, t)
def rbox_rows(c, h, e=0.3, nu=32, nv=16, taper=0.0, arc=0.0):
    c = np.asarray(c, float); h = np.asarray(h, float)
    th = np.linspace(-np.pi, np.pi, nu, endpoint=False); ph = np.linspace(-np.pi / 2, np.pi / 2, nv + 1)[1:-1]
    if arc > 0:
        th = arc_angles(e, h[0], h[1], nu, -np.pi, np.pi, False, arc); ph = arc_angles(e, max(h[0], h[1]), h[2], nv + 1, -np.pi / 2, np.pi / 2, True, arc)[1:-1]"""
assert _old_rbox in txt_tools
txt_tools = txt_tools.replace(_old_rbox, _new_rbox)
_old_box = """def box(c, h, color, label, bone, e=0.3, nu=32, nv=16, tag=None, taper=0.0):
    rows, b0, b1 = rbox_rows(c, h, e, nu, nv, taper); return grid(rows, color, label, bone, cap0=b0, cap1=b1, tag=tag)"""
assert _old_box in txt_tools
txt_tools = txt_tools.replace(_old_box, """def box(c, h, color, label, bone, e=0.3, nu=32, nv=16, tag=None, taper=0.0, arc=0.0):
    rows, b0, b1 = rbox_rows(c, h, e, nu, nv, taper, arc); return grid(rows, color, label, bone, cap0=b0, cap1=b1, tag=tag)""")
out = txt_tools.split('\n')
for f in ('parts_body.py', 'straps_body.py', 'tail_body.py'): out += open(os.path.join(H, f)).read().split('\n')
fin = L(801, 826)
fin = [l.replace("dump(LOG, wpath('v1-parts-log.json')); print('V1PARTS', json.dumps(LOG))", "dump(LOG, wpath('v2-parts-log.json')); print('V2PARTS', json.dumps(LOG))") for l in fin]
out += fin
open(os.path.join(H, 'parts.py'), 'w').write('\n'.join(out) + '\n')
print('wrote', len(out))
