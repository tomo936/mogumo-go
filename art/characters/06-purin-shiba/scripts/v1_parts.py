# しば v1（2026-12-01）: 新しい手順の D・E「手で作る部品・平らな色」。parts.md の 12〜24（まゆの点・プリン・上面・カラメル・頭のカラメル・
# リュック・よこポケット・うしろのファスナーの線・持ち手・よこのファスナー・引き手・肩ベルト・腰ベルト）を Blender の形で作る。
# 色は parts.md の hex（パレットの絵の 1 マス = 1 色。投影しない）。左がわは右がわの鏡（parts.md の決まり）。
# 重み: プリン・カラメル・まゆの点 = head 100%、リュックの部品 = pack 100%、ベルト = chest 100%。
# 入力 = work/stage4-face.blend（stage4.py の出力を写したもの: 体・骨・重み・顔）。出力 = work/stage4.blend（この後 stage5.py）。
# 形の目印は生成の形（work/stage3-raw.blend の区分け）と元の絵（ref/stand-*）から測った値（数字の出どころは各行の説明）。
# 使い方: blender -b -P scripts/v1_parts.py -- config.json
import os, sys
sys.path.insert(0, '/home/otosa/mogumo-go/art/characters/_animal2/scripts')
from a2 import *
import bmesh
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
from mathutils import Vector

LOG = {}
bpy.ops.wm.open_mainfile(filepath=wpath('stage4-face.blend'))
ob = bpy.data.objects['avatar']; me = ob.data
bm = bmesh.new(); bm.from_mesh(me)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update()
labL = bm.verts.layers.int.get('lab'); segL = bm.faces.layers.int.get('seg'); uvL = bm.loops.layers.uv.active; dfL = bm.verts.layers.deform.verify()
HEADG = ob.vertex_groups['head'].index
BODYV = list(bm.verts)
# ---- 2026-12-01 修正（検査）: 体の 2 か所をその場だけなだらかに（顔・腕・ほかは動かさない）
# ① 腰ベルトの上の毛の段: 生成のベルトの盛り上がりのうち、腕とのすき間（|x| ≥ 0.175）は v1_cut でならしていない（膜ができるため）。
#    その点（stage3-raw の区分け strap）だけを、まわりの毛の面（半径 18mm の、ベルトでない点の平面）の高さまで下げる（上げない）
M0_ = set(bpy.data.meshes)
with bpy.data.libraries.load(wpath('stage3-raw.blend')) as (src_, dst_): dst_.meshes = list(src_.meshes)
NEWM_ = [m for m in bpy.data.meshes if m not in M0_]
RAWM = max(NEWM_, key=lambda m: len(m.vertices))
RLAB = np.zeros(len(RAWM.vertices), int); RAWM.attributes['lab'].data.foreach_get('value', RLAB)
RCO = np.array([v.co for v in RAWM.vertices])
RP = RCO[(RLAB == NI['strap']) & (np.abs(RCO[:, 0]) >= 0.17) & (RCO[:, 2] < 0.3)]
kdr = KDTree(len(RP))
for i_, p_ in enumerate(RP): kdr.insert(p_, i_)
kdr.balance()
RIDGE = [v for v in BODYV if kdr.find(v.co)[2] is not None and kdr.find(v.co)[2] < 1e-5]
kdb_ = KDTree(len(BODYV))
for v in BODYV: kdb_.insert(v.co, v.index)
kdb_.balance(); RS = set(v.index for v in RIDGE); nmove = 0
for it in range(3):
    bm.normal_update(); mv = []
    for v in RIDGE:
        nb = [bm.verts[j] for _, j, _ in kdb_.find_range(v.co, 0.018) if j not in RS]
        nb = [w for w in nb if np.array(w.normal) @ np.array(v.normal) > 0.3]
        if len(nb) < 6: continue
        P_ = np.array([w.co for w in nb]); n_ = np.mean([w.normal for w in nb], 0); n_ = n_ / np.linalg.norm(n_); h_ = (np.array(v.co) - P_.mean(0)) @ n_
        if h_ > 0: mv.append((v, -n_ * h_))
    for v, d_ in mv: v.co = Vector(np.array(v.co) + d_)
    nmove = max(nmove, len(mv))
LOG['ridge_fix'] = dict(verts=len(RIDGE), moved=nmove)
for m_ in NEWM_: bpy.data.meshes.remove(m_)
ARMG = [ob.vertex_groups[n].index for n in ('upperarmL', 'forearmL', 'handL', 'fingersL', 'upperarmR', 'forearmR', 'handR', 'fingersR')]
def lap_box(vs, n_it, w=0.5):
    """まわりを止めて、vs の点だけをならす（縮むならし。小さな範囲のでこぼこを消す）"""
    vs = [v for v in vs if not v.is_boundary]
    for _ in range(n_it):
        np_ = [sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) for v in vs]
        for v, q in zip(vs, np_): v.co = v.co * (1 - w) + q * w
    return len(vs)
# ①' 腰ベルトのあたり（腕の後ろ、|x| 0.165〜0.22・z 0.215〜0.30）の胴の点（腕の重みのある点は除く）もならす。ベルトの帯がこの上にのる
LOG['belt_area_fix'] = lap_box([v for v in BODYV if 0.165 < abs(v.co.x) < 0.22 and -0.07 < v.co.y < 0.1 and 0.215 < v.co.z < 0.30
                                and sum(v[dfL].get(g, 0) for g in ARMG) < 0.05], 30)
