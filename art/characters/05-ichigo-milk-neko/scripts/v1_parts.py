# ねこ v1（2026-12-01）: 新しい手順の D・E「手で作る部品・平らな色」（しばの v1_parts.py の道具を写した）。parts.md の 7〜38 を Blender の形で作る。
# 色: parts.md の hex（パレットの絵の 1 マス = 1 色。投影しない）。いちご柄・点・あみ・シール・地図がら・牛乳パックの絵・肉球・足の指の線は
#     デカール（work/decal-atlas.png、透明は切り抜き）を薄い殻に貼る（リーダーの決め 1・3）。いちご・点の場所は元の絵から拾った work/motifs.json。
# 重み: リュック一式 = pack 100%、ベルト・くびわ・すず・牛乳パック = chest 100%、ひげ = head 100%、体の上の殻 = いちばん近い体の面の重み。
# 左右で違う物は絵のとおり（リーダーの決め 2）: 右（−x）上のポケットにクロワッサン、左（+x）うしろに小ぶくろ、左手の下に牛乳パック。
# 入力 = work/stage4-face.blend。出力 = work/stage4.blend（この後 stage5.py）。使い方: blender -b -P scripts/v1_parts.py -- config.json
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
GI = {g.name: g.index for g in ob.vertex_groups}
HEADG = GI['head']
def nrm(a): a = np.asarray(a, float); return a / np.linalg.norm(a)

# ======== 2026-12-01 独立 QA の直し（からだ）。①首の後ろ・左手（+x）の下の折れた面（生成のふさ・ふさぎの残り）を消して、なめらかな面でふさぐ
# ②手足の先（ミトン・足先）の下の色を白にそろえる（ピンクのかけらを消す）。ピンクの毛は後で「ふちが曲線の薄い殻」を重ねる（しばのカラメルと同じ決め）
TEXB = pixels(tex_of(ob))[:, :, :3]; TBH, TBW = TEXB.shape[:2]
CL_ = json.load(open(wpath('v1-cut-log.json'))); FURC = np.array(CL_['fur_rgb']) / 255; WHC = np.array(CL_['white_rgb']) / 255
def pick_uv(ref, seg):
    """体の絵で、まわり 5×5 がその色にいちばん近い画素（1 色で塗る面の UV）"""
    best = None; bd = 9.0
    for f in bm.faces:
        if f.material_index != 0 or f[segL] != seg: continue
        for l in f.loops:
            u = l[uvL].uv; x = int(u[0] * TBW); y = int(u[1] * TBH)
            if not (2 <= x < TBW - 2 and 2 <= y < TBH - 2): continue
            d = float(np.abs(TEXB[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3) - ref).max())
            if d < bd: bd = d; best = ((x + 0.5) / TBW, (y + 0.5) / TBH)
    return best, round(bd, 3)
UVP, dP_ = pick_uv(FURC, NI['fur']); UVW, dW_ = pick_uv(WHC, NI['white']); LOG['flat_uv'] = dict(pink=dP_, white=dW_)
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
from mathutils.geometry import delaunay_2d_cdt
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
bm.normal_update()
refill((0.0, 0.168, 0.508), 0.045, (0, 0.6, -0.8), NI['fur'], UVP, 'neck_back')
refill((0.165, -0.118, 0.300), 0.024, (0.25, -0.55, -0.8), NI['white'], UVW, 'tuft_L')
bl_ = [e for e in bm.edges if e.is_boundary]   # のこった小さいすき間（三角の抜け）は、まわりの色でふさぐ
if bl_:
    for f in bmesh.ops.holes_fill(bm, edges=bl_, sides=0)['faces']:
        f.material_index = 0; f[segL] = NI['white'] if f.calc_center_median().z < 0.33 else NI['fur']; f.smooth = True
        for l in f.loops: l[uvL].uv = UVW if f[segL] == NI['white'] else UVP
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bl2 = [e for e in bm.edges if e.is_boundary]
    if bl2:   # 1 点で触れて閉じなかった所: 近い点をまとめてからもう一度
        bmesh.ops.remove_doubles(bm, verts=list({v for e in bl2 for v in e.verts}), dist=0.004)
        for f in bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)['faces']:
            f.material_index = 0; f[segL] = NI['white']; f.smooth = True
            for l in f.loops: l[uvL].uv = UVW
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
LOG['boundary_after_refill'] = [len(bl_), sum(1 for e in bm.edges if e.is_boundary)]
bm.normal_update()
# 手足の先の下の色を白に（ピンクの殻のふちが波でゆれる幅 + 3mm まで）。点の区分け（lab）は変えない（いちご柄の置き場所の決まりをそのままにする）
WR = {sg: (np.array([sg * 0.191, -0.0785, 0.3385]), nrm([sg * 0.075, -0.958, -0.271])) for sg in (1, -1)}   # 手首の面（いまの白とピンクのさかいの点に当てはめた面、左右をそろえた）
LEGZ, LEGA = 0.066, 0.005   # 足首のさかい（絵 行 1420 前後）と波の高さ
LEG_PINK_TOP = 0.14   # 足のピンクを 1 色にそろえる高さ（ももの付け根の前は、歩くと面が細く折れるので殻をかけない → 1 色の塗りで、さかいの線を作らない）
nwh = 0; npk = 0
for f in bm.faces:
    if f.material_index != 0: continue
    p = np.array(f.calc_center_median()); sg = 1 if p[0] > 0 else -1; p0, nw = WR[sg]
    hand = sg * p[0] > 0.12 and 0.25 < p[2] < 0.46 and p[1] < 0.0 and (p - p0) @ nw > -0.0065
    legr = np.hypot(p[0] - sg * 0.1, p[1] - 0.004) < 0.1 and p[1] < 0.12
    if hand or (legr and p[2] < LEGZ - LEGA - 0.003):
        f[segL] = NI['white']; nwh += 1
        for l in f.loops: l[uvL].uv = UVW
    elif legr and p[2] < LEG_PINK_TOP:   # 足: 白い足先の殻のふちから、太ももの上のピンクの帯の殻の中までを 1 色のピンクに
        f[segL] = NI['fur']; npk += 1
        for l in f.loops: l[uvL].uv = UVP
LOG['tips_white_faces'] = nwh; LOG['leg_pink_faces'] = npk
# おなかの白（前の絵: 列 640〜960・行 920〜1290 のだ円）: だ円の中の前の面を白に。だ円の外（こしの横・ももの上）はピンクの殻を後でかける
BELLY = dict(ax=0.112, zc=0.28, az=0.135)
def belly_q(P): return (P[:, 0] / BELLY['ax']) ** 2 + ((P[:, 2] - BELLY['zc']) / BELLY['az']) ** 2
nbw = 0
for f in bm.faces:
    if f.material_index != 0: continue
    p = np.array(f.calc_center_median())
    if p[1] < 0.04 and belly_q(p[None])[0] < 1.0 and f[segL] != NI['white']:
        f[segL] = NI['white']; nbw += 1
        for l in f.loops: l[uvL].uv = UVW
    elif p[1] < 0.04 and abs(p[0]) < 0.2 and p[2] < LEG_PINK_TOP and belly_q(p[None])[0] >= 1.0:   # だ円の外・ももの付け根の前はピンク 1 色
        f[segL] = NI['fur']; npk += 1
        for l in f.loops: l[uvL].uv = UVP
LOG['belly_white_faces'] = nbw; LOG['leg_pink_faces'] = npk
# 手の下の生成の毛のふさ（ちぎれたふち）: 手首より前・z 0.33 より下の点を、まわりの平均へ少しずつ寄せてならす
HSM = [v for v in bm.verts if v.link_faces and not v.is_boundary and abs(v.co.x) > 0.12 and v.co.z < 0.335 and v.co.y < -0.03
       and (np.array(v.co) - WR[1 if v.co.x > 0 else -1][0]) @ WR[1 if v.co.x > 0 else -1][1] > 0.0]
