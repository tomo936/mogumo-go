# くま v2（2026-12-01）: 新しい手順（docs/superpowers/specs/2026-12-01-avatar-pipeline-research.md）で、持ち物を手で作り直す。
# 入力 = work/v1/stage4.blend（v1 の段 4: 体・骨・重み・顔はオーナーの OK のまま使う）。出力 = work/stage4.blend（この後 stage5.py だけ）。
# ① 生成の形のリュック・ベルト・飾り（pack・strap・deco）と、v1 のクッキーの板（cookie）の面を消す → ② 穴を毛でふさぐ
# ③ 手で作る部品を置く（色は parts.md の平らな色。1 色 = パレットの絵の 1 マス。投影しない）:
#    リュック本体・フタ・バックル 2・持ち手・よこポケット＋ボタン（左右）・ファスナーと点線（左右）・チャーム（クッキー・三日月・コンパス、左右）・
#    肩ベルト（ピンク）＋長さ調整金具＋下のベルト（むらさき）（左右）・クッキー（板＋チョコ 7 つ）
# 左がわは右がわの鏡（オーナー決定）。重み: リュックの部品 = pack 100%、ベルト・クッキー = chest 100%。
# 使い方: blender -b -P v2_parts.py -- ../config.json
import os, sys
sys.path.insert(0, '/home/otosa/mogumo-go/art/characters/_animal2/scripts')
from a2 import *
import bmesh
from mathutils.kdtree import KDTree

LOG = {}
bpy.ops.wm.open_mainfile(filepath=wpath('v1/stage4.blend'))   # 顔まで済んだ v1（顔はオーナーの OK のまま）
ob = bpy.data.objects['avatar']; me = ob.data
V0 = np.array([v.co for v in me.vertices]); lab0 = lab_of(me)
N0 = np.array([v.normal for v in me.vertices])

# ---- 色（parts.md §6。近い色だけまとめた: フタ #fdb5c8・肩ベルト #fbb0c5・よこポケット #f7aabc → リュック #f8aec2、下ベルト #be85aa → むらさき #bb87ad）
HEX = dict(pink='f8aec2', handle='d989a5', purple='bb87ad', zip='a57fa6', dough='d2915c', choco='5e2c16', gold='f9d29c', rim='b6b4d7', white='ffffff')
CN = list(HEX)

# ---- ① 消す: 生成のリュック・飾り・v1 のクッキー、と、背中のリュックの所（体の毛のぎざぎざも含む）の面。
# ベルト（strap）の面は消さずに毛の色にする（細い穴をふさぐと面が乱れるので。新しいベルトがその上にかぶさる）
bm = bmesh.new(); bm.from_mesh(me)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
labL = bm.verts.layers.int.get('lab'); segL = bm.faces.layers.int.get('seg'); uvL = bm.loops.layers.uv.active; dfL = bm.verts.layers.deform.verify()
FUR = NI['fur']; KILL = {NI[n] for n in ('pack', 'deco', 'cookie')}
CUT = dict(x=0.165, z=[0.245, 0.535], y=0.04)          # 背中の消す範囲（|x|・高さ・この y より後ろ）
def in_cut(p): return abs(p[0]) < CUT['x'] and CUT['z'][0] < p[2] < CUT['z'][1] and p[1] > CUT['y']
dead = [f for f in bm.faces if any(v[labL] in KILL or in_cut(v.co) for v in f.verts)]; LOG['faces_removed'] = len(dead)
bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
bm.verts.ensure_lookup_table(); seen = {}; comps = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; seen[v.index] = len(comps); mem = []
    while st:
        a_ = st.pop(); mem.append(a_)
        for e in a_.link_edges:
            b_ = e.other_vert(a_)
            if b_.index not in seen: seen[b_.index] = len(comps); st.append(b_)
    comps.append(mem)
big = max(range(len(comps)), key=lambda i: len(comps[i]))
frag = [v for i, m in enumerate(comps) if i != big for v in m]; LOG['fragment_verts_removed'] = len(frag)
if frag: bmesh.ops.delete(bm, geom=frag, context='VERTS')

# ---- 毛の色の UV: 体の絵で「毛の色に近い」画素の所の点の UV だけを候補にする（リュックのピンクがにじんだ所を使わない）
TEX = pixels(tex_of(ob))[:, :, :3]; TH, TW = TEX.shape[:2]
def texel(uv): return TEX[min(int(uv[1] * TH), TH - 1) % TH, min(int(uv[0] * TW), TW - 1) % TW]
furv = [v for v in bm.verts if v[labL] == FUR]
fcol = np.array([texel(l.uv) for v in furv[::7] for l in [v.link_loops[0][uvL]] if v.link_loops])
FURC = np.median(fcol, 0); LOG['fur_rgb'] = (FURC * 255).round().tolist()
kdo = KDTree(len(bm.verts)); uvo = []
for v in bm.verts:
    good = None
    for l2 in v.link_loops:
        if l2.face[segL] == FUR and np.abs(texel(l2[uvL].uv) - FURC).max() < 0.10 and v[labL] == FUR: good = l2[uvL].uv.copy(); break
    kdo.insert(v.co, len(uvo)); uvo.append(good)
kdo.balance()
LOG['good_uv'] = sum(u is not None for u in uvo)
# 背中の新しい面の色: 毛の色にいちばん近い画素の UV 1 つ（面ごとに変えると、まだらになった）
UV_BACK = min((u for u in uvo if u is not None), key=lambda u: float(np.abs(texel(u) - FURC).sum()))
UV_ANY = next(u for u in uvo if u is not None)
def fur_uv(p):
    for _, i_, _ in kdo.find_n(p, 400):
        if uvo[i_] is not None: return uvo[i_]
    return UV_ANY