# ② 首の後ろの小さなふくらみ（生成の持ち手の根もとの輪のあと）: 頭の下の首の後ろの範囲を、まわりを止めてならす
# ふくらみの点は (±0.04, 0.19, 0.455)（まわりの平均から 2〜6mm 出る）。その輪のまわり（|x| < 0.08・z 0.43〜0.485・y > 0.14）だけ
LOG['neck_fix'] = lap_box([v for v in BODYV if abs(v.co.x) < 0.08 and 0.43 < v.co.z < 0.485 and v.co.y > 0.14], 40)
BVH = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
NOHEAD = [f for f in bm.faces if sum(v[dfL].get(HEADG, 0) for v in f.verts) < 1.5]
BVH_NH = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in NOHEAD])

# ---- 色（parts.md §1。1 色 = パレットの 1 マス）
HEX = dict(pudding='fcd182', top='b96b51', caramel='c96a28', mint='bfd5b7', pocketline='a8bf9e', zipline='838679', pull='a8a497', brow='ecd3b6')
CN = list(HEX); CS = 32; T = np.ones((128, 128, 4), np.float32)
for i, n in enumerate(CN):
    r_, c_ = divmod(i, 4); T[r_ * CS:(r_ + 1) * CS, c_ * CS:(c_ + 1) * CS, :3] = np.array([int(HEX[n][k:k + 2], 16) for k in (0, 2, 4)], np.float32) / 255