for _ in range(12):
    np_ = [sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) for v in HSM]
    for v, q_ in zip(HSM, np_): v.co = v.co * 0.5 + q_ * 0.5
LOG['hand_smoothed'] = len(HSM)
bm.normal_update()
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update(); bm.faces.index_update()
BODYV = list(bm.verts); BV = [v.co.copy() for v in BODYV]; BF = [[v.index for v in f.verts] for f in bm.faces]
BW = [dict(v[dfL].items()) for v in BODYV]
BVH = BVHTree.FromPolygons(BV, BF)
NOHEAD = [fv for fv in BF if sum(BW[i].get(HEADG, 0) for i in fv) < 1.5]
BVH_NH = BVHTree.FromPolygons(BV, NOHEAD)
def nrm(a): a = np.asarray(a, float); return a / np.linalg.norm(a)
def sgnpow(a, e): return np.sign(a) * np.abs(a) ** e

# ---- 材質: parts（平らな色のパレット）・decal（いちご柄などの絵、透明は切り抜き）
HEX = dict(cream='f2d1ab', cream_d='d9b48c', bell='f2d4aa', bell_d='c9a77d', paper='f6d9b6', paper_d='e2bf97', crois='e89754', crois_d='c77a3c', mapgreen='a8a682',
           rice='fbf8f5', nori='60594e', carton='fdf0dc', string='d8c6b2', whisker='fbe7de', pocket_in='e6c39b')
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
dimg = bpy.data.images.load(wpath('decal-atlas.png')); dimg.pack()
dmat = bpy.data.materials.new('decal'); dmat.use_nodes = True; nt = dmat.node_tree; bs = nt.nodes['Principled BSDF']
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = dimg; nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
rnd = nt.nodes.new('ShaderNodeMath'); rnd.operation = 'ROUND'; nt.links.new(tn.outputs['Alpha'], rnd.inputs[0]); nt.links.new(rnd.outputs[0], bs.inputs['Alpha'])
bs.inputs['Roughness'].default_value = 1.0; bs.inputs['Metallic'].default_value = 0.0
try: dmat.blend_method = 'CLIP'
except Exception: pass
me.materials.append(dmat); MD = len(me.materials) - 1
def tile_uv(k, a, b, m=0.0):
    """デカールの絵のマス k の中の点（a・b = −0.5〜0.5、右・上）"""
    r_, c_ = divmod(k, 4); return ((c_ + 0.5 + a * (1 - m)) / 4, (r_ + 0.5 + b * (1 - m)) / 4)

def skin_w(p):
    """体の面のいちばん近い所の重み（その面の点の重みを距離で混ぜ、4 本まで）"""
    q, n_, fi, d = BVH.find_nearest(Vector(p))
    w = {}; tw = 0
    for i in BF[fi]:
        k = 1 / max((BV[i] - q).length, 1e-5); tw += k
        for g, x in BW[i].items(): w[g] = w.get(g, 0) + x * k
    top = sorted(w.items(), key=lambda t: -t[1])[:4]; s = sum(x for _, x in top)
    return {g: x / s for g, x in top}

NEWF = []; CNT = {}; TAGV = {}; OPEN = {}
def grid(P, color, label, bone, close_u=True, cap0=None, cap1=None, smooth=True, tag=None, uvs=None, mat_i=None, open_n=None):
    """P[i][k] = 点（行 i・周 k）を四角でつなぐ。color = パレットの色（uvs があれば点ごとの UV）。bone = 骨の名前か 'skin'（体の重み）。
    open_n = 開いた殻の外向き（面の向きをそろえる。None なら閉じた形）"""
    L = NI[label]; tg = tag or color
    def nv(p, uv=None):
        v = bm.verts.new([float(a) for a in p]); v[labL] = L
        if bone == 'skin':
            for g, x in skin_w(p).items(): v[dfL][g] = x
        else: v[dfL][GI[bone]] = 1.0
        TAGV.setdefault(tg, []).append(v); return v
    R = [[nv(p) for p in row] for row in P]; nk = len(R[0]); fs = []; fuv = []
    for i in range(len(R) - 1):
        for k in range(nk if close_u else nk - 1):
            k2 = (k + 1) % nk; fs.append(bm.faces.new([R[i][k], R[i + 1][k], R[i + 1][k2], R[i][k2]]))
            if uvs is not None: fuv.append([uvs[i][k], uvs[i + 1][k], uvs[i + 1][k2], uvs[i][k2]])
    for cp, row, rev in ((cap0, R[0], False), (cap1, R[-1], True)):
        if cp is None: continue
        c_ = nv(cp)
        for k in range(nk if close_u else nk - 1):
            k2 = (k + 1) % nk; fs.append(bm.faces.new([c_, row[k2], row[k]] if not rev else [c_, row[k], row[k2]]))
    for j, f in enumerate(fs):
        f.material_index = MI if mat_i is None else mat_i; f[segL] = L; f.smooth = smooth
        if uvs is not None and j < len(fuv):
            for l, u in zip(f.loops, fuv[j]): l[uvL].uv = u
        else:
            for l in f.loops: l[uvL].uv = cuv(color)
    if open_n is not None:
        for f in fs: OPEN[f] = open_n
    NEWF.extend(fs); CNT[tg] = CNT.get(tg, 0) + 2 * len(fs); return fs

def rbox_rows(c, h, e=0.3, nu=32, nv=16, taper=0.0):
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
    """面にそった管（断面 = 横 a・縦 b の丸い四角）。はしは半円で丸くとじる"""
    pts = [np.asarray(p, float) for p in pts]; n_ = len(pts)
    a = np.broadcast_to(np.asarray(a, float), (n_,)); b = np.broadcast_to(np.asarray(b, float), (n_,))
    F = []
    for i in range(n_):
        tg = nrm(pts[min(i + 1, n_ - 1)] - pts[max(i - 1, 0)]); nn = np.asarray(nrms[i], float); nn = nrm(nn - (nn @ tg) * tg); F.append((tg, nn, np.cross(tg, nn)))
    th = np.linspace(-np.pi, np.pi, segs, endpoint=False)
    ring = lambda c, i, aa, bb: [c + aa * sgnpow(np.cos(t), e) * F[i][2] + bb * sgnpow(np.sin(t), e) * F[i][1] for t in th]
    rows = [ring(pts[i], i, a[i], b[i]) for i in range(n_)]
    def cap(i, sgn):
        return [ring(pts[i] + sgn * a[i] * np.sin(q) * F[i][0], i, max(a[i] * np.cos(q), 0.0008), max(b[i] * np.cos(q), 0.0006)) for q in np.linspace(0, np.pi / 2, 4)[1:]]
    allr = (cap(0, -1)[::-1] if round_ends[0] else []) + rows + (cap(n_ - 1, 1) if round_ends[1] else [])
    return grid(allr, color, label, bone, cap0=np.mean(allr[0], 0), cap1=np.mean(allr[-1], 0), tag=tag)
def catmull(P, n_per):
    P = [np.array(p, float) for p in P]; out = []; idx = []
    for i in range(len(P) - 1):
        p0 = P[max(i - 1, 0)]; p1 = P[i]; p2 = P[i + 1]; p3 = P[min(i + 2, len(P) - 1)]
        for s in np.linspace(0, 1, n_per, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s * s + (-p0 + 3 * p1 - 3 * p2 + p3) * s ** 3)); idx.append(i + s)
    out.append(P[-1]); idx.append(len(P) - 1); return np.array(out), np.array(idx)
