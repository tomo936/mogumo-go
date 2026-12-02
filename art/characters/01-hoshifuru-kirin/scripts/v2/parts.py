# キリン v2（2026-12-02）: 新しい手順の D・E「手で作る部品・平らな色」。parts.md の 3・7〜13・15・21〜40 を Blender の形で作る（このファイルは scripts/v2/make_parts.py が作る）。
# 道具はうさぎの v1_parts.py を写した。色は parts.md の hex（パレット 1 マス = 1 色、投影しない）。ひづめ・しっぽはグラデーションの帯（UV で色の位置）。
# きらきら・われ目・ファスナー・縫い目・ワッペンの顔・コンパスの針はデカール（work/decal-atlas.png）。
# 重み: リュック一式 = pack 100%、ベルト・首の輪と星 = chest 100%、冠・角・星 = head 100%、しっぽ = tail1・tail2、体の上の殻（耳のピンク・ひづめ・きらきら）= いちばん近い体の面の重み。
# 入力 = work/stage4-face.blend。出力 = work/stage4.blend（この後 v2/stage5k.py）。使い方: blender -b -P scripts/v2/parts.py -- config.json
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
# ======== キリン v2: 体の形を、その場だけ直す（全体はならさない。毛のもこもこのふくらみは動かさない）。v2/make_parts.py が parts.py の体の点を読む前に入れる
# ① 毛のうね・ささくれ（生成の形の、となりの面と 55° 以上折れた辺）: その点とまわり 1 つだけを、まわりを止めてならす（6 回）。耳・顔の材質の点は動かさない
# ② 顔の範囲（頭の前）の鋭いすじ（おでこのぎざぎざのうね）: となりの平均より奥行き（y）が 0.7mm 以上ずれた点＋まわり 1 つの y だけをならす（顔の絵は前からの写しなので y を動かしてもずれない）
# ③ 顔の範囲の裏返った三角（折れ）: 無くなるまで少しずつならす（1 点 9mm まで）
# ④ 顔の材質の中の体の材質の三角（目のふちの白い点）→ 顔の材質に入れる
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update()
NVB = len(bm.verts)
EA = np.array([[e.verts[0].index, e.verts[1].index] for e in bm.edges])
DEG = np.maximum(np.bincount(EA.ravel(), minlength=NVB), 1).astype(float)
def getP(): return np.array([v.co for v in bm.verts], float)
def setP(P, m):
    for i in np.nonzero(m)[0]: bm.verts[int(i)].co = Vector(P[i].tolist())
def nbavg(P):
    acc = np.zeros_like(P); np.add.at(acc, EA[:, 0], P[EA[:, 1]]); np.add.at(acc, EA[:, 1], P[EA[:, 0]]); return acc / DEG[:, None]
def grow(m, k=1):
    for _ in range(k):
        g = m.copy(); g[EA[:, 1][m[EA[:, 0]]]] = True; g[EA[:, 0][m[EA[:, 1]]]] = True; m = g
    return m
FIXLOG = {}
HW = np.array([v[dfL].get(HEADG, 0.0) for v in bm.verts])
EARW = np.array([v[dfL].get(GI['earL'], 0.0) + v[dfL].get(GI['earR'], 0.0) for v in bm.verts])
FACEMI = me.materials.find('face')
FACEV = np.zeros(NVB, bool)
for f in bm.faces:
    if f.material_index == FACEMI:
        for v in f.verts: FACEV[v.index] = True
# ①
bm.normal_update()
SHARP = np.zeros(NVB, bool)
for e in bm.edges:
    if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0) > np.radians(CFG['fix']['crease_deg']):
        SHARP[e.verts[0].index] = SHARP[e.verts[1].index] = True
FREE = ~FACEV & (EARW < 0.01) & (np.array([v.co.z for v in bm.verts]) > 0.012)   # 足の裏のふち（平ら）は動かさない
SM = grow(SHARP & FREE, 1) & FREE
P = getP()
for _ in range(8):
    A = nbavg(P); P[SM] = P[SM] * 0.5 + A[SM] * 0.5
setP(P, SM)
FIXLOG['creases'] = dict(sharp_verts=int((SHARP & FREE).sum()), smoothed=int(SM.sum()))
# ①b 毛のとげ（小さな円すいの先）: となりの平均から法線の外へ 1.8mm 以上とび出た点（＋まわり 1 つ）をならす（8 回）
bm.normal_update(); P = getP(); NRM = np.array([v.normal for v in bm.verts])
SPK_ = np.abs(((P - nbavg(P)) * NRM).sum(1)) > CFG['fix']['spike']   # とげ（外）とくぼみ（内）
SM2 = grow(SPK_ & FREE, 1) & FREE
for _ in range(8):
    A = nbavg(P); P[SM2] = P[SM2] * 0.5 + A[SM2] * 0.5
setP(P, SM2)
FIXLOG['spikes'] = dict(tips=int((SPK_ & (EARW < 0.01)).sum()), smoothed=int(SM2.sum()))
# ①c ひづめのふち（殻のさかい）のまわりの毛のぎざぎざ: 足は高さ 0.025〜0.09、手はうでの先から 0.03〜0.1 の帯だけを強めにならす（殻のふちから毛が突き抜けない）
P = getP(); BAND = (P[:, 2] > 0.025) & (P[:, 2] < 0.09) & (np.abs(P[:, 0]) < 0.2)
S3L_ = json.load(open(wpath('stage3-log.json')))['landmarks']
for s_ in 'LR':
    sh_ = np.array(S3L_['shoulder' + s_]); tp_ = np.array(S3L_['handtip' + s_]); ab_ = tp_ - sh_
    u_ = np.clip(((P - sh_) @ ab_) / (ab_ @ ab_), 0, 1); dax_ = np.linalg.norm(P - (sh_ + u_[:, None] * ab_), axis=1)
    tt_ = (1 - u_) * np.linalg.norm(ab_)
    BAND |= (dax_ < 0.07) & (tt_ > 0.03) & (tt_ < 0.1)
BAND &= FREE
for _ in range(10):
    A = nbavg(P); P[BAND] = P[BAND] * 0.5 + A[BAND] * 0.5
setP(P, BAND); FIXLOG['hoof_band'] = int(BAND.sum())
# ①e 2026-12-02 修正（独立の検査: ひづめのふちが少し角ばる）: ひづめの殻は体の面の上にのるので、体の面のひづめの所（足の先 z < 0.06・うでの先から 7cm）を
#    やせないならし（Taubin、λ 0.5・μ −0.53、6 回）で丸める。足の裏とそのふち（z < 4mm）は動かさない
P = getP(); P0 = P.copy()
HOOFZ = (P[:, 2] < 0.06) & (np.abs(P[:, 0]) < 0.2) & (P[:, 1] > -0.2)
for s_ in 'LR':
    sh_ = np.array(S3L_['shoulder' + s_]); tp_ = np.array(S3L_['handtip' + s_]); ab_ = tp_ - sh_
    u_ = np.clip(((P - sh_) @ ab_) / (ab_ @ ab_), 0, 1); dax_ = np.linalg.norm(P - (sh_ + u_[:, None] * ab_), axis=1)
    HOOFZ |= (dax_ < 0.07) & ((1 - u_) * np.linalg.norm(ab_) < 0.07)
HOOFZ &= ~FACEV & (EARW < 0.01) & (P0[:, 2] > 0.004)   # 足の裏とそのふち（z < 4mm）は動かさない
SOLE = P0[:, 2] < 0.001
for _ in range(6):
    for w_ in (0.5, -0.53):
        A = nbavg(P); P[HOOFZ] += w_ * (A[HOOFZ] - P[HOOFZ])
P[SOLE, 2] = P0[SOLE, 2]; P[:, 2] = np.maximum(P[:, 2], 0.0)
setP(P, HOOFZ); FIXLOG['hoof_round'] = dict(verts=int(HOOFZ.sum()), max_move_mm=round(float(np.linalg.norm(P - P0, axis=1)[HOOFZ].max()) * 1000, 2))
# ①d 2026-12-02 修正（独立の検査: 頭の後ろ（耳・角のうしろ）とおなかの下の、点のような暗いくぼみ）: うさぎの body_fix.py ① と同じ考え。
#    暗い点の正体 = 生成の形の小さなくぼみ（細かい三角の集まり）と、tint.py がそこに焼いた形の陰（AO）。
#    くぼみ = 15 回ならした面より 2.5mm 以上深い点（6 回ならした面からは半分の深さ）か、まわりより暗い点（体の絵の明るさが 15 回ならした明るさより暗い）の島。
#    その島（＋まわり 1 つ）の形を、まわりを止めた膜でふさぎ、体の絵もその三角だけ、まわりの点の色を膜でのばした色で描き直す（毛のもこもこ・ほかの所の色は動かさない）。
#    顔・耳・手足・わきの下は入れない
def _lap(P, n, w=0.5):
    for _ in range(n): P = P * (1 - w) + nbavg(P) * w
    return P
def _comps(m):
    adj = [[] for _ in range(NVB)]
    for a, b in EA:
        if m[a] and m[b]: adj[a].append(b); adj[b].append(a)
    seen = np.zeros(NVB, bool); out = []
    for s0 in np.nonzero(m)[0]:
        if seen[s0]: continue
        st = [s0]; seen[s0] = True; c = []
        while st:
            i = st.pop(); c.append(i)
            for j in adj[i]:
                if not seen[j]: seen[j] = True; st.append(j)
        out.append(c)
    return out
