# しば v1（2026-12-01）: 新しい手順（docs/superpowers/specs/2026-12-01-avatar-pipeline-research.md）の C「からだの形を整える」。
# 入力 = work/stage3-raw.blend（段 3 まで: 生成の形 t123・区分け・骨・重み）。出力 = work/stage3.blend（この後 stage4.py → v1_parts.py → stage5.py）。
# ① 生成の形のリュック（pack）と、頭の上のプリン（プリン・カラメルの区分けで高さ 0.845 より上）の面を消す
# ② 生成のベルト（strap）とカラメル（頭に残った所）の面は消さずに毛の色にし、形のでっぱりをならす
#    （ベルト = まわりの毛の点を止めて中をならす = 帯の下の毛の面になる。カラメル = 弱いならしで たれのでこぼこを消す）
# ③ 穴をふさぐ（大きい穴 = へりの点の主成分の面に格子を置いて三角形に分け、奥行きは薄板スプライン。小さい穴 = ふさぐ → ならす。くまの v2_parts.py と同じ）
# 色は「毛の色に近い画素」の UV を面ごとに使う（投影しない）。手で作る部品は v1_parts.py（段 4 の後）。
# 使い方: blender -b -P scripts/v1_cut.py -- config.json
import os, sys
sys.path.insert(0, '/home/otosa/mogumo-go/art/characters/_animal2/scripts')
from a2 import *
import bmesh
from mathutils.kdtree import KDTree
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

LOG = {}
bpy.ops.wm.open_mainfile(filepath=wpath('stage3-raw.blend'))
ob = bpy.data.objects['avatar']; me = ob.data
AX = np.array([-0.0024, 0.0077])           # プリンの軸（生成のプリンの点の平均）
ZC = 0.845                                  # これより上のプリン・カラメルは消す
bm = bmesh.new(); bm.from_mesh(me)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
labL = bm.verts.layers.int.get('lab'); segL = bm.faces.layers.int.get('seg'); uvL = bm.loops.layers.uv.active; dfL = bm.verts.layers.deform.verify()
FUR, WHITE, PACK, STRAP, PUD, CAR = (NI[n] for n in ('fur', 'white', 'pack', 'strap', 'pudding', 'caramel'))


PKG = ob.vertex_groups['pack'].index; HDG = ob.vertex_groups['head'].index
BOX = dict(x=0.185, z=[0.185, 0.47], y=0.11)   # 背中のリュックの所（生成のリュックのかけら・ベルトのぎざぎざも消す）。しっぽ（pack の骨に 100%）は残す
def is_tail(v): return v[labL] != PACK and v[dfL].get(PKG, 0.0) > 0.999
def killv(v):
    p = v.co
    if v[labL] == PACK: return True
    if abs(p.x) < BOX['x'] and BOX['z'][0] < p.z < BOX['z'][1] and p.y > BOX['y'] and not is_tail(v) and v[dfL].get(HDG, 0.0) < 0.99: return True   # 首の後ろ（持ち手の根もとの輪・かけら）まで。頭は消さない
    if v[labL] in (PUD, CAR) and p.z > ZC: return True
    if p.z > ZC + 0.015 and np.hypot(p.x - AX[0], p.y - AX[1]) < 0.15: return True
    return False


dead = [f for f in bm.faces if any(killv(v) for v in f.verts)]; LOG['faces_removed'] = len(dead)
bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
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
frag = [v for i, m in enumerate(comps) if i != big for v in m]; LOG['fragments'] = sorted([len(m) for i, m in enumerate(comps) if i != big], reverse=True)[:10]
if frag: bmesh.ops.delete(bm, geom=frag, context='VERTS')
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()

# ---- ② でっぱりをならす
def nbr_mean(v): return sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)
SV = [v for v in bm.verts if v[labL] == STRAP and not v.is_boundary and abs(v.co.x) < 0.175]   # 腕とのすき間（|x| ≥ 0.175）はならさない（腕と胴のあいだに膜ができた）
for _ in range(300):                       # ベルト: まわりを止めて中をならす（細い帯なので、帯の下の毛の面になる）
    np_ = [nbr_mean(v) for v in SV]
    for v, q in zip(SV, np_): v.co = q
