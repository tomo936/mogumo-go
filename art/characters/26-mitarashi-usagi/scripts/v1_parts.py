# うさぎ v1（2026-12-01）: 新しい手順の D・E「手で作る部品・平らな色」。parts.md の 3・9・15〜33 を Blender の形で作る（このファイルは scripts/make_parts.py が作る）。
# 道具はねこの v1_parts.py を写した。色は parts.md の hex（パレット 1 マス = 1 色、投影しない）。しま・肉球・星・ファスナーの歯・つやはデカール（work/decal-atlas.png）。
# 重み: リュック一式 = pack 100%、ベルト・だんご・串 = chest 100%、リボン = head 100%、体の上の殻（耳のピンク・肉球）= いちばん近い体の面の重み。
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

bm.normal_update()
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update(); bm.faces.index_update()
# ======== 2026-12-01 修正（独立の検査で不合格）: 体の形を、その場だけ直す（全体はならさない。毛のもこもこのふくらみは動かさない）
# ① 頭の後ろ・体のクレーター（小さなくぼみ）と、胸と腕のあいだの鋭い折れ: くぼみの点だけを、まわりを止めた膜（ラプラス）でふさぐ
# ② 右手のこぶしの穴: 穴の点だけを膜でふさぐ（串は閉じた手を通る = にぎった形）
# ③ 耳の先（平ら・ぎざぎざ）: 先の 5cm を、だ円の帽子へ少しずつ寄せて丸める
# ④ 耳のつけねのあいだの小さな角（とげ）: その点だけ膜でふさぐ
# ⑤ 口のまわり・あごの白いすじ: 生成の形の折れ（裏返った細い三角 → ふちの光で白い線）。顔の範囲の折れた三角の点だけをならす。
#    目のふちの白い点: 顔の材質の切り抜きの穴（顔の中の体の材質の三角）→ 顔の材質に入れる（絵は塗らない。顔の絵の UV は stage4 と同じ前からの写し）
# このファイルは make_parts.py が v1_parts.py の、体の点を読む前（BODYV の前）に入れる
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update()
NVB = len(bm.verts)
EA = np.array([[e.verts[0].index, e.verts[1].index] for e in bm.edges])
DEG = np.maximum(np.bincount(EA.ravel(), minlength=NVB), 1).astype(float)
def getP(): return np.array([v.co for v in bm.verts], float)
def setP(P, m):
    for i in np.nonzero(m)[0]: bm.verts[int(i)].co = Vector(P[i].tolist())
def nbavg(P):
    acc = np.zeros_like(P); np.add.at(acc, EA[:, 0], P[EA[:, 1]]); np.add.at(acc, EA[:, 1], P[EA[:, 0]]); return acc / DEG[:, None]
def lap(P, n, w=0.5):
    for _ in range(n): P = P * (1 - w) + nbavg(P) * w
    return P
def grow(m, k=1):
    for _ in range(k):
        g = m.copy(); g[EA[:, 1][m[EA[:, 0]]]] = True; g[EA[:, 0][m[EA[:, 1]]]] = True; m = g
    return m
def membrane(m, n=200):
    """m の点を、まわり（m でない点）を止めたまま となりの平均へ（くぼみ・とげ・穴を、ふちに張った膜でふさぐ）"""
    P = getP()
    for _ in range(n): A = nbavg(P); P[m] = A[m]
    setP(P, m); return int(m.sum())
def comps(m):
    """m の点のつながり（島）ごとの点の番号"""
    adj = [[] for _ in range(NVB)]
    for a, b in EA:
        if m[a] and m[b]: adj[a].append(b); adj[b].append(a)
    seen = np.zeros(NVB, bool); out = []
    for s in np.nonzero(m)[0]:
        if seen[s]: continue
        st = [s]; seen[s] = True; c = []
        while st:
            i = st.pop(); c.append(i)
            for j in adj[i]:
                if not seen[j]: seen[j] = True; st.append(j)
        out.append(c)
    return out
FIXLOG = {}
HW = np.array([v[dfL].get(HEADG, 0.0) for v in bm.verts])
LEGG = [GI[n] for n in ('thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR')]
LW = np.array([sum(v[dfL].get(g, 0.0) for g in LEGG) for v in bm.verts])
FACEMI = me.materials.find('face')
FACEV = np.zeros(NVB, bool)
for f in bm.faces:
    if f.material_index == FACEMI:
        for v in f.verts: FACEV[v.index] = True
P0 = getP(); x_, y_, z_ = P0.T
EARZ = (np.abs(x_) > 0.09) & (z_ > 0.79)
TAILZ = (np.abs(x_) < 0.1) & (y_ > 0.1) & (z_ < 0.225)

# ① くぼみ: 15 回ならした面からの高さ（法線の向き）が −3mm より深い点（6 回ならした面からは −1.5mm）の島（頭の後ろ・上、体）。顔・耳・首の下・しっぽ・足は入れない
bm.normal_update(); NRM = np.array([v.normal for v in bm.verts])
R15 = np.minimum(((P0 - lap(P0, 15)) * NRM).sum(1), ((P0 - lap(P0, 6)) * NRM).sum(1) * 2.0)   # 大きいくぼみ（15 回）と小さい穴（6 回、深さを 2 倍に見る）
HEADZ = (HW > 0.99) & (y_ > -0.06) & (z_ > 0.52) & (z_ < 0.86) & ~EARZ & ~FACEV
BODYZ = (HW < 0.01) & (LW < 0.01) & (z_ > 0.14) & (z_ < 0.44) & ~TAILZ
DENT = (HEADZ | BODYZ) & (R15 < -0.003)
cl = [c for c in comps(DENT) if len(c) >= 2]
DM = np.zeros(NVB, bool)
for c in cl: DM[c] = True
DM = grow(DM, 1) & (HEADZ | BODYZ)
FIXLOG['dents'] = dict(islands=len(cl), verts=int(DM.sum()), deepest_mm=round(float(-R15[DENT].min()) * 1000, 1) if DENT.any() else 0,
                       where=[np.round(P0[c].mean(0), 3).tolist() + [len(c), round(float(-R15[c].min()) * 1000, 1)] for c in sorted(cl, key=lambda c: -len(c))[:12]])
membrane(DM)

# ② こぶしの穴: 串が手に入る点（前の面の当たり＋12mm、v1_parts の HC_ と同じ）のまわり 2.4cm の、25 回ならした面より 1mm 以上くぼんだ点の
#    いちばん大きい島（指を丸めた手のひらのくぼみ）＋まわり 1 つを、ふちに張った膜でふさぐ。串は閉じた手を通る（にぎった形）
P1 = getP(); bm.normal_update(); NRM = np.array([v.normal for v in bm.verts])
R25 = ((P1 - lap(P1, 25)) * NRM).sum(1)
_h = BVHTree.FromPolygons([v.co for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]).ray_cast(Vector((-0.163, -1.0, 0.362)), Vector((0, 1.0, 0)), 3.0)
HC0 = np.array([-0.163, (_h[0].y if _h[0] is not None else -0.13) + 0.012, 0.362])
NEARH = np.linalg.norm(P1 - HC0, axis=1) < 0.024
cl = sorted(comps(NEARH & (R25 < -0.001)), key=len, reverse=True)
FM = np.zeros(NVB, bool)
if cl: FM[cl[0]] = True
FM = grow(FM, 1) & (np.linalg.norm(P1 - HC0, axis=1) < 0.03)
FIXLOG['fist_hole'] = dict(verts=int(FM.sum()), hand=np.round(HC0, 3).tolist(), deepest_mm=round(float(-R25[FM].min()) * 1000, 1) if FM.any() else 0)
membrane(FM, 400)