BIMG = None
for n_ in me.materials[0].node_tree.nodes:
    if n_.type == 'TEX_IMAGE': BIMG = n_.image
BTW, BTH = BIMG.size; BPX = np.empty(BTW * BTH * 4, np.float32); BIMG.pixels.foreach_get(BPX); BPX = BPX.reshape(BTH, BTW, 4)
VCOL = np.zeros((NVB, 3)); VCN = np.zeros(NVB)
for f in bm.faces:
    if f.material_index != 0: continue
    for l in f.loops:
        u, v = l[uvL].uv; px = min(max(int(u * BTW), 0), BTW - 1); py = min(max(int(v * BTH), 0), BTH - 1)
        VCOL[l.vert.index] += BPX[py, px, :3]; VCN[l.vert.index] += 1
BODYC = VCN > 0; VCOL[BODYC] /= VCN[BODYC][:, None]
LIMBG = [GI[n] for n in ('thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR', 'upperarmL', 'forearmL', 'handL', 'fingersL', 'upperarmR', 'forearmR', 'handR', 'fingersR', 'tail1', 'tail2')]
LIMBW = np.array([sum(v[dfL].get(g, 0.0) for g in LIMBG) for v in bm.verts])
bm.normal_update(); P = getP(); NRM = np.array([v.normal for v in bm.verts]); x_, y_, z_ = P.T
RD = np.minimum(((P - _lap(P, 15)) * NRM).sum(1), ((P - _lap(P, 6)) * NRM).sum(1) * 2.0)
LUM = VCOL @ np.array([0.3, 0.59, 0.11]); LD = LUM - _lap(LUM[:, None], 15)[:, 0]
HEADB = (HW > 0.99) & (y_ > -0.04) & (z_ > 0.6) & (EARW < 0.01) & ~FACEV & BODYC
BELLY = (HW < 0.01) & (LIMBW < 0.05) & (z_ > 0.1) & (z_ < 0.5) & ~((np.abs(x_) > 0.15) & (z_ > 0.24)) & BODYC   # わきの下（腕と胴のさかい）は入れない
ZD = HEADB | BELLY
FIXLOG['dent_pct'] = dict(rd_head=np.round(np.percentile(RD[HEADB], [0.5, 2, 10, 50]) * 1000, 2).tolist(), rd_belly=np.round(np.percentile(RD[BELLY], [0.5, 2, 10, 50]) * 1000, 2).tolist(),
                          ld_head=np.round(np.percentile(LD[HEADB], [0.5, 2, 10, 50]), 3).tolist(), ld_belly=np.round(np.percentile(LD[BELLY], [0.5, 2, 10, 50]), 3).tolist())
DENT = ZD & ((RD < -CFG['fix'].get('dent', 0.0025)) | (LD < -CFG['fix'].get('dent_dark', 0.03)))
cl = [c for c in _comps(DENT) if len(c) >= 2]
DM = np.zeros(NVB, bool)
for c in cl: DM[c] = True
DM = grow(DM, 1) & ZD
FIXLOG['dents'] = dict(islands=len(cl), verts=int(DM.sum()), head=int((DM & HEADB).sum()), belly=int((DM & BELLY).sum()),
                       where=[np.round(P[c].mean(0), 3).tolist() + [len(c), round(float(-RD[c].min()) * 1000, 1), round(float(-LD[c].min()), 3)] for c in sorted(cl, key=lambda c: -len(c))[:16]])
for _ in range(200):
    A = nbavg(P); P[DM] = A[DM]
setP(P, DM)
def repaint_body(CM, C_):
    """体の絵: CM の点をふくむ三角だけを、点の色 C_ で描き直す（tint.py の raster と同じ。三角のふちから 1.5 画素まで）"""
    npx_ = 0
    for f in bm.faces:
        if f.material_index != 0 or not any(CM[v.index] for v in f.verts): continue
        lv = list(f.loops)
        for k in range(1, len(lv) - 1):
            tri = (lv[0], lv[k], lv[k + 1]); T = np.array([[l[uvL].uv[0] * BTW, l[uvL].uv[1] * BTH] for l in tri]); Cv = np.array([C_[l.vert.index] for l in tri])
            x0, y0 = np.floor(T.min(0)).astype(int) - 1; x1, y1 = np.ceil(T.max(0)).astype(int) + 2
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, BTW), min(y1, BTH)
            if x1 <= x0 or y1 <= y0: continue
            X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            (ax_, ay_), (bx_, by_), (cx_, cy_) = T; den = (by_ - cy_) * (ax_ - cx_) + (cx_ - bx_) * (ay_ - cy_)
            if abs(den) < 1e-12: continue
            w0 = ((by_ - cy_) * (X - cx_) + (cx_ - bx_) * (Y - cy_)) / den; w1 = ((cy_ - ay_) * (X - cx_) + (ax_ - cx_) * (Y - cy_)) / den; w2 = 1 - w0 - w1
            ar2 = abs(den); t0 = 1.5 * np.hypot(bx_ - cx_, by_ - cy_) / ar2; t1 = 1.5 * np.hypot(cx_ - ax_, cy_ - ay_) / ar2; t2 = 1.5 * np.hypot(ax_ - bx_, ay_ - by_) / ar2
            ins = (w0 >= -t0) & (w1 >= -t1) & (w2 >= -t2)
            W3 = np.clip(np.stack([w0, w1, w2], -1), 0, 1); W3 /= np.maximum(W3.sum(-1, keepdims=True), 1e-6)
            sub = BPX[y0:y1, x0:x1, :3]; sub[ins] = (W3[ins][:, :, None] * Cv[None]).sum(1); npx_ += int(ins.sum())
    return npx_
def smooth_col(C_, CM, n, full=False):
    """点の色を、体の点どうしのとなりの平均へ（CM の点だけ。full = 膜（まわりの色で置きかえ）、でなければ半分ずつ n 回）"""
    C_ = C_.copy()
    for _ in range(n):
        acc = np.zeros_like(C_); cn = np.zeros(NVB); ok_ = BODYC[EA]
        m0 = ok_[:, 1]; np.add.at(acc, EA[m0, 0], C_[EA[m0, 1]]); np.add.at(cn, EA[m0, 0], 1)
        m1 = ok_[:, 0]; np.add.at(acc, EA[m1, 1], C_[EA[m1, 0]]); np.add.at(cn, EA[m1, 1], 1)
        upd = CM & (cn > 0); A_ = acc[upd] / cn[upd][:, None]
        C_[upd] = A_ if full else (C_[upd] + A_) / 2
    return C_
# 体の絵: 島（＋まわり 2 つ）の点の色を、まわりの点の色の膜で置きかえ、その点をふくむ三角だけを描き直す
CM = grow(DM, 2) & BODYC & ZD
C_ = smooth_col(VCOL, CM, 200, full=True)
npx_ = repaint_body(CM, C_)
BIMG.pixels.foreach_set(BPX.ravel()); BIMG.update(); BIMG.pack()
FIXLOG['dents']['recolor'] = dict(verts=int(CM.sum()), px=npx_)
# ②
P4 = getP()
FZ = (HW > 0.999) & (P4[:, 1] < -0.09) & (np.abs(P4[:, 0]) < 0.2) & (P4[:, 2] > 0.61) & (P4[:, 2] < 0.88) & (EARW < 0.01)
P0 = P4.copy(); nCR = 0
for _ in range(12):
    A = nbavg(P4); CR = FZ & (np.abs(P4[:, 1] - A[:, 1]) > 0.0007); CR = grow(CR, 1) & FZ; nCR = max(nCR, int(CR.sum()))
    P4[CR, 1] = P4[CR, 1] * 0.5 + A[CR, 1] * 0.5
FIXLOG['face_ridges'] = dict(verts=nCR, max_move_mm=round(float(np.abs(P4[:, 1] - P0[:, 1]).max()) * 1000, 2))
setP(P4, FZ); P0 = P4.copy()
# ③
FT = np.array([[v.index for v in f.verts] for f in bm.faces if len(f.verts) == 3 and all(FZ[v.index] for v in f.verts)])
def face_tris_bad(P):
    n_ = np.cross(P[FT[:, 1]] - P[FT[:, 0]], P[FT[:, 2]] - P[FT[:, 0]]); ln = np.linalg.norm(n_, axis=1)
    return FT[(ln < 1e-12) | (n_[:, 1] / np.maximum(ln, 1e-12) > 0.0)]
bad0 = face_tris_bad(P4); it_ = 0; nb_ = len(bad0); MOV = np.zeros(NVB, bool)
while nb_ and it_ < 25:
    BM_ = np.zeros(NVB, bool); BM_[face_tris_bad(P4).ravel()] = True
    BM_ = grow(BM_, 2) & FZ; MOV |= BM_
    A = nbavg(P4); P4[BM_] = P4[BM_] * 0.5 + A[BM_] * 0.5
    D_ = P4 - P0; ln_ = np.linalg.norm(D_, axis=1); P4 = np.where((ln_ > 0.009)[:, None], P0 + D_ * (0.009 / np.maximum(ln_, 1e-9))[:, None], P4)
    it_ += 1; nb_ = len(face_tris_bad(P4))