NKV = [v for v in bm.verts if abs(v.co.x) < 0.075 and 0.43 < v.co.z < 0.50 and v.co.y > 0.12 and not v.is_boundary]   # 首の後ろの、生成の持ち手の根もとの輪（頭の下）: まわりを止めて中をならす
for _ in range(200):
    np_ = [nbr_mean(v) for v in NKV]
    for v, q in zip(NKV, np_): v.co = q
LOG['neck_ring_smoothed'] = len(NKV)
CV = [v for v in bm.verts if v[labL] == CAR and not v.is_boundary]
for _ in range(80):                        # カラメル: ならし（Taubin、縮まない）。25 回では生成のたれの盛り上がりが、だまりの外に毛の色のこぶとして残った
    for f_ in (0.5, -0.53):
        np_ = [nbr_mean(v) for v in CV]
        for v, q in zip(CV, np_): v.co = v.co + f_ * (q - v.co)
LOG['smoothed'] = dict(strap=len(SV), caramel=len(CV))

# ---- 毛の色の UV（体の絵で毛・白い毛の色に近い画素の所の点だけ）
TEX = pixels(tex_of(ob))[:, :, :3]; TH, TW = TEX.shape[:2]
def texel(uv): return TEX[min(int(uv[1] * TH), TH - 1) % TH, min(int(uv[0] * TW), TW - 1) % TW]
FC_ = np.array(CFG['repaint']['colors']['fur']) / 255; WC_ = np.array(CFG['repaint']['colors']['white']) / 255
def ref_med(L, C):
    s_ = [texel(v.link_loops[0][uvL].uv) for v in bm.verts if v[labL] == L and v.link_loops][::5]
    s_ = np.array(s_); return np.median(s_[np.abs(s_ - C).max(1) < 0.2], 0)
FURC, WHC = ref_med(FUR, FC_), ref_med(WHITE, WC_); LOG['fur_rgb'] = (FURC * 255).round().tolist(); LOG['white_rgb'] = (WHC * 255).round().tolist()
kdo = KDTree(len(bm.verts)); uvo = []
for v in bm.verts:
    good = None
    if v[labL] in (FUR, WHITE):
        ref = FURC if v[labL] == FUR else WHC
        for l2 in v.link_loops:
            if l2.face[segL] == v[labL] and np.abs(texel(l2[uvL].uv) - ref).max() < 0.10: good = l2[uvL].uv.copy(); break
    kdo.insert(v.co, len(uvo)); uvo.append(good)
kdo.balance()
LOG['good_uv'] = sum(u is not None for u in uvo)
UV_ANY = min((u for u in uvo if u is not None), key=lambda u: float(np.abs(texel(u) - FURC).sum()))
def fur_uv(p, only_fur=True):
    for _, i_, _ in kdo.find_n(p, 400):
        u = uvo[i_]
        if u is not None and (not only_fur or np.abs(texel(u) - FURC).max() < 0.10): return u
    return UV_ANY
nre = 0
for f in bm.faces:
    if any(v[labL] in (STRAP, CAR) for v in f.verts):
        u_ = UV_ANY; f[segL] = FUR; nre += 1   # 1 つの毛の色（面ごとに変えると、まだらになった）
        for l in f.loops: l[uvL].uv = u_
for v in bm.verts:
    if v[labL] in (STRAP, CAR): v[labL] = FUR
LOG['faces_recolored'] = nre

# ---- ③ 穴をふさぐ
for _ in range(5):   # へりの点が 2 本より多いへり（穴どうしが 1 点で触れる）を単純な輪に
    cnt = {}
    for e in bm.edges:
        if e.is_boundary:
            for v in e.verts: cnt[v] = cnt.get(v, 0) + 1
    badv = [v for v, c_ in cnt.items() if c_ > 2]
    if not badv: break
    bmesh.ops.delete(bm, geom=list({f for v in badv for f in v.link_faces}), context='FACES_ONLY')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