# ④ 耳のつけねのあいだの角（頭のてっぺん (−0.022, 0.012) のまわり 4.5cm・z > 0.828）
P2 = getP()
CROWN = (HW > 0.99) & ((P2[:, 0] + 0.022) ** 2 + (P2[:, 1] - 0.012) ** 2 < 0.045 ** 2) & (P2[:, 2] > 0.828)
FIXLOG['crown_bump'] = dict(verts=int(CROWN.sum()), top_before=round(float(P2[CROWN, 2].max()), 4) if CROWN.any() else None)
membrane(CROWN)
FIXLOG['crown_bump']['top_after'] = round(float(getP()[CROWN, 2].max()), 4) if CROWN.any() else None

# ③ 耳の先: z 0.95 の輪切りの中心・はば（x・y）から、だ円の帽子（高さ = 今の先 −2mm）。z 0.95〜0.975 で少しずつ寄せ、上は全部
P3 = getP(); x_, y_, z_ = P3.T
ZA = 0.95; EARTIP = {}
for sg in (1, -1):
    m = (sg * x_ > 0.08) & (z_ > 0.80); top = float(z_[m].max())
    def slc(z0): s = m & (np.abs(z_ - z0) < 0.006); return P3[s]
    s90, s95 = slc(0.90), slc(0.95)
    def ctr(s): return np.array([(np.percentile(s[:, 0], 3) + np.percentile(s[:, 0], 97)) / 2, (np.percentile(s[:, 1], 3) + np.percentile(s[:, 1], 97)) / 2])
    c90, c95 = ctr(s90), ctr(s95)
    hw = (np.percentile(s95[:, 0], 97) - np.percentile(s95[:, 0], 3)) / 2; hd = (np.percentile(s95[:, 1], 97) - np.percentile(s95[:, 1], 3)) / 2
    ax = nrm([*(c95 - c90) / 0.05, 1.0]); C = np.array([c95[0], c95[1], ZA]); L = top - ZA - 0.002
    ex = nrm(np.cross([0, 1.0, 0], ax)); ey = np.cross(ax, ex)
    sel = m & (z_ > ZA - 0.005); n_ = 0
    for i in np.nonzero(sel)[0]:
        d = P3[i] - C; t = d @ ax
        if t <= 0: continue
        q = np.array([d @ ex / hw, d @ ey / hd, t / L]); s = 1 / np.linalg.norm(q)
        w = sstep((P3[i, 2] - ZA) / 0.025)
        bm.verts[int(i)].co = Vector((P3[i] + w * (C + d * s - P3[i])).tolist()); n_ += 1
    EARTIP[sg] = dict(top=round(top, 4), new_top=round(float(max(v.co.z for v in bm.verts if sg * v.co.x > 0.08 and v.co.z > 0.8)), 4),
                      half_w=round(float(hw), 4), half_d=round(float(hd), 4), moved=n_)
FIXLOG['ear_tips'] = EARTIP

# ⑤ 顔の折れ: 顔の範囲（頭・前 y < −0.06・|x+0.01| < 0.16・z 0.508〜0.70）の三角で、裏返った（法線が後ろ向き = 折れ）ものの点＋まわり 2 つを、
#    折れが無くなるまで少しずつならす（25 回まで・1 点 9mm まで。範囲の外の点は動かさない）
P4 = getP()
FZ = (HW > 0.999) & (P4[:, 1] < -0.06) & (np.abs(P4[:, 0] + 0.01) < 0.16) & (P4[:, 2] > 0.508) & (P4[:, 2] < 0.70)   # あごの下の面（下向きがふつう）は入れない
FT = np.array([[v.index for v in f.verts] for f in bm.faces if len(f.verts) == 3 and all(FZ[v.index] for v in f.verts)])
def face_tris_bad(P):
    n_ = np.cross(P[FT[:, 1]] - P[FT[:, 0]], P[FT[:, 2]] - P[FT[:, 0]]); ln = np.linalg.norm(n_, axis=1)
    return FT[(ln < 1e-12) | (n_[:, 1] / np.maximum(ln, 1e-12) > 0.0)]
# ⑤' 顔の範囲の鋭いすじ（口のまわり・あごの段）: となりの平均より奥行き（y）が 0.7mm 以上ずれた点＋まわり 1 つの y だけをならす（12 回）。
#     y だけなので顔の絵（前からの写し、x・z で決まる）はずれない
P0 = getP(); P4 = P0.copy(); nCR = 0
for _ in range(12):
    A = nbavg(P4); CR = FZ & (np.abs(P4[:, 1] - A[:, 1]) > 0.0007); CR = grow(CR, 1) & FZ; nCR = max(nCR, int(CR.sum()))
    P4[CR, 1] = P4[CR, 1] * 0.5 + A[CR, 1] * 0.5
FIXLOG['face_ridges'] = dict(verts=nCR, max_move_mm=round(float(np.abs(P4[:, 1] - P0[:, 1]).max()) * 1000, 2))
setP(P4, FZ); P0 = P4.copy()
bad0 = face_tris_bad(P4); it_ = 0; nb_ = len(bad0); MOV = np.zeros(NVB, bool)
while nb_ and it_ < 25:
    BM_ = np.zeros(NVB, bool); BM_[face_tris_bad(P4).ravel()] = True
    BM_ = grow(BM_, 2) & FZ; MOV |= BM_
    A = nbavg(P4); P4[BM_] = P4[BM_] * 0.5 + A[BM_] * 0.5
    D_ = P4 - P0; ln_ = np.linalg.norm(D_, axis=1); P4 = np.where((ln_ > 0.009)[:, None], P0 + D_ * (0.009 / np.maximum(ln_, 1e-9))[:, None], P4)   # 1 点 9mm まで（顔の絵をずらさない）
    it_ += 1; nb_ = len(face_tris_bad(P4))
setP(P4, MOV)
FIXLOG['face_folds'] = dict(where0=np.round(P0[bad0].mean(1), 3).tolist(), where1=np.round(P4[face_tris_bad(P4)].mean(1), 3).tolist(), bad_before=len(bad0), bad_after=nb_, iters=it_, verts_moved=int(MOV.sum()),
                            max_move_mm=round(float(np.linalg.norm(P4 - P0, axis=1)[MOV].max()) * 1000, 2) if MOV.any() else 0)
# 顔の材質の穴: 顔の中（|x+0.01| < 0.15・z 0.50〜0.70・前）の体の材質の三角で、顔の材質ととなり合うもの → 顔の材質（12 回くり返す = 顔の中のすじ・穴を全部。向きで外れた折れの面も入る）
X0_, X1_, Z0_, Z1_ = CFG['face']['box']; nfill = 0
for _ in range(12):
    add = []
    for f in bm.faces:
        if f.material_index == FACEMI: continue
        c = f.calc_center_median()
        if not (abs(c.x + 0.01) < 0.15 and 0.50 < c.z < 0.70 and c.y < -0.06): continue
        if any(v[dfL].get(HEADG, 0) < 0.999 for v in f.verts): continue
        nf = sum(1 for e in f.edges for g in e.link_faces if g is not f and g.material_index == FACEMI)
        if nf >= 1: add.append(f)
    for f in add:
        f.material_index = FACEMI
        for l in f.loops: co = l.vert.co; l[uvL].uv = (((co.x - X0_) / (X1_ - X0_)) / 4, (co.z - Z0_) / (Z1_ - Z0_))
    nfill += len(add)
    if not add: break
