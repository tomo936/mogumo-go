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
