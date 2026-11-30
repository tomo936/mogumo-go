# 段 2: 塗り直し（「動物の二本足」型の共通の台本。キャラ固有の数字は config.json の segments・repaint・gate2）。
# 生成の形を向き・大きさをそろえ（norm.py）、点ごとに区分けし（生成の色＋場所の決まり config.segments.rules）、ならし、
# 区分けごとに元の絵の色（repaint.colors）で塗り直して、形から計算した陰（AO）を薄く乗せる。生成の色は区分けを決めるのに使うだけ。
# 目・鼻・口・まゆの点・ほほの赤みのような小さい物は、点では粗いので、絵の画素ごとに（生成の絵の色＋3D の場所で）印を作って塗る（segments.details）。
# 形は動かさない・面は減らさない（方針書 段 2）。
# 使い方: blender -b -P stage2.py -- <config.json>
#   出力: work/stage2.blend（点の区分け lab つき。段 3 が読む）・work/stage2.glb（確かめ用）・work/body-s2.png・gate/gate2.json
#   PREVIEW=1 で work/stage2-seg.glb（区分けの色だけで塗った形）も出す
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a2 import *
from norm import load_normalized
from mathutils.bvhtree import BVHTree
from mathutils import Vector

SG = CFG['segments']; RC = CFG['repaint']; G2 = CFG.get('gate2', {})
LOG = {}
ob, me, V, NV, TRI, vcol, info = load_normalized()
LOG['norm'] = info
nv = len(V); K = len(NAMES)
nbr, E = vneighbors(me)
h_, s_, v_ = hsv(vcol)
x, y, z = V.T; ax = np.abs(x)


def cond(c, H, S, Vv, X, Y, Z, lab=None):
    """決まり 1 つの条件（h・s・v は in_class と同じ。x は |x| の範囲、y・z は範囲。from は今の区分けの名前の一覧）"""
    m = in_class(H, S, Vv, c)
    if 'x' in c: m &= (np.abs(X) >= c['x'][0]) & (np.abs(X) <= c['x'][1])
    if 'sx' in c: m &= (X >= c['sx'][0]) & (X <= c['sx'][1])   # 符号つきの x（左右の片方だけ。くまのクッキーは右手 = x<0）
    if 'ell' in c: m &= ((X - c['ell'][0]) / c['ell'][2]) ** 2 + ((Z - c['ell'][1]) / c['ell'][3]) ** 2 <= 1   # 前から見ただ円 [x, z, 半径 x, 半径 z]（符号つきの x）
    if 'y' in c: m &= (Y >= c['y'][0]) & (Y <= c['y'][1])
    if 'z' in c: m &= (Z >= c['z'][0]) & (Z <= c['z'][1])
    if 'from' in c and lab is not None: m &= np.isin(lab, [NI[n] for n in c['from']])
    return m


# ---------------------------------------------------------------- 点の区分け
lab = np.full(nv, NI[SG['default']]); fixed = np.zeros(nv, bool)
LOG['rules'] = []
for r in SG['rules']:
    m = cond(r, h_, s_, v_, x, y, z, lab); lab[m] = NI[r['to']]
    if r.get('fixed'): fixed |= m
    LOG['rules'].append([r['to'], int(m.sum())])
LOG['labels_raw'] = {n: int((lab == i).sum()) for i, n in enumerate(NAMES)}
keep_small = [NI[n] for n in SG.get('keep_small', [])]
for _ in range(SG['vote_iter']):
    new = lab.copy()
    for i in np.nonzero(~fixed)[0]:
        c = np.bincount(lab[nbr[i] + [i]], minlength=K)
        if c[lab[i]] * 2 < c.sum(): new[i] = c.argmax()
    lab = new


def small_islands(lab, limit):
    comp = -np.ones(nv, int); small = []
    for sidx in range(nv):
        if comp[sidx] >= 0: continue
        st = [sidx]; comp[sidx] = sidx; mem = []
        while st:
            a_ = st.pop(); mem.append(a_)
            for b_ in nbr[a_]:
                if comp[b_] < 0 and lab[b_] == lab[sidx]: comp[b_] = sidx; st.append(b_)
        if len(mem) < limit and lab[sidx] not in keep_small: small.append(mem)
    return small