setP(P4, MOV)
FIXLOG['face_folds'] = dict(bad_before=len(bad0), bad_after=nb_, iters=it_, verts_moved=int(MOV.sum()))
# ④
X0_, X1_, Z0_, Z1_ = CFG['face']['box']; nfill = 0
for _ in range(12):
    add = []
    for f in bm.faces:
        if f.material_index == FACEMI: continue
        c = f.calc_center_median()
        if not (abs(c.x) < 0.2 and 0.61 < c.z < 0.86 and c.y < -0.09): continue
        if any(v[dfL].get(HEADG, 0) < 0.999 for v in f.verts): continue
        nf = sum(1 for e in f.edges for g in e.link_faces if g is not f and g.material_index == FACEMI)
        if nf >= 2: add.append(f)
    for f in add:
        f.material_index = FACEMI
        for l in f.loops: co = l.vert.co; l[uvL].uv = (((co.x - X0_) / (X1_ - X0_)) / 4, (co.z - Z0_) / (Z1_ - Z0_))
    nfill += len(add)
    if not add: break
FIXLOG['face_holes_filled'] = nfill
# ⑤ 2026-12-02 修正（独立の検査: あごの下〜首の輪のあいだの毛が、段のついたぎざぎざの帯）: 頭と首のさかいの折れ（生成の形）とその陰の色。
#    首の輪の上（z 0.585）〜あごの下（z 0.645）の帯だけ: 形をならし（顔の材質の点は奥行き y だけ = 顔の絵はずれない）、体の絵の色をならし、
#    顔の絵の毛の地（生成の体の絵から写した所）のぎざぎざの陰を、まわりの毛の地のぼかしに置きかえる（目・鼻・口・ほっぺの画素は動かさない）
P = getP(); x_, y_, z_ = P.T
NB = (z_ > 0.585) & (z_ < 0.645) & (EARW < 0.01) & (LIMBW < 0.05)
NBW = np.clip(np.minimum((z_ - 0.585) / 0.012, (0.645 - z_) / 0.012), 0, 1)   # 帯のふちはなだらかに
P0 = P.copy()
for _ in range(CFG['fix'].get('neck_iter', 40)):
    A = nbavg(P); D_ = (A - P) * 0.5 * NBW[:, None]
    D_[FACEV, 0] = 0; D_[FACEV, 2] = 0
    P[NB] += D_[NB]
setP(P, NB)
CMN = NB & BODYC
C2_ = smooth_col(C_, CMN, 25)
FIXLOG['neck_band'] = dict(verts=int(NB.sum()), max_move_mm=round(float(np.linalg.norm(P - P0, axis=1).max()) * 1000, 2), recolor_px=repaint_body(CMN, C2_))
BIMG.pixels.foreach_set(BPX.ravel()); BIMG.update(); BIMG.pack()
FIMG = None
for n_ in me.materials[FACEMI].node_tree.nodes:
    if n_.type == 'TEX_IMAGE': FIMG = n_.image
if FIMG is not None:
    X0_, X1_, Z0_, Z1_ = CFG['face']['box']
    TW_, TH_ = FIMG.size; PX = np.empty(TW_ * TH_ * 4, np.float32); FIMG.pixels.foreach_get(PX); PX = PX.reshape(TH_, TW_, 4)
    CW_ = TW_ // 4; rows_ = (np.arange(TH_) + 0.5) / TH_ * (Z1_ - Z0_) + Z0_; cols_ = (np.arange(CW_) + 0.5) / CW_ * (X1_ - X0_) + X0_
    ZONE = ((rows_[:, None] < 0.645)) & (np.abs(cols_[None, :]) < 0.22)
    # 毛の地の色 = 前から見て同じ (x, z) の、体の材質の点（ならした後の色 C2_）のいちばん近い 6 点の距離の重みの色（体の色とつながる）
    FV_ = np.nonzero(BODYC & (z_ > 0.55) & (z_ < 0.70) & (y_ < -0.02) & (EARW < 0.01))[0]
    kdf = KDTree(len(FV_))
    for k_, i in enumerate(FV_): kdf.insert((P[i, 0], 0.0, P[i, 2]), k_)
    kdf.balance()
    rr_, cc_ = np.nonzero(ZONE); BC_ = np.zeros((len(rr_), 3))
    for j, (r__, c__) in enumerate(zip(rr_, cc_)):
        hs = kdf.find_n((cols_[c__], 0.0, rows_[r__]), 6); w_ = np.array([1 / max(d_, 1e-4) for _, _, d_ in hs]); BC_[j] = (w_[:, None] * C2_[FV_[[k_ for _, k_, _ in hs]]]).sum(0) / w_.sum()
    wz = np.clip((0.645 - rows_[rr_]) / 0.02, 0, 1)[:, None]   # 帯の上のふち（z 0.645）へなだらかに
    nch = 0
    for k in range(4):
        Cf = PX[:, k * CW_:(k + 1) * CW_, :3]; fur = np.median(Cf[ZONE], 0)
        mx = Cf.max(2); mn = Cf.min(2); sat = (mx - mn) / np.maximum(mx, 1e-6)
        DRAW = (mx < fur.max() - 0.3) | (sat > 0.35)
        for _ in range(3): DRAW = DRAW | np.roll(DRAW, 1, 0) | np.roll(DRAW, -1, 0) | np.roll(DRAW, 1, 1) | np.roll(DRAW, -1, 1)
        keep = ~DRAW[rr_, cc_]
        Cf[rr_[keep], cc_[keep]] = Cf[rr_[keep], cc_[keep]] * (1 - wz[keep]) + BC_[keep] * wz[keep]
        PX[:, k * CW_:(k + 1) * CW_, :3] = Cf; nch += int(keep.sum())
    FIMG.pixels.foreach_set(PX.ravel()); FIMG.update(); FIMG.pack()
    FIXLOG['neck_band']['face_px'] = nch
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
def _arm(p): return abs(p.x) > 0.205 and 0.24 < p.z < 0.53
TORSO = [fv for fv in NOHEAD if not any(_arm(BV[i]) for i in fv)]
BVH_T = BVHTree.FromPolygons(BV, TORSO)
# ---- 材質: parts（平らな色のパレット）・decal（いちご柄などの絵、透明は切り抜き）
HEX = dict(crown='c89fd8', stalk='dabbd8', star='fcdc8f', earpink='f8afc3', ring='a08dc3', nstar='fdd884', pack='fcb7ca', patch='fde5af', patch_rim='a793ad',
           button='b397c0', strap='fdb4cb', waist='e094bc', buckle='9a70a8', gold='efbf77', gold_rim='d6a46b', dial='acb0d4', ball='c2c7db', gstar='fde19b', cream='f4f0ff')
CN = list(HEX); CS = 32; T = np.ones((256, 256, 4), np.float32)
for i, n in enumerate(CN):
    r_, c_ = divmod(i, 8); T[r_ * CS:(r_ + 1) * CS, c_ * CS:(c_ + 1) * CS, :3] = np.array([int(HEX[n][k:k + 2], 16) for k in (0, 2, 4)], np.float32) / 255
# グラデーションの帯（行 4〜7、32px ずつ）: 0 手のひづめ・1 足のひづめ・2 しっぽのひも・3 しっぽの毛束
def _hx(h): return np.array([int(h[k:k + 2], 16) for k in (0, 2, 4)], np.float32) / 255
GRAD = [['d49acf', 'a382c7'], ['da99c2', 'b391d0'], ['c49cc2', '7465be'], ['eaa9cd', 'df83d1', '7465be']]
for k_, st_ in enumerate(GRAD):
    u_ = (np.arange(256) + 0.5) / 256; seg_ = np.clip(u_ * (len(st_) - 1), 0, len(st_) - 1 - 1e-6); i_ = seg_.astype(int); f_ = (seg_ - i_)[:, None]
    C_ = np.array([_hx(h) for h in st_]); row_ = C_[i_] * (1 - f_) + C_[i_ + 1] * f_
    T[(4 + k_) * CS:(5 + k_) * CS, :, :3] = row_[None]