img = bpy.data.images.new('parts', 128, 128); img.pixels.foreach_set(T.ravel()); img.update()
img.filepath_raw = wpath('parts-tex.png'); img.file_format = 'PNG'; img.save(); img.pack()
mat = bpy.data.materials.new('parts'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes['Principled BSDF']
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; tn.interpolation = 'Closest'; nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 1.0; bs.inputs['Metallic'].default_value = 0.0
me.materials.append(mat); MI = len(me.materials) - 1
def cuv(n): i = CN.index(n); r_, c_ = divmod(i, 4); return ((c_ + 0.5) / 4, (r_ + 0.5) / 4)

NEWF = []; CNT = {}; TAGV = {}
def grid(P, color, label, bone, close_u=True, cap0=None, cap1=None, smooth=True, tag=None):
    """P[i][k] = 点（i = 行、k = 周）。行どうしを四角でつなぐ。cap0・cap1 = 最初・最後の行をふさぐ点"""
    gi = ob.vertex_groups[bone].index; L = NI[label]; tg = tag or color
    def nv(p):
        v = bm.verts.new([float(a) for a in p]); v[labL] = L; v[dfL][gi] = 1.0; TAGV.setdefault(tg, []).append(v); return v
    R = [[nv(p) for p in row] for row in P]; nk = len(R[0]); fs = []
    for i in range(len(R) - 1):
        for k in range(nk if close_u else nk - 1):
            k2 = (k + 1) % nk; fs.append(bm.faces.new([R[i][k], R[i + 1][k], R[i + 1][k2], R[i][k2]]))
    for cp, row, rev in ((cap0, R[0], False), (cap1, R[-1], True)):
        if cp is None: continue
        c_ = nv(cp)
        for k in range(nk if close_u else nk - 1):
            k2 = (k + 1) % nk; fs.append(bm.faces.new([c_, row[k2], row[k]] if not rev else [c_, row[k], row[k2]]))
    for f in fs:
        f.material_index = MI; f[segL] = L; f.smooth = smooth
        for l in f.loops: l[uvL].uv = cuv(color)
    NEWF.extend(fs); CNT[tg] = CNT.get(tg, 0) + 2 * len(fs); return fs

def sgnpow(a, e): return np.sign(a) * np.abs(a) ** e
def nrm(a): a = np.asarray(a, float); return a / np.linalg.norm(a)
def rbox_rows(c, h, e=0.3, nu=32, nv=16, taper=0.0):
    """丸い箱（超楕円体）。taper = 上へ行くほど横・奥を細くする割合"""
    c = np.asarray(c, float); h = np.asarray(h, float)
    th = np.linspace(-np.pi, np.pi, nu, endpoint=False); ph = np.linspace(-np.pi / 2, np.pi / 2, nv + 1)[1:-1]
    rows = []
    for p in ph:
        s_ = 1 - taper * (sgnpow(np.sin(p), e) + 1) / 2
        rows.append([c + h * np.array([s_ * sgnpow(np.cos(p), e) * sgnpow(np.cos(t), e), sgnpow(np.cos(p), e) * sgnpow(np.sin(t), e), sgnpow(np.sin(p), e)]) for t in th])
    return rows, c - [0, 0, h[2]], c + [0, 0, h[2]]
def box(c, h, color, label, bone, e=0.3, nu=32, nv=16, tag=None, taper=0.0):
    rows, b0, b1 = rbox_rows(c, h, e, nu, nv, taper); return grid(rows, color, label, bone, cap0=b0, cap1=b1, tag=tag)
def stube(pts, nrms, a, b, color, label, bone, segs=12, tag=None, e=0.6, round_ends=(True, True)):
    """面にそった平たい管（断面 = 横 a・縦 b の丸い四角）。nrms = 面の法線（断面の縦の向き）。a・b は点ごとの値か 1 つの値。はしは丸くとじる"""
    pts = [np.asarray(p, float) for p in pts]; n_ = len(pts)
    a = np.broadcast_to(np.asarray(a, float), (n_,)); b = np.broadcast_to(np.asarray(b, float), (n_,))
    F = []
    for i in range(n_):
        tg = nrm(pts[min(i + 1, n_ - 1)] - pts[max(i - 1, 0)]); nn = np.asarray(nrms[i], float); nn = nrm(nn - (nn @ tg) * tg); F.append((tg, nn, np.cross(tg, nn)))
    th = np.linspace(-np.pi, np.pi, segs, endpoint=False)
    ring = lambda c, i, aa, bb: [c + aa * sgnpow(np.cos(t), e) * F[i][2] + bb * sgnpow(np.sin(t), e) * F[i][1] for t in th]
    rows = [ring(pts[i], i, a[i], b[i]) for i in range(n_)]
    def cap(i, sgn):
        out = []
        for q in np.linspace(0, np.pi / 2, 4)[1:]:
            out.append(ring(pts[i] + sgn * a[i] * np.sin(q) * F[i][0], i, max(a[i] * np.cos(q), 0.0008), max(b[i] * np.cos(q), 0.0006)))
        return out
    allr = (cap(0, -1)[::-1] if round_ends[0] else []) + rows + (cap(n_ - 1, 1) if round_ends[1] else [])
    return grid(allr, color, label, bone, cap0=np.mean(allr[0], 0), cap1=np.mean(allr[-1], 0), tag=tag)

# ======== 頭のまわり（head 100%）
C = np.array([0.0, 0.0192, 0.6345])        # 頭の中心（stage4 の head_fit で頭の点に当てた球の中心）
AX = np.array([-0.0024, 0.0077])           # プリンの軸（生成のプリンの点の平均）
def head_hit(d):
    d = nrm(d); h = BVH.ray_cast(Vector(C.tolist()), Vector(d.tolist()), 1.0)
    return np.array(h[0]) if h[0] is not None else None
def sph(th, ph):   # 向き（th = 前 0°・左（+x）90°、ph = 上から）
    t, p = np.radians(th), np.radians(ph); return np.array([np.sin(p) * np.sin(t), -np.sin(p) * np.cos(t), np.cos(p)])
# 頭のカラメルだまり（16）: 外のふち = 生成の形のカラメル（区分け）の、10° ごとのいちばん下（上からの角度）。たれ（> 58°）は別に管で作るので 57° にそろえる。
# 耳の所（90〜100°・250〜260°）は生成にカラメルが無い → 38°。ならしてから 2.5° ごとへ
PH10 = [58, 55, 64, 68, 65, 53, 53, 48, 43, None, None, 38, 54, 55, 56, 54, 52, 56, 57, 55, 69, 71, 66, 53, 45, None, None, 44, 49, 53, 54, 52, 51, 52, 55, 57]
pf = np.array([38 if p is None else min(p, 57) for p in PH10], float)
for _ in range(2): pf = (np.roll(pf, 1) + 2 * pf + np.roll(pf, -1)) / 4
NT = 96; TH = np.arange(NT) * 360 / NT
PHO = np.interp(TH, np.r_[np.arange(36) * 10, 360], np.r_[pf, pf[0]])
NR = 10; TK = 0.0105                        # 厚み 0.03H（parts.md 16）
# 2026-12-01 修正（独立の検査で不合格: ふちのぎざぎざと島）: 前は殻のふちを毛の面へ沈めていたので、毛のでこぼこと交わる線がふちになり、
# 中にも毛が突き出して島が出た。→ 殻の面は「まわり 3° の頭の点のいちばん外（包み）」より上に置き（毛が突き抜けない）、
# ふちは PHO のなめらかな曲線のまま、丸いへり（下へ巻き込む壁）で閉じる。壁の下は まわりのいちばん内より 1mm 下まで（すき間を出さない）
HV = np.array([v.co for v in BODYV if v[dfL].get(HEADG, 0) > 0.5 and v.co.z > 0.62]); HD = HV - C; HR = np.linalg.norm(HD, axis=1); HU = HD / HR[:, None]
kdh = KDTree(len(HU))
for i_, u_ in enumerate(HU): kdh.insert(u_, i_)
kdh.balance()
CONE = 2 * np.sin(np.radians(3) / 2)
def env(d):
    """向き d のまわり 3° の頭の点の、いちばん外・いちばん内の半径"""
    rr = [HR[i_] for _, i_, _ in kdh.find_range(Vector(nrm(d).tolist()), CONE)]
    return (max(rr), min(rr)) if rr else (None, None)
ENV_CLIP = 0.006   # 包みは 光線の当たり ＋6mm まで（耳のつけ根の点で殻が持ち上がらない）
NE = NR + 3   # 殻の行（u = 0〜1）＋ふちの外へ少し（へりの丸み）
DIRS = [[sph(TH[k], PHO[k] * min(i / NR, 1.0) + max(i - NR, 0) * 0.6) for k in range(NT)] for i in range(NE + 1)]
R0 = np.array([[(lambda q: np.linalg.norm(q - C) if q is not None else np.nan)(head_hit(d)) for d in row] for row in DIRS])
# 耳のつけ根に当たった光線（まわりより高い）を外す: 行ごとに ±30° の中央値 ＋6mm までに切る（耳の上にテントのような膜が出た）
MED = np.array([[np.nanmedian(np.take(R0[i], range(k - 8, k + 9), mode='wrap')) for k in range(NT)] for i in range(NE + 1)])
R0 = np.where(np.isnan(R0), MED, np.minimum(R0, MED + ENV_CLIP))
R = np.zeros((NE + 1, NT)); RMIN = np.zeros((NE + 1, NT))
for i in range(NE + 1):
    for k in range(NT):
        r0 = R0[i, k]; mx, mn = env(DIRS[i][k])
        R[i, k] = min(max(r0, mx or r0), r0 + ENV_CLIP); RMIN[i, k] = max(min(r0, mn or r0), r0 - ENV_CLIP)
RENV = R.copy()
for _ in range(4):   # なめらかに（ならしてから、包みより下にしない）
    R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4; R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4; R = np.maximum(R, RENV)
for _ in range(2):
    R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4; R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4
R = np.maximum(R, RENV)
LOG['head_caramel_env_mm'] = round(float((R - RENV)[1:NR + 1].max()) * 1000, 2); LOG['head_caramel_r'] = [round(float(R[1:NR + 1].min()), 3), round(float(R[1:NR + 1].max()), 3)]
rows = []
for i in range(1, NR + 1):   # 上の面: 包み＋厚み（まん中 5mm → ふち 2.8mm。包みが毛より最大で数 mm 上なので、見た目の厚みは 0.03H 以下）
    u = i / NR; h = 0.0022 + 0.0022 * np.sqrt(max(0.0, 1 - u ** 4)) + 0.0006
    rows.append([C + sph(TH[k], PHO[k] * u) * (R[i, k] + h) for k in range(NT)])
# 丸いへり: ふちの外へ 0.6° ずつ、上の面の高さから下へ巻き込み、最後は まわりのいちばん内 −1mm
for j, (dph, dr) in enumerate(((0.35, 0.0020), (0.6, 0.0009), (0.7, -0.0008))):
    rows.append([C + sph(TH[k], PHO[k] + dph) * (R[NR, k] + dr) for k in range(NT)])
rows.append([C + sph(TH[k], PHO[k] + 0.7) * (RMIN[NR:, k].min() - 0.001) for k in range(NT)])
grid(rows, 'caramel', 'caramel', 'head', cap1=None, cap0=C + np.array([0, 0, R[0].mean() + TK]), tag='head_caramel')
# たれ（16）: 絵の 右の長いたれ（前の絵 x≈1000 → 左がわ +x の前寄り）・うしろ（後ろの絵 (980,490)）と、生成の形のたれの場所（30°・210° で 68〜71°）。小さいたれ 2 つ（よこの絵）
def head_drip(th0, ph_end, a0, tag='head_drip'):
    k0 = int(round(th0 / 360 * NT)) % NT; ps = np.arange(PHO[k0] - 6, ph_end + 0.01, 1.2); pts = []; ns = []
    for p in ps:
        q = head_hit(sph(th0, p)); n_ = nrm(q - C); pts.append(q + n_ * 0.0022); ns.append(n_)
    L = len(pts); t_ = np.linspace(0, 1, L)
    a = a0 * (1 + 0.25 * np.exp(-((t_ - 0.88) / 0.12) ** 2)); b = 0.55 * a
    stube(pts, ns, a, b, 'caramel', 'caramel', 'head', segs=8, tag=tag)
for th0, pe, a0 in ((30, 69, 0.012), (210, 71, 0.012), (350, 61, 0.010), (140, 61, 0.010)): head_drip(th0, pe, a0)

# プリン（13・14）: 回転体。下 r 0.158（z 0.85、頭に埋まる下は 0.83 まで）→ 上 r 0.132（z 0.968）、側面は少しふくらむ（ぷるぷる）。上のかどは半径 0.014 で丸め、
# 上面は z 0.982（平ら、まん中を 2mm 盛る）。大きさ = 生成の形のプリンの半径（z 0.86〜0.94 で中央値 0.13〜0.15・最大 0.16）と、絵の 上の幅 0.73H・下の幅 0.88H の比
RB, RT, Z0, ZB, ZT, FR = 0.158, 0.132, 0.83, 0.85, 0.968, 0.014
def prof_side(z): u = np.clip((z - ZB) / (ZT - ZB), 0, 1); return RB + (RT - RB) * u + 0.004 * np.sin(np.pi * u)
PROF = [(prof_side(z), z) for z in np.linspace(Z0, ZT, 9)] + [(RT - FR + FR * np.cos(a), ZT + FR * np.sin(a)) for a in np.linspace(0, np.pi / 2, 5)[1:]]
TOPP = [(r, ZT + FR + 0.002 * (1 - (r / (RT - FR)) ** 2)) for r in np.linspace(RT - FR, 0.012, 4)]
NP = 48; THP = np.linspace(0, 2 * np.pi, NP, endpoint=False)
def rev(prof): return [[np.array([AX[0] + r * np.sin(t), AX[1] - r * np.cos(t), z]) for t in THP] for r, z in prof]
grid(rev(PROF), 'pudding', 'pudding', 'head', tag='pudding')
grid(rev(TOPP), 'top', 'pudding', 'head', cap1=np.array([AX[0], AX[1], ZT + FR + 0.002]), tag='pudding_top')
# カラメルのふち（15）: 側面の z 0.947 から、かどを越えて上面の r 0.106 まで、外へ最大 5.5mm の皮（両はしは面の中へ 0.6mm）
def prof_pts(n=40):
    """側面の z_band から上面の内の輪までの点（r, z）と外向きの法線"""
    P = [(prof_side(z), z) for z in np.linspace(0.947, ZT, 6)] + [(RT - FR + FR * np.cos(a), ZT + FR * np.sin(a)) for a in np.linspace(0, np.pi / 2, 6)[1:]] + \
        [(r, ZT + FR + 0.002 * (1 - (r / (RT - FR)) ** 2)) for r in np.linspace(RT - FR, RT - FR - 0.012, 3)[1:]]
    P = np.array(P); N = []
    for i in range(len(P)):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; N.append(nrm([d[1], -d[0]]))
    return P, np.array(N)
PP, PN = prof_pts(); U = np.linspace(0, 1, len(PP))
HC = 0.0055 * np.sin(np.pi * U) ** 0.4 - 0.0006
rows = []
for i in range(len(PP)):
    row = []
    for t in THP:
        wav = 0.003 * np.sin(5 * t + 0.4) * (1 - U[i])
        r, z = PP[i] + PN[i] * HC[i]; row.append(np.array([AX[0] + r * np.sin(t), AX[1] - r * np.cos(t), z + wav]))
    rows.append(row)
grid(rows, 'caramel', 'caramel', 'head', tag='rim_caramel')
# ふちのたれ（15）: 前 4 本・うしろ 4 本（前の絵 x700〜960 に 4 本、長さ 0.1〜0.2H）。太さ = 半幅 13mm（絵のたれは太く丸い。リーダーの決め: 折れない太さ）
def pud_drip(tdeg, L, a0=0.013):
    t = np.radians(tdeg); zs = np.linspace(0.952, 0.947 - L, 8); pts = []; ns = []
    for z in zs:
        r = prof_side(z); d = np.array([np.sin(t), -np.cos(t), 0.0])
        dz = (prof_side(z + 1e-3) - prof_side(z - 1e-3)) / 2e-3; n_ = nrm(d - dz * np.array([0, 0, 1.0]))
        pts.append(np.array([AX[0], AX[1], z]) + d * r + n_ * 0.0024); ns.append(n_)
    tt = np.linspace(0, 1, len(zs)); a = a0 * (1 + 0.25 * np.exp(-((tt - 0.88) / 0.12) ** 2))
    stube(pts, ns, a, 0.5 * a, 'caramel', 'caramel', 'head', segs=8, tag='rim_drip')
for tdeg, L in ((-38, 0.034), (-14, 0.052), (12, 0.042), (34, 0.032), (150, 0.034), (172, 0.046), (196, 0.036), (220, 0.030)): pud_drip(tdeg, L)

# まゆの点（12）: 絵 (665,522)・(912,522) → x ±0.093、z 0.742（顔と同じ合わせ方: 目の下の白いふち 行 714 ↔ 0.598、1px 0.000751m）。
# 大きさ 0.14H×0.08H → 半分 0.026×0.014、盛り上がり 5mm。外へ 5° かたむく
for sg in (1, -1):
    x, z = sg * 0.093, 0.742
    h = BVH.ray_cast(Vector((x, -1.0, z)), Vector((0, 1.0, 0)), 2.0); p = np.array(h[0]); n_ = nrm(np.array(h[1]))
    if n_[1] > 0: n_ = -n_
    up = nrm(np.array([sg * np.sin(np.radians(5)), 0, np.cos(np.radians(5))]) - n_ * (n_ @ [0, 0, 1.0])); w = np.cross(up, n_)
    rows = []
    for ph in np.linspace(0, np.pi / 2, 5)[:-1]:
        rows.append([p + np.cos(ph) * (0.026 * np.cos(a) * w + 0.014 * np.sin(a) * up) + (0.005 * np.sin(ph) - 0.0015) * n_ for a in np.linspace(0, 2 * np.pi, 16, endpoint=False)])
    grid(rows, 'brow', 'white', 'head', cap1=p + 0.005 * n_, tag='brow')

# ======== リュック（pack 100%）
def back_y(x, z):
    h = BVH_NH.ray_cast(Vector((x, 0.0, z)), Vector((0, 1.0, 0)), 1.0); return h[0].y if h[0] is not None else None
YB = np.array([[back_y(x, z) or 0.1 for x in np.linspace(-0.11, 0.11, 5)] for z in np.linspace(0.22, 0.42, 6)])
LOG['back_y'] = np.round(YB, 3).tolist()
PZ, PHZ = 0.32, 0.11                       # 絵: 後ろ y890〜1200 → z 0.43〜0.211、よこ y885〜1200
y_in = float(np.median(YB)) - 0.006
PHY = 0.0725; PYC = y_in + PHY             # 奥行き 0.145（よこの絵 x500〜705 = 205px）
# しっぽ（pack の骨に 100%）は生成の形でリュックの下にくっついていた。同じ骨なので互いに動かない → しっぽの前の面はリュックの中に入ってよい（後ろの絵: しっぽがリュックの下を前からおおう）
PK = dict(c=np.array([0.0, PYC, PZ]), h=np.array([0.125, PHY, PHZ]), e=0.3, taper=0.1)
LOG['pack'] = dict(c=np.round(PK['c'], 4).tolist(), h=np.round(PK['h'], 4).tolist())
fs = box(PK['c'], PK['h'], 'mint', 'pack', 'pack', PK['e'], 32, 16, tag='pack_body', taper=PK['taper'])
# 背中にそわせる: 前の半分の点を、背中の面（後ろへ 4mm 入れる）までの差だけ動かす（前の面 1 → まん中 0）
for v in TAGV['pack_body']:
    u = (PK['c'][1] - v.co.y) / PHY
    if u <= 0: continue
    by = back_y(v.co.x, min(max(v.co.z, 0.2), 0.44))
    if by is None or by > y_in + 0.04: continue   # しっぽへの橋（リュックの中）に当たった所は使わない
    v.co.y += (by - 0.004 - (PK['c'][1] - PHY)) * min(u, 1.0) ** 1.5
def se_x(y, z):
    """リュックの本体の +x の面の x（y・z の所、細くなる分を入れる）"""
    c, h, e = PK['c'], PK['h'], PK['e']; q = 2 / e
    s = 1 - abs((y - c[1]) / h[1]) ** q - abs((z - c[2]) / h[2]) ** q; s_ = 1 - PK['taper'] * (np.clip((z - c[2]) / h[2], -1, 1) + 1) / 2
    return c[0] + h[0] * s_ * max(s, 0) ** (1 / q)
def se_y(x, z):
    """後ろの面の y"""
    c, h, e = PK['c'], PK['h'], PK['e']; q = 2 / e; s_ = 1 - PK['taper'] * (np.clip((z - c[2]) / h[2], -1, 1) + 1) / 2
    s = 1 - abs((x - c[0]) / (h[0] * s_)) ** q - abs((z - c[2]) / h[2]) ** q
    return c[1] + h[1] * max(s, 0) ** (1 / q)
BY_ = PK['c'][1] + PK['h'][1]
# 持ち手（20）: 上の面のまん中、幅 0.27H（±0.044）・高さ 0.1H のうち 0.03、太さ 0.025H（半径 6mm）。頭の下に当たらないよう少し後ろ
# 2026-12-01 修正（検査: よこから見ると細い棒が上に立って見えた）: 布の平たい輪（奥行き 20mm・厚み 5mm）にして、高さを 0.024 に下げ、
# うしろへ 40° 倒して上の面にそわせる（後ろから見るとアーチ、よこから見ると上の面にのった小さな丸いつまみ）
ztop = PK['c'][2] + PK['h'][2]; hy_ = PK['c'][1] + 0.006; TL = np.radians(40)
HPTS = [np.array([0.042 * np.cos(a), hy_ + 0.024 * np.sin(a) * np.sin(TL), ztop - 0.007 + 0.024 * np.sin(a) * np.cos(TL)]) for a in np.linspace(0, np.pi, 15)]
stube(HPTS, [nrm([np.cos(a), np.sin(a) * np.sin(TL), np.sin(a) * np.cos(TL)]) for a in np.linspace(0, np.pi, 15)], 0.010, 0.0026, 'mint', 'pack', 'pack', segs=12, tag='handle', round_ends=(False, False))
# うしろのポケットの線（19、リーダーの決め: 線の絵 = 面にぴったりの細い帯）: 後ろの絵 x700〜910・y≈1012 → x −0.077〜+0.07・z 0.344、まん中が 4mm 下がる弧
xs = np.linspace(-0.074, 0.074, 21); zl = 0.344 - 0.004 * (1 - (xs / 0.074) ** 2)
stube([np.array([x, se_y(x, z) + 0.0004, z]) for x, z in zip(xs, zl)], [np.array([0, 1.0, 0])] * len(xs), 0.0022, 0.0009, 'pocketline', 'pack', 'pack', segs=8, tag='pocket_line')
def pull(p, n_, color='pull', tag='pull'):
    """引き手（22）: 小さな丸い板 幅 12mm×長さ 24mm×厚み 4mm、上のはしが線の所、下へたれる。面の法線 n_ の向きに 2mm 出す"""
    n_ = nrm(n_); up = nrm(np.array([0, 0, 1.0]) - n_ * n_[2]); w = np.cross(up, n_); c = p - up * 0.012 + n_ * 0.0025
    rows = []
    for k, hgt in enumerate(np.linspace(-1, 1, 7)[1:-1]):
        s_ = np.sqrt(1 - hgt ** 2) ** 0.5
        rows.append([c + n_ * 0.002 * hgt + s_ * (0.006 * sgnpow(np.cos(a), 0.5) * w + 0.012 * sgnpow(np.sin(a), 0.5) * up) for a in np.linspace(0, 2 * np.pi, 16, endpoint=False)])
    grid(rows, color, 'pack', 'pack', cap0=c - n_ * 0.002, cap1=c + n_ * 0.002, tag=tag)
pull(np.array([0.066, se_y(0.066, 0.343), 0.343]), [0, 1, 0])          # 後ろの絵 (710,1050) = 線の左はし（キャラの左 +x）
for sg in (1, -1):
    # よこのポケット（18）: よこの絵 x520〜680・y1050〜1180 → y 0.145〜0.258・z 0.226〜0.317、出 0.08H。ふた（上）つき
    pz, py_ = 0.27, PK['c'][1] - 0.004
    xo = se_x(py_, pz)
    box([sg * (xo + 0.012), py_, pz], [0.017, 0.052, 0.045], 'mint', 'pack', 'pack', 0.35, 20, 10, tag='pocket')
    box([sg * (xo + 0.016), py_, pz + 0.035], [0.017, 0.054, 0.014], 'mint', 'pack', 'pack', 0.3, 20, 8, tag='pocket_lid')
    # よこのたてファスナー（21）: よこの絵 x≈612・y895〜1050 → y 0.193、z 0.317〜0.427。引き手は下のはし（よこの絵 (598,1040)）
    yz = 0.193; zs = np.linspace(0.33, 0.418, 10)
    stube([np.array([sg * (se_x(yz, z) + 0.0004), yz, z]) for z in zs], [np.array([sg, 0, 0.0])] * len(zs), 0.0022, 0.0009, 'zipline', 'pack', 'pack', segs=8, tag='side_zip')
    pull(np.array([sg * se_x(yz, 0.334), yz, 0.334]), [sg, 0, 0])

# ======== 肩ベルト（23）・腰ベルト（24）（chest 100%）: 生成の形のベルトの中心の点（左がわ +x、z ごとの平均）を目印にして道を引き、
# 体の中（同じ高さの胸のまん中）から目印へ向けた光線が胴に当たる所へ寄せる（腕は胴の外なので、先に胴に当たる。頭の面は除く）。
# はしの 2 点はリュックの中（見えない）。幅: 肩 0.1H（35mm）→ わきの下から 0.08H（28mm）
# 2026-12-01 修正（検査: リュックの上の角に細い三角が出た・腰ベルトのはしが腕の後ろではねた）: 肩ベルトは上の角（丸いかど）を通らず、
# 前の面のかどより内がわ・下（x 0.09・z 0.405）からリュックに入る。腰ベルトは下のかどではなく、よこの面（ポケットの前）の z 0.245 に入る。
# はしは半円でとじて、リュックの中に 1 点ぶん入れる（見える所はリュックの面に当たって終わる）
CTRL = [(0.07, PK['c'][1] - 0.03, 0.385), (0.09, 0.15, 0.405), (0.112, 0.10, 0.428), (0.148, 0.045, 0.447), (0.165, -0.008, 0.437), (0.158, -0.045, 0.407), (0.149, -0.067, 0.37),
        (0.152, -0.071, 0.33), (0.163, -0.066, 0.30), (0.176, -0.056, 0.275), (0.188, -0.033, 0.247), (0.193, 0.002, 0.227), (0.19, 0.04, 0.213),
        (0.178, 0.078, 0.214), (0.15, 0.118, 0.232), (0.11, PK['c'][1] - 0.02, 0.245)]
SPLIT = 9
def catmull(P, n_per):
    P = [np.array(p, float) for p in P]; out = []; idx = []
    for i in range(len(P) - 1):
        p0 = P[max(i - 1, 0)]; p1 = P[i]; p2 = P[i + 1]; p3 = P[min(i + 2, len(P) - 1)]
        for s in np.linspace(0, 1, n_per, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s * s + (-p0 + 3 * p1 - 3 * p2 + p3) * s ** 3)); idx.append(i + s)
    out.append(P[-1]); idx.append(len(P) - 1); return np.array(out), np.array(idx)