for it in range(6):
    small = small_islands(lab, SG['min_island'])
    if not small: break
    for mem in small:
        ms = set(mem); c = np.zeros(K, int)
        for a_ in mem:
            for b_ in nbr[a_]:
                if b_ not in ms: c[lab[b_]] += 1
        if c.sum(): lab[mem] = c.argmax()
LOG['labels'] = {n: int((lab == i).sum()) for i, n in enumerate(NAMES)}
LOG['small_islands_left'] = len(small_islands(lab, SG['min_island']))
me.attributes.new('lab', 'INT', 'POINT').data.foreach_set('value', lab)
seg = np.array([np.bincount(lab[t], minlength=K).argmax() for t in TRI])
me.attributes.new('seg', 'INT', 'FACE').data.foreach_set('value', seg)

# ---------------------------------------------------------------- 塗るときの区分け: 画素で描く小さい物（detail_classes）の点は、まわりの区分けにする
plab = lab.copy(); dcl = [NI[n] for n in SG.get('detail_classes', [])]
for _ in range(50):
    todo = np.nonzero(np.isin(plab, dcl))[0]
    if not len(todo): break
    for i in todo:
        c = np.bincount([plab[b] for b in nbr[i] if plab[b] not in dcl], minlength=K)
        if c.sum(): plab[i] = c.argmax()
Pv = np.eye(K, dtype=np.float32)[plab]
for _ in range(RC['smooth_iter']):
    Pn = np.zeros_like(Pv)
    for i in range(nv): Pn[i] = Pv[nbr[i]].mean(0) if nbr[i] else Pv[i]
    Pv = 0.5 * Pv + 0.5 * Pn

