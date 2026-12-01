# うさぎ v1（2026-12-01）: 新しい手順の C「からだの形を整える」。ねこの v1_cut.py を写した。
# 形 u456 はリュック・ベルトを消した絵から作ったので、生成のリュック・ベルトは無い（pack の区分けは骨の置き場所のための背中の点。消さない）。
# 入力 = work/stage3-raw.blend。出力 = work/stage3.blend（この後 stage4.py → v1_parts.py → stage5.py）。
# ①b 体から浮いた薄い板（あごの下・腕のつけね）を消す ②' 右手（こぶし）のとげを軽くならす ③ 穴をふさぐ
# （1 回目の形 t123 の、リュック・ベルトを消す ① ② と しっぽを球へ寄せる ④ は、USE_T123 = True のときだけ）
# ③ 穴をふさぐ（しばと同じ: 大きい穴 = 薄板スプライン、小さい穴 = ふさいでならす）
# 使い方: blender -b -P scripts/v1_cut.py -- config.json
import os, sys
sys.path.insert(0, '/home/otosa/mogumo-go/art/characters/_animal2/scripts')
from a2 import *
import bmesh
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

LOG = {}
bpy.ops.wm.open_mainfile(filepath=wpath('stage3-raw.blend'))
ob = bpy.data.objects['avatar']; me = ob.data
bm = bmesh.new(); bm.from_mesh(me)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
labL = bm.verts.layers.int.get('lab'); segL = bm.faces.layers.int.get('seg'); uvL = bm.loops.layers.uv.active; dfL = bm.verts.layers.deform.verify()
FUR, PACK, STRAP = (NI[n] for n in ('fur', 'pack', 'strap')); WHITE = -99
HDG = ob.vertex_groups['head'].index
BOX = dict(x=0.215, z=[0.19, 0.47], y=0.05)   # 背中の広い範囲（生成のリュックのよこ・ベルトのつけねのちぎれた面ごと消し、なめらかな面でふさぐ）
def is_tail(v): p = v.co; return v[labL] != PACK and abs(p.x) < 0.09 and p.z < 0.215 and p.y > 0.11
SLAB = set()
USE_T123 = False
PITS = [(-0.095, 0.525, 0.028)]   # くぼみの場所（x・z・消す半径 m）
def killv(v):
    p = v.co
    if not USE_T123: return False
    if v[labL] == PACK: return True
    if v.index in SLAB: return True
    if v[labL] == STRAP and p.y > 0.1 and p.z > 0.44: return True   # 首の後ろのベルト・持ち手の根もとの輪
    if abs(p.x) < BOX['x'] and BOX['z'][0] < p.z < BOX['z'][1] and p.y > BOX['y'] and not is_tail(v) and v[dfL].get(HDG, 0.0) < 0.99: return True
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
# ---- ①b 薄い板（生成のベルト・リュックのふち・串のあとが体から浮いた 1 枚の面）を消す: 点から内がわへ FLAP_D の中に別の面があれば板（毛の面の下は体の中で、遠くまで何も無い）。
# 胴の高さ（首より下・足より上）だけ。消したあとは下の ③ でふさぐ
FLAP_D = 0.007
def flap_pass(zone=None):
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
    bvf = BVHTree.FromBMesh(bm)
    bad = set()
    for v in bm.verts:
        p = v.co
        if zone is not None:
            if not zone(p) or not v.link_faces: continue
        elif not (0.12 < p.z < 0.465) or v[dfL].get(HDG, 0.0) > 0.5 or not v.link_faces: continue
        n = v.normal
        h = bvf.ray_cast(p - n * 0.0004, -n, FLAP_D)
        if h[0] is None: continue
        if h[2] in {f.index for f in v.link_faces}: continue
        bad.add(v)
    dead = [f for f in bm.faces if sum(1 for v in f.verts if v in bad) >= 2]
    bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.verts.ensure_lookup_table(); seen = {}; cs = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen[v.index] = 1; mem = []
        while st:
            a_ = st.pop(); mem.append(a_)
            for e in a_.link_edges:
                b_ = e.other_vert(a_)
                if b_.index not in seen: seen[b_.index] = 1; st.append(b_)
        cs.append(mem)
    big_ = max(cs, key=len); fr_ = [v for m in cs if m is not big_ for v in m]
    if fr_: bmesh.ops.delete(bm, geom=fr_, context='VERTS')
    # 消したあとにのこった、1 辺だけでつながる細いへりの三角（ささくれ）を 3 回はがす
    for _ in range(3):
        bm.faces.ensure_lookup_table()
        sl = [f for f in bm.faces if sum(1 for e in f.edges if e.is_boundary) >= 2]
        if not sl: break
        bmesh.ops.delete(bm, geom=sl, context='FACES_ONLY')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    return dict(flap_verts=len(bad), faces=len(dead), frag=len(fr_))