def inside_pack(p): return abs(p[0]) < se_x(min(max(p[1], PK['c'][1] - PHY + 0.002), PK['c'][1] + PHY - 0.002), min(max(p[2], PZ - PHZ + 0.002), PZ + PHZ - 0.002)) - 0.004 and p[1] > PK['c'][1] - PHY + 0.006
TKB = 0.007; SINK = 0.001
def band_row(c, tg, nn, W2, T2, n=8, e=0.18):
    wv = np.cross(tg, nn); return [c + W2 * sgnpow(np.cos(t), e) * wv + T2 * sgnpow(np.sin(t), e) * nn for t in np.linspace(-np.pi, np.pi, n, endpoint=False)]
def band(CEN, NRM, W2s, color, tag):
    rows = []; F = []
    for i in range(len(CEN)):
        tg = nrm(CEN[min(i + 1, len(CEN) - 1)] - CEN[max(i - 1, 0)]); nn = nrm(NRM[i] - (NRM[i] @ tg) * tg); F.append((tg, nn)); rows.append(band_row(CEN[i], tg, nn, W2s[i], TKB / 2))
    def cap(i, sgn):
        tg, nn = F[i]; return [band_row(CEN[i] + sgn * W2s[i] * np.sin(a) * tg, tg, nn, max(W2s[i] * np.cos(a), 0.0015), TKB / 2 * (1 - 0.35 * np.sin(a) ** 4)) for a in np.linspace(0, np.pi / 2, 4)[1:]]
    allr = cap(0, -1)[::-1] + rows + cap(len(CEN) - 1, 1)
    grid(allr, color, 'strap', 'chest', cap0=np.mean(allr[0], 0), cap1=np.mean(allr[-1], 0), tag=tag)
