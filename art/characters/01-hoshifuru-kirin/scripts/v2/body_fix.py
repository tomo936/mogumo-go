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