def loops_of():
    bE = set(e for e in bm.edges if e.is_boundary); out = []
    while bE:
        e0 = bE.pop(); grp = [e0]; vs_ = set(e0.verts); g_ = True
        while g_:
            g_ = False
            for e in list(bE):
                if e.verts[0] in vs_ or e.verts[1] in vs_: grp.append(e); vs_ |= set(e.verts); bE.discard(e); g_ = True
        out.append(grp)
    return sorted(out, key=len, reverse=True)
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
def tps_fit(P, lam=2e-5):
    X = P[:, :2]; Y = P[:, 2]; n_ = len(X); d = np.hypot(X[:, None, 0] - X[None, :, 0], X[:, None, 1] - X[None, :, 1])
    K = np.where(d > 0, d * d * np.log(d + 1e-12), 0) + lam * np.eye(n_); Pm = np.c_[np.ones(n_), X]
    A = np.block([[K, Pm], [Pm.T, np.zeros((3, 3))]]); sol = np.linalg.solve(A, np.r_[Y, np.zeros(3)])
    return lambda q: (lambda dd: (np.where(dd > 0, dd * dd * np.log(dd + 1e-12), 0) @ sol[:n_]) + sol[n_] + sol[n_ + 1] * q[:, 0] + sol[n_ + 2] * q[:, 1])(np.hypot(q[:, None, 0] - X[None, :, 0], q[:, None, 1] - X[None, :, 1]))
def inside_poly(q, P):
    x_, y_ = q[:, 0][:, None], q[:, 1][:, None]; x1, y1 = P[:, 0][None], P[:, 1][None]; x2, y2 = np.roll(P[:, 0], -1)[None], np.roll(P[:, 1], -1)[None]
    c_ = ((y1 > y_) != (y2 > y_)) & (x_ < (x2 - x1) * (y_ - y1) / (y2 - y1 + 1e-12) + x1); return c_.sum(1) % 2 == 1