# ---------------------------------------------------------------- 毛のでこぼこを全体で軽くならす（repaint.surface_smooth があるときだけ。無いキャラは形を動かさない）
# Taubin（lam で縮め mu で戻す = 縮まないならし）を iters 回。点ごとの強さ w: 区分けごと（weights、既定 1）と場所の決まり（zones: cond と同じ条件＋"w"）の小さい方。
# 強さの境は となりの平均で blur 回なじませる。足の裏は高さ 0 に戻す。前と横の輪郭（高さごとの左右・前後のはし）の変わりを数える
SM = RC.get('surface_smooth')
if SM:
    V0s = V.copy(); wv = np.ones(nv)
    for n_, k_ in SM.get('weights', {}).items(): wv[lab == NI[n_]] = np.minimum(wv[lab == NI[n_]], k_)
    for zc in SM.get('zones', []): mz = cond(zc, h_, s_, v_, x, y, z, lab); wv[mz] = np.minimum(wv[mz], zc['w'])
    dg = np.zeros(nv); np.add.at(dg, E[:, 0], 1); np.add.at(dg, E[:, 1], 1); dg = np.maximum(dg, 1)
    def nmean(A):
        S_ = np.zeros_like(A); np.add.at(S_, E[:, 0], A[E[:, 1]]); np.add.at(S_, E[:, 1], A[E[:, 0]])
        return S_ / (dg[:, None] if A.ndim == 2 else dg)
    for _ in range(SM.get('blur', 3)): wv = 0.5 * wv + 0.5 * nmean(wv)
    rough0 = float(np.linalg.norm(nmean(V) - V, axis=1).mean())
    for _ in range(SM['iters']):
        for f_ in (SM.get('lam', 0.5), SM.get('mu', -0.53)): V = V + f_ * wv[:, None] * (nmean(V) - V)
    V[:, 2] -= V[:, 2].min()
    me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.update()
    V, NV, TRI = mesh_arrays(me)
    dm = np.linalg.norm(V - V0s, axis=1)
    bv0 = BVHTree.FromPolygons([Vector(p_) for p_ in V0s.tolist()], TRI.tolist())
    dsurf = np.array([bv0.find_nearest(Vector(p_))[3] for p_ in V.tolist()])   # 元の面からの距離（形の変わり。面に沿った点の移りは数えない）
    bv1 = BVHTree.FromPolygons([Vector(p_) for p_ in V.tolist()], TRI.tolist())
    drev = np.array([bv1.find_nearest(Vector(p_))[3] for p_ in V0s.tolist()])   # 元の点から新しい面へ（へこんだ・縮んだ量）
    LOG['smooth_rev'] = dict(max=round(float(drev.max()), 4), p99=round(float(np.percentile(drev, 99)), 4), at=np.round(V0s[drev.argmax()], 3).tolist(),
                             fwd_at=np.round(V0s[dsurf.argmax()], 3).tolist())
    print('SMOOTHREV', LOG['smooth_rev'])
    def sil_rows(P_, ax_, res_=0.001):
        """前（ax_=0）・横（ax_=1）から見た影の、高さ res_ ごとの はしの位置（左・右）"""
        A_ = P_[:, [ax_, 2]] / res_; nz_ = int(np.ceil(P_[:, 2].max() / res_)) + 2
        lo_ = np.full(nz_, np.inf); hi_ = np.full(nz_, -np.inf)
        for t_ in TRI:
            T_ = A_[t_]; z0_, z1_ = int(np.floor(T_[:, 1].min())), int(np.ceil(T_[:, 1].max()))
            for zr_ in range(z0_, z1_ + 1):
                xs_ = []
                for a_, b_ in ((0, 1), (1, 2), (2, 0)):
                    za, zb_ = T_[a_, 1], T_[b_, 1]
                    if (za - zr_) * (zb_ - zr_) <= 0 and za != zb_: xs_.append(T_[a_, 0] + (zr_ - za) / (zb_ - za) * (T_[b_, 0] - T_[a_, 0]))
                if xs_ and 0 <= zr_ < nz_: lo_[zr_] = min(lo_[zr_], min(xs_)); hi_[zr_] = max(hi_[zr_], max(xs_))
        return lo_ * res_, hi_ * res_
    from mathutils.kdtree import KDTree
    sd_ = []
    for ax_ in (0, 1):   # 影のふちの点どうしの近さ（ふちに垂直な向きの距離。片方の点から相手のふちへ、両方向）
        ed_ = []
        for P_ in (V0s, V):
            lo_, hi_ = sil_rows(P_, ax_); zz_ = np.arange(len(lo_)) * 0.001; ok_ = np.isfinite(lo_)
            ed_.append(np.concatenate([np.stack([lo_[ok_], zz_[ok_]], 1), np.stack([hi_[ok_], zz_[ok_]], 1)]))
        dd_ = []
        for A_, Bp_ in ((ed_[0], ed_[1]), (ed_[1], ed_[0])):
            kd_ = KDTree(len(Bp_))
            for i_, p_ in enumerate(Bp_): kd_.insert((p_[0], p_[1], 0.0), i_)
            kd_.balance(); dd_ += [kd_.find((p_[0], p_[1], 0.0))[2] for p_ in A_]
        sd_.append(np.array(dd_))
    sil = max(float(d_.max()) for d_ in sd_)
    LOG['smooth_silhouette'] = dict(front_max=round(float(sd_[0].max()), 4), front_p99=round(float(np.percentile(sd_[0], 99)), 4),
                                    side_max=round(float(sd_[1].max()), 4), side_p99=round(float(np.percentile(sd_[1], 99)), 4))
    print('SMOOTHSIL', LOG['smooth_silhouette'])
    LOG['surface_smooth'] = dict(iters=SM['iters'], move_max=round(float(dm.max()), 4), surf_dev_max=round(float(dsurf.max()), 4), surf_dev_p99=round(float(np.percentile(dsurf, 99)), 4),
                                 surf_dev_mean=round(float(dsurf.mean()), 5), silhouette_max=round(float(sil), 4),
                                 rough_before=round(rough0, 5), rough_after=round(float(np.linalg.norm(nmean(V) - V, axis=1).mean()), 5))
    print('SMOOTH', LOG['surface_smooth'])