for sg in (1, -1):
    C_, I_ = catmull([(sg * x, y, z) for x, y, z in CTRL], 4)
    NRM_ = np.zeros_like(C_); HIT = np.zeros(len(C_), bool)
    for i, p in enumerate(C_):
        if inside_pack(p): continue
        o = np.array([0.0, 0.02, p[2]]); d = nrm(p - o)
        h = BVH_NH.ray_cast(Vector(o.tolist()), Vector(d.tolist()), 1.0)
        if h[0] is None:
            # 2026-12-01 修正: 肩の上（横の光線が胴に当たらない所）は、いちばん近い胴の面へ寄せる（前は面の中を通って毛に埋もれ、リュックの上で切れて見えた）
            q, nq, _, dq = BVH_NH.find_nearest(Vector(p.tolist()), 0.05)
            if q is None: continue
            n_ = nrm(np.array(nq)); C_[i] = np.array(q); NRM_[i] = n_ if n_ @ (np.array(q) - o) > 0 else -n_; HIT[i] = True; continue
        C_[i] = np.array(h[0]); n_ = nrm(np.array(h[1])); NRM_[i] = n_ if n_ @ d > 0 else -n_; HIT[i] = True
    hi = np.where(HIT)[0]
    for i in np.where(~HIT)[0]: NRM_[i] = NRM_[hi[np.argmin(np.abs(hi - i))]]
    for it in range(30):
        NRM_[1:-1] = (NRM_[:-2] + 2 * NRM_[1:-1] + NRM_[2:]) / 4; NRM_ /= np.linalg.norm(NRM_, axis=1)[:, None]
        if it < 9: C_[1:-1] = (C_[:-2] + 2 * C_[1:-1] + C_[2:]) / 4
    for it in range(2):   # ならしで浮いた所を毛の面へもどす（道にそってならした差を引く）
        dd_ = np.zeros(len(C_))
        for i in hi:
            q, nq, _, _ = BVH_NH.find_nearest(Vector(C_[i])); dd_[i] = (C_[i] - np.array(q)) @ NRM_[i]
        for _ in range(8): dd_[1:-1] = np.where(HIT[1:-1], (dd_[:-2] + 2 * dd_[1:-1] + dd_[2:]) / 4, dd_[1:-1])
        C_ -= NRM_ * np.where(HIT, dd_, 0.0)[:, None]
    CEN = C_ + NRM_ * (TKB / 2 - SINK) * HIT[:, None]
    W2s = np.array([(0.035 if I_[i] <= SPLIT else 0.035 - 0.007 * min(1.0, (I_[i] - SPLIT) / 1.5)) / 2 for i in range(len(CEN))])
    # 帯の下の毛だけを帯の内がわより 1mm 下へ（帯の幅の中だけ、頭は動かさない）
    TG = np.array([CEN[min(i + 1, len(CEN) - 1)] - CEN[max(i - 1, 0)] for i in range(len(CEN))]); TG /= np.linalg.norm(TG, axis=1)[:, None]
    NN = NRM_ - (NRM_ * TG).sum(1)[:, None] * TG; NN /= np.linalg.norm(NN, axis=1)[:, None]; WV = np.cross(TG, NN)
    kdc = KDTree(len(CEN))
    for i, p in enumerate(CEN): kdc.insert(p, i)
    kdc.balance(); ntuck = 0
    for v in BODYV:
        hw_ = v[dfL].get(HEADG, 0) > 0.01   # 頭の点（あごの下の毛）は、帯を少し（6mm まで）こえる所だけ下げる（肩で毛のすじが帯を横切った）
        co = np.array(v.co); _, i, dd = kdc.find(co)
        if dd > 0.04 or not HIT[i]: continue
        r_ = co - CEN[i]; h = r_ @ NN[i]; w = r_ @ WV[i]; tt = r_ @ TG[i]
        if abs(w) < W2s[i] + 0.001 and abs(tt) < 0.02 and -TKB / 2 - 0.001 < h < (0.006 if hw_ else 0.015):   # 2026-12-01: 帯のはばより少し外まで（肩で毛のすじが帯を横切った）
            v.co = Vector(co - NN[i] * (h + TKB / 2 + 0.001)); ntuck += 1
    INP = np.array([inside_pack(p) for p in C_]); oi = np.where(~INP)[0]
    out_ = np.zeros(len(C_), bool); out_[max(oi.min() - 1, 0):min(oi.max() + 2, len(C_))] = True   # 外の点＋両はしにリュックの中の 1 点
    band(CEN[out_], NRM_[out_], W2s[out_], 'mint', 'strap')
    LOG.setdefault('strap', []).append(dict(side=sg, hit=int(HIT.sum()), n=len(C_), tucked=ntuck, path=[[round(float(a),4) for a in c]+[int(HIT[i]), bool(inside_pack(C_[i]))] for i, c in enumerate(CEN)]))