FIXLOG['face_holes_filled'] = nfill
# ⑤'' 顔の絵の毛の地（生成の体の絵から写した所）に焼き込まれた、口のわき・あごの折れの白い・灰色のすじ: 口の下〜あご（z 0.49〜0.56・|x+0.01| < 0.16）の
#     毛の地の画素だけを、まわりの毛の地のぼかし（半径 約 9px、絵の画素は混ぜない）に置きかえる。目・鼻・口・ほほ（毛の色から離れた画素とそのまわり 3px）は動かさない
FIMG = None
for n_ in me.materials[FACEMI].node_tree.nodes:
    if n_.type == 'TEX_IMAGE': FIMG = n_.image
if FIMG is not None:
    TW_, TH_ = FIMG.size; PX = np.empty(TW_ * TH_ * 4, np.float32); FIMG.pixels.foreach_get(PX); PX = PX.reshape(TH_, TW_, 4)
    CW_ = TW_ // 4; rows_ = (np.arange(TH_) + 0.5) / TH_ * (Z1_ - Z0_) + Z0_; cols_ = (np.arange(CW_) + 0.5) / CW_ * (X1_ - X0_) + X0_
    ZONE = ((rows_[:, None] > 0.49) & (rows_[:, None] < 0.56)) & (np.abs(cols_[None, :] + 0.01) < 0.16)
    def box(a, r):
        c = np.cumsum(np.pad(a, ((r + 1, r), (0, 0)), mode='edge'), 0); a = c[2 * r + 1:] - c[:-2 * r - 1]
        c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r)), mode='edge'), 1); return c[:, 2 * r + 1:] - c[:, :-2 * r - 1]
    nch = 0
    for k in range(4):
        C_ = PX[:, k * CW_:(k + 1) * CW_, :3]; fur = np.median(C_[ZONE], 0)
        mx = C_.max(2); mn = C_.min(2); sat = (mx - mn) / np.maximum(mx, 1e-6)
        DRAW = (mx < fur.max() - 0.25) | (sat > 0.16)
        for _ in range(3): DRAW = DRAW | np.roll(DRAW, 1, 0) | np.roll(DRAW, -1, 0) | np.roll(DRAW, 1, 1) | np.roll(DRAW, -1, 1)
        W_ = (~DRAW).astype(np.float32); acc = np.stack([box(C_[:, :, j] * W_, 9) for j in range(3)], 2); cnt = box(W_, 9)[:, :, None]
        BL = np.where(cnt > 1, acc / np.maximum(cnt, 1e-6), C_)
        CH_M = ZONE & ~DRAW
        C_[CH_M] = BL[CH_M]; PX[:, k * CW_:(k + 1) * CW_, :3] = C_; nch += int(CH_M.sum())
    FIMG.pixels.foreach_set(PX.ravel()); FIMG.update(); FIMG.pack()
    FIXLOG['face_fur_base_px'] = nch
bm.normal_update()
LOG['body_fix'] = FIXLOG

BODYV = list(bm.verts); BV = [v.co.copy() for v in BODYV]; BF = [[v.index for v in f.verts] for f in bm.faces]
BW = [dict(v[dfL].items()) for v in BODYV]
BVH = BVHTree.FromPolygons(BV, BF)
NOHEAD = [fv for fv in BF if sum(BW[i].get(HEADG, 0) for i in fv) < 1.5]
BVH_NH = BVHTree.FromPolygons(BV, NOHEAD)
def nrm(a): a = np.asarray(a, float); return a / np.linalg.norm(a)
def sgnpow(a, e): return np.sign(a) * np.abs(a) ** e

# 胴だけ（腕・頭をのぞく）の面: ベルトの道を胴の面に寄せるため
def _arm(p): return (p.x < -0.15 and p.y < 0.0 and 0.27 < p.z < 0.47) or (abs(p.x) > 0.152 and 0.18 < p.z < 0.43)
TORSO = [fv for fv in NOHEAD if not any(_arm(BV[i]) for i in fv)]
BVH_T = BVHTree.FromPolygons(BV, TORSO)
# ---- 材質: parts（平らな色のパレット）・decal（いちご柄などの絵、透明は切り抜き）
HEX = dict(pink='faabb7', pink_d='eb9ba8', purple='c191ba', waist='e08fb5', gold='e2af74', gold_d='a07664', mochi='f5e8dc', sauce='782e0e',
           amber='c69164', stick='dca986', ribbon='b06743', ribbon_d='8a4a2b', earpink='f2b8b6', chain='a8a0aa', star='fddc9c', cream='f9f5f0')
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

def clip_shell(sfun, OFF, name, seg=NI['fur'], uvc=None):
    bm.normal_update()
    cand = [f for f in bm.faces if f.material_index == 0]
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
        g.material_index = MI; g[segL] = seg; g.smooth = True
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
# ======== うさぎの部品（parts.md 3・9・15〜33）。この節は v1_parts.py の後半（make_parts.py がねこの道具とつないで v1_parts.py を書く）
S_ = 1 / 1442.0   # 元の絵の 1px（身長 1 = 足の裏 行 1497 〜 耳の先 行 55）
XS = 0.00068      # 横の 1px（形の幅 0.486 ↔ 絵 716px）
def fpx(col, row): return (col - 897) * XS, (1497 - row) * S_   # 前の絵 → x・z
def hpx(col, row): return (col - 885) * 0.00076 - 0.01, 0.47 + (850 - row) * 0.000673   # 頭（顔と同じ合わせ方）
def hit_front(x, z, y0=-1.0):
    h = BVH.ray_cast(Vector((x, y0, z)), Vector((0, 1.0, 0)), 3.0); return h
def rows_rot(P, R, c):
    return [[c + R @ (np.asarray(p) - c) for p in row] for row in P]
def rotm(axis, ang):
    axis = nrm(axis); K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K

# ---- 耳の内がわのピンク（3）: 葉の形の薄い殻（体の重み = 頭）
# 2026-12-01 修正（独立の検査: ふちががさがさ）: 前は耳の毛の面を葉の形で切った殻だった（三角の並びと毛のでこぼこでふちががさがさ）。
# → 葉の形のなめらかな線をふちにした格子の殻（ねこ・しばの「ふちを曲線で作った部品」と同じ考え）。面 = 前からの光線の当たりと、まわり 5mm の
#    耳の点のいちばん前（包み）より 1.2mm 前（毛が突き抜けない）。ふちは外へ 0.8mm・毛の中へ 1mm 巻き込むへり。葉の線（形）は前と同じ。
#    先は耳の先（丸めた後）より 12mm 下で止める
EARS = {1: ((0.140, 0.835), (0.183, 0.975)), -1: ((-0.147, 0.835), (-0.178, 0.975))}   # 耳の中心の線（輪切りの中心、z 0.835 と 0.975）
EARY = {1: 0.008, -1: -0.006}   # 耳の前後のまん中（輪切り z 0.83 の y のまん中）。これより前の点だけ
def ear_leaf(sg, r, ph, z_end):
    """葉の形の上の点（x, z）: r = まん中 0 → ふち 1、ph = ふちを回る角。t = 葉の長さの向き 0〜1（前の s_ear と同じ式）"""
    (x0, z0), (x1, z1) = EARS[sg]; zs = z0 - 0.06 / 0.82 * (z1 - z0)
    t = 0.5 - 0.5 * r * np.cos(ph); s = r * np.sin(ph); z = zs + t * (z_end - zs)
    xc = x0 + (x1 - x0) * np.clip((z - z0) / (z1 - z0), -0.5, 1.5)
    return np.array([xc + s * 0.036 * max(np.sin(np.pi * t), 1e-3) ** 0.55, z])
