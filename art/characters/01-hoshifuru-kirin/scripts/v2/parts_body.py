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