LOG['holes'] = []
for grp in loops_of():
    ring = order_loop(grp)
    if ring is None or len(ring) < 40:
        continue
    P3 = np.array([v.co for v in ring]); C3 = P3.mean(0)
    # 面の向き: へりの点のまわりの面の法線の平均の逆（穴の外向き）→ 投影の向き n。面内の 2 軸 a・b
    nrm = np.mean([np.array(f.normal) for v in ring for f in v.link_faces], 0); n = nrm / np.linalg.norm(nrm)
    if C3[1] > 0.05 and C3[2] < 0.5: n = np.array([0.0, 1.0, 0.0])   # 背中の穴: 後ろへまっすぐ（しっぽに引っぱられて傾かない）
    a = np.cross(n, [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(n, a)
    to2 = lambda P: np.c_[(P - C3) @ a, (P - C3) @ b]; dep = lambda P: (P - C3) @ n
    B2 = to2(P3); BY = dep(P3); ntl = np.array([not is_tail(v) for v in ring])   # しっぽのへりの点は当てはめに使わない（三角形にはつなぐ）
    near = []
    for v in (bm.verts if C3[2] < 0.8 else []):   # 頭の上の穴（プリンの下、見えない）はへりだけで平らに
        if v.link_faces and not v.is_boundary and np.array(v.normal) @ n > 0.3 and not is_tail(v):
            q = to2(np.array(v.co)[None])[0]; d2 = np.min(np.hypot(B2[:, 0] - q[0], B2[:, 1] - q[1]))
            if 0.004 < d2 < 0.04 and abs(dep(np.array(v.co)[None])[0]) < 0.08: near.append((q[0], q[1], dep(np.array(v.co)[None])[0]))
    near = np.array(near[::3]) if near else np.zeros((0, 3))
    SP_ = np.vstack([np.c_[B2, BY][ntl], near]); tps = tps_fit(SP_)
    GS = 0.012; gx, gz = np.meshgrid(np.arange(B2[:, 0].min(), B2[:, 0].max(), GS), np.arange(B2[:, 1].min(), B2[:, 1].max(), GS))
    G = np.c_[gx.ravel(), gz.ravel()]; G = G[inside_poly(G, B2)]
    if len(G): dmin = np.array([np.min(np.hypot(B2[:, 0] - q[0], B2[:, 1] - q[1])) for q in G]); G = G[dmin > GS * 0.6]
    vco, _, fcs, vorig, _, _ = delaunay_2d_cdt([Vector(p_) for p_ in B2] + [Vector(p_) for p_ in G], [], [list(range(len(B2)))], 1, 1e-7)
    nb_ = len(B2); kdb = KDTree(len(ring))
    for i, v in enumerate(ring): kdb.insert(Vector((B2[i, 0], B2[i, 1], 0)), i)
    kdb.balance(); newv = {}; nf = 0; nbad = 0
    def vert_of(k):
        o_ = list(vorig[k])
        if o_ and o_[0] < nb_: return ring[o_[0]]
        if k in newv: return newv[k]
        q = np.array([vco[k][0], vco[k][1]]); d_ = float(tps(q[None])[0])
        v = bm.verts.new((C3 + q[0] * a + q[1] * b + d_ * n).tolist()); v[labL] = FUR
        wsum = {}; tw = 0
        for _, i_, dd in kdb.find_n((q[0], q[1], 0), 6):
            w0 = 1 / max(dd, 1e-4); tw += w0
            for gk, w_ in ring[i_][dfL].items(): wsum[gk] = wsum.get(gk, 0) + w_ * w0
        for gk, w_ in wsum.items(): v[dfL][gk] = w_ / tw
        newv[k] = v; return v
    for fc in fcs:
        vs = [vert_of(k) for k in fc]
        if len(set(vs)) < 3: nbad += 1; continue
        try: f = bm.faces.new(vs)
        except ValueError: nbad += 1; continue
        f.normal_update()
        if np.array(f.normal) @ n < 0: f.normal_flip()
        f.material_index = 0; f[segL] = FUR; f.smooth = True; nf += 1
        u_ = UV_ANY
        for l in f.loops: l[uvL].uv = u_
    LOG['holes'].append(dict(kind='tps', boundary=nb_, center=np.round(C3, 3).tolist(), n=np.round(n, 2).tolist(), faces=nf, bad=nbad,
                             resid_mm=round(float(np.abs(tps(SP_[:, :2]) - SP_[:, 2]).max()) * 1000, 2)))
for grp in loops_of():   # 小さい穴
    bv_ = {v for e in grp for v in e.verts}; wsum = {}
    for v in bv_:
        for gk, w_ in v[dfL].items(): wsum[gk] = wsum.get(gk, 0) + w_ / len(bv_)
    before = set(bm.faces)
    fs = bmesh.ops.holes_fill(bm, edges=grp, sides=0)['faces']
    if not fs: continue
    if len(grp) > 6: fs = bmesh.ops.poke(bm, faces=fs)['faces']
    patch = [f for f in bm.faces if f not in before]
    tri = bmesh.ops.triangulate(bm, faces=patch)['faces']
    iv = list({v for f in tri for v in f.verts if v not in bv_})
    for v in iv:
        v[labL] = FUR
        for gk, w_ in wsum.items(): v[dfL][gk] = w_
    for _ in range(30):
        np_ = [nbr_mean(v) for v in iv]
        for v, q_ in zip(iv, np_): v.co = v.co * 0.5 + q_ * 0.5
    for f in tri:
        f.material_index = 0; f[segL] = FUR; u_ = fur_uv(f.calc_center_median(), False)
        for l in f.loops: l[uvL].uv = u_
    LOG['holes'].append(dict(kind='small', boundary=len(grp)))
bl_ = [e for e in bm.edges if e.is_boundary]
LOG['boundary_at'] = [np.round((e.verts[0].co + e.verts[1].co) / 2, 3).tolist() for e in bl_]
if bl_:   # 残った細いすき間: 近い点をまとめてふさぐ（くまと同じ）
    bmesh.ops.remove_doubles(bm, verts=list({v for e in bl_ for v in e.verts}), dist=0.004)
    bl_ = [e for e in bm.edges if e.is_boundary]
    if bl_: bmesh.ops.holes_fill(bm, edges=bl_, sides=0)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
LOG['boundary_left'] = sum(1 for e in bm.edges if e.is_boundary)
bm.to_mesh(me); me.update()
LOG['tris'] = sum(len(p.vertices) - 2 for p in me.polygons)
save('stage3.blend')
dump(LOG, wpath('v1-cut-log.json')); print('V1CUT', json.dumps(LOG))