EARC = 0; LOG['ear_pink'] = {}
for sg in (1, -1):
    (x0, z0), (x1, z1) = EARS[sg]
    EF = [fv for fv in BF if all(BV[i].z > 0.79 and sg * BV[i].x > 0.07 for i in fv)]
    BVH_E = BVHTree.FromPolygons(BV, EF)
    EI = [i for i in range(len(BV)) if BV[i].z > 0.79 and sg * BV[i].x > 0.07]
    EP = [i for i in EI if BV[i].y < EARY[sg] + 0.01]
    kde = KDTree(len(EP))
    for k, i in enumerate(EP): kde.insert((BV[i].x, 0.0, BV[i].z), k)
    kde.balance()
    z_end = min(z0 + 0.94 / 0.82 * (z1 - z0), max(BV[i].z for i in EI) - 0.012)
    def ysurf(q):
        h = BVH_E.ray_cast(Vector((q[0], -1.0, q[1])), Vector((0, 1.0, 0)), 3.0); return h[0].y if h[0] is not None else np.nan
    def yenv(q):
        y0 = ysurf(q); ys = [BV[EP[k]].y for _, k, _ in kde.find_range((q[0], 0.0, q[1]), 0.005) if np.isnan(y0) or abs(BV[EP[k]].y - y0) < 0.008]; return min(ys) if ys else np.nan
    NT_, NR_ = 64, 6; PH = np.linspace(0, 2 * np.pi, NT_, endpoint=False)
    XZ = np.array([[ear_leaf(sg, (i + 1) / NR_, ph, z_end) for ph in PH] for i in range(NR_)])
    YS = np.array([[ysurf(q) for q in row] for row in XZ]); YE = np.array([[yenv(q) for q in row] for row in XZ])
    YE = np.fmin(YS, YE); YE = np.where(np.isnan(YE), np.nanmedian(YE), YE); YS = np.where(np.isnan(YS), YE, YS); YE = np.maximum(YE, YS - 0.004)   # 包みは光線の当たりの前 4mm まで（耳のふちの毛で殻が浮かない）
    Y = YE - 0.0012
    for _ in range(3):
        Y[1:-1] = (Y[:-2] + 2 * Y[1:-1] + Y[2:]) / 4; Y = (np.roll(Y, 1, 1) + 2 * Y + np.roll(Y, -1, 1)) / 4; Y = np.minimum(np.maximum(Y, YS - 0.006), YE - 0.0012)   # 光線の当たりの前 6mm まで（くぼみの上に浮かない）
    rows = [[np.array([q[0], Y[i, k], q[1]]) for k, q in enumerate(row)] for i, row in enumerate(XZ)]
    cen = ear_leaf(sg, 0.0, 0.0, z_end); O = XZ[-1]; T = np.roll(O, -1, 0) - np.roll(O, 1, 0)
    N2 = np.c_[T[:, 1], -T[:, 0]]; N2 /= np.linalg.norm(N2, axis=1)[:, None]; N2 *= np.sign(((O - cen) * N2).sum(1))[:, None]
    RIM = O + N2 * 0.0008
    rows.append([np.array([q[0], (lambda y0: y0 if not np.isnan(y0) else YS[-1, k])(ysurf(q)) + 0.001, q[1]]) for k, q in enumerate(RIM)])
    yc = np.fmin(ysurf(cen), yenv(cen)) - 0.0012
    fs_ = grid(rows, 'earpink', 'fur', 'skin', cap0=np.array([cen[0], yc, cen[1]]), tag='ear_pink', open_n=np.array([0, -1.0, 0])); EARC += len(fs_)
    # 殻の下の毛: 殻より前に出た耳の点を、殻の 0.8mm 奥へ（殻の中に毛が見えない。殻のある所だけ・奥へだけ）
    SV = list({v for f in fs_ for v in f.verts}); SI = {v: k for k, v in enumerate(SV)}
    BVH_S = BVHTree.FromPolygons([v.co.copy() for v in SV], [[SI[v] for v in f.verts] for f in fs_])
    npb = 0
    for i in EP:
        v = BODYV[i]; h = BVH_S.ray_cast(Vector((v.co.x, -1.0, v.co.z)), Vector((0, 1.0, 0)), 3.0)
        if h[0] is not None and v.co.y < h[0].y + 0.0008: v.co.y = h[0].y + 0.0008; npb += 1
    LOG['ear_pink'][sg] = dict(pushed=npb)
    LOG['ear_pink'][sg].update(z_end=round(float(z_end), 4), above_surface_mm=[round(float((YS - Y).min()) * 1000, 2), round(float((YS - Y).max()) * 1000, 2)])
CNT['ear_pink'] = 2 * EARC

# ---- 肉球（9）: 左手（前の絵 (1173,1168)）・右手（こぶしの前、(640,1020)）・足先（前の絵 行 1480）
for col, row, sz, k in ((1173, 1170, 0.034, 0), (640, 1022, 0.026, 0)):
    x, z = fpx(col, row); h = hit_front(x, z)
    if h[0] is None: continue
    n_ = nrm(np.array(h[1])); n_ = n_ if n_[1] < 0 else -n_
    shell_decal(np.array(h[0]), n_, [0, 0, 1], sz, k, 'pads', N=4)
for col in (790, 1010):
    x, z = fpx(col, 1474); h = hit_front(x, z)
    if h[0] is None: continue
    n_ = nrm(np.array(h[1])); n_ = n_ if n_[1] < 0 else -n_
    shell_decal(np.array(h[0]), n_, [0, 0, 1], 0.05, 1, 'toes', N=4, Sv=0.018)

# ======== リュック（17〜27、pack 100%）
def back_y(x, z):
    h = BVH_NH.ray_cast(Vector((x, 0.0, z)), Vector((0, 1.0, 0)), 1.0); return h[0].y if h[0] is not None else None
YB = np.array([[back_y(x, z) or 0.142 for x in np.linspace(-0.1, 0.1, 5)] for z in np.linspace(0.22, 0.44, 6)])
LOG['back_y'] = np.round(YB, 3).tolist()
y_in = float(np.median(YB)) - 0.004
PZ, PHZ, PHX, PHY, TAP = 0.332, 0.121, 0.104, 0.056, 0.06   # 後ろの絵: 行 840〜1195（z 0.456〜0.209）・列 520〜880、よこの絵 奥行き
PYC = y_in + PHY
PK = dict(c=np.array([0.0, PYC, PZ]), h=np.array([PHX, PHY, PHZ]), e=0.3, taper=TAP)
LOG['pack'] = dict(c=np.round(PK['c'], 4).tolist(), h=np.round(PK['h'], 4).tolist())
box(PK['c'], PK['h'], 'pink', 'pack', 'pack', PK['e'], 32, 16, tag='pack_body', taper=TAP)
for v in TAGV['pack_body']:   # 前の半分を背中の面にそわせる
    u = (PYC - v.co.y) / PHY
    if u <= 0: continue
    by = back_y(v.co.x, min(max(v.co.z, 0.215), 0.45))
    if by is None or by > y_in + 0.05: continue
    v.co.y += (by - 0.004 - (PYC - PHY)) * min(u, 1.0) ** 1.5
def se(c, h, e, taper, x=None, y=None, z=None):
    q = 2 / e; s_ = 1 - taper * (np.clip((z - c[2]) / h[2], -1, 1) + 1) / 2
    if x is None:
        s = 1 - abs((y - c[1]) / h[1]) ** q - abs((z - c[2]) / h[2]) ** q; return c[0] + h[0] * s_ * max(s, 0) ** (1 / q)
    s = 1 - abs((x - c[0]) / (h[0] * s_)) ** q - abs((z - c[2]) / h[2]) ** q; return c[1] + h[1] * max(s, 0) ** (1 / q)