# ---------------------------------------------------------------- 薄い持ち物に厚みをつける（repaint.inflate があるときだけ。くまのクッキー 2026-11-30）
# 区分け label の点を、点の法線の向きへ d m 出す（板の表と裏が反対へ出るので厚みが 2d 増える）。強さは区分けの印を blur 回なじませた値（手とのつなぎ目はゆるく）
IF_ = RC.get('inflate')
if IF_:
    V, NV, TRI = mesh_arrays(me)
    wc_ = (lab == NI[IF_['label']]).astype(float); dgi_ = np.maximum(np.bincount(E.ravel(), minlength=nv), 1)
    for _ in range(IF_.get('blur', 2)):
        acc_ = np.zeros(nv); np.add.at(acc_, E[:, 0], wc_[E[:, 1]]); np.add.at(acc_, E[:, 1], wc_[E[:, 0]]); wc_ = 0.5 * wc_ + 0.5 * acc_ / dgi_
    th0_ = np.ptp(((V[lab == NI[IF_['label']]]) - V[lab == NI[IF_['label']]].mean(0)) @ np.array(IF_.get('axis', [0, 1, 0])))
    V = V + IF_['d'] * wc_[:, None] * NV
    me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.update(); V, NV, TRI = mesh_arrays(me)
    LOG['inflate'] = dict(label=IF_['label'], d=IF_['d'], verts=int((wc_ > 0.01).sum()),
                          extent_axis_before=round(float(th0_), 4), extent_axis_after=round(float(np.ptp((V[lab == NI[IF_['label']]] - V[lab == NI[IF_['label']]].mean(0)) @ np.array(IF_.get('axis', [0, 1, 0])))), 4))
    print('INFLATE', LOG['inflate'])

# ---------------------------------------------------------------- 形から計算した陰（AO）
bvh = BVHTree.FromPolygons([Vector(p_) for p_ in V.tolist()], TRI.tolist())
rng = np.random.default_rng(7); NR = RC['ao_rays']; MD = RC['ao_dist']
u1 = rng.random(NR); u2 = rng.random(NR); rr = np.sqrt(u1); th = 2 * np.pi * u2
Dl = np.stack([rr * np.cos(th), rr * np.sin(th), np.sqrt(1 - u1)], 1)
ao = np.ones(nv)
for i in range(nv):
    n_ = NV[i]; t1 = np.cross(n_, [0, 0, 1] if abs(n_[2]) < 0.9 else [1, 0, 0]); t1 /= np.linalg.norm(t1); t2 = np.cross(n_, t1)
    o = Vector((V[i] + n_ * 0.0015).tolist()); occ = 0.0
    for d in (Dl @ np.stack([t1, t2, n_])).tolist():
        hit = bvh.ray_cast(o, Vector(d), MD)
        if hit[0] is not None: occ += 1 - hit[3] / MD
    ao[i] = 1 - occ / NR
for _ in range(RC['ao_smooth']):
    ao = 0.5 * ao + 0.5 * np.array([ao[nb].mean() if nb else ao[i] for i, nb in enumerate(nbr)])
LOG['ao_pct_1_10_50_90'] = [round(float(np.percentile(ao, p_)), 3) for p_ in (1, 10, 50, 90)]
shade = lambda a: 1 - RC['ao_strength'] * (1 - a)


# ---------------------------------------------------------------- 絵の画素ごと
def raster(faces, U, W, H):
    fid = -np.ones((H, W), np.int64); bar = np.zeros((H, W, 3), np.float32)
    for f in faces:
        T = U[f]; x0, y0 = np.floor(T.min(0)).astype(int); x1, y1 = np.ceil(T.max(0)).astype(int) + 1
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W), min(y1, H)
        if x1 <= x0 or y1 <= y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        (ax_, ay), (bx, by), (cx_, cy_) = T
        den = (by - cy_) * (ax_ - cx_) + (cx_ - bx) * (ay - cy_)
        if abs(den) < 1e-12: continue
        w0 = ((by - cy_) * (X - cx_) + (cx_ - bx) * (Y - cy_)) / den; w1 = ((cy_ - ay) * (X - cx_) + (ax_ - cx_) * (Y - cy_)) / den; w2 = 1 - w0 - w1
        ins = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        fid[y0:y1, x0:x1][ins] = f
        bar[y0:y1, x0:x1][ins] = np.clip(np.stack([w0, w1, w2], -1)[ins], 0, 1)
    return fid, bar


def dilate_fill(rgb, cov, maxit=400):
    rgb = rgb.copy(); cov = cov.copy()
    for _ in range(maxit):
        if cov.all(): break
        m_ = cov.astype(np.float32); acc = np.zeros_like(rgb); cnt = np.zeros_like(m_)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            acc += np.roll(np.roll(rgb * m_[:, :, None], dy, 0), dx, 1); cnt += np.roll(np.roll(m_, dy, 0), dx, 1)
        g_ = (~cov) & (cnt > 0); rgb[g_] = acc[g_] / cnt[g_][:, None]; cov |= g_
    if not cov.all(): rgb[~cov] = rgb[cov].mean(0)
    return rgb