# ---- 仕上げと確かめ: 部品の点が体の中に入っている数（体の面の内がわ 1.5mm より深い）
# 面の向き: 閉じた部品は形から（recalc）、開いた皮（頭のカラメル・ふちのカラメル・プリンの側面と上面）は面ごとに「中の点から外へ」にそろえる
# （開いた皮を recalc にまかせると裏返り、外から見えずに中の面が見えた。2026-12-01 検査）
SHEET_REF = {'head_caramel': C, 'rim_caramel': np.array([AX[0], AX[1], 0.9]), 'pudding': np.array([AX[0], AX[1], 0.9]), 'pudding_top': np.array([AX[0], AX[1], 0.9])}
VT = {v: t for t, vs in TAGV.items() for v in vs}
closed = [f for f in NEWF if VT[f.verts[0]] not in SHEET_REF]
bmesh.ops.recalc_face_normals(bm, faces=closed)
nflip = 0
# 皮ごとに、面の多数決で向きを決めて全部そろえる（grid の面の巡りは 1 つの皮の中で同じ。面ごとに決めると、頭のカラメルのへりの壁が裏返る）
for f in NEWF:
    ref = SHEET_REF.get(VT[f.verts[0]])
    if ref is None or VT[f.verts[0]] == 'head_caramel': continue
    f.normal_update()
    if np.array(f.normal) @ (np.array(f.calc_center_median()) - ref) < 0: f.normal_flip(); nflip += 1