ZT = PZ + PHZ
# ふた（18）: 上の 45%（z 0.345 から上）をおおう、本体より細い丸い箱（後ろの絵 列 575〜845）
LZ0 = 0.345; LC = np.array([0.0, PYC + 0.004, (LZ0 + ZT + 0.007) / 2]); LH = np.array([0.082, PHY + 0.011, (ZT + 0.007 - LZ0) / 2])
box(LC, LH, 'pink', 'pack', 'pack', 0.3, 32, 10, tag='flap')
def back_face(x, z):
    yb = se(PK['c'], PK['h'], 0.3, TAP, x=x, z=z)
    if LZ0 + 0.004 < z < ZT and abs(x) < LH[0] - 0.006: yb = max(yb, se(LC, LH, 0.3, 0.0, x=x, z=z))
    return yb
# 星のワッペン（19）: ふたのまん中（後ろの絵 (709,932) → z 0.392）、直径 0.05。顔はその上の小さなデカール
ys_ = back_face(0, 0.395)
quad_decal([0, ys_ + 0.0012, 0.395], [0, 1, 0], [0, 0, 1], 0.054, 0.054, 6, 'star', 'pack')
quad_decal([0, ys_ + 0.0020, 0.391], [0, 1, 0], [0, 0, 1], 0.026, 0.026, 2, 'star_face', 'pack')
# 前の大ポケット（20）＋ふた・紫のボタン 2 つ・留め具 2 つ（21）
pyb = back_face(0, 0.27)
PC = np.array([0.0, pyb + 0.010, 0.268]); PH_ = np.array([0.062, 0.013, 0.042])
box(PC, PH_, 'pink', 'pack', 'pack', 0.35, 24, 10, tag='front_pocket')
PF = np.array([0.0, PC[1] + 0.005, 0.298]); PFH = np.array([0.065, 0.011, 0.016])
box(PF, PFH, 'pink', 'pack', 'pack', 0.4, 24, 8, tag='front_pocket_flap')
for sx in (0.044, -0.044):
    box([sx, PF[1] + PFH[1] + 0.0015, 0.297], [0.0075, 0.003, 0.0075], 'purple', 'pack', 'pack', 1.0, 10, 5, tag='button')
    box([sx, PC[1] + PH_[1] + 0.002, 0.262], [0.0065, 0.0028, 0.010], 'purple', 'pack', 'pack', 0.5, 12, 6, tag='lock_tab')
# 上の持ち手（23）: ふたの上の面のまん中の半円のアーチ（両はしはふたの中へ 5mm もぐらせる。頭の下とのすき間に収める）
ZL = LC[2] + LH[2]
hd_ = BVH.ray_cast(Vector((0.0, PYC, ZL)), Vector((0, 0, 1.0)), 0.3); gap_ = (hd_[0].z - ZL) if hd_[0] is not None else 0.05
HH_ = float(np.clip(gap_ - 0.008, 0.014, 0.022)); TL = np.radians(30); LOG['handle'] = dict(gap=round(gap_, 4), height=round(HH_, 4))
A_ = np.linspace(0, np.pi, 17)
HPTS = [np.array([0.032 * np.cos(a), PYC + HH_ * np.sin(a) * np.sin(TL), ZL + HH_ * np.sin(a) * np.cos(TL)]) for a in A_]
HN = [nrm([np.cos(a), np.sin(a) * np.sin(TL), np.sin(a) * np.cos(TL)]) for a in A_]
HPTS = [HPTS[0] + np.array([0, 0, -0.005])] + HPTS + [HPTS[-1] + np.array([0, 0, -0.005])]; HN = [HN[1]] + HN + [HN[-2]]
stube(HPTS, HN, 0.006, 0.0035, 'pink', 'pack', 'pack', segs=12, tag='handle', e=0.6)
# よこポケット（22）＋ふた＋紫のボタン、よこのファスナー（24）、引き手と鎖（25）、すず（26）、月（27）
for sg in (1, -1):
    yp = PYC + 0.004
    xo = se(PK['c'], PK['h'], 0.3, TAP, y=yp, z=0.27)
    SC = np.array([sg * (xo + 0.011), yp, 0.268]); SH = np.array([0.013, 0.042, 0.038])
    box(SC, SH, 'pink', 'pack', 'pack', 0.35, 20, 10, tag='side_pocket')
    SF = np.array([sg * (xo + 0.014), yp, 0.296]); SFH = np.array([0.016, 0.044, 0.012])
    box(SF, SFH, 'pink', 'pack', 'pack', 0.4, 20, 8, tag='side_pocket_flap')
    box([sg * (SF[0] * sg + SFH[0] + 0.0015), yp, 0.294], [0.003, 0.0065, 0.0065], 'purple', 'pack', 'pack', 1.0, 10, 5, tag='button')
    # ファスナー: よこの面の上（z 0.33〜0.44）、前後のまん中より少し前。紫の歯のデカール（面にそった縦の帯）
    yz = PYC - 0.012; xz = se(PK['c'], PK['h'], 0.3, TAP, y=yz, z=0.385)
    quad_decal([sg * (xz + 0.0012), yz, 0.385], [sg, 0, 0], [0, 0, 1], 0.012, 0.1, 5, 'zipper', 'pack')
    # 引き手: ファスナーの上のはしの後ろ（すずの上）。小さな紫の板 → 鎖（灰紫の細い管）→ すず
    yq = PYC + PHY * 0.55; xq = se(PK['c'], PK['h'], 0.3, TAP, y=yq, z=0.41)
    PT = np.array([sg * (xq + 0.004), yq, 0.41])
    box(PT, [0.0028, 0.0055, 0.008], 'purple', 'pack', 'pack', 0.5, 12, 6, tag='zip_pull')
    BC = np.array([sg * (xq + 0.006 + 0.016), yq, 0.348]); BR = 0.016
    chain = [PT + np.array([sg * 0.002, 0, -0.007]), (PT + BC) / 2 + np.array([sg * 0.004, 0, 0]), BC + np.array([0, 0, BR + 0.004])]
    pts, _ = catmull(chain, 4); stube(pts, [np.array([sg, 0, 0])] * len(pts), 0.0018, 0.0018, 'chain', 'pack', 'pack', segs=6, tag='chain', e=1.0)
    box(BC, [BR, BR, BR * 0.95], 'gold', 'pack', 'pack', e=1.0, nu=16, nv=10, tag='bell')
    th_ = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    ringp = [BC + np.array([np.cos(t) * BR * 1.01, np.sin(t) * BR * 1.01, -0.002]) for t in th_]
    stube(ringp + [ringp[0]], [nrm(p - BC) for p in ringp] + [nrm(ringp[0] - BC)], 0.0013, 0.001, 'gold_d', 'pack', 'pack', segs=4, tag='bell_groove', round_ends=(False, False))
    box(BC + np.array([sg * BR * 0.86, 0, -BR * 0.45]), [0.0028, 0.0028, 0.006], 'gold_d', 'pack', 'pack', e=0.5, nu=12, nv=6, tag='bell_slit')
    lp = [BC + np.array([0, 0.004 * np.cos(a), BR * 0.92 + 0.004 + 0.004 * np.sin(a)]) for a in np.linspace(0, 2 * np.pi, 13)]
    stube(lp, [np.array([1.0, 0, 0])] * len(lp), 0.0015, 0.0015, 'gold', 'pack', 'pack', segs=6, tag='bell_loop', round_ends=(False, False))
    # 月（三日月の板。はしは丸い）: すずの上の前（後ろの絵 (830,975)）。弧にそって太さが変わる管
    MC = np.array([sg * (xq + 0.008), yq - 0.026, 0.372]); arc_ = np.linspace(np.radians(-120), np.radians(120), 13)
    mp = [MC + np.array([0, 0.012 * np.cos(a), 0.012 * np.sin(a)]) for a in arc_]
    wa = 0.0055 * np.cos(arc_ * 0.75) ** 1.2 + 0.0012
    stube(mp, [np.array([sg, 0, 0])] * len(mp), 0.003, wa, 'gold', 'pack', 'pack', segs=8, tag='moon', e=0.8)