def soften(m, n):
    for _ in range(n): m = (m + np.roll(m, 1, 0) + np.roll(m, -1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 1)) / 5
    return m


def grow(m, n):
    for _ in range(n): m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    return m


img = tex_of(ob); W, H = img.size
P0 = pixels(img)[:, :, :3].copy()                                   # 生成の絵（区分けの印を作るためだけ）
LV = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', LV)
UVa = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', UVa); UVa = UVa.reshape(-1, 3, 2)
fid, bar = raster(range(len(TRI)), UVa * [W, H], W, H)
cov = fid >= 0; F = fid[cov]; Bc = bar[cov]; Bc /= np.maximum(Bc.sum(1, keepdims=True), 1e-6)
VI = TRI[F]
q = (Pv[VI] * Bc[:, :, None]).sum(1)
q = (q / np.maximum(q.max(1, keepdims=True), 1e-9)) ** RC['sharp']; q /= q.sum(1, keepdims=True)
xyz = (V[VI] * Bc[:, :, None]).sum(1)
aot = (ao[VI] * Bc).sum(1)
Cc = np.array([RC['colors'][n] for n in NAMES], np.float32) / 255.0
rgb = (q @ Cc) * shade(aot)[:, None]
img_out = np.zeros((H, W, 3), np.float32); img_out[cov] = rgb
img_out = dilate_fill(img_out, cov)
# 小さい物（画素ごと）: 生成の絵の色と 3D の場所で印を作り、ふちをやわらかくして、その色（陰つき）で塗る
X3 = np.zeros((H, W, 3), np.float32); X3[cov] = xyz
AO2 = np.ones((H, W), np.float32); AO2[cov] = aot
h0, s0, v0 = hsv(P0)
LOG['details'] = {}
for d in SG.get('details', []):
    m = cond(d, h0, s0, v0, X3[:, :, 0], X3[:, :, 1], X3[:, :, 2]) & cov
    m = grow(m, d.get('grow', 0))
    a = soften(m.astype(np.float32), d.get('soft', 1)) * d.get('alpha', 1.0)
    a *= cov
    c = np.array(RC['colors'][d['to']], np.float32) / 255.0
    img_out = img_out * (1 - a[:, :, None]) + (c[None, None] * shade(AO2)[:, :, None]) * a[:, :, None]
    LOG['details'][d['to'] + ('/' + d['name'] if 'name' in d else '')] = int(m.sum())