def quad_decal(c, n_, up, w, h, k, tag, bone):
    """平らな板のデカール（部品の平らな面の上）。c = まん中、n_ = 外向き、up = 絵の上、w・h = 幅・高さ"""
    n_ = nrm(n_); up = nrm(np.asarray(up, float) - n_ * (n_ @ up)); r = np.cross(up, n_)
    A = [-0.5, 0.5]
    P = [[np.asarray(c) + r * a * w + up * b * h for a in A] for b in A]
    U = [[tile_uv(k, a, b) for a in A] for b in A]
    grid(P, 'cream', 'pack', bone, close_u=False, tag=tag, uvs=U, mat_i=MD, open_n=n_)

# ======== 体の上のデカール（いちご・点・肉球・足の指の線）: 体の面に沿った薄い殻（体の重み）
DEC_N = [0]
def shell_decal(c, n_, up, S, k, tag, off=0.0018, N=5, Sv=None):
    """体の面の点 c（外向き n_）のまわり S×Sv の格子を体の面へ落とし、off 浮かせた殻。絵 = マス k"""
    n_ = nrm(n_); up = nrm(np.asarray(up, float) - n_ * (n_ @ up)); r = np.cross(up, n_); Sv = Sv or S
    off = off + 0.00025 * (DEC_N[0] % 4); DEC_N[0] += 1
    for it in range(3):   # 2026-12-01 QA: 細いしっぽの上では格子のあいだが毛の面より下にもぐって穴に見えた → もぐる所があれば格子を細かく・少し浮かせる
        P, U = shell_grid(c, n_, up, r, S, Sv, k, off, N)
        cen = [(P[i][j] + P[i + 1][j] + P[i][j + 1] + P[i + 1][j + 1]) / 4 for i in range(N) for j in range(N)]
        cl = min(float((q_ - np.array(h_[0])) @ (np.array(h_[1]) if np.array(h_[1]) @ n_ > 0 else -np.array(h_[1]))) for q_ in cen for h_ in [BVH.find_nearest(Vector(q_.tolist()))])
        if cl > 0.0002: break
        N = min(N * 2, 8); off += 0.0006; LOG.setdefault('decal_refined', {}).setdefault(tag, 0); LOG['decal_refined'][tag] += 1
    grid(P, 'cream', 'fur', 'skin', close_u=False, tag=tag, uvs=U, mat_i=MD, open_n=n_)
def shell_grid(c, n_, up, r, S, Sv, k, off, N):
    A = np.linspace(-0.5, 0.5, N + 1); P = []; U = []
    for b in A:
        row = []; urow = []
        for a in A:
            p0 = np.asarray(c) + r * a * S + up * b * Sv
            h = BVH.ray_cast(Vector((p0 + n_ * 0.04).tolist()), Vector((-n_).tolist()), 0.09)
            if h[0] is None or np.array(h[1]) @ n_ < 0.2:
                q, nq, _, _ = BVH.find_nearest(Vector(p0.tolist())); h = (q, nq)
            nq = nrm(np.array(h[1])); nq = nq if nq @ n_ > 0 else -nq
            row.append(np.array(h[0]) + nq * off); urow.append(tile_uv(k, a, b))
        P.append(row); U.append(urow)
    return P, U

S_ = 1 / 1419.0   # 元の絵の 1px（体。身長 1 = 足の裏 行 1500 〜 耳の先 行 81）
def to3d(view, col, row):
    """元の絵の画素 → 形の座標の 2 つ（横の軸の値・高さ）と光線（向き・始まり）。頭（行 < 825）は顔と同じ合わせ方"""
    head = row < 825
    z = 0.515 + (825 - row) * 0.000626 if head else (1500 - row) * S_
    if view == 'front':
        x = (col - 800) * 0.00076 if head else (col - 807) * S_; return np.array([x, -1.0, z]), np.array([0, 1.0, 0])
    if view == 'back':
        x = -(col - 800) * 0.00076 if head else -(col - 800.5) * S_; return np.array([x, 1.0, z]), np.array([0, -1.0, 0])
    y = 0.02 - (col - 834.5) * 0.000789 if head else -(col - 852) * S_
    return np.array([-1.0, y, z]), np.array([1.0, 0, 0])   # よこ = キャラの右（−x）を見た絵
def img_up(view, u):
    ux, uy = u   # 絵の上の向き（列・行。行は下向き）
    return {'front': np.array([ux, 0, -uy]), 'back': np.array([-ux, 0, -uy]), 'side': np.array([0, -ux, -uy])}[view]
MOT = json.load(open(wpath('motifs.json')))
def tail_zone(view, col, row): return view == 'back' and 730 < col < 870 and 990 < row < 1330
cand = []
for view in ('front', 'side', 'back'):
    for kind, lst in (('berry', MOT[view]['berries']), ('seed', MOT[view]['seeds'])):
        for m in lst:
            col, row = m['c']
            if tail_zone(view, col, row): continue
            o, d = to3d(view, col, row); up = img_up(view, m['up'] if kind == 'berry' else (m['axis'] if m['axis'][1] < 0 else [-m['axis'][0], -m['axis'][1]]))
            for mir in ((False, True) if view == 'side' else (False,)):
                o_, d_, up_ = o.copy(), d.copy(), up.copy()
                if mir: o_[0] = -o_[0]; d_[0] = -d_[0]; up_[0] = -up_[0]
                h = BVH.ray_cast(Vector(o_.tolist()), Vector(d_.tolist()), 3.0)
                if h[0] is None: continue
                n_ = nrm(np.array(h[1])); n_ = n_ if n_ @ d_ < 0 else -n_
                face = float(-(n_ @ d_))
                if face < 0.35: continue   # 絵のふち（ななめに見える所）は別の絵にまかせる
                cand.append(dict(kind=kind, p=np.array(h[0]), n=n_, up=up_, face=face, view=view + ('-mirror' if mir else '')))
cand.sort(key=lambda c: -c['face'])
acc = {'berry': [], 'seed': []}
for c in cand:
    if c['kind'] == 'berry':
        if any(np.linalg.norm(c['p'] - a['p']) < 0.062 for a in acc['berry']): continue   # 殻どうしが重ならない間（絵のいちごの間かく 100〜130px = 0.07〜0.09）
    else:
        if any(np.linalg.norm(c['p'] - a['p']) < 0.046 for a in acc['berry']) or any(np.linalg.norm(c['p'] - a['p']) < 0.022 for a in acc['seed']): continue
    acc[c['kind']].append(c)
# 白い毛（顔・おなか・手足の先）の上には置かない（parts.md 7）: いちばん近い体の点の区分け
WHITE_ = NI['white']
def on_white(p):
    q, _, fi, _ = BVH.find_nearest(Vector(p.tolist())); return sum(BODYV[i][labL] == WHITE_ for i in BF[fi]) >= 2
for k_ in acc: acc[k_] = [c for c in acc[k_] if not on_white(c['p'])]
for c in acc['berry']: shell_decal(c['p'], c['n'], c['up'], 0.074, 0, 'berry', N=5)
for c in acc['seed']: shell_decal(c['p'], c['n'], c['up'], 0.016, 1, 'seed', N=2, Sv=0.024)
LOG['motifs'] = dict(berries=len(acc['berry']), seeds=len(acc['seed']), by_view={v: sum(c['view'] == v for c in acc['berry']) for v in ('front', 'side', 'side-mirror', 'back')})
# 肉球（16）: 手の先の前の面（元の絵 (615,1050)・(1000,1050)）。足の指の線（17）: 足先の前（行 1480）
for col, row in ((615, 1050), (1010, 1030)):   # 左は生成のミトンの下のふさが前へ出ているので少し上・外
    o, d = to3d('front', col, row); h = BVH.ray_cast(Vector(o.tolist()), Vector(d.tolist()), 3.0)
    if h[0] is None: continue
    n_ = nrm(np.array(h[1])); n_ = n_ if n_[1] < 0 else -n_
    shell_decal(np.array(h[0]), n_, [0, 0, 1], 0.05, 6, 'pads', N=4)