# ======== 肩ベルト（28）・バックル（29）・腰ベルト＋バックル（30）（chest 100%）: 体の軸から向き θ（0 = 前・90 = 左）と高さ z の所の胴の面へ寄せた道。
# はしはリュックの中（見えない所）で半円でとじる
AXO = np.array([0.0, 0.005])
FACEVS = {v.index for f in bm.faces if f.material_index == FACEMI for v in f.verts}   # 顔の材質の点（帯の下げで動かさない）
CTRL = [(165, 0.43), (140, 0.452), (115, 0.462), (90, 0.462), (66, 0.452), (48, 0.43), (40, 0.40), (38, 0.365), (40, 0.335),
        (52, 0.31), (70, 0.292), (92, 0.28), (112, 0.27), (132, 0.258), (150, 0.248), (164, 0.244)]
SPLIT = 10   # CTRL のこの点から先は腰ベルトの色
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
        h = BVH_T.ray_cast(Vector(o.tolist()), Vector(d.tolist()), 1.0)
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
    for it in range(2):
        dd_ = np.zeros(len(C_))
        for i in hi:
            q, nq, _, _ = BVH_T.find_nearest(Vector(C_[i])); dd_[i] = (C_[i] - np.array(q)) @ NRM_[i]
        for _ in range(8): dd_[1:-1] = np.where(HIT[1:-1], (dd_[:-2] + 2 * dd_[1:-1] + dd_[2:]) / 4, dd_[1:-1])
        C_ -= NRM_ * np.where(HIT, dd_, 0.0)[:, None]
    CEN = C_ + NRM_ * (TKB / 2 - SINK) * HIT[:, None]
    W2s = np.full(len(CEN), 0.036 / 2)
    TG = np.array([CEN[min(i + 1, len(CEN) - 1)] - CEN[max(i - 1, 0)] for i in range(len(CEN))]); TG /= np.linalg.norm(TG, axis=1)[:, None]
    NN = NRM_ - (NRM_ * TG).sum(1)[:, None] * TG; NN /= np.linalg.norm(NN, axis=1)[:, None]; WV = np.cross(TG, NN)
    INP = np.array([inside_pack(p) for p in C_]); oi = np.where(~INP)[0]
    out_ = np.zeros(len(C_), bool); out_[max(oi.min() - 1, 0):min(oi.max() + 2, len(C_))] = True
    ks = int(np.searchsorted(I_, SPLIT))
    # 2026-12-01 修正（独立の検査: 胸の前の下のはしが角ばったくさび・そばに白い毛のとげ）: 前は肩ベルトが腕の根もとの中へ入って、腕の毛との交わりの線が
    # はしに見えた（腕の毛も帯の下へ押し下げてとげが出た）。→ 帯の上の面から外へ光線を出し、3cm 以内で体（腕）に当たる点を「腕の下」とし、
    # 肩ベルトは腕の下に入る前で、腰ベルトは腕の下から出た所で、半円のはしでとじる（はしは胸・わきの毛の面の上で終わる。腕の下は見えないので帯を作らない）
    def covered(i):
        for a_ in (-0.8, 0.0, 0.8):   # 帯の上の面の 3 点から外へ
            o_ = CEN[i] + NN[i] * (TKB / 2 + 0.0005) + WV[i] * a_ * W2s[i]
            if BVH.ray_cast(Vector(o_.tolist()), Vector(NN[i].tolist()), 0.03)[0] is not None: return True
        return False
    COV = np.array([bool(HIT[i] and out_[i] and covered(i)) for i in range(len(CEN))])
    ib0 = int(np.argmin(np.abs(C_[:, 2] - 0.365) + 10 * (I_ > SPLIT) + 10 * (~HIT)))   # 肩ベルトのバックルの点
    e1 = ks; w0 = ks
    after = [i for i in range(ib0 + 2, len(CEN)) if COV[i]]
    if after and after[0] <= ks + 1:
        e1 = after[0] - 2   # 半円のはし（帯の幅の半分）が腕に届かないよう 1 点手前
        run = after[0]
        while True:   # 腰ベルトは、腕の下から出て 4 点以上つづけて見える所から（すき間の小さな窓には作らない）
            while run + 1 < len(CEN) and COV[run + 1]: run += 1
            nxt = [i for i in range(run + 1, min(run + 5, len(CEN))) if COV[i]]
            if not nxt: break
            run = nxt[0]
        w0 = run + 2
        # はしが腕の手前の空中で終わって見えないよう、腕の下（覆われた所）へ 2 点まで入れる。ただし帯の上の面が体（腕）にめりこむ点には入れない
        def pen(i):
            for a_ in (-0.8, 0.0, 0.8):
                o_ = CEN[i] + NN[i] * (TKB / 2) + WV[i] * a_ * W2s[i]; q_, nq_, _, _ = BVH.find_nearest(Vector(o_.tolist()))
                if q_ is not None and (o_ - np.array(q_)) @ np.array(nq_) < -0.0005: return True
            return False
        for k_ in range(3):
            if not pen(w0 - 1): w0 -= 1
            else: break
    if COV[ks] and w0 > ks:   # 色の切りかえの点が腕の下なら、腰ベルトは前と同じく腕の下から（はしは腕の下 2 点の奥にかくす）
        w0 = ks + 2 if COV[min(ks + 2, len(CEN) - 1)] else ks
    m1 = out_.copy(); m1[e1 + 1:] = False; m2 = out_.copy(); m2[:w0] = False
    LOG.setdefault('strap_cover', []).append(dict(side=sg, covered=[int(i) for i in np.nonzero(COV)[0]], ks=ks, ib=ib0, pink_end=int(e1), waist_start=int(w0), n=len(CEN)))
    # 帯の下・へりの毛を下げる（帯のある所だけ）: 帯の幅の中は帯の下面より 0.8mm 下、へりの外 1.5〜8mm で帯の上面の高さまでなだらかに（毛が帯を突き抜けない・へりが毛に埋もれない）。
    # 2026-12-01 修正（検査: 首の後ろ・肩・腕の根もとで帯のへりが欠けて毛が突き抜けた）: 前は頭の点を動かさず、へりの外は下げなかった。
    # 頭の点も（顔の材質の点はのぞく）帯の上 6mm までの毛は下げる。はしの先も同じ（半円の外 8mm まで）
    VIS = np.nonzero((m1 | m2) & HIT)[0]
    ENDS = {}
    for seg_ in (np.nonzero(m1 & HIT)[0], np.nonzero(m2 & HIT)[0]):
        if len(seg_): ENDS[int(seg_[0])] = -1; ENDS[int(seg_[-1])] = 1
    kdc = KDTree(len(VIS))
    for k_, i in enumerate(VIS): kdc.insert(CEN[i], k_)
    kdc.balance(); ntuck = 0
    for v in BODYV:
        if v.index in FACEVS: continue
        hd_ = v[dfL].get(HEADG, 0) > 0.01
        co = np.array(v.co); _, k_, dd = kdc.find(co)
        if dd > 0.05: continue
        i = int(VIS[k_]); r_ = co - CEN[i]; h_ = r_ @ NN[i]; w = r_ @ WV[i]; tt = r_ @ TG[i]
        if abs(tt) > 0.025 or h_ > (0.006 if hd_ else 0.012) or h_ < -TKB / 2 - 0.004: continue
        aw = abs(w) - W2s[i]
        if i in ENDS and tt * ENDS[i] > 0: aw = np.hypot(w, tt) - W2s[i]
        elif abs(tt) > 0.012: continue
        if aw > 0.008: continue
        hmax = -TKB / 2 - 0.0008 + max(aw - 0.0015, 0.0) / 0.0065 * (TKB + 0.0015)
        if h_ > hmax: v.co = Vector(co - NN[i] * (h_ - hmax)); ntuck += 1
    band(CEN[m1], NRM_[m1], W2s[m1], 'pink', 'strap')
    band(CEN[m2], NRM_[m2], W2s[m2] * 0.92, 'waist', 'waist_belt')
    # 肩ベルトのバックル（29）: 胸の前（z 0.365 の点）の紫の四角い枠（盛り上がりの板＋横棒）
    ib = int(np.argmin(np.abs(C_[:, 2] - 0.365) + 10 * (I_ > SPLIT) + 10 * (~HIT)))
    tg, nn = TG[ib], NN[ib]; wv = np.cross(tg, nn); c0 = CEN[ib] + nn * (TKB / 2 + 0.0015)
    Rm = np.c_[wv, nn, tg]
    P_ = rbox_rows([0, 0, 0], [0.022, 0.0028, 0.018], 0.25, 20, 6)
    grid([[c0 + Rm @ p for p in row] for row in P_[0]], 'purple', 'strap', 'chest', cap0=c0 + Rm @ P_[1], cap1=c0 + Rm @ P_[2], tag='buckle')
    stube([c0 + nn * 0.003 - wv * 0.017, c0 + nn * 0.003 + wv * 0.017], [nn, nn], 0.0022, 0.0016, 'purple', 'strap', 'chest', segs=8, tag='buckle_bar')
    # 腰ベルトのバックル: 色の切りかえの所（よこ）
    ib2 = min(max(ks, w0 + 1), len(CEN) - 1)   # 腰ベルトが ks より後から始まるなら、その始まりの上（帯の無い所に浮かせない）
    tg, nn = TG[ib2], NN[ib2]; wv = np.cross(tg, nn); c0 = CEN[ib2] + nn * (TKB / 2 + 0.0012); Rm = np.c_[wv, nn, tg]
    P_ = rbox_rows([0, 0, 0], [0.02, 0.0025, 0.012], 0.25, 20, 6)
    grid([[c0 + Rm @ p for p in row] for row in P_[0]], 'purple', 'strap', 'chest', cap0=c0 + Rm @ P_[1], cap1=c0 + Rm @ P_[2], tag='waist_buckle')
    LOG.setdefault('strap', []).append(dict(side=sg, hit=int(HIT.sum()), n=len(C_), tucked=ntuck))