LOG['flaps'] = [flap_pass(), flap_pass(), flap_pass(lambda p: p.x < -0.12 and 0.42 < p.z < 0.53 and p.y < 0.02), flap_pass(lambda p: p.x < -0.12 and 0.42 < p.z < 0.53 and p.y < 0.02)]
# ②' 右手（だんごを持つこぶし、x < −0.15・y < −0.06・z 0.28〜0.44）: 毛のとげ（へりの細い先）を、となりの平均へ半分ずつ 6 回寄せる（串の穴の形は残す）
HSM = [v for v in bm.verts if v.co.x < -0.15 and v.co.y < -0.06 and 0.28 < v.co.z < 0.44 and v.link_edges and not v.is_boundary]
for _ in range(6):
    np_ = [sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) for v in HSM]
    for v, q_ in zip(HSM, np_): v.co = v.co * 0.5 + q_ * 0.5
LOG['hand_smoothed'] = len(HSM)
# あごの下（頭の下の面、下向き）: 毛のつららのような垂れ（つららの先がとがる）を、となりの平均へ寄せてならす（12 回）
bm.normal_update()
CSM = [v for v in bm.verts if 0.4 < v.co.z < 0.53 and v.normal.z < -0.15 and v.link_edges and not v.is_boundary]
for _ in range(12):
    np_ = [sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) for v in CSM]
    for v, q_ in zip(CSM, np_): v.co = v.co * 0.5 + q_ * 0.5
LOG['chin_smoothed'] = len(CSM)
STRAP0 = [v for v in bm.verts if v[labL] == STRAP]   # ベルトの点（下で毛の色に変わる前に覚える）
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()

def nbr_mean(v): return sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)
# ---- 毛の色の UV（体の絵で毛・白い毛の色に近い画素の所の点だけ）
TEX = pixels(tex_of(ob))[:, :, :3]; TH, TW = TEX.shape[:2]
def texel(uv): return TEX[min(int(uv[1] * TH), TH - 1) % TH, min(int(uv[0] * TW), TW - 1) % TW]
FC_ = np.array(CFG['repaint']['colors']['fur']) / 255
def ref_med(L, C):
    s_ = [texel(v.link_loops[0][uvL].uv) for v in bm.verts if v[labL] == L and v.link_loops][::5]
    s_ = np.array(s_); return np.median(s_[np.abs(s_ - C).max(1) < 0.2], 0)
FURC = ref_med(FUR, FC_); WHC = FURC; LOG['fur_rgb'] = (FURC * 255).round().tolist(); LOG['white_rgb'] = LOG['fur_rgb']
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
UV_WHITE = UV_ANY
NS = [v for v in bm.verts if v[labL] in (FUR, WHITE)]; NSL = [v[labL] for v in NS]; kdn = KDTree(len(NS))
for i_, v in enumerate(NS): kdn.insert(v.co, i_)
kdn.balance()
nre = 0
for f in bm.faces:
    if any(v[labL] == STRAP for v in f.verts):
        L_ = NSL[kdn.find(f.calc_center_median())[1]]   # いちばん近いベルトでない点の毛の色（ピンク／白）
        u_ = UV_ANY if L_ == FUR else UV_WHITE; f[segL] = L_; nre += 1
        for l in f.loops: l[uvL].uv = u_
for v in bm.verts:
    if v[labL] == STRAP: v[labL] = FUR
LOG['faces_recolored'] = nre