# ベルトの面 → 毛の色（面ごとに近くのきれいな毛の UV 1 つ）
SL = NI['strap']; nstrap = 0
for f in bm.faces:
    if any(v[labL] == SL for v in f.verts):
        u_ = fur_uv(f.calc_center_median()); f[segL] = FUR; nstrap += 1
        for l in f.loops: l[uvL].uv = u_
LOG['strap_faces_recolored'] = nstrap

# ---- ② 穴をふさぐ。背中の大きい穴: 後ろから見た平面（x, z）で、へりの多角形の中に格子の点を置いて三角形に分け（制約つきドロネー）、
# 奥行き y は、へりとそのまわりの毛の点に当てた薄板スプライン（なめらかに曲がる面）で決める。小さい穴は今までどおり（ふさぐ → ならす）
# へりの点が 2 本より多いへりを持つ（穴どうしが 1 点で触れる）所は、その点のまわりの面も消して、穴を単純な輪にする
for _ in range(5):
    cnt = {}
    for e in bm.edges:
        if e.is_boundary:
            for v in e.verts: cnt[v] = cnt.get(v, 0) + 1
    badv = [v for v, c_ in cnt.items() if c_ > 2]
    if not badv: break
    bmesh.ops.delete(bm, geom=list({f for v in badv for f in v.link_faces}), context='FACES_ONLY')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
LOG['pinch_fix_left'] = len(badv)
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector
bE = set(e for e in bm.edges if e.is_boundary); loops_e = []
while bE:
    e0 = bE.pop(); grp = [e0]; vs_ = set(e0.verts); g_ = True
    while g_:
        g_ = False
        for e in list(bE):
            if e.verts[0] in vs_ or e.verts[1] in vs_: grp.append(e); vs_ |= set(e.verts); bE.discard(e); g_ = True
    loops_e.append(grp)
loops_e.sort(key=len, reverse=True); LOG['holes'] = [len(g) for g in loops_e]
def order_loop(grp):
    adj = {}
    for e in grp:
        a_, b_ = e.verts; adj.setdefault(a_, []).append(b_); adj.setdefault(b_, []).append(a_)
    if any(len(x) != 2 for x in adj.values()): return None
    st = grp[0].verts[0]; out = [st]; prev = None; cur = st
    while True:
        nx = [w for w in adj[cur] if w is not prev][0]
        if nx is st: break
        out.append(nx); prev, cur = cur, nx
    return out
def wavg(vs):
    ws = {}
    for v in vs:
        for gk, w_ in v[dfL].items(): ws[gk] = ws.get(gk, 0) + w_ / len(vs)
    return ws
PATCH_V = []; NEWBACK = []
# 大きい穴
ring = order_loop(loops_e[0])
if ring is None:
    adj = {}
    for e in loops_e[0]:
        for v in e.verts: adj[v] = adj.get(v, 0) + 1
    bad_ = [v for v, c_ in adj.items() if c_ != 2]
    print('V2PARTS', json.dumps(LOG)); print('BADLOOP', len(loops_e[0]), [(np.round(v.co, 3).tolist(), adj[v]) for v in bad_][:20]); sys.exit(1)
B2 = np.array([[v.co.x, v.co.z] for v in ring]); BY_ = np.array([v.co.y for v in ring])
# スプラインの点: へり＋まわり 4cm の後ろ向きの毛の点（間引き）
near = []
for v in bm.verts:
    if v.link_faces and v.normal.y > 0.35 and v[labL] == FUR:
        d2 = np.min(np.hypot(B2[:, 0] - v.co.x, B2[:, 1] - v.co.z))
        if 0.004 < d2 < 0.04 and v.co.y > CUT['y'] - 0.03: near.append((v.co.x, v.co.z, v.co.y))
near = np.array(near[::3]) if near else np.zeros((0, 3))
SP_ = np.vstack([np.c_[B2, BY_], near]); LOG['tps_points'] = len(SP_)
def tps_fit(P, lam=2e-5):
    X = P[:, :2]; Y = P[:, 2]; n_ = len(X); d = np.hypot(X[:, None, 0] - X[None, :, 0], X[:, None, 1] - X[None, :, 1])
    K = np.where(d > 0, d * d * np.log(d + 1e-12), 0) + lam * np.eye(n_); Pm = np.c_[np.ones(n_), X]
    A = np.block([[K, Pm], [Pm.T, np.zeros((3, 3))]]); sol = np.linalg.solve(A, np.r_[Y, np.zeros(3)])
    return lambda q: (lambda dd: (np.where(dd > 0, dd * dd * np.log(dd + 1e-12), 0) @ sol[:n_]) + sol[n_] + sol[n_ + 1] * q[:, 0] + sol[n_ + 2] * q[:, 1])(np.hypot(q[:, None, 0] - X[None, :, 0], q[:, None, 1] - X[None, :, 1]))
tps = tps_fit(SP_)
LOG['tps_resid_mm'] = round(float(np.abs(tps(SP_[:, :2]) - SP_[:, 2]).max()) * 1000, 2)
def inside_poly(q, P):
    x_, y_ = q[:, 0][:, None], q[:, 1][:, None]; x1, y1 = P[:, 0][None], P[:, 1][None]; x2, y2 = np.roll(P[:, 0], -1)[None], np.roll(P[:, 1], -1)[None]
    c_ = ((y1 > y_) != (y2 > y_)) & (x_ < (x2 - x1) * (y_ - y1) / (y2 - y1 + 1e-12) + x1); return c_.sum(1) % 2 == 1