img = bpy.data.images.new('parts', 256, 256); img.pixels.foreach_set(T.ravel()); img.update()
img.filepath_raw = wpath('parts-tex.png'); img.file_format = 'PNG'; img.save(); img.pack()
mat = bpy.data.materials.new('parts'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes['Principled BSDF']
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; tn.interpolation = 'Closest'; nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 1.0; bs.inputs['Metallic'].default_value = 0.0
me.materials.append(mat); MI = len(me.materials) - 1
def cuv(n): i = CN.index(n); r_, c_ = divmod(i, 8); return ((c_ + 0.5) / 8, (r_ + 0.5) / 8)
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

def arc_angles(e, a, b, n, lo, hi, endpoint, arc):
    t = np.linspace(lo, hi, 4097); P = np.c_[a * sgnpow(np.cos(t), e), b * sgnpow(np.sin(t), e)]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; F = arc * L / L[-1] + (1 - arc) * (t - lo) / (hi - lo)
    u = np.linspace(0, 1, n, endpoint=endpoint); return np.interp(u, F, t)
def rbox_rows(c, h, e=0.3, nu=32, nv=16, taper=0.0, arc=0.0):
    c = np.asarray(c, float); h = np.asarray(h, float)
    th = np.linspace(-np.pi, np.pi, nu, endpoint=False); ph = np.linspace(-np.pi / 2, np.pi / 2, nv + 1)[1:-1]
    if arc > 0:
        th = arc_angles(e, h[0], h[1], nu, -np.pi, np.pi, False, arc); ph = arc_angles(e, max(h[0], h[1]), h[2], nv + 1, -np.pi / 2, np.pi / 2, True, arc)[1:-1]
    rows = []
    for p in ph:
        s_ = 1 - taper * (sgnpow(np.sin(p), e) + 1) / 2
        rows.append([c + h * np.array([s_ * sgnpow(np.cos(p), e) * sgnpow(np.cos(t), e), sgnpow(np.cos(p), e) * sgnpow(np.sin(t), e), sgnpow(np.sin(p), e)]) for t in th])
    return rows, c - [0, 0, h[2]], c + [0, 0, h[2]]
def box(c, h, color, label, bone, e=0.3, nu=32, nv=16, tag=None, taper=0.0, arc=0.0):
    rows, b0, b1 = rbox_rows(c, h, e, nu, nv, taper, arc); return grid(rows, color, label, bone, cap0=b0, cap1=b1, tag=tag)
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
        for l in g.loops: l[uvL].uv = uvc(l.vert.co) if callable(uvc) else uvc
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
# ======== キリンの部品（parts.md 3・7〜13・15・21〜40）。v2/make_parts.py が道具（うさぎの v1_parts.py）とつないで v2/parts.py を書く
# 大きさの単位: 身長 1（足の裏 0 〜 頭の毛のてっぺん 1）。H（頭の高さ、parts.md）= 0.436。前の絵の列 → x = (列 − 801) × 0.000817、行 → z = (1501 − 行) / 1205
H_ = 0.436
def fx(col): return (col - 801) * 0.000817
def fz(row): return (1501 - row) / 1205
def bx(col): return -(col - 797) * 0.000817   # うしろの絵（左右が逆）
def rotm(axis, ang):
    axis = nrm(axis); K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K
def frame_rows(rows, c, R):
    return [[np.asarray(c) + R @ np.asarray(p) for p in row] for row in rows]
def hit(o, d, dist=3.0, bvh=None):
    h = (bvh or BVH).ray_cast(Vector(np.asarray(o, float).tolist()), Vector(nrm(d).tolist()), dist); return h
def ell_rows(h, e=1.0, nu=24, nv=12, taper=0.0):
    rows, b0, b1 = rbox_rows([0, 0, 0], h, e, nu, nv, taper); return rows, b0, b1
def ellipsoid(c, R, h, color, label, bone, e=1.0, nu=24, nv=12, taper=0.0, tag=None, uvz=None):
    """向き R（列 = 局所の x・y・z）の だ円体（taper で上が細い）。uvz = 局所の z（−1〜1）→ UV の関数（グラデーション）"""
    rows, b0, b1 = ell_rows(h, e, nu, nv, taper)
    uvs = None
    if uvz is not None:
        uvs = [[uvz(p[2] / h[2]) for p in row] for row in rows]
    fs = grid(frame_rows(rows, c, R), color, label, bone, cap0=np.asarray(c) + R @ b0, cap1=np.asarray(c) + R @ b1, tag=tag, uvs=uvs)
    if uvz is not None:   # ふたの三角もふくめて、点の局所の z から UV
        for f in fs:
            for l in f.loops: l[uvL].uv = uvz(float(np.clip((np.array(l.vert.co) - c) @ R[:, 2] / h[2], -1, 1)))
    return fs
def star_r(th, R, rin, p=1.6, rot=0.0):
    k = 0.5 + 0.5 * np.cos(5 * (th - np.pi / 2 - rot)); return rin + (R - rin) * k ** p
def star(c, ex, ey, ez, R, rin, T, color, label, bone, tag, e=0.55, nu=90, nv=10, p=1.6):
    """ふくらんだ 5 つ角の星（角は丸い）。ex・ey = 星の面（ey = 上）、ez = 前。T = 厚みの半分"""
    c = np.asarray(c, float); th = np.linspace(0, 2 * np.pi, nu, endpoint=False); ph = np.linspace(-np.pi / 2, np.pi / 2, nv + 1)[1:-1]
    rr = star_r(th, R, rin, p)
    rows = [[c + sgnpow(np.cos(q), e) * rr[k] * (np.cos(t) * ex + np.sin(t) * ey) + sgnpow(np.sin(q), e) * T * ez for k, t in enumerate(th)] for q in ph]
    return grid(rows, color, label, bone, cap0=c - T * ez, cap1=c + T * ez, tag=tag)
def star_front(c, ex, ey, ez, R, rin, T, a, b, e=0.55, p=1.6):
    """星の前の面の上の点（面の中の a・b、前へ）"""
    rho_t = np.hypot(a, b); t = np.arctan2(b, a); r = star_r(t, R, rin, p); rho = min(rho_t / r, 0.999)
    return np.asarray(c) + a * ex + b * ey + T * (1 - rho ** (2 / e)) ** (e / 2) * ez

# ---- パレット（平らな色）とグラデーションの帯（parts.md の hex）
# 0 手のひづめ #d49acf→#a382c7 ・1 足のひづめ #da99c2→#b391d0 ・2 しっぽのひも #c49cc2→#7465be ・3 しっぽの毛束 #eaa9cd→#df83d1→#7465be
def guv(k, t): return (float(np.clip(t, 0.01, 0.99)), (4 + k + 0.5) / 8)

# ======== ① 頭の毛の冠（10、head）: 先の丸い毛の葉 6 枚を頭のてっぺんにたばねる。前の絵 x 700〜890、頭の上に 0.13H。よこの絵では頭の上にそって前後に
def top_z(x, y):
    h = hit([x, y, 2.0], [0, 0, -1.0]); return h[0].z if h[0] is not None else 0.98
# 葉は頭のてっぺんの 1 か所（前の絵 x 0、よこの絵 行 260〜300 の冠）から放射状に、外へ倒して重ねる（ふさの形。歯のように並べない）
CROWN_C = np.array([0.0, 0.0])
LEAVES = [(0, 0.0, 0.0, 0.085, 0.032), (35, 0.014, 0.6, 0.075, 0.03), (-35, 0.014, 0.6, 0.075, 0.03), (90, 0.02, 0.75, 0.068, 0.028), (-90, 0.02, 0.75, 0.068, 0.028),
          (140, 0.018, 0.65, 0.07, 0.028), (-140, 0.018, 0.65, 0.07, 0.028), (180, 0.022, 0.55, 0.072, 0.029), (15, 0.026, 0.45, 0.06, 0.026)]   # (向き°: 0 = 後ろ・90 = 左, 根もとのずれ, 倒す量, 長さ, はば)
for ang, off, tilt, L_, W_ in LEAVES:
    a_ = np.radians(ang); rd = np.array([np.sin(a_), np.cos(a_), 0.0])
    x_, y_ = CROWN_C + rd[:2] * off; z0 = top_z(x_, y_)
    d = nrm(np.array([0, 0, 1.0]) + rd * tilt)
    sd = nrm(np.cross(d, rd)) if tilt > 0 else np.array([1.0, 0, 0]); R = np.c_[sd, np.cross(d, sd), d]
    c = np.array([x_, y_, z0]) + d * (L_ * 0.5 - 0.013)
    ellipsoid(c, R, [W_, W_ * 0.7, L_ / 2 + 0.008], 'crown', 'fur', 'head', e=1.0, nu=14, nv=8, taper=0.62, tag='crown')

# ======== ② 角のくき（11）・角の星（12）・星のきらきら（13）（head、動かさない）
SR = 0.083; SRIN = 0.043; ST = 0.022
for sg in (1, -1):
    sx = sg * 0.12; sy = 0.01; z0 = top_z(sx, sy)
    tilt = np.radians(10) * sg
    ex = np.array([np.cos(tilt), 0, -np.sin(tilt)]); ey = np.array([np.sin(tilt), 0, np.cos(tilt)]); ez = np.array([0, -1.0, 0])
    SC = np.array([sx, sy, 0]) + ey * 0 + np.array([sg * 0.025, 0, z0 + 0.105])
    bot = SC - ey * (SRIN * 0.9)
    stube([np.array([sx, sy, z0 - 0.025]), np.array([sx, sy, z0 + 0.02]), (np.array([sx, sy, z0 + 0.02]) + bot) / 2, bot + ey * 0.01],
          [np.array([0, -1.0, 0])] * 4, 0.021, 0.021, 'stalk', 'fur', 'head', segs=14, tag='horn_stalk', e=1.0)
    star(SC, ex, ey, ez, SR, SRIN, ST, 'star', 'fur', 'head', 'horn_star', nu=60, nv=8)
    # 前の面のきらきら（大きなきらめき＋小さな点。前の絵の左の星 (605,165) あたり）: 面にそわせた 5×5 の格子
    def sp(a, b, SC=SC, ex=ex, ey=ey, ez=ez): return star_front(SC, ex, ey, ez, SR, SRIN, ST, a, b) + ez * 0.0012
    S_ = 0.07; A_ = np.linspace(-0.5, 0.5, 6)
    P_ = [[sp(-0.008 + a * S_, 0.008 + b * S_) for a in A_] for b in A_]; U_ = [[tile_uv(9, a, b) for a in A_] for b in A_]
    grid(P_, 'cream', 'fur', 'head', close_u=False, tag='star_sparkle', uvs=U_, mat_i=MD, open_n=ez)

# ======== ③ 耳の内がわのピンク（3）: 耳の前の面の上の薄い殻（ふちは なめらかな葉の形の線で切る = 曲線のふち。体の面にそうので毛が突き抜けない）。重みは体の耳と同じ
BL_ = json.load(open(wpath('v2-bones-log.json'))); LOG['ear_pink'] = {}
for sg, s in ((1, 'L'), (-1, 'R')):
    root = np.array(BL_['ear' + s]['root']); tip = np.array(BL_['ear' + s]['tip'])
    EP = [i for i in range(len(BV)) if BW[i].get(GI['ear' + s], 0) > 0.3 and BV[i].y < root[1] + 0.01]
    xa, xb = sg * 0.228, sg * (abs(tip[0]) - 0.022)
    TT = np.linspace(0, 1, 9)
    def zstat(x):
        zs = [BV[i].z for i in EP if abs(BV[i].x - x) < 0.008]; return ((min(zs) + max(zs)) / 2, (max(zs) - min(zs)) / 2) if zs else (root[2], 0.02)
    ZS = np.array([zstat(xa + t * (xb - xa)) for t in TT]); ZM, ZH = ZS[:, 0], ZS[:, 1]
    ZM = np.convolve(np.r_[ZM[0], ZM, ZM[-1]], [0.25, 0.5, 0.25], 'valid'); ZH = np.convolve(np.r_[ZH[0], ZH, ZH[-1]], [0.25, 0.5, 0.25], 'valid')
    def s_ear(P, vs, sg=sg, xa=xa, xb=xb, ZM=ZM, ZH=ZH):
        t = (P[:, 0] - xa) / (xb - xa); tc = np.clip(t, 0, 1)
        prof = np.clip(1 - tc ** 2.2, 0, 1) ** 0.55 * np.minimum(1.0, (tc + 0.06) / 0.3) ** 0.5   # 根もとは丸く、先はとがる
        hw = np.interp(tc, TT, ZH) * 0.8 * prof; zc = np.interp(tc, TT, ZM)
        ny = np.array([v.normal.y for v in vs]); ew = np.array([v[dfL].get(GI['ear' + ('L' if sg > 0 else 'R')], 0.0) for v in vs])
        return np.max(np.c_[np.abs(P[:, 2] - zc) - hw, -t * 0.05, (t - 1) * 0.05, ny + 0.25, 0.05 - ew], axis=1)
    # 2026-12-02 修正（独立の検査: ふちが段々・右耳の先に切れこみと白い点）: 前は耳の毛の面を葉の形で切った殻（三角の並びと、面の向き・耳の重みの条件でふちが段々）。
    # → うさぎの耳と同じ、葉の形のなめらかな線をふちにした格子の殻。葉の線は前と同じ（根もと xa → 先 xb、まん中 zc(t)、半はば hw(t)）。
    #    面 = 前からの光線の当たり（耳の面だけ）と、まわり 5mm の耳の点のいちばん前（包み）より 1.2mm 前。ふちは外へ 0.8mm・毛の中へ巻き込むへり
    xa_old = xa; xa = sg * 0.24   # 2026-12-02: 根もと（頭とのさかい、前からの光線が頭に当たる所）は 12mm 外から
    def leaf(r, ph, xa=xa, xb=xb, ZM=ZM, ZH=ZH, x0=xa_old):
        t = 0.5 - 0.5 * r * np.cos(ph); sv = r * np.sin(ph)
        tz = ((xa + t * (xb - xa)) - x0) / (xb - x0)   # 葉の線のまん中・はばは前と同じ x の所から
        prof = np.clip(1 - t ** 2.2, 0, 1) ** 0.55 * min(1.0, (t + 0.06) / 0.3) ** 0.5
        return np.array([xa + t * (xb - xa), np.interp(tz, TT, ZM) + sv * np.interp(tz, TT, ZH) * 0.8 * prof])
    EG = GI['ear' + s]
    EF = [fv for fv in BF if all(BW[i].get(EG, 0) > 0.0 or (sg * BV[i].x > 0.2 and BV[i].z > 0.86) for i in fv)]   # 耳と、耳の根もとの頭の面（光線の穴をなくす）
    BVH_E = BVHTree.FromPolygons(BV, EF)
    EPI = [i for i in range(len(BV)) if BW[i].get(EG, 0) > 0.05 and BV[i].y < root[1] + 0.01]
    kde = KDTree(len(EPI))
    for k, i in enumerate(EPI): kde.insert((BV[i].x, 0.0, BV[i].z), k)
    kde.balance()
    def ysurf(q):
        h = BVH_E.ray_cast(Vector((q[0], -1.0, q[1])), Vector((0, 1.0, 0)), 3.0); return h[0].y if h[0] is not None else np.nan
    def yenv(q):
        y0 = ysurf(q); ys = [BV[EPI[k]].y for _, k, _ in kde.find_range((q[0], 0.0, q[1]), 0.005) if np.isnan(y0) or abs(BV[EPI[k]].y - y0) < 0.008]; return min(ys) if ys else np.nan
    NT_, NR_ = 56, 12; PH = np.linspace(0, 2 * np.pi, NT_, endpoint=False)
    def onsurf(q, off):
        """前からの光線が耳の面に当たった点から、面の外向き（前向きにそろえる）へ off"""
        h = BVH_E.ray_cast(Vector((q[0], -1.0, q[1])), Vector((0, 1.0, 0)), 3.0)
        if h[0] is None: h = BVH_E.find_nearest(Vector((q[0], root[1], q[1])))
        n_ = nrm(np.array(h[1])); n_ = n_ if n_[1] < 0 else -n_
        return np.array(h[0]) + n_ * off, n_
    XZ = np.array([[leaf((i + 1) / NR_, ph) for ph in PH] for i in range(NR_)])
    rows = [[onsurf(q, 0.0014)[0] for q in row] for row in XZ]
    cen = leaf(0.0, 0.0); O = XZ[-1]; T_ = np.roll(O, -1, 0) - np.roll(O, 1, 0)
    N2 = np.c_[T_[:, 1], -T_[:, 0]]; N2 /= np.linalg.norm(N2, axis=1)[:, None]; N2 *= np.sign(((O - cen) * N2).sum(1))[:, None]
    rows.append([onsurf(q, 0.0003)[0] for q in O + N2 * 0.0008])   # ふちのへり: 外へ 0.8mm・面から 0.3mm（毛の中へ巻き込む）
    YS = np.array([[r_[1] for r_ in row] for row in rows])
    yc = onsurf(cen, 0.0014)[0][1]
    fs_ = grid(rows, 'earpink', 'fur', 'skin', cap0=onsurf(cen, 0.0014)[0], tag='ear_pink', open_n=np.array([0, -1.0, 0]))
    # 重み: いちばん近い面の重み（skin_w）は面のさかいで飛ぶので、細かい格子では耳を動かすと となりの三角が裏返る（関門 6 の折り返し）。
    #       → 殻の点の重みを、殻の辺にそって 40 回ならす（なめらかな重み）
    SV_ = list({v for f in fs_ for v in f.verts}); SI_ = {v: k for k, v in enumerate(SV_)}
    GS_ = sorted({g for v in SV_ for g, _ in v[dfL].items()}); WM_ = np.array([[v[dfL].get(g, 0.0) for g in GS_] for v in SV_])
    ED_ = np.array([[SI_[e.verts[0]], SI_[e.verts[1]]] for e in {e for f in fs_ for e in f.edges}])
    DG_ = np.maximum(np.bincount(ED_.ravel(), minlength=len(SV_)), 1)[:, None]
    for _ in range(40):
        acc = np.zeros_like(WM_); np.add.at(acc, ED_[:, 0], WM_[ED_[:, 1]]); np.add.at(acc, ED_[:, 1], WM_[ED_[:, 0]]); WM_ = 0.5 * WM_ + 0.5 * acc / DG_
    WM_ /= np.maximum(WM_.sum(1, keepdims=True), 1e-9)
    for k, v in enumerate(SV_):
        for j, g in enumerate(GS_):
            if WM_[k, j] > 1e-4: v[dfL][g] = float(WM_[k, j])
            elif g in v[dfL]: del v[dfL][g]
    # 殻の下の毛: 殻より前に出た耳の点を、殻の 0.8mm 奥へ（殻のある所だけ・奥へだけ）
    BVH_S = BVHTree.FromPolygons([v.co.copy() for v in SV_], [[SI_[v] for v in f.verts] for f in fs_])
    npb = 0
    for i in EPI:
        v = BODYV[i]; h = BVH_S.ray_cast(Vector((v.co.x, -1.0, v.co.z)), Vector((0, 1.0, 0)), 3.0)
        if h[0] is not None and v.co.y < h[0].y + 0.0008: v.co.y = h[0].y + 0.0008; npb += 1
    LOG['ear_pink'][s] = dict(faces=len(fs_), x=[round(xa, 3), round(xb, 3)], pushed=npb)

# ======== ④ ひづめ（7・8）: ふちがなめらかな曲線の薄い殻、色は頂点ごとの UV でピンク→むらさきのグラデーション。われ目（9）は線のデカール
_clip_uv = clip_shell
HW_ = {}
for sg in (1, -1):
    arm_pts = np.array([BV[i] for i in range(len(BV)) if sg * BV[i].x > 0.232 and 0.2 < BV[i].z < 0.36])   # うでの先（胴のわき |x| ≤ 0.213 は入れない）
    tipp = arm_pts[np.argmin(arm_pts[:, 2])]
    ax = nrm(np.array([sg * np.sin(np.radians(20)), 0, -np.cos(np.radians(20))]))   # うでの向き（外へ約 20°、下へ）
    LH = 0.062   # ひづめの長さ（うでの先から、うでの向きに）。前の絵 行 1095〜1175（0.066）
    HW_[sg] = (tipp, ax, LH)
    S3_ = json.load(open(wpath('stage3-log.json')))['landmarks']; SH_ = np.array(S3_['shoulder' + ('L' if sg > 0 else 'R')])
    def s_hand(P, vs, sg=sg, tipp=tipp, ax=ax, LH=LH, SH_=SH_):
        t = (P - tipp) @ -ax   # 先から上へ
        ab = tipp - SH_; u = np.clip(((P - SH_) @ ab) / (ab @ ab), 0, 1); dax = np.linalg.norm(P - (SH_ + u[:, None] * ab), axis=1)   # うでの軸からの距離
        return np.max(np.c_[t - LH, 0.222 - sg * P[:, 0], P[:, 2] - 0.37, dax - 0.06], axis=1)   # 胴のわき（|x| ≤ 0.213）には付けない
    def uv_hand(p, tipp=tipp, ax=ax, LH=LH): return guv(0, 1 - np.clip(((np.asarray(p) - tipp) @ -ax) / LH, 0, 1))
    clip_shell(s_hand, 0.0012, 'hoof_hand%+d' % sg, NI['fur'], uv_hand)
    def s_foot(P, vs, sg=sg):
        nz = np.array([v.normal.z for v in vs])
        return np.max(np.c_[P[:, 2] - 0.05, -sg * P[:, 0] + 0.02, -nz - 0.9], axis=1)   # 足の裏のふちまで包む（平らな足の裏だけのぞく）
    def uv_foot(p): return guv(1, 1 - np.clip(np.asarray(p)[2] / 0.05, 0, 1))
    fsf_ = clip_shell(s_foot, 0.0012, 'hoof_foot%+d' % sg, NI['fur'], uv_foot)
    for v in {v for f in fsf_ for v in f.verts}:   # 地面より下へ出ない（足が沈まない）
        if v.co.z < 0.0003: v.co.z = 0.0003
    # われ目: 足先の前のまん中（前の絵 (675,1490)・(905,1488)）、手のひづめの前（よこの絵 (815,1160)）
    for xx_ in ((fx(675) if sg < 0 else fx(905)),):
        h = hit([xx_, -1.0, 0.02], [0, 1.0, 0])
        if h[0] is not None: shell_decal(np.array(h[0]), [0, -1.0, 0], [0, 0, 1], 0.02, 4, 'hoof_crack', off=0.0024, N=4, Sv=0.03)

# ======== ⑤ 首の輪（21）と首の星（22）（chest 100%。頭が動いても輪は動かさない）: 首のまわりの面から測った平たい輪
RZ = 0.567; RHH = 0.021; RT = 0.011; NA = 48
TH = np.linspace(0, 2 * np.pi, NA, endpoint=False)
RAD = []
for t in TH:
    d = np.array([np.sin(t), -np.cos(t), 0.0]); rs = []
    for zz in (RZ - RHH, RZ, RZ + RHH):
        h = hit([0, 0.0, zz], d, 1.0, BVH)
        rs.append(np.hypot(h[0].x, h[0].y) if h[0] is not None else 0.16)
    RAD.append(max(rs))
RAD = np.array(RAD)
for _ in range(6): RAD = (np.roll(RAD, 1) + 2 * RAD + np.roll(RAD, -1)) / 4
SEC = [(np.cos(a), np.sin(a)) for a in np.linspace(-np.pi, np.pi, 12, endpoint=False)]
rows = []
for ca, sa in SEC:
    row = []
    for k, t in enumerate(TH):
        d = np.array([np.sin(t), -np.cos(t), 0.0]); r = RAD[k] + 0.002 + RT * (1 + sgnpow(ca, 0.5)) / 2
        row.append(d * r + np.array([0, 0, RZ + RHH * sgnpow(sa, 0.35)]))
    rows.append(row)
rows.append(rows[0])
fs_ring = grid(rows, 'ring', 'strap', 'chest', tag='neck_ring')
bmesh.ops.remove_doubles(bm, verts=list(TAGV['neck_ring']), dist=1e-6)
TAGV['neck_ring'] = [v for v in TAGV['neck_ring'] if v.is_valid]
yf = -(RAD[0] + 0.002 + RT)
star([0, yf - 0.006, RZ - 0.004], np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), np.array([0, -1.0, 0]), 0.027, 0.014, 0.007, 'nstar', 'strap', 'chest', 'neck_star', nu=40, nv=6)
LOG['neck_ring'] = dict(z=RZ, r=[round(float(RAD.min()), 4), round(float(RAD.max()), 4)])