# ======== リボン（15・16、head 100%）: 左の耳（+x）のつけねの前。前の絵: 結び目 (1067,300)・輪の幅 0.45H・たれる端 2 本（先は丸く）
KX, KZ = hpx(1067, 300)
hk = BVH.ray_cast(Vector((KX, -1.0, KZ)), Vector((0, 1.0, 0)), 3.0)
K0 = np.array(hk[0]) if hk[0] is not None else np.array([KX, -0.12, KZ])
NO = np.array(hk[1]) if hk[0] is not None else np.array([0, -1.0, 0]); NO = nrm([NO[0], min(NO[1], -0.3), 0])   # 頭の面の外向き（水平）
TX = nrm(np.cross([0, 0, 1.0], NO)); TX = TX if TX[0] > 0 else -TX   # 面にそった横（+x がわ）
RB = 0.23   # 頭の丸み（面にそって曲げる）
def RW(p):
    """リボンの局所の点（横 p0・外 p1・上 p2）→ 形の座標。外は頭の面から 1.2cm、横へ行くほど頭の丸みにそって後ろへ曲げる"""
    p = np.asarray(p, float); return K0 + TX * p[0] + NO * (p[1] + 0.012 - p[0] ** 2 / (2 * RB)) + np.array([0, 0, 1.0]) * p[2]
def pushout(q, mo=0.011):
    """頭の面から mo より近ければ、面の外へ押し出す（リボンが頭にもぐらない）"""
    h_ = BVH.find_nearest(Vector(q.tolist()))
    if h_[0] is None: return q
    n_ = nrm(np.array(h_[1])); d_ = (q - np.array(h_[0])) @ n_
    return q + n_ * (mo - d_) if d_ < mo else q
K = RW([0, 0, 0]); LOG['ribbon_knot'] = np.round(K, 4).tolist()
RT = rotm([0, 1, 0], np.radians(-10))   # 外（+x）へ 10° たおす
class _RW:
    def __matmul__(self, p): return p
def stripe_uv(u, v): return tile_uv(4, u - 0.5, v - 0.5, 0.06)
def ribbon_tail(pts, nrms, a, b, segs=10, e=0.35):
    """たれる端: 平たい帯（断面 横 a・厚み b）。しまの絵を帯の長さにそって貼る（v = 帯の幅の位置）。はしは半円で丸くとじる"""
    pts = [np.asarray(p, float) for p in pts]; n_ = len(pts); F = []
    for i in range(n_):
        tg = nrm(pts[min(i + 1, n_ - 1)] - pts[max(i - 1, 0)]); nn = nrm(np.asarray(nrms[i], float) - (np.asarray(nrms[i], float) @ tg) * tg); F.append((tg, nn, np.cross(tg, nn)))
    th = np.linspace(-np.pi, np.pi, segs, endpoint=False)
    def ring(c, i, aa, bb): return [c + aa * sgnpow(np.cos(t), e) * F[i][2] + bb * sgnpow(np.sin(t), e) * F[i][1] for t in th]
    vv = [0.5 + 0.5 * sgnpow(np.cos(t), e) for t in th]
    rows = []; U = []; tot = n_ + 12   # 2026-12-01 修正（検査: 先が斜めにとがって見えた）: はしの丸みを 3 段 → 6 段、厚みは先までほぼ保ち、長さの向きは 0.7 倍（少し丸い先）
    def add(r_, k): rows.append(r_); U.append([stripe_uv(k / tot, v_) for v_ in vv])
    for j, q in enumerate(np.linspace(0, np.pi / 2, 7)[1:][::-1]): add(ring(pts[0] - 0.7 * a * np.sin(q) * F[0][0], 0, max(a * np.cos(q), 0.0008), max(b * np.cos(q) ** 0.3, 0.0006)), j)
    for i in range(n_): add(ring(pts[i], i, a, b), i + 6)
    for j, q in enumerate(np.linspace(0, np.pi / 2, 7)[1:]): add(ring(pts[-1] + 0.7 * a * np.sin(q) * F[-1][0], n_ - 1, max(a * np.cos(q), 0.0008), max(b * np.cos(q) ** 0.3, 0.0006)), n_ + 6 + j)
    return grid(rows, 'ribbon', 'fur', 'head', uvs=U, mat_i=MD, cap0=np.mean(rows[0], 0), cap1=np.mean(rows[-1], 0), tag='bow_tail')