# ---- ④ しっぽ（わた玉）: 生成のしっぽの上はリュックのふちとつながってちぎれていた → しっぽの点を当てはめた球へ寄せる（毛の小さな凹凸は 3 割のこす）。
# 体とのつけね（y 0.115〜0.135）はなめらかに 0 へ
TP = [v for v in bm.verts if abs(v.co.x) < 0.085 and 0.1 < v.co.z < 0.23 and v.co.y > 0.115] if USE_T123 else []
if TP:
    P_ = np.array([v.co for v in TP]); sol = np.linalg.lstsq(np.c_[2 * P_, np.ones(len(P_))], (P_ ** 2).sum(1), rcond=None)[0]
    TC = sol[:3]; TR = float(np.sqrt(sol[3] + TC @ TC))
    for v in TP:
        d = np.array(v.co) - TC; r = np.linalg.norm(d); w = sstep((v.co.y - 0.115) / 0.02)
        v.co = Vector(TC + d / r * (r * (1 - w) + w * (TR + 0.3 * (r - TR))))
    LOG['tail_sphere'] = dict(c=np.round(TC, 4).tolist(), r=round(TR, 4), verts=len(TP))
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
def fill_holes_all():
    for grp in loops_of():
        ring = order_loop(grp)
        if ring is None or len(ring) < 40:
            continue
        P3 = np.array([v.co for v in ring]); C3 = P3.mean(0)
        if C3[2] > 0.47: continue   # 頭の下（首の後ろ、持ち手の根もと）の穴は小さい穴と同じにふさぐ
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
            L_ = NSL[kdn.find(f.calc_center_median())[1]]   # いちばん近い元の点の毛の色（ピンク／白）
            f.material_index = 0; f[segL] = L_; u_ = UV_ANY if L_ == FUR else UV_WHITE
            for l in f.loops: l[uvL].uv = u_
        LOG['holes'].append(dict(kind='small', boundary=len(grp)))
fill_holes_all()
# ---- ② ベルト（strap）の面と、そのまわり 1 輪の面を消す（うさぎ: 生成のベルトは毛から立った うね で、ならすと体と腕のあいだに膜が残った）。③ でふさぐ
STV = {v for v in STRAP0 if v.is_valid} if USE_T123 else set()
STV |= {e.other_vert(v) for v in STV for e in v.link_edges}
dead_s = [f for f in bm.faces if any(v in STV for v in f.verts)]
bmesh.ops.delete(bm, geom=dead_s, context='FACES_ONLY')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
LOG['strap_deleted'] = len(dead_s); LOG['flaps2'] = flap_pass()
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()

fill_holes_all()
# ---- ⑤ 口の左（キャラの右）のほほのくぼみ（生成の形の深い穴。顔の当てはめでも埋まらなかった）: まわりの面ごと消して、前から見た薄板スプラインでふさぐ（ねこの v1_parts.py の refill を写した）
def nrm(a): a = np.asarray(a, float); return a / np.linalg.norm(a)
def loops_near(C, R):
    bE = set(e for e in bm.edges if e.is_boundary and min(np.linalg.norm(np.array(v.co) - C) for v in e.verts) < R); out = []
    while bE:
        e0 = bE.pop(); grp = [e0]; vs_ = set(e0.verts); g_ = True
        while g_:
            g_ = False
            for e in list(bE):
                if e.verts[0] in vs_ or e.verts[1] in vs_: grp.append(e); vs_ |= set(e.verts); bE.discard(e); g_ = True
        out.append(grp)
    return sorted(out, key=len, reverse=True)