# ======== ⑥ リュック（23〜33、pack 100%）
def back_y(x, z):
    h = BVH_NH.ray_cast(Vector((x, 1.0, z)), Vector((0, -1.0, 0)), 1.0); return h[0].y if h[0] is not None else None
YB = np.array([[back_y(x, z) or 0.19 for x in np.linspace(-0.1, 0.1, 5)] for z in np.linspace(0.27, 0.53, 6)])
LOG['back_y'] = np.round(YB, 3).tolist()
y_in = float(np.median(YB)) - 0.006
PZ, PHZ, PHX, PHY, TAP = 0.41, 0.152, 0.128, 0.075, 0.07
PYC = y_in + PHY
PK = dict(c=np.array([0.0, PYC, PZ]), h=np.array([PHX, PHY, PHZ]), e=0.3, taper=TAP)
LOG['pack'] = dict(c=np.round(PK['c'], 4).tolist(), h=np.round(PK['h'], 4).tolist())
box(PK['c'], PK['h'], 'pack', 'pack', 'pack', PK['e'], 56, 24, tag='pack_body', taper=TAP, arc=0.6)   # 2026-12-02: 点を平らな面へ（arc）・ふやす（多角形のまだらをなくす）
for v in TAGV['pack_body']:   # 前の半分を背中の面にそわせる
    u = (PYC - v.co.y) / PHY
    if u <= 0: continue
    by = back_y(v.co.x, min(max(v.co.z, 0.27), 0.55))
    if by is None or by < y_in - 0.06: continue
    v.co.y += (by - 0.003 - (PYC - PHY)) * min(u, 1.0) ** 1.5