GS = 0.014; gx, gz = np.meshgrid(np.arange(B2[:, 0].min(), B2[:, 0].max(), GS), np.arange(B2[:, 1].min(), B2[:, 1].max(), GS))
G = np.c_[gx.ravel(), gz.ravel()]; G = G[inside_poly(G, B2)]
dmin = np.array([np.min(np.hypot(B2[:, 0] - q[0], B2[:, 1] - q[1])) for q in G]); G = G[dmin > GS * 0.6]
vco, _, fcs, vorig, _, _ = delaunay_2d_cdt([Vector(p_) for p_ in B2] + [Vector(p_) for p_ in G], [], [list(range(len(B2)))], 1, 1e-7)
nb_ = len(B2); ws_all = wavg(ring)
from mathutils.kdtree import KDTree as KD2
kdb = KD2(len(ring))
for i, v in enumerate(ring): kdb.insert((v.co.x, 0, v.co.z), i)
kdb.balance()
newv = {}
def vert_of(k):
    o_ = [x for x in vorig[k]]
    if o_ and o_[0] < nb_: return ring[o_[0]]
    if k in newv: return newv[k]
    q = np.array([vco[k][0], vco[k][1]]); y_ = float(tps(q[None])[0])
    v = bm.verts.new((q[0], y_, q[1])); v[labL] = FUR
    nn = kdb.find_n((q[0], 0, q[1]), 6); wsum = {}; tw = 0
    for _, i_, d_ in nn:
        w0 = 1 / max(d_, 1e-4); tw += w0
        for gk, w_ in ring[i_][dfL].items(): wsum[gk] = wsum.get(gk, 0) + w_ * w0
    for gk, w_ in wsum.items(): v[dfL][gk] = w_ / tw
    newv[k] = v; PATCH_V.append(v); return v
nbad = 0
for fc in fcs:
    vs = [vert_of(k) for k in fc]
    if len(set(vs)) < 3: nbad += 1; continue
    try: f = bm.faces.new(vs)
    except ValueError: nbad += 1; continue
    f.normal_update()
    if f.normal.y < 0: f.normal_flip()
    f.material_index = 0; f[segL] = FUR; f.smooth = True
    for l in f.loops: l[uvL].uv = UV_BACK
    NEWBACK.append(f)
LOG['back_patch'] = dict(boundary=nb_, grid=len(G), faces=len(NEWBACK), bad=nbad)
# 小さい穴（持ち手の根もとなど）
for grp in loops_e[1:]:
    bv_ = {v for e in grp for v in e.verts}; ws_ = wavg(bv_); before = set(bm.faces)
    fs = bmesh.ops.holes_fill(bm, edges=grp, sides=0)['faces']
    if not fs: continue
    if len(grp) > 6:
        fs = bmesh.ops.poke(bm, faces=fs)['faces']
    patch = [f for f in bm.faces if f not in before]
    tri = bmesh.ops.triangulate(bm, faces=patch)['faces']
    iv = list({v for f in tri for v in f.verts if v not in bv_})
    for v in iv:
        v[labL] = FUR
        for gk, w_ in ws_.items(): v[dfL][gk] = w_
    for _ in range(30):
        newp_ = [sum((e.other_vert(v).co for e in v.link_edges), v.co * 0) / len(v.link_edges) for v in iv]
        for v, q_ in zip(iv, newp_): v.co = v.co * 0.5 + q_ * 0.5
    for f in tri:
        f.material_index = 0; f[segL] = FUR; u_ = fur_uv(f.calc_center_median())
        for l in f.loops: l[uvL].uv = u_
    PATCH_V += iv
# 首の後ろ（リュックの上、頭の下）の生成のとがりをならす（v1 ではリュックの持ち手に隠れていた）
NK = [v for v in bm.verts if abs(v.co.x) < 0.16 and 0.505 < v.co.z < 0.585 and v.co.y > 0.07 and v.link_faces and not v.is_boundary]
for _ in range(8):
    newp_ = [sum((e.other_vert(v).co for e in v.link_edges), v.co * 0) / len(v.link_edges) for v in NK]
    for v, q_ in zip(NK, newp_): v.co = v.co * 0.4 + q_ * 0.6
LOG['neck_smoothed'] = len(NK)
# 体の絵でリュックのピンクがにじんだ毛の面（画素の青 > 緑）を毛の色に
npink = 0
for f in bm.faces:
    if f.material_index != 0 or f[segL] != FUR: continue
    uv_ = sum((l[uvL].uv for l in f.loops), Vector((0, 0))) / len(f.loops); c_ = texel(uv_)
    if c_[2] > c_[1] + 0.01:
        u_ = fur_uv(f.calc_center_median()); npink += 1
        for l in f.loops: l[uvL].uv = u_
LOG['pink_faces_recolored'] = npink
bl_ = [e for e in bm.edges if e.is_boundary]
if bl_:   # 残った細いすき間: 近い点をまとめる
    bmesh.ops.remove_doubles(bm, verts=list({v for e in bl_ for v in e.verts}), dist=0.004)
    bl_ = [e for e in bm.edges if e.is_boundary]
    if bl_: bmesh.ops.holes_fill(bm, edges=bl_, sides=0)