def refill(C, R, n, lab, uvc, name):
    """C のまわり R の体の面を消し、できた穴を、外の面からなめらかにつないだ面（薄板スプライン、向き n から見た高さ）でふさぐ"""
    C = np.asarray(C, float); n = nrm(n)
    dead = [f for f in bm.faces if f.material_index == 0 and any(np.linalg.norm(np.array(v.co) - C) < R for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
    for _ in range(5):   # 穴のへりが 1 点で触れる所をほどく
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        cnt = {}
        for e in bm.edges:
            if e.is_boundary and min(np.linalg.norm(np.array(v.co) - C) for v in e.verts) < R * 1.8:
                for v in e.verts: cnt[v] = cnt.get(v, 0) + 1
        badv = [v for v, c_ in cnt.items() if c_ > 2]
        if not badv: break
        bmesh.ops.delete(bm, geom=list({f for v in badv for f in v.link_faces}), context='FACES_ONLY')
    lps = loops_near(C, R * 1.8); ring = order_loop(lps[0]) if lps else None
    info = dict(removed=len(dead), loops=[len(g) for g in lps])
    if ring is None: LOG.setdefault('refill', {})[name] = info; return
    P3 = np.array([v.co for v in ring]); C3 = P3.mean(0)
    a = np.cross(n, [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(n, a)
    to2 = lambda P: np.c_[(P - C3) @ a, (P - C3) @ b]; dep = lambda P: (P - C3) @ n
    B2 = to2(P3); near = []
    for v in bm.verts:
        if not v.link_faces or v.is_boundary: continue
        p = np.array(v.co)
        if np.linalg.norm(p - C3) > R * 2.5 or np.array(v.normal) @ n < 0.2: continue
        q = to2(p[None]); d2 = np.min(np.hypot(B2[:, 0] - q[0, 0], B2[:, 1] - q[0, 1]))
        if 0.003 < d2 < 0.02 and not inside_poly(q, B2)[0]: near.append((q[0, 0], q[0, 1], dep(p[None])[0]))
    near = np.array(near[::2]) if near else np.zeros((0, 3))
    SP_ = np.vstack([np.c_[B2, dep(P3)], near]); tps = tps_fit(SP_)
    GS = 0.005; gx, gz = np.meshgrid(np.arange(B2[:, 0].min(), B2[:, 0].max(), GS), np.arange(B2[:, 1].min(), B2[:, 1].max(), GS))
    G = np.c_[gx.ravel(), gz.ravel()]; G = G[inside_poly(G, B2)]
    if len(G): G = G[np.array([np.min(np.hypot(B2[:, 0] - q[0], B2[:, 1] - q[1])) for q in G]) > GS * 0.6]
    vco, _, fcs, vorig, _, _ = delaunay_2d_cdt([Vector(p_) for p_ in B2] + [Vector(p_) for p_ in G], [], [list(range(len(B2)))], 1, 1e-7)
    nb_ = len(B2); kdb = KDTree(len(ring))
    for i, v in enumerate(ring): kdb.insert(Vector((B2[i, 0], B2[i, 1], 0)), i)
    kdb.balance(); newv = {}; nf = 0
    def vert_of(k):
        o_ = list(vorig[k])
        if o_ and o_[0] < nb_: return ring[o_[0]]
        if k in newv: return newv[k]
        q = np.array([vco[k][0], vco[k][1]]); v = bm.verts.new((C3 + q[0] * a + q[1] * b + float(tps(q[None])[0]) * n).tolist()); v[labL] = lab
        wsum = {}; tw = 0
        for _, i_, dd in kdb.find_n((q[0], q[1], 0), 6):
            w0 = 1 / max(dd, 1e-4); tw += w0
            for gk, w_ in ring[i_][dfL].items(): wsum[gk] = wsum.get(gk, 0) + w_ * w0
        for gk, w_ in wsum.items(): v[dfL][gk] = w_ / tw
        newv[k] = v; return v
    for fc in fcs:
        vs = [vert_of(k) for k in fc]
        if len(set(vs)) < 3: continue
        try: f = bm.faces.new(vs)
        except ValueError: continue
        f.normal_update()
        if np.array(f.normal) @ n < 0: f.normal_flip()
        f.material_index = 0; f[segL] = lab; f.smooth = True; nf += 1
        for l in f.loops: l[uvL].uv = uvc
    info.update(ring=nb_, faces=nf, resid_mm=round(float(np.abs(tps(SP_[:, :2]) - SP_[:, 2]).max()) * 1000, 2), left=sum(1 for e in bm.edges if e.is_boundary))
    LOG.setdefault('refill', {})[name] = info
bm.normal_update(); bvq = BVHTree.FromBMesh(bm)
for (px_, pz_, pr_) in PITS:
    hq = bvq.ray_cast(Vector((px_, -1.0, pz_)), Vector((0, 1.0, 0)), 3.0)
    if hq[0] is None: continue
    refill((px_, hq[0].y - 0.004, pz_), pr_, (0, -1.0, 0), FUR, UV_ANY, 'pit_%.3f_%.3f' % (px_, pz_)); bm.normal_update(); bvq = BVHTree.FromBMesh(bm)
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