def se(c, h, e, taper, x=None, y=None, z=None):
    q = 2 / e; s_ = 1 - taper * (np.clip((z - c[2]) / h[2], -1, 1) + 1) / 2
    if x is None:
        s = 1 - abs((y - c[1]) / h[1]) ** q - abs((z - c[2]) / h[2]) ** q; return c[0] + h[0] * s_ * max(s, 0) ** (1 / q)
    s = 1 - abs((x - c[0]) / (h[0] * s_)) ** q - abs((z - c[2]) / h[2]) ** q; return c[1] + h[1] * max(s, 0) ** (1 / q)
ZT = PZ + PHZ
# ふた（24）: 上の 45%（後ろの絵 行 810〜975 → z 0.437 から上）
LZ0 = 0.437; LC = np.array([0.0, PYC + 0.008, (LZ0 + ZT + 0.008) / 2]); LH = np.array([0.114, PHY + 0.016, (ZT + 0.008 - LZ0) / 2])
box(LC, LH, 'pack', 'pack', 'pack', 0.3, 48, 12, tag='flap', arc=0.6)
def back_face(x, z):
    yb = se(PK['c'], PK['h'], 0.3, TAP, x=x, z=z)
    if LZ0 + 0.004 < z < ZT and abs(x) < LH[0] - 0.006: yb = max(yb, se(LC, LH, 0.3, 0.0, x=x, z=z))
    return yb
# 縫い目（37）: ふたの下のふちの少し上・前ポケットのふたの下（破線のデカール）
for zz, ww in ((LZ0 + 0.012, 0.17),):
    yy = back_face(0, zz); quad_decal([0, yy + 0.0012, zz], [0, 1, 0], [0, 0, 1], ww, 0.008, 6, 'stitch', 'pack')
