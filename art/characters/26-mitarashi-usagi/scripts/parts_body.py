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