for col in (671, 942):
    o, d = to3d('front', col, 1470); h = BVH.ray_cast(Vector(o.tolist()), Vector(d.tolist()), 3.0)
    if h[0] is None: continue
    n_ = nrm(np.array(h[1])); n_ = n_ if n_[1] < 0 else -n_
    shell_decal(np.array(h[0]), n_, [0, 0, 1], 0.03, 7, 'toes', N=3)

# ======== ひげ（15、head 100%）: 元の絵の前の 3 本ずつ（根もと = ほほの面の 1.5cm 中・先 = 絵の先）。太さ = 絵 30px
def hpx(col, row): return (col - 800) * 0.000816, 0.515 + (825 - row) * 0.000626
WH = [((500, 630), (325, 612)), ((492, 668), (337, 697)), ((500, 708), (375, 773))]
for sg in (1, -1):
    for (rc, rr), (tc, tr) in WH:
        rx, rz = hpx(rc if sg < 0 else 1600 - rc, rr); tx, tz = hpx(tc if sg < 0 else 1600 - tc, tr)
        h = BVH.ray_cast(Vector((rx, -1.0, rz)), Vector((0, 1.0, 0)), 3.0)
        ry = h[0].y if h[0] is not None else -0.15
        P0 = np.array([rx, ry + 0.012, rz]); P2 = np.array([tx, ry + 0.004, tz])
        P0 = P0 + nrm(P0 - P2) * 0.012
        mid = (P0 + P2) / 2 + np.array([0, -0.004, 0.006])
        pts, _ = catmull([P0, mid, P2], 4)
        stube(pts, [np.array([0, -1.0, 0])] * len(pts), 0.0085, 0.0085, 'whisker', 'white', 'head', segs=8, tag='whisker', e=1.0)

# ======== くびわ（18）・すず（19）（chest 100%）
AXO = np.array([0.0, 0.02])
def rad(z, th):
    t = np.radians(th); d = Vector((np.sin(t), -np.cos(t), 0)); h = BVH.ray_cast(Vector((AXO[0], AXO[1], z)), d, 1.0)
    return (h[0] - Vector((AXO[0], AXO[1], z))).length if h[0] is not None else None
ZC_, HC_, TC_ = 0.448, 0.013, 0.0055
# 前の絵: くびわは あごの下の x ±0.15（肩ベルトの上のはし）まで見える。うしろは頭の下にかくれるので、前の弧（θ −62〜62°）だけ。はしは丸くとじる
THS = np.linspace(-62, 62, 23)
RR = []
for th in THS:
    rs = [rad(z, th) for z in np.linspace(ZC_ - HC_, ZC_ + 0.004, 5)]; rs = [r for r in rs if r is not None]
    RR.append(min(max(rs), 0.19) if rs else 0.17)