# 星のワッペン（25）: ふたのまん中より右（後ろの絵 (852,908)）、直径 0.07。星の板（ふち）＋星＋顔のデカール
WX, WZ = bx(852), fz(908); ys_ = back_face(WX, WZ)
star([WX, ys_ + 0.002, WZ], np.array([-1.0, 0, 0]), np.array([0, 0, 1.0]), np.array([0, 1.0, 0]), 0.037, 0.02, 0.0035, 'patch_rim', 'pack', 'pack', 'patch_rim', nu=40, nv=4)
star([WX, ys_ + 0.0035, WZ], np.array([-1.0, 0, 0]), np.array([0, 0, 1.0]), np.array([0, 1.0, 0]), 0.031, 0.017, 0.0035, 'patch', 'pack', 'pack', 'patch', nu=40, nv=4)
quad_decal([WX, ys_ + 0.0074, WZ - 0.002], [0, 1, 0], [0, 0, 1], 0.026, 0.026, 7, 'patch_face', 'pack')
# 前の大ポケット（26）＋ふた＋ボタン（27）: 後ろの絵 x 695〜905・行 1050〜1170
pyb = back_face(0, 0.32)
PC = np.array([0.0, pyb + 0.014, 0.322]); PH_ = np.array([0.088, 0.019, 0.05])
box(PC, PH_, 'pack', 'pack', 'pack', 0.35, 36, 10, tag='front_pocket', arc=0.6)
PF = np.array([0.0, PC[1] + 0.007, 0.36]); PFH = np.array([0.091, 0.015, 0.018])
box(PF, PFH, 'pack', 'pack', 'pack', 0.4, 36, 8, tag='front_pocket_flap', arc=0.6)
box([bx(797), PF[1] + PFH[1] + 0.0015, 0.356], [0.0085, 0.003, 0.0085], 'button', 'pack', 'pack', 1.0, 12, 6, tag='button')
quad_decal([0, PC[1] + PH_[1] + 0.0012, 0.29], [0, 1, 0], [0, 0, 1], 0.13, 0.008, 6, 'stitch', 'pack')
# 上の持ち手（29）: ふたの上のまん中の半円のアーチ（両はしはふたの中へ 6mm もぐらせる = 端は面の中で丸くとじる）
ZL = LC[2] + LH[2]
hd_ = BVH.ray_cast(Vector((0.0, PYC, ZL)), Vector((0, 0, 1.0)), 0.3); gap_ = (hd_[0].z - ZL) if hd_[0] is not None else 0.06
HH_ = float(np.clip(gap_ - 0.01, 0.018, 0.04)); TL = np.radians(25); LOG['handle'] = dict(gap=round(gap_, 4), height=round(HH_, 4))
A_ = np.linspace(0, np.pi, 17)
HPTS = [np.array([0.045 * np.cos(a), PYC + HH_ * np.sin(a) * np.sin(TL), ZL + HH_ * np.sin(a) * np.cos(TL)]) for a in A_]
HN = [nrm([np.cos(a), np.sin(a) * np.sin(TL), np.sin(a) * np.cos(TL)]) for a in A_]
HPTS = [HPTS[0] + np.array([0, 0, -0.006])] + HPTS + [HPTS[-1] + np.array([0, 0, -0.006])]; HN = [HN[1]] + HN + [HN[-2]]
stube(HPTS, HN, 0.0075, 0.0045, 'pack', 'pack', 'pack', segs=12, tag='handle', e=0.6)
# よこポケット（28）＋ふた＋ボタン、ファスナー（30）、金の小さな星（リーダーの決め 4）
for sg in (1, -1):
    yp = PYC + 0.004
    xo = se(PK['c'], PK['h'], 0.3, TAP, y=yp, z=0.33)
    SC = np.array([sg * (xo + 0.013), yp, 0.33]); SH = np.array([0.015, 0.058, 0.042])
    box(SC, SH, 'pack', 'pack', 'pack', 0.35, 32, 10, tag='side_pocket', arc=0.6)
    SF = np.array([sg * (xo + 0.016), yp, 0.362]); SFH = np.array([0.018, 0.06, 0.013])
    box(SF, SFH, 'pack', 'pack', 'pack', 0.4, 32, 8, tag='side_pocket_flap', arc=0.6)
    box([sg * (SF[0] * sg + SFH[0] + 0.0015), yp, 0.359], [0.003, 0.0085, 0.0085], 'button', 'pack', 'pack', 1.0, 12, 6, tag='button')
    yz = PYC - 0.02; xz = se(PK['c'], PK['h'], 0.3, TAP, y=yz, z=0.46)
    quad_decal([sg * (xz + 0.0012), yz, 0.46], [sg, 0, 0], [0, 0, 1], 0.012, 0.15, 5, 'zipper', 'pack')
    yq = PYC + 0.03; xq = se(PK['c'], PK['h'], 0.3, TAP, y=yq, z=0.485)
    star([sg * (xq + 0.003), yq, 0.485], np.array([0, -sg * 1.0, 0]), np.array([0, 0, 1.0]), np.array([sg * 1.0, 0, 0]), 0.012, 0.006, 0.0025, 'gstar', 'pack', 'pack', 'pack_star', nu=30, nv=4)
# 引き手と鎖（31）・月（32）・コンパス（33）: キャラの右（−x）だけ。後ろの絵: 引き手 (935,945)・月 (912,985)・コンパス (962,1030)
sg = -1
yq = PYC + PHY * 0.55; xq = se(PK['c'], PK['h'], 0.3, TAP, y=yq, z=0.47)
PT = np.array([sg * (xq + 0.004), yq, 0.472])
box(PT, [0.003, 0.006, 0.009], 'gold', 'pack', 'pack', 0.5, 12, 6, tag='zip_pull')
MC = np.array([sg * (xq + 0.008), yq + 0.004, 0.432]); CC = np.array([sg * (xq + 0.009), yq - 0.03, 0.395]); CR_ = 0.024
for tgt in (MC + np.array([0, 0, 0.018]), CC + np.array([0, 0, CR_ + 0.006])):
    pts, _ = catmull([PT + np.array([0, 0, -0.008]), (PT + tgt) / 2 + np.array([sg * 0.004, 0, 0]), tgt], 4)
    stube(pts, [np.array([sg, 0, 0])] * len(pts), 0.0022, 0.0022, 'gold', 'pack', 'pack', segs=6, tag='chain', e=1.0)
arc_ = np.linspace(np.radians(-125), np.radians(125), 15)
mp = [MC + np.array([0, 0.016 * np.cos(a + np.pi), 0.016 * np.sin(a + np.pi)]) for a in arc_]
wa = 0.0065 * np.cos(arc_ * 0.72) ** 1.2 + 0.0014
stube(mp, [np.array([sg, 0, 0])] * len(mp), 0.0035, wa, 'gold', 'pack', 'pack', segs=8, tag='moon', e=0.8)
Rc = np.c_[np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), np.array([sg * 1.0, 0, 0])]
ellipsoid(CC, Rc, [CR_, CR_, 0.0055], 'gold_rim', 'pack', 'pack', e=1.0, nu=28, nv=8, tag='compass')
ellipsoid(CC + np.array([sg * 0.0040, 0, 0]), Rc, [CR_ * 0.8, CR_ * 0.8, 0.0025], 'dial', 'pack', 'pack', e=1.0, nu=28, nv=6, tag='compass_dial')
quad_decal(CC + np.array([sg * 0.0074, 0, 0]), [sg, 0, 0], [0, 0, 1], 0.03, 0.03, 8, 'compass_needle', 'pack')
lp = [CC + np.array([0, 0.004 * np.cos(a), CR_ + 0.002 + 0.004 * np.sin(a)]) for a in np.linspace(0, 2 * np.pi, 13)]
stube(lp, [np.array([1.0, 0, 0])] * len(lp), 0.0016, 0.0016, 'gold', 'pack', 'pack', segs=6, tag='compass_loop', round_ends=(False, False))

# ======== ⑦ 肩ベルト（34）・バックル（35）・わきの下〜腰のベルト（36）（chest 100%）。うさぎの v1_parts.py の帯を写して、キリンの道・幅・色にした
# ======== 肩ベルト（28）・バックル（29）・腰ベルト＋バックル（30）（chest 100%）: 体の軸から向き θ（0 = 前・90 = 左）と高さ z の所の胴の面へ寄せた道。
# はしはリュックの中（見えない所）で半円でとじる
AXO = np.array([0.0, 0.005])
FACEVS = {v.index for f in bm.faces if f.material_index == FACEMI for v in f.verts}   # 顔の材質の点（帯の下げで動かさない）
CTRL = [(165, 0.53), (140, 0.548), (115, 0.552), (90, 0.548), (66, 0.535), (48, 0.505), (40, 0.47), (37, 0.437), (38, 0.4), (42, 0.37),
        (52, 0.345), (68, 0.328), (90, 0.318), (110, 0.31), (130, 0.298), (150, 0.285), (164, 0.278)]
SPLIT = 10   # CTRL のこの点から先は腰ベルトの色
def inside_pack(p):
    if not (PZ - PHZ + 0.004 < p[2] < PZ + PHZ - 0.004): return False
    y_ = min(max(p[1], PYC - PHY + 0.002), PYC + PHY - 0.002)
    return abs(p[0]) < se(PK['c'], PK['h'], 0.3, TAP, y=y_, z=p[2]) - 0.004 and p[1] > PYC - PHY + 0.004
