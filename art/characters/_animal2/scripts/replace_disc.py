# 持ち物を作り直す（くまのクッキー 2026-11-30 夜、オーナー「クッキーだけぐちゃぐちゃ」）: config.replace_disc があるときだけ使う台本。
# 段 3 の後（work/stage3.blend を読み、同じ名前で書く）。生成の形の label の面（点が 1 つでも label の面）を消し、残った小さい島を消し、
# 手にあいた穴をふさぎ、まるい板（直径 D・厚み t・ふちは半円で丸く、ふちの半径を bump だけゆらす）を置く。
# 置き場所・向き = 消す前の label の点の主成分（中心・いちばん薄い向き）。上と下の面 = 元の絵（crop.img）のクッキーの画素、ふち = 生地の色。
# 重みは bone に 100%（腕は動かさないキャラ用）。新しい点の lab は label。手の点とクッキーの近さ（めりこみ・すき間）を数える。
# 使い方: blender -b -P replace_disc.py -- config.json（stage3 の後、stage4 の前）
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a2 import *
import bmesh

RD = CFG['replace_disc']; LOG = {}
bpy.ops.wm.open_mainfile(filepath=wpath('stage3.blend'))
ob = bpy.data.objects['avatar']; me = ob.data
V = np.array([v.co for v in me.vertices]); lab = np.array([a.value for a in me.attributes['lab'].data]); LI = NI[RD['label']]
ck = lab == LI; P = V[ck]
c = P.mean(0); _, _, vt = np.linalg.svd(P - c, full_matrices=False); n = vt[2]
if 'normal' in RD: n = np.array(RD['normal'], float)
n /= np.linalg.norm(n)
if n[1] > 0: n = -n                                   # 前（−y）向き
eu = np.array([1.0, 0, 0]) - n[0] * n; eu /= np.linalg.norm(eu)   # 絵の右（+x）を板の上へ
ev = np.cross(n, eu)
if ev[2] < 0: ev = -ev
if 'center' in RD: c = np.array(RD['center'], float)
c = c + n * RD.get('shift_n', 0.0)
R = RD['D'] / 2; t = RD['t']; LOG['disc'] = dict(center=np.round(c, 4).tolist(), normal=np.round(n, 3).tolist(), D=RD['D'], t=t)

bm = bmesh.new(); bm.from_mesh(me)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
labL = bm.verts.layers.int.get('lab'); segL = bm.faces.layers.int.get('seg'); uvL = bm.loops.layers.uv.active; dfL = bm.verts.layers.deform.verify()
dead = [f for f in bm.faces if any(v[labL] == LI for v in f.verts)]; LOG['faces_removed'] = len(dead)
bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS'); LOG['verts_removed'] = len(loose)
# 小さい島（体から離れたかけら）を消す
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
# 穴をふさぐ（面の UV・色は となりの面の UV をそのまま使う）
nb0 = sum(1 for e in bm.edges if e.is_boundary)
def disc_sdf(p_):
    d_ = np.asarray(p_) - c; hz_ = d_ @ n; rr_ = np.linalg.norm(d_ - hz_ * n); return np.sqrt(max(rr_ - (R - t / 2), 0) ** 2 + hz_ ** 2) - t / 2
bE = [e for e in bm.edges if e.is_boundary]; left = set(bE); LOG['loops'] = []; loops_e = []
while left:
    e0 = left.pop(); grp = [e0]; vs_ = set(e0.verts); grow_ = True
    while grow_:
        grow_ = False
        for e in list(left):
            if e.verts[0] in vs_ or e.verts[1] in vs_: grp.append(e); vs_ |= set(e.verts); left.discard(e); grow_ = True
    loops_e.append(grp); pts_ = np.array([v.co for v in vs_]); sd_ = [disc_sdf(p_) for p_ in pts_]
    LOG['loops'].append(dict(edges=len(grp), centroid=np.round(pts_.mean(0), 3).tolist(), span=round(float(np.ptp(pts_, 0).max()), 3), sdf_max_mm=round(max(sd_) * 1000, 1)))
# 穴ごとに: ふさぐ → まん中に点 → 内側の辺を 2 つに切る → 内側の点を となりの平均へ寄せる（へりは動かさない、まく）。
# 色は へりの毛（fur）の面の UV 1 つ（ぬりの すじを出さない）、重みは へりの点の平均
FUR = NI[RD.get('fill_label', 'fur')]; filled = []; NFL = 0
from mathutils.kdtree import KDTree
kdo = KDTree(len(bm.verts)); uvo = []
for v in bm.verts:
    lp_ = [l2 for l2 in v.link_loops]
    lf_ = [l2 for l2 in lp_ if l2.face[segL] == FUR] or lp_
    kdo.insert(v.co, len(uvo)); uvo.append(lf_[0][uvL].uv.copy() if lf_ else None)