def bow_loop(side):
    # 平たい涙の形: 長さの向き u（結び目 → 先）、幅 v（上下）。厚み（前後）は中が厚く、ふちで 0
    NU_, NV_ = 14, 10; L_ = 0.064; P = []; U = []
    for i in range(NU_ + 1):
        t = i / NU_; r_ = 0.012 + 0.024 * np.sin(np.pi * min(t * 0.8 + 0.1, 1.0)) ** 0.8 * (0.55 + 0.45 * t)
        row = []; urow = []
        for j in range(NV_):
            a = 2 * np.pi * j / NV_; cz = np.cos(a); sy = np.sin(a)
            p = np.array([side * (-0.006 + (L_ + 0.006) * t), (0.009 * np.sqrt(max(np.sin(np.pi * t), 0)) + 0.003) * sy, r_ * cz + 0.012 * t * t * (1 if side > 0 else 1)])
            row.append(RW(RT @ np.array([p[0], -p[1], p[2]]))); urow.append(stripe_uv(t, 0.5 + 0.5 * cz))
        P.append(row); U.append(urow)
    cap0 = RW(RT @ np.array([0.0, 0, 0])); cap1 = RW(RT @ np.array([side * (0.006 + L_ + 0.002), 0, 0.012]))
    return grid(P, 'ribbon', 'fur', 'head', uvs=U, mat_i=MD, cap0=cap0, cap1=cap1, tag='bow_loop')
for side in (1, -1): bow_loop(side)
BOWV = TAGV.get('bow_loop', [])
def surf_d(q_):
    h_ = BVH.find_nearest(Vector(q_)); return (np.array(q_) - np.array(h_[0])) @ nrm(np.array(h_[1])) if h_[0] is not None else 1.0
need = max(0.0, max(0.007 - surf_d(v.co) for v in BOWV)); LOG['bow_shift'] = round(need, 4)
for v in BOWV: v.co = Vector(np.array(v.co) + NO * need)
K0 = K0 + NO * need
box(RW([0, 0.004, 0]), [0.017, 0.010, 0.017], 'ribbon_d', 'fur', 'head', e=0.7, nu=16, nv=8, tag='bow_knot')
# たれる端: 結び目から下へ、頭の面にそって（面から 7mm）。前の絵の先: (1000,470) と (1160,495)
HEADF = [fv for fv in BF if sum(BW[i].get(HEADG, 0) for i in fv) > 2.5 and all(BV[i].z < 0.85 for i in fv)]
BVH_H = BVHTree.FromPolygons(BV, HEADF)
for ex, ez in ((-0.03, -0.08), (0.026, -0.09)):   # 端の先（局所の横・上）。前の絵の先 (1000,470)・(1160,495) のあたり
    pts = []; NR_ = []
    for f_ in np.linspace(0, 1, 7):
        pts.append(RW([ex * f_, 0.0, ez * f_ - 0.008])); NR_.append(NO)
    sh_ = max(0.0, max(0.009 - (q_ - np.array(BVH.find_nearest(Vector(q_.tolist()))[0])) @ NO for q_ in pts))
    pts = [q_ + NO * sh_ for q_ in pts]; LOG.setdefault('tail_shift', []).append(round(sh_, 4))
    ribbon_tail(pts, NR_, 0.0125, 0.0028)

# ======== だんご（31）・たれ（32）・串（33）（chest 100%。右手と一緒に動く）
# 串は右手のこぶしの穴（前から見た穴のまん中 x −0.163・z 0.362）を通る。向き: 前の絵で垂直から外へ 26°、よこの絵で前へ 35°
HC_ = np.array([-0.163, 0.0, 0.362])
hh = BVH.ray_cast(Vector((HC_[0], -1.0, HC_[2])), Vector((0, 1.0, 0)), 3.0); h2 = BVH.ray_cast(Vector((HC_[0], 1.0, HC_[2])), Vector((0, -1.0, 0)), 3.0)
HC_[1] = (hh[0].y + 0.012) if hh[0] is not None else -0.10
DIRS = nrm([-np.tan(np.radians(26)), -np.tan(np.radians(35)), 1.0]); LOG['stick'] = dict(hand=np.round(HC_, 4).tolist(), dir=np.round(DIRS, 3).tolist())
SR_ = 0.0055; T0, T1 = -0.085, 0.42
sp_ = [HC_ + DIRS * t for t in np.linspace(T0, T1, 12)]
stube(sp_, [nrm(np.cross(DIRS, [1, 0, 0]))] * len(sp_), SR_, SR_, 'stick', 'fur', 'chest', segs=12, tag='stick', e=1.0)
MR = 0.047
# 2026-12-01 修正: こぶしの穴は体の形でふさいだ（body_fix.py ②）ので、穴の奥の毛の色の玉（fist_plug）はやめた（閉じた手の面から出てしまう）
UPV = nrm(np.cross(np.cross(DIRS, [0, 0, 1]), DIRS)) if abs(DIRS[2]) < 0.99 else np.array([0, -1.0, 0])
for k_, tc in enumerate((0.135, 0.222, 0.309)):
    C = HC_ + DIRS * tc
    box(C, [MR, MR, MR], 'mochi', 'fur', 'chest', e=1.0, nu=22, nv=12, tag='mochi')
    # たれ: 串の向き（上）を極にした球の帽子。下のふちは波（3〜4 山）＋丸いしずく 2 つ。ふちは球の面へ 1mm もぐらせて閉じる（厚み 3mm に見える）
    a1 = nrm(np.cross(DIRS, [0, 0, 1])); a2 = np.cross(DIRS, a1)
    NPH = 36; ph = np.linspace(0, 2 * np.pi, NPH, endpoint=False); ph0 = 0.7 * k_
    thb = np.radians(98) + np.radians(9) * np.sin(4 * ph + ph0) + np.radians(5) * np.sin(7 * ph + 2 * ph0)
    for dc in (1.3 + k_, 3.6 + 0.8 * k_):   # しずく: 丸い先の垂れ
        dd = np.angle(np.exp(1j * (ph - dc))); thb += np.radians(16) * np.exp(-(dd / 0.22) ** 2)
    def sph(th, phi, r): return C + r * (np.cos(th) * DIRS + np.sin(th) * (np.cos(phi) * a1 + np.sin(phi) * a2))
    RS = MR + 0.003; rows = []
    for f_ in np.linspace(0.08, 1.0, 7):
        rows.append([sph(f_ * tb, p, RS) for tb, p in zip(thb, ph)])
    rows.append([sph(tb + np.radians(2.5), p, MR + 0.0018) for tb, p in zip(thb, ph)])
    rows.append([sph(tb + np.radians(4.5), p, MR - 0.0015) for tb, p in zip(thb, ph)])
    grid(rows, 'sauce', 'fur', 'chest', cap0=sph(0, 0, RS), tag='sauce')
    # 飴色のふち（リーダーの決め 2）: たれのふちの少し上の細い帯（たれの面の 0.4mm 上）
    rows = [[sph(tb - np.radians(9), p, RS + 0.0004) for tb, p in zip(thb, ph)], [sph(tb - np.radians(3), p, RS + 0.0004) for tb, p in zip(thb, ph)]]
    for f in grid(rows, 'amber', 'fur', 'chest', tag='sauce_rim'): OPEN[f] = nrm(np.array(f.calc_center_median()) - C)
    # つや（白い点のデカール）: 上の前の左（絵の光）
    gd = nrm(DIRS * 0.55 - np.array([0, 1.0, 0]) * 0.6 + np.array([-1.0, 0, 0]) * 0.35)
    gc = C + gd * (RS + 0.0009)
    quad_decal(gc, gd, DIRS, 0.016, 0.011, 3, 'gloss', 'chest')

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