TKB = 0.008; SINK = 0.001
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
    W2s = np.full(len(CEN), 0.046 / 2)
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
    ib0 = int(np.argmin(np.abs(C_[:, 2] - 0.437) + 10 * (I_ > SPLIT) + 10 * (~HIT)))   # 肩ベルトのバックルの点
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
    # 2026-12-02 修正（独立の検査: 手の近くで肩ベルトのはしがくさびの形・肩ベルトに薄いピンクのまだら（さかいが破れた形））: 前は肩ベルトのはしと
    # 腰ベルトのはじめが同じ点・同じ高さで重なり、2 つの半円のはしが交わってちらついた（まだら）。肩ベルトのはしは腕の根もとの折れに入ってくさびに見えた。
    # → 肩ベルトは腕の手前 3 点で終え、はしの 5 点を外へ 3mm 持ち上げて、腰ベルトの上にのる半円のはしにする（腰ベルトは 1 点手前から、肩ベルトの下ではじまる）
    if w0 == ks and e1 == ks:
        e1 = ks - 3; w0 = e1 - 1
    m1 = out_.copy(); m1[e1 + 1:] = False; m2 = out_.copy(); m2[:w0] = False
    LIFT = np.zeros(len(CEN)); kk_ = np.arange(len(CEN)); LIFT[kk_ <= e1] = 0.003 * np.clip((kk_[kk_ <= e1] - (e1 - 5)) / 4.0, 0, 1)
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
    band(CEN[m1] + NN[m1] * LIFT[m1][:, None], NRM_[m1], W2s[m1], 'strap', 'strap')
    # 腰ベルト: 腕の下（覆われた所）に入る前で半円のはしでとじ（腕の根もとの面に当てる）、腕の後ろから出た所で また半円のはしではじめる
    #（前は腕の下へそのまま通して、腕の面との交わりがくさびの形に見えた。腕は動かさないので、腕の下のすき間は見えない）
    cv_ = [i for i in np.nonzero(COV)[0] if i > w0]
    if cv_:
        c0_ = cv_[0]; run = c0_
        while True:
            while run + 1 < len(CEN) and COV[run + 1]: run += 1
            nxt = [i for i in range(run + 1, min(run + 5, len(CEN))) if COV[i]]
            if not nxt: break
            run = nxt[0]
        m2a = m2.copy(); m2a[c0_:] = False; m2b = m2.copy(); m2b[:run + 2] = False
        LOG['strap_cover'][-1].update(waist_front_end=int(c0_ - 1), waist_back_start=int(run + 2))
        for mm_ in (m2a, m2b):
            if mm_.sum() >= 2: band(CEN[mm_], NRM_[mm_], W2s[mm_] * 0.92, 'waist', 'waist_belt')
    else:
        band(CEN[m2], NRM_[m2], W2s[m2] * 0.92, 'waist', 'waist_belt')
    # 肩ベルトのバックル（29）: 胸の前（z 0.365 の点）の紫の四角い枠（盛り上がりの板＋横棒）
    ib = int(np.argmin(np.abs(C_[:, 2] - 0.437) + 10 * (I_ > SPLIT) + 10 * (~HIT)))
    tg, nn = TG[ib], NN[ib]; wv = np.cross(tg, nn); c0 = CEN[ib] + nn * (TKB / 2 + 0.0015)
    Rm = np.c_[wv, nn, tg]
    P_ = rbox_rows([0, 0, 0], [0.027, 0.003, 0.024], 0.25, 20, 6)
    grid([[c0 + Rm @ p for p in row] for row in P_[0]], 'buckle', 'strap', 'chest', cap0=c0 + Rm @ P_[1], cap1=c0 + Rm @ P_[2], tag='buckle')
    stube([c0 + nn * 0.0034 - wv * 0.021, c0 + nn * 0.0034 + wv * 0.021], [nn, nn], 0.0026, 0.0018, 'buckle', 'strap', 'chest', segs=8, tag='buckle_bar')
    LOG.setdefault('strap', []).append(dict(side=sg, hit=int(HIT.sum()), n=len(C_), tucked=ntuck))


# ======== ⑧ しっぽ（38〜40）: ひも（tail1 → tail2 へなめらかに）・毛束（tail2 100%）・つけねの丸（tail1 100%）。色はグラデーションの帯
TB = CFG['kirin_bones']['tail']
hb_ = hit([0.0, 1.0, TB['root'][2]], [0, -1.0, 0])
TR0 = np.array([0.0, (hb_[0].y if hb_[0] is not None else TB['root'][1]) - 0.004, TB['root'][2]])
T1 = np.array(TB['mid']); T2 = np.array(TB['tip'])
STK = [TR0, TR0 + np.array([0.002, 0.03, -0.004]), T1 + np.array([0, -0.02, -0.006]), T1]
pts, _ = catmull(STK, 5)
ns = [nrm(np.cross(nrm(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]), [1.0, 0, 0])) for i in range(len(pts))]
fs_ = stube(pts, ns, 0.0085, 0.0085, 'cream', 'fur', 'tail1', segs=12, tag='tail_stalk', e=1.0)
L_ = np.cumsum(np.r_[0, np.linalg.norm(np.diff(pts, axis=0), axis=1)]); LL = L_[-1]
def stalk_t(p):
    d = np.linalg.norm(pts - np.asarray(p), axis=1); return float(L_[np.argmin(d)] / LL)
for f in fs_:
    for l in f.loops: l[uvL].uv = guv(2, stalk_t(l.vert.co))
for v in TAGV['tail_stalk']:   # 根元は tail1、先へ向かって tail2 へ（なめらかに長く混ぜる = 曲げても折れない）
    t = stalk_t(v.co); w2 = float(sstep((t - 0.15) / 0.85))
    v[dfL][GI['tail1']] = 1 - w2
    if w2 > 1e-4: v[dfL][GI['tail2']] = w2
# 毛束: 先の丸い毛の葉 6 枚（tail2 100%）。毛束の向き = T1 → T2（上・後ろ・少し外）。根もと ピンク → 先 青むらさき
AXT = nrm(T2 - T1); LT = float(np.linalg.norm(T2 - T1))
PERP = nrm(np.cross(AXT, [1.0, 0, 0])); SIDE = np.cross(AXT, PERP)
TUFT = [(0.0, 0.0, 1.0, 0.024), (0.0, -0.15, 0.92, 0.021), (0.0, 0.3, 0.9, 0.022), (0.0, 0.6, 0.72, 0.02), (0.5, 0.1, 0.85, 0.021), (-0.5, 0.1, 0.85, 0.021),
        (0.45, 0.45, 0.7, 0.019), (-0.45, 0.45, 0.7, 0.019), (0.8, -0.05, 0.6, 0.017), (-0.8, -0.05, 0.6, 0.017)]   # (横, 後ろ下, 長さ, はば)。細い葉を扇に重ねる（前上 = リュックの方へは少しだけ）
for a_, b_, lf, wd in TUFT:
    d = nrm(AXT + SIDE * a_ * 0.85 + PERP * b_ * 0.75); L2 = LT * lf
    R = np.c_[nrm(np.cross(PERP, d)), nrm(np.cross(d, np.cross(PERP, d))), d]
    c = T1 + d * (L2 / 2 - 0.004)
    ellipsoid(c, R, [wd, wd * 0.8, L2 / 2 + 0.004], 'cream', 'fur', 'tail2', e=1.0, nu=16, nv=9, taper=0.72, tag='tail_tuft',
              uvz=lambda u, lf=lf: guv(3, (u + 1) / 2 * lf))
# 毛束の上の金の小さな星（15）: 毛束の面（外から光線）に、面の向きにそって置く
TFV = list(TAGV['tail_tuft']); TFI = {v: i for i, v in enumerate(TFV)}
TFF = [[TFI[v] for v in f.verts] for f in {f for v in TFV for f in v.link_faces}]
BVH_TF = BVHTree.FromPolygons([v.co.copy() for v in TFV], TFF)
for a_, b_, t_ in ((0.55, 0.1, 0.6), (-0.3, 0.5, 0.7)):
    d = nrm(AXT + SIDE * a_ * 0.85 + PERP * b_ * 0.75); p0 = T1 + d * LT * t_
    for dirn in (PERP, -PERP):
        h = BVH_TF.ray_cast(Vector((p0 + dirn * 0.08).tolist()), Vector((-dirn).tolist()), 0.16)
        if h[0] is None: continue
        n_ = nrm(np.array(h[1])); n_ = n_ if n_ @ dirn > 0 else -n_
        ex_ = nrm(np.cross(n_, AXT)); ey_ = np.cross(n_, ex_)
        star(np.array(h[0]) + n_ * 0.0012, ex_, ey_, n_, 0.007, 0.0035, 0.0018, 'gstar', 'fur', 'tail2', 'tail_star', nu=25, nv=3)
        break
# つけねの丸（40）: 2026-12-02 やめた（独立の検査: しっぽのつけねの灰色っぽい白いこぶ。リーダーの指示で取る）。ひもの根もとは体の面の 4mm 中で丸くとじる
LOG['tail'] = dict(root=np.round(TR0, 4).tolist(), mid=T1.tolist(), tip=T2.tolist())

# ======== ⑨ 毛の上のきらきら（15）: 白い点・白いきらめき・青のしずく（デカール、30 こ以内）。前の絵の目立つ所だけ。体の面にそった薄い殻（体の重み）
SPK = [('f', 648, 372, 1, 0.032), ('f', 684, 984, 3, 0.016), ('f', 720, 1060, 0, 0.008), ('f', 835, 1010, 0, 0.007), ('f', 905, 985, 0, 0.009),
       ('f', 650, 1050, 0, 0.007), ('f', 760, 1120, 0, 0.006), ('f', 880, 1180, 0, 0.008), ('f', 700, 1240, 0, 0.007), ('f', 950, 1080, 0, 0.006),
       ('f', 560, 1000, 0, 0.007), ('f', 1060, 990, 0, 0.007), ('f', 1000, 360, 0, 0.008), ('f', 1060, 470, 0, 0.006), ('f', 600, 430, 0, 0.007),
       ('f', 860, 1290, 0, 0.006), ('f', 960, 380, 1, 0.016), ('b', 860, 475, 1, 0.02), ('b', 600, 470, 0, 0.008), ('b', 700, 540, 0, 0.007),
       ('b', 960, 560, 0, 0.007), ('b', 640, 1250, 0, 0.007), ('b', 930, 1270, 0, 0.007), ('s', 905, 360, 1, 0.024)]
for v_, c_, r_, k_, sz in SPK:
    z = fz(r_)
    if v_ == 'f': o, d = [fx(c_), -1.0, z], [0, 1.0, 0]
    elif v_ == 'b': o, d = [bx(c_), 1.0, z], [0, -1.0, 0]
    else: o, d = [-1.0, 0.2278 - (c_ - 579) * 0.0009, z], [1.0, 0, 0]
    h = hit(o, d)
    if h[0] is None: continue
    n_ = nrm(np.array(h[1])); n_ = n_ if n_ @ np.array(d) < 0 else -n_
    shell_decal(np.array(h[0]), n_, [0, 0, 1], sz, k_, 'sparkle', off=0.0015, N=3)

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
dump(LOG, wpath('v2-parts-log.json')); print('V2PARTS', json.dumps(LOG))