for tg_, ref in (('head_caramel', C),):
    fs_ = [f for f in NEWF if VT[f.verts[0]] == tg_]
    for f in fs_: f.normal_update()
    vote = sum(np.sign(np.array(f.normal) @ (np.array(f.calc_center_median()) - ref)) for f in fs_)
    if vote < 0:
        for f in fs_: f.normal_flip()
        nflip += len(fs_)
LOG['sheet_faces_flipped'] = nflip
NEWF_SET = set(NEWF)
# 2026-12-01 修正（検査: 首の後ろ・腰ベルトの上の毛のぎざぎざ）: 形はならしたが、体の絵に生成の持ち手・ベルトの暗いかげが描かれていて、
# ぎざぎざの色の段に見えた（色だけの撮影で確かめた）。その範囲の体の面は、ほかの直した面と同じ 1 つの毛の色（いちばん多く使われている UV の点）にする
from collections import Counter
UVC = Counter((round(l[uvL].uv.x, 5), round(l[uvL].uv.y, 5)) for f in bm.faces if f.material_index == 0 for l in f.loops)
UVF = Vector(UVC.most_common(1)[0][0])
def in_fix(p): return (abs(p.x) < 0.10 and 0.415 < p.z < 0.50 and p.y > 0.12) or (0.16 < abs(p.x) < 0.225 and -0.075 < p.y < 0.11 and 0.205 < p.z < 0.31)
nrc = 0
for f in bm.faces:
    if f.material_index != 0 or f in NEWF_SET: continue
    if all(in_fix(v.co) for v in f.verts) and not any(v[dfL].get(g, 0) > 0.05 for v in f.verts for g in ARMG):
        for l in f.loops: l[uvL].uv = UVF
        nrc += 1
LOG['fur_recolor'] = dict(faces=nrc, uv=[round(UVF.x, 4), round(UVF.y, 4)])
bmesh.ops.triangulate(bm, faces=NEWF)
pen = {}
for tg, vs in TAGV.items():
    n_in = 0
    for v in vs:
        q, nq, _, d = BVH.find_nearest(v.co)
        if q is not None and (np.array(v.co) - np.array(q)) @ np.array(nq) < -0.0015 and d > 0.0015: n_in += 1
    pen[tg] = [n_in, len(vs)]
LOG['inside_body'] = pen
bm.to_mesh(me); me.update()
LOG['new_tris'] = CNT; LOG['new_tris_total'] = sum(CNT.values()); LOG['tris'] = sum(len(p.vertices) - 2 for p in me.polygons)
save('stage4.blend')
dump(LOG, wpath('v1-parts-log.json')); print('V1PARTS', json.dumps(LOG))