LOG['fill_inner_verts'] = len(PATCH_V); LOG['boundary_left'] = sum(1 for e in bm.edges if e.is_boundary)
LOG['boundary_left_at'] = [np.round((e.verts[0].co + e.verts[1].co) / 2, 3).tolist() for e in bm.edges if e.is_boundary]
if os.environ.get('NOPARTS'):
    bm.to_mesh(me); me.update(); save('dbg-noparts.blend'); print('V2PARTS', json.dumps(LOG)); sys.exit(0)
# ---- パレットの絵（128×128、4×4 マス・1 マス 32px。小さく表示したときのミップでもとなりの色とまざりにくい）
CS = 32; T = np.ones((128, 128, 4), np.float32)
for i, n in enumerate(CN):
    r_, c_ = divmod(i, 4); T[r_ * CS:(r_ + 1) * CS, c_ * CS:(c_ + 1) * CS, :3] = np.array([int(HEX[n][k:k + 2], 16) for k in (0, 2, 4)], np.float32) / 255
img = bpy.data.images.new('parts', 128, 128); img.pixels.foreach_set(T.ravel()); img.update()   # 行 0 = 下（UV の v=0）
img.filepath_raw = wpath('parts-tex.png'); img.file_format = 'PNG'; img.save(); img.pack()
mat = bpy.data.materials.new('parts'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes['Principled BSDF']
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; tn.interpolation = 'Closest'; nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 1.0; bs.inputs['Metallic'].default_value = 0.0
names = [m.name for m in me.materials]
MI = names.index('cookie'); me.materials[MI] = mat          # v1 のクッキーの材質の場所を使う（クッキーの面は消した）
def cuv(n): i = CN.index(n); r_, c_ = divmod(i, 4); return ((c_ + 0.5) / 4, (r_ + 0.5) / 4)

NEWF = []; CNT = {}; ALLNEW = []
def grid(P, color, label, bone, close_u=True, cap0=None, cap1=None, close_v=False, smooth=True, tag=None):
    """P[i][k] = 点（i = 行、k = 周）。行どうしを四角でつなぐ。cap0・cap1 = 最初・最後の行をふさぐ点"""
    gi = ob.vertex_groups[bone].index; L = NI[label]
    def nv(p):
        v = bm.verts.new([float(a) for a in p]); v[labL] = L; v[dfL][gi] = 1.0; ALLNEW.append(v); return v
    R = [[nv(p) for p in row] for row in P]; nk = len(R[0]); fs = []
    for i in range(len(R) if close_v else len(R) - 1):
        i2 = (i + 1) % len(R)
        for k in range(nk if close_u else nk - 1):
            k2 = (k + 1) % nk; fs.append(bm.faces.new([R[i][k], R[i2][k], R[i2][k2], R[i][k2]]))
    for cp, row, rev in ((cap0, R[0], False), (cap1, R[-1], True)):
        if cp is None: continue
        c_ = nv(cp)
        for k in range(nk if close_u else nk - 1):
            k2 = (k + 1) % nk; fs.append(bm.faces.new([c_, row[k2], row[k]] if not rev else [c_, row[k], row[k2]]))
    for f in fs:
        f.material_index = MI; f[segL] = L; f.smooth = smooth
        for l in f.loops: l[uvL].uv = cuv(color)
    NEWF.extend(fs); CNT[tag or color] = CNT.get(tag or color, 0) + 2 * len(fs); return fs

def sgnpow(a, e): return np.sign(a) * np.abs(a) ** e
def rbox(c, h, e=0.3, nu=32, nv=16):
    """丸い箱（超楕円体）。行 = 下→上"""
    c = np.asarray(c, float); h = np.asarray(h, float)
    th = np.linspace(-np.pi, np.pi, nu, endpoint=False); ph = np.linspace(-np.pi / 2, np.pi / 2, nv + 1)[1:-1]
    rows = [[c + h * np.array([sgnpow(np.cos(p), e) * sgnpow(np.cos(t), e), sgnpow(np.cos(p), e) * sgnpow(np.sin(t), e), sgnpow(np.sin(p), e)]) for t in th] for p in ph]
    return rows, c - [0, 0, h[2]], c + [0, 0, h[2]]
def box(c, h, color, label, bone, e=0.3, nu=32, nv=16, tag=None):
    rows, b0, b1 = rbox(c, h, e, nu, nv); return grid(rows, color, label, bone, cap0=b0, cap1=b1, tag=tag)
def se_x(c, h, e, y, z):
    """超楕円体の +x の面の x（y・z の所）"""
    q = 2 / e; s = 1 - abs((y - c[1]) / h[1]) ** q - abs((z - c[2]) / h[2]) ** q
    return c[0] + h[0] * max(s, 0) ** (1 / q)
def frame(n, up):
    n = np.asarray(n, float); n /= np.linalg.norm(n); u = np.asarray(up, float); u = u - (u @ n) * n; u /= np.linalg.norm(u); return n, u, np.cross(u, n)
def disc(c, n, up, R, t, side, face, label, bone, face_r=None, ring=None, segs=24, back=None, tag=None):
    """平たい円柱（面の向き n）。side = ふちの色、face = 表の色（face_r があれば内側だけ face、外の輪は ring の色）。back = 裏の色"""
    n, u, w = frame(n, up); c = np.asarray(c, float); th = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    P = lambda r, h: [c + r * (np.cos(a) * u + np.sin(a) * w) + h * n for a in th]
    grid([P(R, -t / 2), P(R, t / 2)], side, label, bone, smooth=False, tag=tag)
    if face_r:
        grid([P(R, t / 2), P(face_r, t / 2)], ring, label, bone, smooth=False, tag=tag)
        grid([P(face_r, t / 2)], face, label, bone, cap1=c + t / 2 * n, smooth=False, tag=tag)
    else:
        grid([P(R, t / 2)], face, label, bone, cap1=c + t / 2 * n, smooth=False, tag=tag)
    grid([P(R, -t / 2)], back or side, label, bone, cap0=c - t / 2 * n, smooth=False, tag=tag)
def dome(c, n, r, hgt, color, label, bone, segs=10, rows=4, tag=None):
    """半球（ふくらみ hgt）。底は面に埋める"""
    n, u, w = frame(n, [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0]); c = np.asarray(c, float); th = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    R_ = [[c + r * np.cos(p) * (np.cos(a) * u + np.sin(a) * w) + (hgt * np.sin(p) - 0.3 * hgt) * n for a in th] for p in np.linspace(0, np.pi / 2, rows + 1)[:-1]]
    grid(R_, color, label, bone, cap1=c + 0.7 * hgt * n, tag=tag)
def tube(pts, r, color, label, bone, segs=8, caps=True, tag=None):
    pts = [np.asarray(p, float) for p in pts]; rows = []
    for i, p in enumerate(pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d)
        a = np.cross(d, [0, 0, 1] if abs(d[2]) < 0.9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(d, a)
        rows.append([p + r * (np.cos(t) * a + np.sin(t) * b) for t in np.linspace(0, 2 * np.pi, segs, endpoint=False)])
    grid(rows, color, label, bone, cap0=pts[0] if caps else None, cap1=pts[-1] if caps else None, tag=tag)

# ======== リュック（pack の骨に 100%）
PK = dict(c=np.array([0, 0.177, 0.39]), h=np.array([0.124, 0.078, 0.122]), e=0.28)
box(PK['c'], PK['h'], 'pink', 'pack', 'pack', PK['e'], 28, 14, tag='pack_body')
LID = dict(c=np.array([0, 0.180, 0.459]), h=np.array([0.1265, 0.0845, 0.0575]), e=0.28)   # フタ: 本体の上 0.2H をおおう（後ろへ 7mm・横へ 2.5mm・上へ 5mm 出る）
box(LID['c'], LID['h'], 'pink', 'pack', 'pack', LID['e'], 28, 10, tag='lid')
BY = PK['c'][1] + PK['h'][1]; LY = LID['c'][1] + LID['h'][1]       # 本体・フタの後ろの面の y
for sx in (-1, 1):   # バックル: フタのふちから下がるベルト＋金具の枠、フタの上のベルト
    x = sx * 0.066
    zl = LID['c'][2] - LID['h'][2]                                   # フタの下のふち
    box([x, LY + 0.001, zl + 0.024], [0.0165, 0.0032, 0.026], 'purple', 'pack', 'pack', 0.35, 10, 5, tag='buckle')   # フタの上のベルト
    box([x, BY + 0.003, zl - 0.018], [0.0165, 0.0045, 0.024], 'purple', 'pack', 'pack', 0.35, 10, 5, tag='buckle')   # 本体の上のベルト
    box([x, BY + 0.0075, zl - 0.022], [0.0205, 0.0028, 0.014], 'purple', 'pack', 'pack', 0.25, 10, 5, tag='buckle')  # 金具
# 持ち手（上の面のまん中、x の向きの半分のだ円の輪）
hc = np.array([0, PK['c'][1] - 0.004, LID['c'][2] + LID['h'][2] - 0.004])
tube([hc + [0.05 * np.cos(a), 0, 0.036 * np.sin(a)] for a in np.linspace(0, np.pi, 13)], 0.0058, 'handle', 'pack', 'pack', 8, tag='handle')
for sg in (1, -1):   # 左右（左 = +x を作り、右は鏡）
    # よこポケット＋フタ＋ボタン
    pc = np.array([sg * 0.146, 0.205, 0.322]); ph = np.array([0.026, 0.047, 0.048]); pe = 0.35
    box(pc, ph, 'pink', 'pack', 'pack', pe, 16, 8, tag='pocket')
    xo = abs(pc[0]) + se_x([0, pc[1], pc[2]], ph, pe, 0.205, 0.352)
    box([sg * (xo + 0.0015), 0.205, 0.352], [0.0035, 0.049, 0.019], 'pink', 'pack', 'pack', 0.3, 12, 6, tag='pocket')
    dome([sg * (xo + 0.004), 0.205, 0.343], [sg, 0, 0], 0.0085, 0.006, 'purple', 'pack', 'pack', tag='button')
    # ファスナー（よこの面のまん中、縦）と点線、上に引き手
    ys, z0, z1 = 0.176, 0.37, 0.497
    zs = np.linspace(z0, z1, 7)
    tube([[sg * (se_x(PK['c'], PK['h'], PK['e'], ys, z) + 0.001), ys, z] for z in zs], 0.0032, 'zip', 'pack', 'pack', 6, tag='zipper')
    for z in np.arange(0.38, 0.49, 0.017):
        dome([sg * se_x(PK['c'], PK['h'], PK['e'], ys + 0.014, z), ys + 0.014, z], [sg, 0, 0], 0.0032, 0.002, 'zip', 'pack', 'pack', 6, 1, tag='dots')
    pull = np.array([sg * (se_x(PK['c'], PK['h'], PK['e'], ys, z1) + 0.004), ys, z1 - 0.002])
    box(pull, [0.003, 0.006, 0.009], 'zip', 'pack', 'pack', 0.4, 12, 6, tag='zipper')
    # チャーム: クッキーのバッジ（よこの面、ファスナーの上）・三日月とコンパス（後ろのかどにぶら下がる。斜め後ろ向き）
    bx = se_x(PK['c'], PK['h'], PK['e'], ys, 0.448)
    disc([sg * (bx + 0.004), ys, 0.448], [sg, 0, 0], [0, 0, 1], 0.021, 0.006, 'dough', 'dough', 'pack', 'pack', segs=16, tag='charm')
    for du, dv in ((-0.008, 0.007), (0.009, 0.004), (0.0, -0.009)):
        dome([sg * (bx + 0.007), ys + du, 0.448 + dv], [sg, 0, 0], 0.0035, 0.0022, 'choco', 'pack', 'pack', 6, 2, tag='charm')
    nd = np.array([sg * 0.6, 0.8, 0.0])
    cres = np.array([sg * 0.131, 0.252, 0.432]); comp = np.array([sg * 0.133, 0.257, 0.39])
    # 三日月: 弧にそった太さの変わる棒（まん中が太く、両はしは細くとがる）。口は斜め後ろ下へ
    n_, u_, w_ = frame(nd, [0, 0, 1]); rows = []
    for k, a in enumerate(np.linspace(np.radians(40), np.radians(320), 15)):
        f_ = np.sin(np.pi * k / 14); rad = 0.0008 + 0.0042 * f_
        ctr_ = cres + 0.0115 * (np.cos(a) * w_ + np.sin(a) * u_)
        d_ = -np.sin(a) * w_ + np.cos(a) * u_; a1 = np.cos(a) * w_ + np.sin(a) * u_
        rows.append([ctr_ + rad * (np.cos(t) * a1 + 0.55 * np.sin(t) * n_) for t in np.linspace(0, 2 * np.pi, 8, endpoint=False)])
    grid(rows, 'gold', 'pack', 'pack', cap0=np.mean(rows[0], 0), cap1=np.mean(rows[-1], 0), tag='charm')
    disc(comp, nd, [0, 0, 1], 0.019, 0.007, 'rim', 'white', 'pack', 'pack', face_r=0.0135, ring='rim', segs=16, back='rim', tag='charm')
    # 針（小さな菱形の棒）
    tube([comp + 0.0045 * n_ + [0, 0, -0.008], comp + 0.0045 * n_ + [0, 0, 0.008]], 0.0018, 'zip', 'pack', 'pack', 4, tag='charm')
    # 金のひも: 三日月とコンパスの上から、リュックの後ろのかどの中へ（浮かせない）
    for ctr_, rr in ((cres, 0.0115), (comp, 0.019)):
        top_ = ctr_ + [0, 0, rr + 0.0035]
        tube([top_ - [0, 0, 0.004], top_, np.array([sg * 0.116, 0.243, top_[2] + 0.012])], 0.0014, 'gold', 'pack', 'pack', 5, tag='cord')

# 元の絵に合わせる（2026-12-01 検査: うしろの絵の本体の幅 370px = 0.262、よこの絵で背中は頭の後ろとほぼそろう）:
# リュックの部品をまとめて、横に 1.048 倍・前へ 1.5cm
PSX, PDY = 1.048, -0.015
for v in ALLNEW: v.co.x *= PSX; v.co.y += PDY
PK['c'][1] += PDY; PK['h'][0] *= PSX
# ======== 肩ベルト（chest に 100%）: 生成のベルトの外の面の点（左がわ = +x で測った値）を目印にして道を引き、
# 体の中（胸のまん中 O）から目印へ向けた光線が体の面に当たる所へ寄せる（腕は体の外なので、先に胴に当たる）。面の向きはまわりでならす。
# はしの 2 点はリュックの中（見えない）。ピンク = リュックの上 → 肩 → 胸の前の調整金具、むらさき = 金具 → わきの下 → リュックの下
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update()
body_faces = [f for f in bm.faces if f not in set(NEWF)]
BVH = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in body_faces])
CTRL = [(0.105, 0.15, 0.47), (0.122, 0.105, 0.49), (0.138, 0.06, 0.515), (0.148, 0.01, 0.52), (0.136, -0.06, 0.49), (0.136, -0.095, 0.452),
        (0.142, -0.112, 0.415), (0.150, -0.112, 0.385), (0.160, -0.10, 0.352), (0.178, -0.072, 0.332), (0.192, -0.035, 0.318), (0.196, 0.005, 0.315),
        (0.19, 0.045, 0.31), (0.165, 0.09, 0.305), (0.13, 0.125, 0.305), (0.105, 0.15, 0.31)]