# ---------------------------------------------------------------- 元の絵を写す（repaint.project があるときだけ。くま 2026-11-30 夜）
# views = 元の絵ごとの平らな写し方: col = c[0] + sign × (点の axis の座標 − c[1]) × s、row = bottom − 高さ × s（絵の上からの行）。
# 向きの重み: front = 前向き（−y）、back = 後ろ向き（+y）、side = 横向き（|x|。左右とも同じ横の絵）の p 乗。背景（白）は使わない。
# color: 区分け labels の所（＋場所の決まり zone）を、絵の色そのもので塗る（リュックの模様・耳の内側）。
# detail: 毛の所の明るさの細かい凹凸だけ（絵の明るさ − ぼかした明るさ、絵の毛の色に近い画素だけ）を k 倍で掛ける（形は動かさない）
PJ = RC.get('project')
if PJ:
    N3 = np.zeros((H, W, 3), np.float32); N3[cov] = (NV[VI] * Bc[:, :, None]).sum(1); N3 /= np.maximum(np.linalg.norm(N3, axis=-1, keepdims=True), 1e-6)
    RF = {}
    for vn_, vw_ in PJ['views'].items():
        Pi_ = load_png(vw_['img'])[::-1, :, :3].copy(); hh_, ss_, vv_ = hsv(Pi_); RF[vn_] = (Pi_, ~((ss_ < 0.06) & (vv_ > 0.93)))
    def boxblur(A_, r_):
        for ax_ in (0, 1):
            c_ = np.cumsum(np.pad(A_, [(r_ + 1, r_) if a == ax_ else (0, 0) for a in range(A_.ndim)], mode='edge'), axis=ax_)
            A_ = (np.take(c_, np.arange(2 * r_ + 1, c_.shape[ax_]), axis=ax_) - np.take(c_, np.arange(0, c_.shape[ax_] - 2 * r_ - 1), axis=ax_)) / (2 * r_ + 1)
        return A_
    def sample(vn_, pts_, arr_):
        vw_ = PJ['views'][vn_]; s_ = vw_['s']
        col_ = np.round(vw_['c'][0] + vw_['sign'] * (pts_[:, vw_['axis']] - vw_['c'][1]) * s_).astype(int); row_ = np.round(vw_['bottom'] - pts_[:, 2] * s_).astype(int)
        ok_ = (col_ >= 0) & (col_ < arr_.shape[1]) & (row_ >= 0) & (row_ < arr_.shape[0]); col_ = np.clip(col_, 0, arr_.shape[1] - 1); row_ = np.clip(row_, 0, arr_.shape[0] - 1)
        return arr_[row_, col_], ok_ & RF[vn_][1][row_, col_]
    def vweight(vn_, n_, p_):
        return np.clip({'front': -n_[:, 1], 'back': n_[:, 1], 'side': np.abs(n_[:, 0])}[vn_], 0, None) ** p_
    qf = np.zeros((H, W, K), np.float32); qf[cov] = q
    LOG['project'] = []
    for job in PJ['jobs']:
        a_ = qf[:, :, [NI[n] for n in job['labels']]].sum(-1) if 'labels' in job else cov.astype(np.float32)
        if 'zone' in job: a_ = a_ * cond(job['zone'], np.zeros((H, W)), np.zeros((H, W)), np.ones((H, W)), X3[:, :, 0], X3[:, :, 1], X3[:, :, 2]) * cov
        a_ = soften(a_, job.get('soft', 1)) * cov; sel_ = a_ > 0.01; pts_ = X3[sel_]; nn_ = N3[sel_]
        acc_ = np.zeros((len(pts_), 3), np.float32); wsum_ = np.zeros(len(pts_), np.float32)
        for vn_ in job['views']:
            if job['mode'] == 'color':
                c_, ok_ = sample(vn_, pts_, RF[vn_][0])
                if job.get('skip_fur'):   # 絵の毛の画素（色相 skip_fur = [h0, h1, s の上限]、陰でも色相は同じ）と白いふちは写さない（リュックの所に絵の背中・背景が当たったとき）
                    hc_, sc_, vc_ = hsv(c_); sf_ = job['skip_fur']
                    ok_ &= ~(((hc_ >= sf_[0]) & (hc_ <= sf_[1]) & (sc_ < sf_[2])) | ((sc_ < 0.1) & (vc_ > 0.88)))
            else:
                if 'hp_' + vn_ not in RF:
                    Pi_, fg_ = RF[vn_]; fc_ = np.array(RC['colors'][job.get('fur', 'fur')], np.float32) / 255
                    fm_ = (np.linalg.norm(Pi_ - fc_, axis=-1) < job.get('fur_dist', 0.15)) & fg_
                    L_ = Pi_.mean(-1); m_ = fm_.astype(np.float32); r_ = job.get('radius', 6)
                    bl_ = boxblur(boxblur(L_ * m_, r_), r_) / np.maximum(boxblur(boxblur(m_, r_), r_), 1e-3)
                    RF['hp_' + vn_] = np.where(boxblur(m_, 2) > 0.99, (L_ - bl_) / np.maximum(bl_, 1e-3), 0)[:, :, None].repeat(3, -1)
                c_, ok_ = sample(vn_, pts_, RF['hp_' + vn_])
            w_ = vweight(vn_, nn_, job.get('p', 2)) * ok_; acc_ += c_ * w_[:, None]; wsum_ += w_
        got_ = wsum_ > job.get('min_w', 0.05); res_ = acc_ / np.maximum(wsum_, 1e-6)[:, None]
        al_ = a_[sel_] * got_ * job.get('alpha', 1.0)
        cur_ = img_out[sel_]
        if job['mode'] == 'color':
            new_ = res_ * (shade(AO2[sel_]) ** job.get('ao', 0.5))[:, None]
        else:
            new_ = cur_ * (1 + np.clip(job['k'] * res_, -job.get('clip', 0.3), job.get('clip', 0.3)))
        img_out[sel_] = cur_ * (1 - al_[:, None]) + new_ * al_[:, None]
        LOG['project'].append(dict(name=job['name'], px=int(sel_.sum()), got=int(got_.sum()), hp_sd=round(float(res_[got_].std()), 4) if job['mode'] != 'color' else None))
    print('PROJECT', LOG['project'])
