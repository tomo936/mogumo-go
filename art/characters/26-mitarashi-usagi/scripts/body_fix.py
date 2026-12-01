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