ADJ_I = 7                                                    # 調整金具の目印（胸の前、parts.md F (1010,925) 付近）
def catmull(P, n_per):
    P = [np.array(p, float) for p in P]; out = []; idx = []
    for i in range(len(P) - 1):
        p0 = P[max(i - 1, 0)]; p1 = P[i]; p2 = P[i + 1]; p3 = P[min(i + 2, len(P) - 1)]
        for s in np.linspace(0, 1, n_per, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s * s + (-p0 + 3 * p1 - 3 * p2 + p3) * s ** 3)); idx.append(i + s)
    out.append(P[-1]); idx.append(len(P) - 1); return np.array(out), np.array(idx)
def inside_pack(p): return abs(p[0]) < PK['h'][0] - 0.004 and p[1] > PK['c'][1] - PK['h'][1] + 0.004
# 2026-12-01 検査の直し: 平たい帯（角だけ丸い四角の断面）・はしは丸く・毛の上にじかに乗せる（すき間なし）。
# リュックの中の点も、外に出た所の面の向きを使う（向きがねじれて、リュックのふちで葉っぱのようにとがっていた）
TK = 0.007; SINK = 0.001      # 帯の厚み・帯の内がわの面を毛へ 1mm 沈める
def band_row(c, tg, nn, W2, T2, n=12, e=0.18):
    wv = np.cross(tg, nn)
    return [c + W2 * sgnpow(np.cos(t), e) * wv + T2 * sgnpow(np.sin(t), e) * nn for t in np.linspace(-np.pi, np.pi, n, endpoint=False)]