Pb = np.ones((H, W, 4), np.float32); Pb[:, :, :3] = np.clip(img_out, 0, 1)
img.pixels.foreach_set(Pb.ravel()); img.update()
img.filepath_raw = wpath('body-s2.png'); img.file_format = 'PNG'; img.save(); img.pack()
# 材質を作り直す（色の絵だけ。生成の材質の金属・荒さ・法線の絵は使わない）
mat = bpy.data.materials.new('body'); mat.use_nodes = True; nt = mat.node_tree
bsdf = nt.nodes['Principled BSDF']; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img
nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 1.0; bsdf.inputs['Metallic'].default_value = 0.0
me.materials.clear(); me.materials.append(mat)
for im in list(bpy.data.images):
    if im != img and im.users == 0: bpy.data.images.remove(im)
img.name = 'body'
save('stage2.blend')
glb = wpath('stage2.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', export_apply=False, export_animations=False, export_skins=False,
                          export_image_format='WEBP', export_image_quality=84, export_attributes=False)

# ---------------------------------------------------------------- 関門 2 の数字
comp = components_v(np.ones(nv, bool), nbr)
AZ = CFG['arm_zone']
arm_f, tor_f = [], []
Tc = V[TRI].mean(1)
for s, sg in (('L', 1), ('R', -1)):
    zr = (Tc[:, 2] > AZ['gap_z'][0]) & (Tc[:, 2] < AZ['gap_z'][1])
    arm_f.append(np.nonzero(zr & (sg * Tc[:, 0] > AZ['x0']))[0]); tor_f.append(np.nonzero(zr & (sg * Tc[:, 0] < AZ['x0'] - AZ['gap_margin']) & (sg * Tc[:, 0] > 0))[0])
gaps = {s: round(tri_min_dist(V, TRI, arm_f[i], tor_f[i]), 4) for i, s in enumerate('LR')}
# 区分けごとの塗った色（陰ののった中央値）と目標の色
painted = {}
for i, n in enumerate(NAMES):
    mm = q[:, i] > 0.9
    if mm.sum() > 50: painted[n] = [int(c * 255) for c in np.median(rgb[mm], 0)]
res = dict(tris=len(TRI), verts=nv, islands=len(comp), small_islands_left=LOG['small_islands_left'],
           foot_min_z=round(float(V[:, 2].min()), 5), height=round(float(V[:, 2].max() - V[:, 2].min()), 5),
           arm_gap=gaps, glb_mb=round(os.path.getsize(glb) / 1e6, 3), tex=[W, H],
           labels=LOG['labels'], details=LOG['details'], painted_median=painted, ao=LOG['ao_pct_1_10_50_90'])
chk = {}
if 'tris' in G2: chk['tris'] = G2['tris'][0] <= res['tris'] <= G2['tris'][1]
chk['islands'] = res['islands'] == 1
chk['small_islands'] = res['small_islands_left'] == 0
chk['foot_z0'] = abs(res['foot_min_z']) < 1e-4
chk['arm_gap'] = min(gaps.values()) >= G2.get('arm_gap_min', 0.005)
chk['glb_mb'] = res['glb_mb'] <= G2.get('glb_mb_max', 2.0)
chk['tex'] = max(W, H) <= 2048
res['check'] = chk; res['pass'] = all(chk.values())
dump(dict(gate2=res, log=LOG), os.path.join(GATE, 'gate2.json'))
print('GATE2', json.dumps(res, ensure_ascii=False))

if os.environ.get('PREVIEW'):
    me.materials.clear()
    for n in NAMES:
        m_ = bpy.data.materials.new('s_' + n); m_.use_nodes = True
        m_.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = tuple((np.array(RC['seg_preview'].get(n, RC['colors'][n])) / 255.0) ** 2.2) + (1,)
        me.materials.append(m_)
    me.polygons.foreach_set('material_index', seg)
    bpy.ops.export_scene.gltf(filepath=wpath('stage2-seg.glb'), export_format='GLB', export_apply=False, export_attributes=False)