kdo.balance()
for grp in loops_e:
    bv_ = {v for e in grp for v in e.verts}
    uv0 = None
    for v in bv_:
        for l2 in v.link_loops:
            if l2.face[segL] == FUR: uv0 = l2[uvL].uv.copy(); break
        if uv0 is not None: break
    wsum = {}
    for v in bv_:
        for g_, w_ in v[dfL].items(): wsum[g_] = wsum.get(g_, 0) + w_ / len(bv_)
    before = set(bm.faces)
    fs = bmesh.ops.holes_fill(bm, edges=grp, sides=0)['faces']
    fs = bmesh.ops.poke(bm, faces=fs)['faces']
    inner = list({e for f in fs for e in f.edges if not any(v in bv_ for v in e.verts) or (e.verts[0] not in bv_) != (e.verts[1] not in bv_)})
    inner = [e for e in inner if not (e.verts[0] in bv_ and e.verts[1] in bv_)]
    sub = bmesh.ops.subdivide_edges(bm, edges=inner, cuts=RD.get('fill_cuts', 2), use_grid_fill=False)
    patch = [f for f in bm.faces if f not in before]
    tri = bmesh.ops.triangulate(bm, faces=patch)['faces']
    iv = list({v for f in tri for v in f.verts if v not in bv_})
    for v in iv:
        v[labL] = FUR
        for g_, w_ in wsum.items(): v[dfL][g_] = w_
    for _ in range(RD.get('fill_relax', 60)):
        newp_ = [sum((e.other_vert(v).co for e in v.link_edges), v.co * 0) / len(v.link_edges) for v in iv]
        for v, q_ in zip(iv, newp_): v.co = v.co * 0.5 + q_ * 0.5
    for f in tri:
        f.material_index = 0; f[segL] = FUR
        # 色: 面ごとに いちばん近い元の点の UV 1 つ（となりの毛の絵の色をそのまま。面の中で UV をまたがせない = すじが出ない）
        cands = [uvo[i_] for _, i_, _ in kdo.find_n(f.calc_center_median(), 4) if uvo[i_] is not None]
        uvf = cands[0] if cands else uv0
        if uvf is not None:
            for l in f.loops: l[uvL].uv = uvf
    filled += tri; NFL += len(iv)
LOG['hole'] = dict(boundary_edges=nb0, fill_faces=len(filled), fill_inner_verts=NFL, boundary_left=sum(1 for e in bm.edges if e.is_boundary))

# ---- まるい板
SEG = RD.get('segs', 48); rng = np.random.default_rng(3)
th = np.linspace(0, 2 * np.pi, SEG, endpoint=False)
wob = 1 + RD.get('bump', 0.03) * (0.6 * np.sin(5 * th + 0.7) + 0.4 * np.sin(9 * th + 2.1) + 0.3 * rng.standard_normal(SEG) / 2)
PH = np.radians([90, 60, 30, 0, -30, -60, -90]); rc = R - t / 2
rings = []
for ph in PH:
    rings.append([(rc * wob[k] + t / 2 * np.cos(ph), t / 2 * np.sin(ph)) for k in range(SEG)])
inner_top = [(rc * wob[k] * 0.55, t / 2) for k in range(SEG)]; inner_bot = [(rc * wob[k] * 0.55, -t / 2) for k in range(SEG)]
rows = [inner_top] + rings + [inner_bot]
def P3(rr, hz, k): return c + rr * (np.cos(th[k]) * eu + np.sin(th[k]) * ev) + hz * n
gi = ob.vertex_groups[RD['bone']].index
newv = []
def addv(p):
    v = bm.verts.new(p.tolist()); v[labL] = LI; v[dfL][gi] = 1.0; newv.append(v); return v