def band(CEN, NRM, W2s, color, tag):
    """CEN の道にそった平たい帯。両はしは帯の幅の半円で丸くとじる"""
    rows = []; F = []
    for i in range(len(CEN)):
        tg = CEN[min(i + 1, len(CEN) - 1)] - CEN[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        nn = NRM[i] - (NRM[i] @ tg) * tg; nn /= np.linalg.norm(nn); F.append((tg, nn))
        rows.append(band_row(CEN[i], tg, nn, W2s[i], TK / 2))
    def cap(i, sgn):
        tg, nn = F[i]; out = []
        for a in np.linspace(0, np.pi / 2, 6)[1:]:
            out.append(band_row(CEN[i] + sgn * W2s[i] * np.sin(a) * tg, tg, nn, max(W2s[i] * np.cos(a), 0.0015), TK / 2 * (1 - 0.35 * np.sin(a) ** 4)))
        return out
    head = cap(0, -1)[::-1]; tail = cap(len(CEN) - 1, 1)
    allr = head + rows + tail
    grid(allr, color, 'strap', 'chest', cap0=np.mean(allr[0], 0), cap1=np.mean(allr[-1], 0), tag=tag)
_newv = {v for f in NEWF for v in f.verts}; BODYV = [v for v in bm.verts if v not in _newv]
for sg in (1, -1):
    ms_ = (lab0 == NI['strap']) & (sg * V0[:, 0] > 0); SP = V0[ms_]; SN = N0[ms_]
    C_, I_ = catmull([(sg * x, y, z) for x, y, z in CTRL], 6)   # 帯の向きがなめらかに変わるよう、点を細かく
    NRM = np.zeros_like(C_); HIT = np.zeros(len(C_), bool); SRC = []
    for i, p in enumerate(C_):
        if inside_pack(p): SRC.append('pack'); continue
        d_ = np.linalg.norm(SP - p, axis=1); k_ = np.argsort(d_)[:10]
        if d_[k_[0]] < 0.02:
            q = SP[k_[:4]].mean(0); nn = SN[k_[:6]].mean(0); nn /= np.linalg.norm(nn)
            C_[i] = q; NRM[i] = nn; HIT[i] = True; SRC.append('old'); continue
        q, nq, _, dist = BVH.find_nearest(Vector(p)); q = np.array(q); nq = np.array(nq)
        C_[i] = q; NRM[i] = nq; HIT[i] = True; SRC.append('in' if (p - q) @ nq < 0 else 'near')
    hi = np.where(HIT)[0]
    for i in np.where(~HIT)[0]: NRM[i] = NRM[hi[np.argmin(np.abs(hi - i))]]   # リュックの中 = いちばん近い外の点の向き
    for it in range(30):    # 面の向きと道をならす（はしは動かさない。向きは強めに = 帯の面が段にならない）
        NRM[1:-1] = (NRM[:-2] + 2 * NRM[1:-1] + NRM[2:]) / 4; NRM /= np.linalg.norm(NRM, axis=1)[:, None]
        if it < 9: C_[1:-1] = (C_[:-2] + 2 * C_[1:-1] + C_[2:]) / 4
    # ならしで毛から浮いた所（首のつけ根などのへこみ）は、毛の面へもどす（体の中に入った所はそのまま）
    # 道と毛の面の高さの差（+ = 浮き）を道にそってならしてから引く（毛のでこぼこはなぞらない = 帯の面が段にならない）
    nback = 0
    for it in range(2):
        dd_ = np.zeros(len(C_))
        for i in hi:
            q, nq, _, _ = BVH.find_nearest(Vector(C_[i])); dd_[i] = (C_[i] - np.array(q)) @ NRM[i]
        for _ in range(8): dd_[1:-1] = np.where(HIT[1:-1], (dd_[:-2] + 2 * dd_[1:-1] + dd_[2:]) / 4, dd_[1:-1])
        dd_ = np.where(HIT, dd_, 0.0); C_ -= NRM * dd_[:, None]; nback = int((dd_ > 0.0005).sum())
    CEN = C_ + NRM * (TK / 2 - SINK) * HIT[:, None]
    W2s = np.array([(0.0376 if I_[i] <= ADJ_I else 0.028) / 2 for i in range(len(CEN))])
    # 帯の下の毛だけを、帯の内がわの面より 1mm 下へ（帯の幅の中だけ。まわりは押さない = 溝を作らない）
    TG = np.array([CEN[min(i + 1, len(CEN) - 1)] - CEN[max(i - 1, 0)] for i in range(len(CEN))]); TG /= np.linalg.norm(TG, axis=1)[:, None]
    NN = NRM - (NRM * TG).sum(1)[:, None] * TG; NN /= np.linalg.norm(NN, axis=1)[:, None]; WV = np.cross(TG, NN)
    kdc = KDTree(len(CEN))
    for i, p in enumerate(CEN): kdc.insert(p, i)
    kdc.balance(); ntuck = 0
    for v in BODYV:
        co = np.array(v.co); _, i, dd = kdc.find(co)
        if dd > 0.04 or not HIT[i]: continue
        r_ = co - CEN[i]; h = r_ @ NN[i]; w = r_ @ WV[i]; tt = r_ @ TG[i]
        if abs(w) < W2s[i] - 0.001 and abs(tt) < 0.012 and -TK / 2 - 0.001 < h < 0.012:
            v.co = Vector(co - NN[i] * (h + TK / 2 + 0.001)); ntuck += 1
    LOG.setdefault('tucked', []).append(ntuck); LOG.setdefault('reprojected', []).append(nback)
    # 帯はリュックの外の所だけ（はしの丸みがリュックのかべに当たって終わる。リュックの中へななめに入れると、かべの外に細い三角が残ってとげに見えた）
    out_ = np.zeros(len(C_), bool); out_[hi.min():hi.max() + 1] = True
    ip = (I_ <= ADJ_I + 0.01) & out_; iu = (I_ >= ADJ_I - 0.01) & out_
    band(CEN[ip], NRM[ip], W2s[ip], 'pink', 'strap_pink')
    band(CEN[iu], NRM[iu], W2s[iu], 'purple', 'strap_purple')
    i = int(np.argmin(np.abs(I_ - ADJ_I)))
    tg = CEN[i + 1] - CEN[i - 1]; tg /= np.linalg.norm(tg); nn = NRM[i] - (NRM[i] @ tg) * tg; nn /= np.linalg.norm(nn); wv = np.cross(tg, nn)
    ctr = CEN[i]
    rows = []
    for p in np.linspace(-np.pi / 2, np.pi / 2, 7)[1:-1]:
        rows.append([ctr + 0.0225 * sgnpow(np.cos(p), 0.3) * sgnpow(np.cos(t), 0.3) * wv + 0.007 * sgnpow(np.cos(p), 0.3) * sgnpow(np.sin(t), 0.3) * nn + 0.022 * sgnpow(np.sin(p), 0.3) * tg
                     for t in np.linspace(-np.pi, np.pi, 12, endpoint=False)])
    grid(rows, 'purple', 'strap', 'chest', cap0=ctr - 0.022 * tg, cap1=ctr + 0.022 * tg, tag='adjuster')
    LOG.setdefault('strap', []).append(dict(side=sg, src={k: SRC.count(k) for k in set(SRC)}, adj=np.round(ctr, 3).tolist()))

# ======== クッキー（chest に 100%）: v1 と同じ板（場所・向き・大きさ・ふちのゆれ）を、平らな生地の色で。チョコ 7 つは小さな半球（別の面の色）
RD = CFG['replace_disc']; c = np.array(RD['center'], float); n = np.array(RD['normal'], float); n /= np.linalg.norm(n)
if n[1] > 0: n = -n
eu = np.array([1.0, 0, 0]) - n[0] * n; eu /= np.linalg.norm(eu); ev = np.cross(n, eu)
if ev[2] < 0: ev = -ev
c = c + n * RD.get('shift_n', 0.0); R = RD['D'] / 2; t = RD['t']
SEG = 32; rng = np.random.default_rng(3); th = np.linspace(0, 2 * np.pi, SEG, endpoint=False)
wob = 1 + RD.get('bump', 0.03) * (0.6 * np.sin(5 * th + 0.7) + 0.4 * np.sin(9 * th + 2.1) + 0.3 * rng.standard_normal(SEG) / 2)
rc = R - t / 2; rng2 = np.random.default_rng(7)
def P3(rr, hz, k): return c + rr * (np.cos(th[k]) * eu + np.sin(th[k]) * ev) + hz * n
rows = []
for s in (0.25, 0.5, 0.75):   # 上の面: 少しぼこぼこ（形で。0.8mm の高さのゆれ）
    rows.append([P3(rc * wob[k] * s, t / 2 + 0.0012 * (1 - s) + 0.0008 * rng2.standard_normal(), k) for k in range(SEG)])
for ph in np.radians([90, 60, 30, 0, -30, -60, -90]):
    rows.append([P3(rc * wob[k] + t / 2 * np.cos(ph), t / 2 * np.sin(ph), k) for k in range(SEG)])
for s in (0.75, 0.5, 0.25):
    rows.append([P3(rc * wob[k] * s, -t / 2 - 0.0006 * (1 - s), k) for k in range(SEG)])
grid(rows, 'dough', 'cookie', 'chest', cap0=c + (t / 2 + 0.0014) * n, cap1=c - (t / 2 + 0.0008) * n, tag='cookie')
CH = json.load(open(wpath('v1/replace-disc-log.json')))['chips']
for cu, cw, _ in CH:
    p = c + R * (cu * eu + cw * ev) + (t / 2 + 0.0004) * n
    dome(p, n, 0.0094, 0.0047, 'choco', 'cookie', 'chest', 10, 3, tag='chips')

bmesh.ops.recalc_face_normals(bm, faces=NEWF)
bmesh.ops.triangulate(bm, faces=NEWF)
bm.to_mesh(me); me.update()
LOG['new_tris'] = CNT; LOG['new_tris_total'] = sum(CNT.values()); LOG['tris'] = sum(len(p.vertices) - 2 for p in me.polygons)
save('stage4.blend')
dump(LOG, wpath('v2-parts-log.json')); print('V2PARTS', json.dumps(LOG))