RR = np.array(RR)
for _ in range(3): RR[1:-1] = np.maximum(RR[1:-1], (RR[:-2] + 2 * RR[1:-1] + RR[2:]) / 4)
cpts = [np.array([AXO[0] + np.sin(np.radians(th)) * (r + 0.003 + TC_), AXO[1] - np.cos(np.radians(th)) * (r + 0.003 + TC_), ZC_]) for th, r in zip(THS, RR)]
stube(cpts, [nrm([np.sin(np.radians(th)), -np.cos(np.radians(th)), 0]) for th in THS], HC_, TC_, 'cream', 'strap', 'chest', segs=10, tag='collar', e=0.35)
RR = np.r_[RR[len(RR) // 2], RR]
yfront = AXO[1] - (RR[0] + 0.003 + 2 * TC_)
BC = np.array([0.0, yfront - 0.022, ZC_ - HC_ - 0.018]); BR = 0.027
box(BC, [BR, BR, BR * 0.95], 'bell', 'strap', 'chest', e=1.0, nu=24, nv=14, tag='bell')
th_ = np.linspace(0, 2 * np.pi, 24, endpoint=False)
for zz, rr_, col in ((BC[2] - 0.004, 1.0, 'bell_d'),):   # すずの割れ目の帯（下の半分の上の溝）
    ringp = [BC + np.array([np.cos(t) * BR * 1.01, np.sin(t) * BR * 1.01, -0.004]) for t in th_]
    stube(ringp + [ringp[0]], [nrm(p - BC) for p in ringp] + [nrm(ringp[0] - BC)], 0.0016, 0.0012, 'bell_d', 'strap', 'chest', segs=6, tag='bell_groove', round_ends=(False, False))
box(BC + np.array([0, -BR * 0.86, -BR * 0.45]), [0.0035, 0.004, 0.009], 'bell_d', 'strap', 'chest', e=0.5, nu=12, nv=6, tag='bell_slit')
lp = [BC + np.array([0, 0.006 * np.cos(a), BR * 0.92 + 0.006 + 0.006 * np.sin(a)]) for a in np.linspace(0, 2 * np.pi, 13)]
stube(lp, [np.array([1.0, 0, 0])] * len(lp), 0.0022, 0.0022, 'bell', 'strap', 'chest', segs=6, tag='bell_loop', round_ends=(False, False))

# ======== リュック（20〜26、29〜35、pack 100%）
def back_y(x, z):
    h = BVH_NH.ray_cast(Vector((x, 0.0, z)), Vector((0, 1.0, 0)), 1.0); return h[0].y if h[0] is not None else None
YB = np.array([[back_y(x, z) or 0.12 for x in np.linspace(-0.11, 0.11, 5)] for z in np.linspace(0.24, 0.46, 6)])
LOG['back_y'] = np.round(YB, 3).tolist()
y_in = float(np.median(YB)) - 0.004
PZ, PHZ, PHX, PHY, TAP = 0.353, 0.131, 0.14, 0.076, 0.08   # 後ろの絵: 行 830〜1200（z 0.484〜0.222）・列 600〜1000（半幅 0.14）、よこの絵 奥行き 0.155
PYC = y_in + PHY
PK = dict(c=np.array([0.0, PYC, PZ]), h=np.array([PHX, PHY, PHZ]), e=0.3, taper=TAP)
LOG['pack'] = dict(c=np.round(PK['c'], 4).tolist(), h=np.round(PK['h'], 4).tolist())
box(PK['c'], PK['h'], 'cream', 'pack', 'pack', PK['e'], 32, 16, tag='pack_body', taper=TAP)
for v in TAGV['pack_body']:   # 前の半分を背中の面にそわせる
    u = (PYC - v.co.y) / PHY
    if u <= 0: continue
    by = back_y(v.co.x, min(max(v.co.z, 0.23), 0.47))
    if by is None or by > y_in + 0.05: continue
    v.co.y += (by - 0.004 - (PYC - PHY)) * min(u, 1.0) ** 1.5
def se(c, h, e, taper, x=None, y=None, z=None):
    """丸い箱の面: x を求める（y・z から）か y を求める（x・z から）"""
    q = 2 / e; s_ = 1 - taper * (np.clip((z - c[2]) / h[2], -1, 1) + 1) / 2
    if x is None:
        s = 1 - abs((y - c[1]) / h[1]) ** q - abs((z - c[2]) / h[2]) ** q; return c[0] + h[0] * s_ * max(s, 0) ** (1 / q)
    s = 1 - abs((x - c[0]) / (h[0] * s_)) ** q - abs((z - c[2]) / h[2]) ** q; return c[1] + h[1] * max(s, 0) ** (1 / q)
ZT = PZ + PHZ
# ふた（21）: リュックの上 3 分の 1（z 0.364 から上）をおおう少し大きい丸い箱
LZ0 = 0.364; LC = np.array([0.0, PYC + 0.003, (LZ0 + ZT + 0.006) / 2]); LH = np.array([PHX + 0.007, PHY + 0.006, (ZT + 0.006 - LZ0) / 2])
box(LC, LH, 'cream', 'pack', 'pack', 0.3, 32, 10, tag='lid', taper=0.06)
def back_face(x, z):
    yb = se(PK['c'], PK['h'], 0.3, TAP, x=x, z=z)
    if LZ0 + 0.004 < z < ZT: yb = max(yb, se(LC, LH, 0.3, 0.06, x=x, z=z))
    return yb
# ふたの留め具ベルト（22）2 本＋金具: 後ろの絵 x730〜770・860〜900 → x ±0.046、ふたの上 z 0.40 から下へ z 0.342
for sx in (0.046, -0.046):
    zs = np.linspace(0.405, 0.343, 9)
    stube([np.array([sx, back_face(sx, z) + 0.0028, z]) for z in zs], [np.array([0, 1.0, 0])] * len(zs), 0.0125, 0.0022, 'cream', 'pack', 'pack', segs=10, tag='lid_strap', e=0.3)
    box([sx, back_face(sx, 0.343) + 0.005, 0.343], [0.0155, 0.0038, 0.0085], 'cream_d', 'pack', 'pack', e=0.35, nu=16, nv=6, tag='buckle')
# 背面ポケット（23）＋ふた＋シール（35）
pyb = back_face(0, 0.30)
PC = np.array([0.0, pyb + 0.012, 0.302]); PH_ = np.array([0.056, 0.016, 0.036])
box(PC, PH_, 'cream', 'pack', 'pack', 0.35, 24, 10, tag='back_pocket')
box([0, PC[1] + 0.006, 0.335], [0.059, 0.013, 0.011], 'cream', 'pack', 'pack', 0.4, 24, 8, tag='back_pocket_lid')
quad_decal([0, PC[1] + PH_[1] + 0.0012, 0.298], [0, 1, 0], [0, 0, 1], 0.042, 0.042, 4, 'sticker', 'pack')
# 持ち手（24）: ふたの上の面のまん中に立つ半円のアーチ（2026-12-01 QA: 前は 40° 倒して低く、ふたにうもれて見えなかった）。
# 幅 ±0.042（後ろの絵 x740〜860）、高さは頭の下とのすき間に収める（絵 0.05H ≈ 0.026）。両はしは半円でとじて、ふたの面の中へ 5mm もぐらせ、根もとに小さな留め具
ZL = LC[2] + LH[2]   # ふたの上の面
hd_ = BVH.ray_cast(Vector((0.0, PYC, ZL)), Vector((0, 0, 1.0)), 0.3); gap_ = (hd_[0].z - ZL) if hd_[0] is not None else 0.05
HH_ = float(np.clip(gap_ - 0.006, 0.016, 0.028)); TL = np.radians(12); LOG['handle'] = dict(gap=round(gap_, 4), height=round(HH_, 4))
A_ = np.linspace(0, np.pi, 17)
HPTS = [np.array([0.042 * np.cos(a), PYC + HH_ * np.sin(a) * np.sin(TL), ZL + HH_ * np.sin(a) * np.cos(TL)]) for a in A_]
HN = [nrm([np.cos(a), np.sin(a) * np.sin(TL), np.sin(a) * np.cos(TL)]) for a in A_]
HPTS = [HPTS[0] + np.array([0, 0, -0.005])] + HPTS + [HPTS[-1] + np.array([0, 0, -0.005])]; HN = [HN[1]] + HN + [HN[-2]]
stube(HPTS, HN, 0.0075, 0.0035, 'cream', 'pack', 'pack', segs=12, tag='handle', e=0.6)
for sx in (0.042, -0.042): box([sx, PYC, ZL + 0.001], [0.0095, 0.0075, 0.0035], 'cream_d', 'pack', 'pack', 0.4, 16, 6, tag='handle_tab')
# 地図の巻き物（29）＋地図がら（30）＋とめひも（31）: 後ろの絵 x ±0.10、行 830〜1060 → z 0.31〜0.505、半径 0.022、背面から 0.006 後ろ
# 2026-12-01 QA: 地図がらを筒に絵で巻くと、筒にそって縞にのびた → 紙は 1 色の閉じた筒（はしは丸め）、緑の島は曲線のふちの薄い殻、上のはしに巻きのうず（細い帯）
SR = 0.022; HEX_MAP = 'mapgreen'
for sx in (0.10, -0.10):
    yc = back_face(sx, 0.40) + 0.006; z0, z1 = 0.31, 0.505; NU = 24
    thc = np.linspace(0, 2 * np.pi, NU, endpoint=False)
    prof = [(SR * 0.82, z0), (SR * 0.97, z0 + 0.0015), (SR, z0 + 0.004)] + [(SR, z) for z in np.linspace(z0 + 0.012, z1 - 0.012, 5)] + [(SR, z1 - 0.004), (SR * 0.97, z1 - 0.0015), (SR * 0.82, z1)]
    P = [[np.array([sx + rr * np.cos(t), yc + rr * np.sin(t), z]) for t in thc] for rr, z in prof]
    grid(P, 'paper', 'pack', 'pack', cap0=np.array([sx, yc, z0]), cap1=np.array([sx, yc, z1]), tag='scroll')
    # 上のはしの巻きのうず: 中心から外へ 1.6 周の細い帯（紙のかげの色）
    sp_ = [np.array([sx + rr * np.cos(t), yc + rr * np.sin(t), z1 + 0.0006]) for t, rr in zip(np.linspace(0, 2 * np.pi * 1.6, 40), np.linspace(0.003, SR * 0.78, 40))]
    stube(sp_, [np.array([0, 0, 1.0])] * len(sp_), 0.0011, 0.0007, 'paper_d', 'pack', 'pack', segs=4, tag='scroll_swirl', e=0.6)
    # 緑の島: 筒の面（半径 SR+0.7mm）にのせた、ふちが曲線の薄い殻。後ろ（+y）と外がわに 5 つ。形は sin を足しただけのやわらかい輪郭
    ISL = [(1.35, 0.47, 0.016, 0.0), (2.05, 0.42, 0.012, 1.3), (1.0, 0.39, 0.014, 2.1), (1.7, 0.35, 0.015, 0.7), (2.3, 0.455, 0.010, 2.8)]
    for th0, zc, rr0, ph in ISL:
        th0_ = th0 if sx > 0 else np.pi - th0   # 外がわ（左の巻き物は +x、右は −x）へ鏡うつし
        RS = SR + 0.0007; ang = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        rad_ = rr0 * (1 + 0.22 * np.sin(2 * ang + ph) + 0.12 * np.sin(3 * ang + 2 * ph) + 0.08 * np.sin(5 * ang + ph))
        rows = []
        for f_ in np.linspace(0.34, 1.0, 3):
            row = []
            for a_, r_ in zip(ang, rad_):
                u_ = f_ * r_ * np.cos(a_) * 1.15; v_ = f_ * r_ * np.sin(a_)
                t_ = th0_ + u_ / RS; z_ = float(np.clip(zc + v_, z0 + 0.006, z1 - 0.006))
                row.append(np.array([sx + RS * np.cos(t_), yc + RS * np.sin(t_), z_]))
            rows.append(row)
        cen_ = np.array([sx + RS * np.cos(th0_), yc + RS * np.sin(th0_), zc])
        grid(rows, HEX_MAP, 'pack', 'pack', cap0=cen_, tag='scroll_map', open_n=nrm([np.cos(th0_), np.sin(th0_), 0]))
    for zz in (0.406, 0.342):
        ringp = [np.array([sx + (SR + 0.002) * np.cos(t), yc + (SR + 0.002) * np.sin(t), zz]) for t in np.r_[thc, thc[:1]]]
        stube(ringp, [nrm([np.cos(t), np.sin(t), 0]) for t in np.r_[thc, thc[:1]]], 0.0065, 0.0018, 'cream', 'pack', 'pack', segs=6, tag='scroll_tie', e=0.3, round_ends=(False, False))
# よこポケット（25）上 2 つ・あみポケット（26）下 2 つ＋あみ・クロワッサン（33、右だけ）・おにぎり（34、両がわ）
for sg in (1, -1):
    yp = PYC + 0.018
    xo = se(PK['c'], PK['h'], 0.3, TAP, y=yp, z=0.345)
    box([sg * (xo + 0.014), yp, 0.345], [0.02, 0.046, 0.038], 'cream', 'pack', 'pack', 0.35, 20, 10, tag='side_pocket')
    xo2 = se(PK['c'], PK['h'], 0.3, TAP, y=yp, z=0.262)
    NC = np.array([sg * (xo2 + 0.016), yp, 0.262]); NH = np.array([0.021, 0.046, 0.033])
    box(NC, NH, 'pocket_in', 'pack', 'pack', 0.35, 20, 10, tag='net_pocket')
    # おにぎり（2026-12-01 QA: 前の三角の柱は、のりのはしが細くとがって羽のように出て、後ろから黒い棒に見えた）:
    # 角を丸めた三角（角の円 半径 9mm を 3 つ、そのまわり）を、ふちを面取りした厚み 18mm の柱に。のりは下のまん中を包む帯（丸い箱、ごはんより 0.8mm 外）。
    # ポケットの面からごはんは 1mm だけ出す（あみの絵の 2.5mm 内がわ）
    oc = NC + np.array([sg * (NH[0] - 0.008), 0, 0.006])
    RC_, CR_ = 0.016, 0.009
    outl = []
    for i_ in range(3):
        th_ = np.pi / 2 + i_ * 2 * np.pi / 3
        for a_ in np.linspace(th_ - np.pi / 3, th_ + np.pi / 3, 7)[:-1]:
            outl.append((RC_ * np.cos(th_) + CR_ * np.cos(a_), RC_ * np.sin(th_) + CR_ * np.sin(a_)))
    P = []
    for xx, sc in ((-0.009, 0.86), (-0.0075, 1.0), (0.0075, 1.0), (0.009, 0.86)):
        P.append([oc + np.array([sg * xx, sc * u_, sc * v_]) for u_, v_ in outl])
    grid(P, 'rice', 'pack', 'pack', cap0=oc + [sg * -0.009, 0, 0], cap1=oc + [sg * 0.009, 0, 0], tag='onigiri')
    zb = RC_ * np.sin(np.radians(210)) - CR_   # ごはんの下のへり
    box(oc + np.array([0, 0, zb + 0.0092]), [0.0098, 0.0085, 0.0098], 'nori', 'pack', 'pack', 0.3, 12, 6, tag='nori')
    quad_decal(NC + np.array([sg * (NH[0] + 0.0045), 0, 0.0]), [sg, 0, 0], [0, 0, 1], 0.086, 0.06, 2, 'net', 'pack')
    if sg < 0:   # クロワッサン（2026-12-01 QA: 前は細い管で、平らなオレンジのしみに見えた）。よこの絵: あみポケットのふち（z 0.295）の上に立つ、
        # 巻いた生地の段 4 つ（下が大きく上へ細る、ソフトクリームのような巻き）＋先。よこの絵 列 562〜655・行 987〜1083 → 高さ 0.067・幅 0.065。
        # 位置: 前後はリュックのまん中より 1cm 前（絵と同じ割合）、横は上のポケットの外の面に半分うめる（よこから全部見え、後ろからは外へ出て見える）
        xsp = xo + 0.034; cyc = PYC - 0.011; zb_ = NC[2] + NH[2] - 0.003
        ROLL = [(0.010, 0.019, 0.028, 0.0125), (0.026, 0.0165, 0.0235, 0.0118), (0.041, 0.0135, 0.018, 0.0105), (0.054, 0.0105, 0.0125, 0.009), (0.064, 0.0065, 0.0075, 0.0065)]
        for j_, (dz, rx_, ry_, rz_) in enumerate(ROLL):
            lean = 0.0035 * j_   # 上へいくほど少し後ろへ（絵の先の向き）
            box([sg * (xsp + 0.002 - 0.0015 * j_), cyc + lean, zb_ + dz], [rx_, ry_, rz_], 'crois', 'pack', 'pack', 1.0, 16, 8, tag='croissant')
# 小ぶくろ（32）: 左（+x）うしろ、よこポケットの上の前に下がるきんちゃく。ひも・いちごのシール（35）
PB = np.array([se(PK['c'], PK['h'], 0.3, TAP, y=PYC + 0.05, z=0.35) + 0.024, PYC + 0.055, 0.335])
box(PB, [0.026, 0.028, 0.032], 'cream', 'pack', 'pack', 0.8, 20, 12, tag='pouch')
box(PB + [0, 0, 0.038], [0.011, 0.011, 0.01], 'cream', 'pack', 'pack', 0.8, 14, 6, tag='pouch_neck')
box(PB + [0, 0, 0.05], [0.017, 0.016, 0.006], 'cream', 'pack', 'pack', 0.6, 16, 6, tag='pouch_top')
sp = [PB + [0, 0, 0.046], PB + [-0.012, 0.0, 0.07], PB + [-0.03, -0.01, 0.075]]
pts, _ = catmull(sp, 5); stube(pts, [np.array([0, 1.0, 0])] * len(pts), 0.0024, 0.0024, 'cream_d', 'pack', 'pack', segs=6, tag='pouch_string', e=1.0)
quad_decal(PB + [0, 0.0285 * 0.97, 0.0], [0, 1, 0], [0, 0, 1], 0.026, 0.026, 4, 'sticker', 'pack')
# よこのシール（35）: 右（−x）の面の上（よこの絵 (625,900) → y 0.16・z 0.423）
ys_ = PYC - 0.01; xs_ = se(PK['c'], PK['h'], 0.3, TAP, y=ys_, z=0.425)
quad_decal([-(xs_ + 0.0012), ys_, 0.425], [-1, 0, 0], [0, 0, 1], 0.056, 0.056, 4, 'sticker', 'pack')

# ======== 牛乳パック（36〜38、chest 100%）: 左手の下（前の絵 x962〜1072・行 1100〜1235）、ひもで下がる
cx_, cz_ = (1017 - 807) * S_, (1500 - 1180) * S_
h = BVH.ray_cast(Vector((cx_, -1.0, cz_)), Vector((0, 1.0, 0)), 3.0); ysf = h[0].y if h[0] is not None else -0.15
CC = np.array([cx_, ysf - 0.042, cz_]); CH2 = np.array([0.026, 0.019, 0.026])   # 腰の面から前へはなす（体にめりこまない）
box(CC, CH2, 'carton', 'strap', 'chest', 0.15, 24, 10, tag='carton')
rows = []
for t in np.linspace(0, 1, 4):   # 切り妻の屋根（前後に傾く 2 面、尾根は左右）
    yy_ = CH2[1] * (1 - t) + 0.0015 * t; zz_ = CC[2] + CH2[2] + 0.016 * t
    rows.append([np.array([CC[0] + sx_ * CH2[0] * 0.98, CC[1] + sy_ * yy_, zz_]) for sx_, sy_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
grid(rows, 'carton', 'strap', 'chest', cap0=CC + [0, 0, CH2[2]], cap1=CC + [0, 0, CH2[2] + 0.016], tag='carton_roof')
box(CC + [0, 0, CH2[2] + 0.019], [CH2[0] * 0.95, 0.003, 0.004], 'carton', 'strap', 'chest', 0.4, 12, 6, tag='carton_tab')
quad_decal(CC + [0, -CH2[1] - 0.0012, -0.001], [0, -1, 0], [0, 0, 1], 0.047, 0.05, 5, 'carton_pic', 'chest')
hh = BVH.ray_cast(Vector((cx_, CC[1], CC[2] + 0.06)), Vector((0, 0, 1.0)), 0.2); top_ = np.array(hh[0]) if hh[0] is not None else CC + [0, 0, 0.08]
# ひも（38）: 2026-12-01 QA: 前は細い丸い棒 1 本 → 屋根のつまみから手の下までの、平たく丸い帯の輪（とじた輪なので、はしが無い）。上は手の中へ 5mm
zb_s = CC[2] + CH2[2] + 0.019; zt_s = top_[2] + 0.005; zc_s = (zb_s + zt_s) / 2; hz_s = (zt_s - zb_s) / 2
lp_s = [np.array([cx_ + 0.0075 * np.sin(a), (CC[1] + top_[1]) / 2, zc_s - hz_s * np.cos(a)]) for a in np.linspace(0, 2 * np.pi, 29)]
stube(lp_s, [np.array([0, -1.0, 0])] * len(lp_s), 0.0027, 0.0013, 'string', 'strap', 'chest', segs=8, tag='carton_string', e=0.7, round_ends=(False, False))
LOG['carton_string'] = dict(bottom=round(float(zb_s), 4), top=round(float(zt_s), 4))

# ======== 肩ベルト（27）・腰ベルト（28）（chest 100%）: 体の軸（0, 0.02）から向き θ（0 = 前・90 = 左）と高さ z の所の胴の面へ寄せた道。
# はしはリュックの中（見えない所）で半円でとじる。前の絵: 肩ベルトは x ±0.14 を下へ、腰ベルトはわきの下を通ってリュックの下のよこへ
CTRL = [(165, 0.43), (140, 0.452), (115, 0.458), (90, 0.456), (66, 0.448), (48, 0.43), (40, 0.40), (38, 0.36), (40, 0.325),
        (52, 0.302), (68, 0.293), (88, 0.29), (108, 0.288), (128, 0.284), (148, 0.28), (162, 0.28)]
def inside_pack(p):
    if not (PZ - PHZ + 0.004 < p[2] < PZ + PHZ - 0.004): return False
    y_ = min(max(p[1], PYC - PHY + 0.002), PYC + PHY - 0.002)
    return abs(p[0]) < se(PK['c'], PK['h'], 0.3, TAP, y=y_, z=p[2]) - 0.004 and p[1] > PYC - PHY + 0.004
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
    P0 = [np.array([AXO[0] + sg * np.sin(np.radians(t)) * 0.2, AXO[1] - np.cos(np.radians(t)) * 0.2, z]) for t, z in CTRL]
    C_, I_ = catmull(P0, 4)
    NRM_ = np.zeros_like(C_); HIT = np.zeros(len(C_), bool)
    for i, p in enumerate(C_):
        o = np.array([AXO[0], AXO[1], p[2]]); d = nrm(p - o)
        h = BVH_NH.ray_cast(Vector(o.tolist()), Vector(d.tolist()), 1.0)
        if h[0] is None:
            q, nq, _, dq = BVH_NH.find_nearest(Vector(p.tolist()), 0.1)
            if q is None: continue
            h = (q, nq)
        q = np.array(h[0])
        if inside_pack(q): C_[i] = q; NRM_[i] = d; continue
        n_ = nrm(np.array(h[1])); C_[i] = q; NRM_[i] = n_ if n_ @ d > 0 else -n_; HIT[i] = True
    hi = np.where(HIT)[0]
    for i in np.where(NRM_.any(1) == False)[0]: NRM_[i] = NRM_[hi[np.argmin(np.abs(hi - i))]]
    for it in range(30):
        NRM_[1:-1] = (NRM_[:-2] + 2 * NRM_[1:-1] + NRM_[2:]) / 4; NRM_ /= np.linalg.norm(NRM_, axis=1)[:, None]
        if it < 9: C_[1:-1] = (C_[:-2] + 2 * C_[1:-1] + C_[2:]) / 4
    for it in range(2):   # ならしで浮いた・沈んだ所を毛の面へもどす
        dd_ = np.zeros(len(C_))
        for i in hi:
            q, nq, _, _ = BVH_NH.find_nearest(Vector(C_[i])); dd_[i] = (C_[i] - np.array(q)) @ NRM_[i]
        for _ in range(8): dd_[1:-1] = np.where(HIT[1:-1], (dd_[:-2] + 2 * dd_[1:-1] + dd_[2:]) / 4, dd_[1:-1])
        C_ -= NRM_ * np.where(HIT, dd_, 0.0)[:, None]
    CEN = C_ + NRM_ * (TKB / 2 - SINK) * HIT[:, None]
    W2s = np.full(len(CEN), 0.034 / 2)
    TG = np.array([CEN[min(i + 1, len(CEN) - 1)] - CEN[max(i - 1, 0)] for i in range(len(CEN))]); TG /= np.linalg.norm(TG, axis=1)[:, None]
    NN = NRM_ - (NRM_ * TG).sum(1)[:, None] * TG; NN /= np.linalg.norm(NN, axis=1)[:, None]; WV = np.cross(TG, NN)
    kdc = KDTree(len(CEN))
    for i, p in enumerate(CEN): kdc.insert(p, i)
    kdc.balance(); ntuck = 0
    for v in BODYV:   # 帯の下の毛だけを帯の内がわより 1mm 下へ（頭は動かさない）
        if v[dfL].get(HEADG, 0) > 0.01: continue
        co = np.array(v.co); _, i, dd = kdc.find(co)
        if dd > 0.04 or not HIT[i]: continue
        r_ = co - CEN[i]; h_ = r_ @ NN[i]; w = r_ @ WV[i]; tt = r_ @ TG[i]
        if abs(w) < W2s[i] + 0.001 and abs(tt) < 0.02 and -TKB / 2 - 0.001 < h_ < 0.015:
            v.co = Vector(co - NN[i] * (h_ + TKB / 2 + 0.001)); ntuck += 1
    INP = np.array([inside_pack(p) for p in C_]); oi = np.where(~INP)[0]
    out_ = np.zeros(len(C_), bool); out_[max(oi.min() - 1, 0):min(oi.max() + 2, len(C_))] = True
    band(CEN[out_], NRM_[out_], W2s[out_], 'cream', 'strap')
    LOG.setdefault('strap', []).append(dict(side=sg, hit=int(HIT.sum()), n=len(C_), tucked=ntuck))

# ======== 手足のピンクの毛の薄い殻（2026-12-01 独立 QA: 手足の白とピンクのさかいが三角の並びでぎざぎざ・ちぎれ）。
# 追記の決め「生成の形の上に塗る色の境は、ふちを曲線で作った部品にする」: 体の面（材質 0）を、なめらかな関数 s（負が中）の 0 の線で
# 三角の中まで切り取り（辺の上の 0 の点をつなぐ）、外へ OFF 浮かせたピンクの殻にする。ふち = 手首・足首の面に、毛のふさのようなゆるい波（sin）。
# 殻の下の白（手足の先）は最初に 1 色にそろえた。重み = 元の点の重みを辺の上で混ぜる。いちご柄の殻（1.8mm〜）より下（1.2mm）
def clip_shell(sfun, OFF, name, seg=NI['fur'], uvc=UVP):
    bm.normal_update()
    cand = [f for f in bm.faces if f.material_index == 0 and f[segL] in (NI['fur'], NI['white'])]
    vs_ = list({v for f in cand for v in f.verts}); vi = {v: i for i, v in enumerate(vs_)}
    PP = np.array([v.co for v in vs_]); SV = sfun(PP, vs_)
    newv = {}
    def mk(key, pa, na, wa, pb=None, nb=None, wb=None, t=0.0):
        if key in newv: return newv[key]
        if pb is None: p_, n_, w_ = pa, na, wa
        else:
            p_ = pa * (1 - t) + pb * t; n_ = na * (1 - t) + nb * t; w_ = {}
            for g, x in wa.items(): w_[g] = w_.get(g, 0) + x * (1 - t)
            for g, x in wb.items(): w_[g] = w_.get(g, 0) + x * t
        v = bm.verts.new((p_ + nrm(n_) * OFF).tolist()); v[labL] = seg
        for g, x in w_.items():
            if x > 1e-4: v[dfL][g] = x
        newv[key] = v; return v
    out = []
    for f in cand:
        ids = [vi[v] for v in f.verts]; ss = SV[ids]
        if (ss >= 0).all(): continue
        poly = []
        for j in range(len(ids)):
            a, b = ids[j], ids[(j + 1) % len(ids)]; sa, sb = SV[a], SV[b]
            va, vb = vs_[a], vs_[b]
            if sa < 0: poly.append(mk(('v', a), PP[a], np.array(va.normal), dict(va[dfL].items())))
            if (sa < 0) != (sb < 0):
                t = sa / (sa - sb); key = ('e', min(a, b), max(a, b)); tt = t if a < b else 1 - t
                lo, hi = (a, b) if a < b else (b, a)
                poly.append(mk(key, PP[lo], np.array(vs_[lo].normal), dict(vs_[lo][dfL].items()), PP[hi], np.array(vs_[hi].normal), dict(vs_[hi][dfL].items()), tt))
        poly = [v for k, v in enumerate(poly) if v is not poly[k - 1]]
        if len(poly) < 3: continue
        try: g = bm.faces.new(poly)
        except ValueError: continue
        g.material_index = 0; g[segL] = seg; g.smooth = True
        for l in g.loops: l[uvL].uv = uvc
        out.append(g)
    tri = bmesh.ops.triangulate(bm, faces=out)['faces']
    # くぼんだ所（手の下・股）で殻が体の面と交わる所は、交わる三角の点を外へ 0.8mm ずつ（3 回まで）
    def bvh_of(fs):
        vl = list({v for f in fs for v in f.verts}); ix = {v: i for i, v in enumerate(vl)}
        return BVHTree.FromPolygons([v.co for v in vl], [[ix[v] for v in f.verts] for f in fs])
    BVb = bvh_of([f for f in cand if f.is_valid])
    npush = 0
    for it in range(3 if name == 'belly_side' else 0):   # 手の殻は押し出さない（いちご柄 1.8mm より上に出ないように）
        BVs = BVHTree.FromPolygons([Vector(v.co) for f in tri for v in f.verts], [[3 * i, 3 * i + 1, 3 * i + 2] for i in range(len(tri))])
        hit = {i for i, _ in BVs.overlap(BVb)}
        if not hit: break
        mv = {v for i in hit for v in tri[i].verts}
        for v in mv: v.co += v.normal * 0.0008
        npush += len(mv); bm.normal_update()
    LOG.setdefault('limb_shells', {})[name] = dict(faces=len(tri), verts=len(newv), pushed=npush); return tri
def wave_around(P, p0, ax, A, k, ph=0.0):
    a_ = nrm(np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [1, 0, 0])); b_ = np.cross(ax, a_)
    return A * np.sin(k * np.arctan2((P - p0) @ b_, (P - p0) @ a_) + ph)
SHELL_T = 0
for sg in (1, -1):
    p0, nw = WR[sg]
    def s_arm(P, vs, sg=sg, p0=p0, nw=nw):
        hw = np.array([v[dfL].get(HEADG, 0.0) for v in vs])
        return np.max(np.c_[(P - p0) @ nw,                                             # 手首（前が白い手）
                            0.125 - sg * P[:, 0],                                      # 胸がわ（肩ベルトの下）
                            0.255 - P[:, 2], P[:, 2] - 0.465, P[:, 1] - 0.06, hw - 0.3], axis=1)
    SHELL_T += len(clip_shell(s_arm, 0.0012, 'arm%+d' % sg))
    ax0 = np.array([sg * 0.1, 0.004, 0.0])
    # 足は、ひざ・足首の前で曲げると体の面が細く折れる（足と太ももの重みがとなり合う）ので、そこ（z 0.075〜0.09）に殻をかけない（かけると曲げたときに交わった）。
    # 白い足先の殻（足のうらはのぞく）。その上の体は 1 色のピンク（さかいの線は殻のふちだけ）
    def s_foot(P, vs, sg=sg, ax0=ax0):
        r_ = np.hypot(P[:, 0] - ax0[0], P[:, 1] - ax0[1]); th = np.arctan2(P[:, 1] - ax0[1], sg * (P[:, 0] - ax0[0]))
        nz = np.array([v.normal.z for v in vs])
        return np.max(np.c_[P[:, 2] - (LEGZ + LEGA * np.sin(8 * th + 0.4)), r_ - 0.1, P[:, 1] - 0.12, -nz - 0.5], axis=1)
    SHELL_T += len(clip_shell(s_foot, 0.0012, 'foot%+d' % sg, NI['white'], UVW))

def s_side(P, vs):   # こしの横（前）のピンク: だ円の外・前の半分・ももの付け根（z 0.135）から手の下まで。内のふち = おなかの白とのさかい
    return np.max(np.c_[1.0 - belly_q(P), P[:, 2] - 0.30, 0.135 - P[:, 2], P[:, 1] - 0.04, np.abs(P[:, 0]) - 0.2], axis=1)
SHELL_T += len(clip_shell(s_side, 0.0012, 'belly_side'))
CNT['limb_shell'] = SHELL_T

# ---- 面の向き: 閉じた部品は形から、開いた殻（デカール・地図の島）は外向き
bm.normal_update()
TAGOF = {v: t for t, vs in TAGV.items() for v in vs}
closed = [f for f in NEWF if f not in OPEN]
bmesh.ops.recalc_face_normals(bm, faces=closed)
nflip = 0
for f in NEWF:
    if f in OPEN:
        f.normal_update()
        if np.array(f.normal) @ OPEN[f] < 0: f.normal_flip(); nflip += 1
LOG['open_flipped'] = nflip
bmesh.ops.triangulate(bm, faces=NEWF)
pen = {}
BVHB = BVHTree.FromPolygons(BV, BF)
for tg, vs in TAGV.items():
    n_in = 0
    for v in vs:
        q, nq, _, d = BVHB.find_nearest(v.co)
        if q is not None and (np.array(v.co) - np.array(q)) @ np.array(nq) < -0.0015 and d > 0.0015: n_in += 1
    pen[tg] = [n_in, len(vs)]
LOG['inside_body'] = pen
bm.to_mesh(me); me.update()
LOG['new_tris'] = CNT; LOG['new_tris_total'] = sum(CNT.values()); LOG['tris'] = sum(len(p.vertices) - 2 for p in me.polygons)
save('stage4.blend')
dump(LOG, wpath('v1-parts-log.json')); print('V1PARTS', json.dumps(LOG))