VR = [[addv(P3(rr, hz, k)) for k, (rr, hz) in enumerate(row)] for row in rows]
ct = addv(c + t / 2 * n); cb = addv(c - t / 2 * n)
if 'cookie' not in [m.name for m in me.materials]:
    # 絵: 左の正方形 = 元の絵のクッキー（見えている所。手で隠れた所は となりの色で埋める）、右 = 生地の色
    cr = RD['crop']; Pi = load_png(cr['img'])[::-1, :, :3]; h_, s_, v_ = hsv(Pi)
    x0, x1, y0, y1 = cr['win']; W_ = Pi[y0:y1, x0:x1]; hh, ss, vv = h_[y0:y1, x0:x1], s_[y0:y1, x0:x1], v_[y0:y1, x0:x1]
    dough = (hh > 0.055) & (hh < 0.13) & (ss > RD['crop'].get('s_min', 0.5)) & (vv > 0.6); chip = (hh < 0.08) & (ss > 0.45) & (vv < 0.45) & (vv > 0.12)
    ys, xs = np.nonzero(dough); cx = (np.percentile(xs, 1) + np.percentile(xs, 99)) / 2; hw = (np.percentile(xs, 99) - np.percentile(xs, 1)) / 2
    top = np.percentile(ys, 1); hv = hw * abs(n[1]); cy = top + hv
    LOG['crop'] = dict(cx=round(float(cx + x0), 1), cy=round(float(cy + y0), 1), half_w=round(float(hw), 1), half_h=round(float(hv), 1))
    # 上と下の面の絵は手で描く（元の絵のクッキーは手で一部が隠れているので写さない）: 生地の色（元の絵の生地の画素の中央値）に
    # まるい陰（ふちほど暗い）と こまかい まだら、チョコ = 元の絵のチョコの場所（暗い画素の塊の中心、大きい順に chips 個）に 丸い暗い茶色＋小さい光
    dc = np.median(W_[dough], 0)
    TS = 256; yy, xx = np.mgrid[0:TS, 0:TS]; u_ = (xx + 0.5) / TS * 2 - 1; w_ = 1 - (yy + 0.5) / TS * 2; r2 = u_ ** 2 + w_ ** 2
    lab_ = -np.ones(chip.shape, int); comps_ = []
    for sy0, sx0 in zip(*np.nonzero(chip)):
        if lab_[sy0, sx0] >= 0: continue
        st = [(sy0, sx0)]; lab_[sy0, sx0] = len(comps_); pts = []
        while st:
            a_, b_ = st.pop(); pts.append((a_, b_))
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q_ = (a_ + da, b_ + db)
                if 0 <= q_[0] < chip.shape[0] and 0 <= q_[1] < chip.shape[1] and chip[q_] and lab_[q_] < 0: lab_[q_] = len(comps_); st.append(q_)
        comps_.append(np.array(pts))
    cps = []
    for pts in sorted(comps_, key=len, reverse=True):
        cu = (pts[:, 1].mean() - cx) / hw; cw = (cy - pts[:, 0].mean()) / hv
        if len(pts) >= 40 and cu ** 2 + cw ** 2 < 0.85: cps.append((cu, cw, len(pts)))
    cps = cps[:RD['crop'].get('chips', 7)] + [tuple(e_) + (0,) for e_ in RD['crop'].get('extra_chips', [])]   # extra_chips = 手で隠れて見えないチョコ（u, w）
    LOG['chips'] = [[round(float(a_), 2), round(float(b_), 2), int(n_)] for a_, b_, n_ in cps]
    rng2 = np.random.default_rng(11)
    def blur2(A_, n_):
        for _ in range(n_): A_ = (A_ + np.roll(A_, 1, 0) + np.roll(A_, -1, 0) + np.roll(A_, 1, 1) + np.roll(A_, -1, 1)) / 5
        return A_
    mott = blur2(rng2.standard_normal((TS, TS)), 6); mott /= mott.std()
    spk = blur2(rng2.standard_normal((TS, TS)), 1); spk /= spk.std()
    shade_ = (1.06 - 0.22 * np.clip(r2, 0, 1) ** 1.5) * (1 + RD['crop'].get('mottle', 0.02) * mott) * (1 - RD['crop'].get('speckle', 0.0) * np.clip(spk - 1.6, 0, 2))
    sq = (np.clip(dc * RD['crop'].get('dough_gain', 1.0), 0, 1)[None, None] * shade_[:, :, None]).astype(np.float32)
    chc = np.array(RD['crop'].get('chip_color', [92, 45, 26]), np.float32) / 255; hlc = np.array([165, 110, 80], np.float32) / 255
    rch = RD['crop'].get('chip_r', 0.11)
    for k_, (cu, cw, _) in enumerate(cps):
        ang = np.arctan2(w_ - cw, u_ - cu); wob_ = 1 + 0.12 * np.sin(3 * ang + k_) + 0.06 * np.sin(5 * ang + 2 * k_)
        d_ = np.sqrt((u_ - cu) ** 2 + (w_ - cw) ** 2) / (rch * wob_)
        al = np.clip((1 - d_) / 0.18, 0, 1)
        dome = np.clip(1 - d_ ** 2, 0, 1)
        col = chc[None, None] * (0.8 + 0.35 * dome[:, :, None])
        sq = sq * (1 - al[:, :, None]) + col * al[:, :, None]
        dh = np.sqrt((u_ - cu + 0.35 * rch) ** 2 + (w_ - cw - 0.35 * rch) ** 2) / (0.28 * rch)
        ah = np.clip((1 - dh) / 0.5, 0, 1) * 0.7 * al
        sq = sq * (1 - ah[:, :, None]) + hlc[None, None] * ah[:, :, None]
    LOG['crop']['procedural'] = True
    side = np.array(RD.get('side_color', (dc * 255).tolist()), np.float32) / 255 * 0.92
    T = np.zeros((TS, 2 * TS, 4), np.float32); T[:, :, 3] = 1; T[:, :TS, :3] = sq; T[:, TS:, :3] = side
    img = bpy.data.images.new('cookie', 2 * TS, TS); img.pixels.foreach_set(T[::-1].ravel()); img.update()
    img.filepath_raw = wpath('cookie-tex.png'); img.file_format = 'PNG'; img.save(); img.pack()
    mat = bpy.data.materials.new('cookie'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes['Principled BSDF']
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 1.0; bs.inputs['Metallic'].default_value = 0.0
    me.materials.append(mat)
mi = [m.name for m in me.materials].index('cookie')
def uv_of(p, f_n):
    d = np.array(p) - c; a_ = d @ eu / R; b_ = d @ ev / R
    if abs(f_n @ n) > 0.55:
        if f_n @ n < 0: a_ = -a_                     # 裏は左右を返す
        return (0.25 + 0.25 * np.clip(a_, -1, 1), 0.5 + 0.5 * np.clip(b_, -1, 1))
    return (0.75, 0.5)
nf = []
def face(vs):
    f = bm.faces.new(vs); nf.append(f); return f
for k in range(SEG):
    k2 = (k + 1) % SEG
    face([ct, VR[0][k], VR[0][k2]]); face([cb, VR[-1][k2], VR[-1][k]])
    for r in range(len(VR) - 1):
        face([VR[r][k], VR[r + 1][k], VR[r + 1][k2], VR[r][k2]])
bmesh.ops.recalc_face_normals(bm, faces=nf)
for f in nf:
    f.material_index = mi; f[segL] = LI; fn = np.array(f.normal)
    for l in f.loops: l[uvL].uv = uv_of(l.vert.co, fn)
bmesh.ops.triangulate(bm, faces=nf)                   # 後の段は三角形だけを読む
bm.to_mesh(me); me.update()
# ---- 手とクッキーの近さ（丸い板の距離: 芯の円板からの距離 − t/2。負 = めりこみ）
V2 = np.array([v.co for v in me.vertices]); lab2 = np.array([a.value for a in me.attributes['lab'].data]); hand = lab2 != LI
d = V2[hand] - c; hz = d @ n; rr = np.linalg.norm(d - np.outer(hz, n), axis=1)
sdf = np.sqrt(np.maximum(rr - rc, 0) ** 2 + hz ** 2) - t / 2
hx = V2[hand][:, 0] < RD.get('hand_x', -0.2)   # 手（ミトン）だけ
LOG['contact_hand_mm'] = dict(min=round(float(sdf[hx].min()) * 1000, 1), n_inside_3mm=int((sdf[hx] < -0.003).sum()), n_within_2mm=int((np.abs(sdf[hx]) < 0.002).sum()))
LOG['contact_mm'] = dict(min=round(float(sdf.min()) * 1000, 1), n_inside_3mm=int((sdf < -0.003).sum()), n_inside=int((sdf < 0).sum()),
                         n_within_2mm=int((np.abs(sdf) < 0.002).sum()), nearest_hand_at=np.round(V2[hand][sdf.argmin()], 3).tolist())
LOG['new_verts'] = len(newv); LOG['tris'] = sum(len(p.vertices) - 2 for p in me.polygons)
save('stage3.blend')
dump(LOG, wpath('replace-disc-log.json')); print('REPLACEDISC', json.dumps(LOG))
