# 段 4: 顔（「動物の二本足」型の共通の台本。キャラ固有の数字は config.json の face）。
# 頭の前の面（頭の骨に 100%・前向き・face.box の中）だけを材質 face にし、前から平らに写した絵（4 こまを横に並べる）を貼る。
# こま 0 = 体の絵を、同じ面の同じ場所から写したもの（だから毛との境で色が変わらない）に、目（ふつう）・鼻・口を描き直したもの
#   （生成の絵の目・鼻・口は線が切れて白い点が混ざるので写さない: 箱の中を地の色でならしてから、だ円・角の丸い逆三角・ω の線で描く。2026-11-26）。
#   鼻は形（メッシュ）の盛り上がりに合わせた角の丸い逆の五角形（config face.nose）。生成の鼻は暗いところだけを形に沿ってならす（2026-11-26 午後）
# こま 1〜3 は こま 0 から目と口だけを描き替える:
#   1 半分とじ（目の上半分を消して、まぶたの線）・2 とじ（目を消して下向きの弧）・3 うれしい（目を消して上向きの弧 ∩ ＋口を少し開ける。仮）
# 目を消すのは、目の箱のまわり 1 画素を元の色に固定して中をならす（ラプラスの式）。目・口の箱の外は 1 画素も変えない（数えて確かめる）。
# 使い方: blender -b -P stage4.py -- <config.json>   （work/stage3.blend を読む）
#   出力: work/stage4.blend・work/face4.png（4 こま）・work/stage4-log.json。PREVIEW=1 で こま 0 と目の箱だけ書いて止める
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a2 import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from collections import deque

bpy.ops.wm.open_mainfile(filepath=wpath('stage3.blend'))
ob = bpy.data.objects['avatar']; me = ob.data; FC = CFG['face']; LOG = {}
X0, X1, Z0, Z1 = FC['box']; CW = FC['cell_w']; CH_ = int(round(CW * (Z1 - Z0) / (X1 - X0)))
# 顔の面をならす（face.flatten = [[cx, cz, rx, rz], ...] m。くま 2026-11-26「目のまわりがえぐれて目と合っていない・鼻の凹凸」）:
# 生成の形は目の所がくぼみ・鼻がふくらんでいて、平らに描いた目と鼻が合わずにでこぼこに見えた。だ円の外の輪（1〜1.6 倍）の前向きの点に
# なめらかな 2 次の曲面 y = f(x, z) を当てはめ、だ円の中の点の奥行き（y）をその曲面にそろえる。1〜flatten_blend 倍は元の面へ少しずつ戻す。
# 面は足さない・切らない（点の奥行きを動かすだけ）。骨と重みは変わらない
# head_fit（くま 2026-11-30 リーダー決定「根本から」）: 頭全体に 1 つのなめらかな面を当てはめ、顔の前の範囲をその面へ移す（目・鼻ごとのだ円は使わない）。
# 面 = 頭の中心（頭の点に当てた球の中心）から見た向きごとの半径 r(向き) を、向きの成分 x・y・z の deg 次までの多項式で表したもの
# （頭の点 = 高さ zn より上。外れ値（耳・口元のふくらみ・目の所のへこみ）は 2.5σ で外して当て直す）。
# 動かす重み = 顔の範囲 zone = [cx, cz, rx, rz]（前から見たときの x・高さ、m）の中は 1、fall 倍まで余弦で 0 へ、あごは chin = [z0, z1] で 0→1、前の面だけ。
# mode = 'fill' ならへこみだけを埋める（下）。点は中心からの向きに沿って動かす。面は足さない・切らない。無ければ何もしない（しばは変わらない）
if FC.get('head_fit'):
    HF = FC['head_fit']; Vh = np.array([v.co for v in me.vertices])
    Hm = Vh[:, 2] > HF['zn']; Hp = Vh[Hm]; kp = np.ones(len(Hp), bool)
    for _ in range(6):
        sol = np.linalg.lstsq(np.c_[2 * Hp[kp], np.ones(kp.sum())], (Hp[kp] ** 2).sum(1), rcond=None)[0]; Cc = sol[:3]; Rr = np.sqrt(sol[3] + Cc @ Cc)
        dd_ = np.linalg.norm(Hp - Cc, axis=1) - Rr; kp = np.abs(dd_) < 2.5 * np.std(dd_[kp])
    Ph = Vh - Cc; rh = np.linalg.norm(Ph, axis=1); Dh = Ph / rh[:, None]; DG = HF.get('deg', 4)
    def hbasis(D_):
        a_, b_, c_ = D_.T; return np.stack([a_ ** i * b_ ** j * c_ ** k for i in range(DG + 1) for j in range(DG + 1 - i) for k in range(DG + 1 - i - j)], 1)
    kp = Hm.copy()
    for _ in range(10):
        coh = np.linalg.lstsq(hbasis(Dh[kp]), rh[kp], rcond=None)[0]; resh = rh - hbasis(Dh) @ coh; sdh = np.std(resh[kp])
        kp = Hm & (np.abs(resh) < 2.5 * sdh)
    zx, zz, zrx, zrz = HF['zone']; FL_ = HF.get('fall', 1.6)
    q_ = np.sqrt(((Vh[:, 0] - zx) / zrx) ** 2 + ((Vh[:, 2] - zz) / zrz) ** 2)
    wh = np.where(q_ <= 1, 1.0, 0.5 + 0.5 * np.cos(np.pi * np.clip((q_ - 1) / (FL_ - 1), 0, 1)))
    c0_, c1_ = HF['chin']; wh *= sstep((Vh[:, 2] - c0_) / (c1_ - c0_)) * sstep(-Ph[:, 1] / HF.get('front', 0.08))
    # mode 'fill'（くま 2026-11-30）: 面より内側の点（目の所のくぼみ・口のすじ）だけを面まで外へ出す。面より外の口元のふくらみ（元の絵の横の輪郭と同じ）は動かさない
    dlt = -resh if HF.get('mode') != 'fill' else np.maximum(-resh, 0)
    rn_ = rh + wh * dlt
    # smooth = 回数: 動かした所の半径を、となりの点の平均へ半分ずつ寄せる（埋めた所と口元の境のすじを消す。くま 2026-11-30）
    if HF.get('smooth'):
        Eh = np.array([e.vertices[:] for e in me.edges]); dgh = np.bincount(Eh.ravel(), minlength=len(rn_)).astype(float); act_ = wh > 0.01
        for _ in range(int(HF['smooth'])):
            acc = np.zeros(len(rn_)); np.add.at(acc, Eh[:, 0], rn_[Eh[:, 1]]); np.add.at(acc, Eh[:, 1], rn_[Eh[:, 0]])
            rn_ = np.where(act_, 0.5 * rn_ + 0.5 * acc / np.maximum(dgh, 1), rn_)
        dlt = (rn_ - rh) / np.maximum(wh, 1e-6)
    # bumps（くま 2026-11-30 夜）: 頭の面より外へ出た小さいこぶ（max m 以下。2 倍で 0）を面まで戻す。顔の範囲の外も（こめかみ）。
    # 耳（|x| > ear_x かつ z > ear_z）・口元のだ円 muzzle [cx, cz, rx, rz]（前 y < 0 だけ）・首（z0 から z1 へ 0→1）は動かさない。動かす量は smooth 回となりへなじませる（広いすそ）
    BU = HF.get('bumps'); dB = np.zeros(len(rh))
    if BU:
        out_ = np.clip(resh, 0, None); cap_ = BU['max']
        mk_ = (1 - sstep((out_ - cap_) / cap_)) * sstep((Vh[:, 2] - BU['z'][0]) / (BU['z'][1] - BU['z'][0])) * Hm
        mk_ *= 1 - ((np.abs(Vh[:, 0]) > BU['ear_x']) & (Vh[:, 2] > BU['ear_z']))
        mx_, mz_, mrx_, mrz_ = BU['muzzle']; mk_ *= 1 - ((((Vh[:, 0] - mx_) / mrx_) ** 2 + ((Vh[:, 2] - mz_) / mrz_) ** 2 < 1) & (Vh[:, 1] < 0))
        hz_ = mk_ > 0; LOG['bumps_before_mm'] = dict(p50=round(float(np.median(out_[hz_])) * 1000, 2), p90=round(float(np.percentile(out_[hz_], 90)) * 1000, 2),
                                                     p99=round(float(np.percentile(out_[hz_], 99)) * 1000, 2), max=round(float(out_[hz_].max()) * 1000, 2), n_over3mm=int((out_[hz_] > 0.003).sum()))
        dB = -out_ * mk_
        Eb = np.array([e.vertices[:] for e in me.edges]); dgb = np.maximum(np.bincount(Eb.ravel(), minlength=len(dB)), 1)
        for _ in range(int(BU.get('smooth', 6))):
            acc = np.zeros(len(dB)); np.add.at(acc, Eb[:, 0], dB[Eb[:, 1]]); np.add.at(acc, Eb[:, 1], dB[Eb[:, 0]]); dB = 0.5 * dB + 0.5 * acc / dgb
        dB = np.minimum(dB + BU.get('thr', 0.0), 0) * (mk_ > 0.01) * BU.get('k', 1.0)   # thr: なじませた後の こぶの量から thr m を引く（毛の細かい凹凸は残し、まとまったこぶだけ戻す）
        rn_ = rn_ + dB
        LOG['bumps_moved'] = dict(n=int((dB < -1e-4).sum()), max_mm=round(float(-dB.min()) * 1000, 2))
    newp = Cc + Dh * rn_[:, None]
    mv_ = np.nonzero((wh > 1e-4) | (dB < -1e-6))[0]
    for i in mv_: me.vertices[int(i)].co = newp[i].tolist()
    me.update()
    LOG['head_fit'] = dict(center=[round(float(v), 4) for v in Cc], R=round(float(Rr), 4), sd_mm=round(float(sdh) * 1000, 2), kept=int(kp.sum()), head=int(Hm.sum()),
                           moved=int(len(mv_)), max_move_mm=round(float(np.abs(wh * dlt).max()) * 1000, 1))
if FC.get('flatten'):
    Vf = np.array([v.co for v in me.vertices]); Nf = np.array([v.normal for v in me.vertices])
    front = (Nf[:, 1] < -0.2) & (Vf[:, 1] < 0)
    # flatten_ny（くま 2026-11-30）: ならす点の法線の前後の成分の上限。くぼみの壁は横を向き、前向き（-0.2）の決まりから外れて動かず、輪・とげに見えた。当てはめの輪は前向きのまま
    frontS = (Nf[:, 1] < FC.get('flatten_ny', -0.2)) & (Vf[:, 1] < 0)
    Y = Vf[:, 1].copy(); moved = []
    BL = FC.get('flatten_blend', 1.3)
    # flatten_seq（くま 2026-11-30）: 上から順にならし、当てはめは前の結果（Y = ならし済み）に対して行い、輪からまだならしていない後のだ円の範囲（BL 倍の中）を外す（後ろのだ円の輪は、先にならした所を使える）。
    # 目と鼻の輪が重なって、くぼみ・ふくらみを含んだまま当てはめていたため（無ければ前のまま）
    SEQ = FC.get('flatten_seq', False)
    RR = [np.sqrt(((Vf[:, 0] - a) / c) ** 2 + ((Vf[:, 2] - b) / d) ** 2) for a, b, c, d in FC['flatten']]
    for k, (cx_, cz_, rx_, rz_) in enumerate(FC['flatten']):
        r = RR[k]; src_ = Y if SEQ else Vf[:, 1]
        ring = front & (r > BL) & (r < BL + 0.6)
        if SEQ:
            for j in range(k + 1, len(RR)):
                ring &= RR[j] > BL
        u, w = Vf[ring, 0] - cx_, Vf[ring, 2] - cz_
        A = np.stack([np.ones_like(u), u, w, u * u, u * w, w * w], 1)
        co, *_ = np.linalg.lstsq(A, src_[ring], rcond=None)
        sel_ = frontS & (r < BL)
        u, w = Vf[sel_, 0] - cx_, Vf[sel_, 2] - cz_
        fit = np.stack([np.ones_like(u), u, w, u * u, u * w, w * w], 1) @ co
        t = np.clip((r[sel_] - 1) / (BL - 1), 0, 1); t = t * t * (3 - 2 * t)
        Y[sel_] = fit * (1 - t) + src_[sel_] * t
        moved.append(round(float(np.abs(Y[sel_] - Vf[sel_, 1]).max()) * 1000, 1))
    # flatten_smooth = [回数, 幅]（くま 2026-11-30）: ならした所と元の境（だ円の 1−幅〜BL+幅 倍）の前向きの点の奥行きを、となりの点の平均へ半分ずつ寄せる
    if FC.get('flatten_smooth'):
        it_, bw_ = FC['flatten_smooth']; rmin = np.min(RR, 0)
        band = frontS & (rmin > 1 - bw_) & (rmin < BL + bw_)
        E_ = np.array([e.vertices[:] for e in me.edges])
        for _ in range(int(it_)):
            acc = np.zeros(len(Y)); cnt = np.zeros(len(Y))
            np.add.at(acc, E_[:, 0], Y[E_[:, 1]]); np.add.at(acc, E_[:, 1], Y[E_[:, 0]])
            np.add.at(cnt, E_[:, 0], 1); np.add.at(cnt, E_[:, 1], 1)
            Y[band] = 0.5 * Y[band] + 0.5 * acc[band] / np.maximum(cnt[band], 1)
        LOG['flatten_smooth_verts'] = int(band.sum())
    LOG['flatten_moved_mm'] = moved
    for i in np.nonzero(Y != Vf[:, 1])[0]: me.vertices[int(i)].co.y = float(Y[i])
    me.update()
V, _, TRI = mesh_arrays(me)
names = [g.name for g in ob.vertex_groups]; hw = np.zeros(len(V))
hi = names.index('head')
for v in me.vertices:
    for g in v.groups:
        if g.group == hi: hw[v.index] = g.weight
FN = np.cross(V[TRI[:, 1]] - V[TRI[:, 0]], V[TRI[:, 2]] - V[TRI[:, 0]]); FN /= np.maximum(np.linalg.norm(FN, axis=1, keepdims=True), 1e-12)
FCn = V[TRI].mean(1)
inbox = lambda P: (P[..., 0] > X0) & (P[..., 0] < X1) & (P[..., 2] > Z0) & (P[..., 2] < Z1)
sel = (hw[TRI] > 0.999).all(1) & (FN[:, 1] < -FC['front_dot']) & inbox(V[TRI]).all(1) & (FCn[:, 1] < 0)
# 鼻の盛り上がりの上と横の壁（上や横を向くので前向きの決まりから外れ、体の絵 = 毛の色のまま残って、斜めから輪に見えた）も顔の材質に入れる。2026-11-26 午後
NS = FC['nose']
nsel = (hw[TRI] > 0.999).all(1) & (np.abs(FCn[:, 0] - NS['cx']) < NS['top_hw']) & (FCn[:, 2] > NS['tip_z']) & (FCn[:, 2] < NS['top_z']) \
    & (FCn[:, 1] < V[:, 1].min() + NS['depth']) & (FN[:, 1] < NS['wall_ny'])
LOG['nose_wall_faces'] = int((nsel & ~sel).sum()); sel |= nsel
LOG['faces'] = int(sel.sum())
# 体の絵と UV
timg = tex_of(ob); TW, TH = timg.size; tex = pixels(timg)[:, :, :3]
UV = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', UV); UV = UV.reshape(-1, 3, 2)
bvh = BVHTree.FromPolygons(V.tolist(), TRI.tolist())


def sample(img, uv):
    W_, H_ = img.shape[1], img.shape[0]; x = uv[0] * W_ - 0.5; y = uv[1] * H_ - 0.5
    x0 = int(math.floor(x)); y0 = int(math.floor(y)); fx = x - x0; fy = y - y0
    g = lambda yy, xx: img[min(max(yy, 0), H_ - 1), min(max(xx, 0), W_ - 1)]
    return (g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy) + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy


cell = np.zeros((CH_, CW, 3), np.float32); cover = np.zeros((CH_, CW), bool)
for r in range(CH_):
    z = Z1 - (r + 0.5) / CH_ * (Z1 - Z0)
    for c in range(CW):
        x = X0 + (c + 0.5) / CW * (X1 - X0)
        hit = bvh.ray_cast(Vector((x, -2.0, z)), Vector((0, 1, 0)))
        if hit[0] is None or not sel[hit[2]]: continue
        f = hit[2]; P = np.array(hit[0]); A, B, C = V[TRI[f]]
        v0, v1, v2 = B - A, C - A, P - A; d00 = v0 @ v0; d01 = v0 @ v1; d11 = v1 @ v1; d20 = v2 @ v0; d21 = v2 @ v1
        den = d00 * d11 - d01 * d01; w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den; w0 = 1 - w1 - w2
        uv = UV[f, 0] * w0 + UV[f, 1] * w1 + UV[f, 2] * w2
        cell[r, c] = sample(tex, uv); cover[r, c] = True
LOG['cover'] = round(float(cover.mean()), 3)
# 面の外（絵のすき間）は近い色でうめる（ふちへ黒がにじまないように）
cv = cover.copy()
while not cv.all():
    m_ = cv.astype(np.float32); acc = np.zeros_like(cell); cnt = np.zeros_like(m_)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        acc += np.roll(np.roll(cell * m_[:, :, None], dy, 0), dx, 1); cnt += np.roll(np.roll(m_, dy, 0), dx, 1)
    gr = (~cv) & (cnt > 0); cell[gr] = acc[gr] / cnt[gr][:, None]; cv |= gr
yy, xx = np.mgrid[0:CH_, 0:CW]
def to_px(x, z): return ((x - X0) / (X1 - X0) * CW, (Z1 - z) / (Z1 - Z0) * CH_)


def blobs(mask):
    lab = np.zeros(mask.shape, int); out = []
    for sy, sx in zip(*np.nonzero(mask)):
        if lab[sy, sx]: continue
        q = deque([(sy, sx)]); lab[sy, sx] = len(out) + 1; pts = []
        while q:
            a_, b_ = q.popleft(); pts.append((a_, b_))
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c_, d_ = a_ + da, b_ + db
                if 0 <= c_ < mask.shape[0] and 0 <= d_ < mask.shape[1] and mask[c_, d_] and not lab[c_, d_]:
                    lab[c_, d_] = len(out) + 1; q.append((c_, d_))
        out.append(np.array(pts))
    return sorted(out, key=len, reverse=True)


ink = np.array(CFG['repaint']['colors']['eyes'], np.float32) / 255
dist = np.linalg.norm(cell - ink, axis=2)
ex0, ex1 = to_px(FC['eye_x'][0], 0)[0], to_px(FC['eye_x'][1], 0)[0]; ez1, ez0 = to_px(0, FC['eye_z'][0])[1], to_px(0, FC['eye_z'][1])[1]
EB = []
# eye_boxes = [[x0, z0, x1, z1], ...] m（くま 2026-11-30）: 生成の絵に目が無い形（顔を消した絵から作った形）は、描く目の箱を設定で決める
if FC.get('eye_boxes'):
    for x0_, z0_, x1_, z1_ in FC['eye_boxes']:
        pa, pb = to_px(x0_, z1_), to_px(x1_, z0_); EB.append([int(pa[1]), int(pa[0]), int(pb[1]), int(pb[0])])
for sg in (() if FC.get('eye_boxes') else (-1, 1)):   # 画像の左 = キャラの右（x が小さい方）
    xa, xb = (CW / 2 - (ex1 - CW / 2), CW / 2 - (ex0 - CW / 2)) if sg < 0 else (ex0, ex1)
    zone = (xx > xa) & (xx < xb) & (yy > ez0) & (yy < ez1)
    b = blobs((dist < FC['eye_t']) & zone)[0]
    EB.append([int(b[:, 0].min()), int(b[:, 1].min()), int(b[:, 0].max()), int(b[:, 1].max())])
LOG['eyes'] = EB
if os.environ.get('PREVIEW'):
    pv = cell.copy()
    for r0, c0, r1, c1 in EB: pv[r0, c0:c1 + 1] = pv[r1, c0:c1 + 1] = pv[r0:r1 + 1, c0] = pv[r0:r1 + 1, c1] = (1, 0, 0)
    im = bpy.data.images.new('pv', CW, CH_, alpha=False); im.pixels.foreach_set(np.dstack([pv, np.ones((CH_, CW))])[::-1].astype(np.float32).ravel())
    im.filepath_raw = wpath('face-cell0.png'); im.file_format = 'PNG'; im.save()
    print('STAGE4PV', json.dumps(LOG)); sys.exit(0)


def erase(img, box, pad):
    r0, c0, r1, c1 = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
    R = img[r0 - 1:r1 + 2, c0 - 1:c1 + 2].copy()
    t = np.linspace(0, 1, R.shape[0])[:, None, None]; R[1:-1, 1:-1] = (R[0:1] * (1 - t) + R[-1:] * t)[1:-1, 1:-1]
    for _ in range(3000): R[1:-1, 1:-1] = (R[:-2, 1:-1] + R[2:, 1:-1] + R[1:-1, :-2] + R[1:-1, 2:]) / 4
    out = img.copy(); out[r0:r1 + 1, c0:c1 + 1] = R[1:-1, 1:-1]; return out


def stroke(img, pts, th, col):
    pts = np.array(pts, np.float64); r0 = int(pts[:, 0].min() - th - 2); r1 = int(pts[:, 0].max() + th + 3)
    c0 = int(pts[:, 1].min() - th - 2); c1 = int(pts[:, 1].max() + th + 3)
    Y, X = np.mgrid[r0:r1, c0:c1] + 0.5; d = np.full(Y.shape, 1e9)
    for (ya, xa), (yb, xb) in zip(pts[:-1], pts[1:]):
        vx, vy = xb - xa, yb - ya; L2 = vx * vx + vy * vy
        t_ = np.clip(((X - xa) * vx + (Y - ya) * vy) / max(L2, 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(X - xa - t_ * vx, Y - ya - t_ * vy))
    a = np.clip(th / 2 - d + 0.5, 0, 1)[:, :, None]; out = img.copy()
    out[r0:r1, c0:c1] = out[r0:r1, c0:c1] * (1 - a) + col * a; return out


def arc(box, yfrac, hfrac, up):
    r0, c0, r1, c1 = box; h, w = r1 - r0, c1 - c0
    xs = np.linspace(c0 + w * 0.08, c1 - w * 0.08, 24); sn = np.sin(np.pi * (xs - xs[0]) / (xs[-1] - xs[0]))
    ys = r0 + h * yfrac + (-1 if up else 1) * h * hfrac * sn
    return list(zip(ys, xs))


PAD = FC['erase_pad']; th = max(2.5, (EB[0][2] - EB[0][0]) * FC['line_w'])
nose_c = np.array(CFG['repaint']['colors']['nose'], np.float32) / 255
# 鼻と口の箱: 暗いところを少し太らせて（生成の絵の切れ目をつなぐ）かたまりにし、上 = 鼻・下 = 口
mx0, mx1 = to_px(-FC['mouth_x'], 0)[0], to_px(FC['mouth_x'], 0)[0]; nz0 = to_px(0, FC['nose_z'])[1]; mz1 = to_px(0, FC['mouth_z'][0])[1]
dark = (np.linalg.norm(cell - nose_c, axis=2) < FC['mouth_t']) & (xx > mx0) & (xx < mx1) & (yy > nz0) & (yy < mz1)
R_ = FC['join_px']; fat = dark.copy()
for dy in range(-R_, R_ + 1):
    for dx in range(-R_, R_ + 1):
        if dy * dy + dx * dx <= R_ * R_: fat |= np.roll(np.roll(dark, dy, 0), dx, 1)
bl = sorted([b for b in blobs(fat) if (dark[b[:, 0], b[:, 1]]).sum() > 30], key=lambda b: b[:, 0].mean())
def bbox(b):
    b = b[dark[b[:, 0], b[:, 1]]]; return [int(b[:, 0].min()), int(b[:, 1].min()), int(b[:, 0].max()), int(b[:, 1].max())]
NB, MB = (bbox(bl[0]), bbox(bl[-1])) if bl else (None, None); LOG['nose_old'] = NB; LOG['mouth'] = MB; LOG['nose_mouth_blobs'] = len(bl)
# 口の箱を設定で決める（生成の絵で口が薄く、暗いかたまりが鼻だけのキャラ。くま 2026-11-26）: face.mouth_box = [上の z, 下の z, 半幅 x]（m、中心は鼻の cx）
if 'mouth_box' in FC:
    mzt, mzb, mhw = FC['mouth_box']; mcx = to_px(FC['nose']['cx'], 0)[0]; mhp = mhw * CW / (X1 - X0)
    MB = [int(to_px(0, mzt)[1]), int(mcx - mhp), int(to_px(0, mzb)[1]), int(mcx + mhp)]; LOG['mouth'] = MB
# 描く鼻の形 = 形（メッシュ）の鼻の盛り上がり（上と横の壁まで含めて覆う。壁が明るいと斜めから輪に見えるため）。config face.nose（模型の x・z、m）
ncx = to_px(NS['cx'], 0)[0]
NPOLY = [(to_px(0, NS['top_z'])[1], ncx - NS['top_hw'] * CW / (X1 - X0)), (to_px(0, NS['top_z'])[1], ncx + NS['top_hw'] * CW / (X1 - X0)),
         (to_px(0, NS['mid_z'])[1], ncx + NS['mid_hw'] * CW / (X1 - X0)), (to_px(0, NS['tip_z'])[1], ncx),
         (to_px(0, NS['mid_z'])[1], ncx - NS['mid_hw'] * CW / (X1 - X0))]
NBOX = [int(min(p[0] for p in NPOLY)) - 1, int(min(p[1] for p in NPOLY)) - 1, int(max(p[0] for p in NPOLY)) + 1, int(max(p[1] for p in NPOLY)) + 1]
LOG['nose'] = NBOX


def fill(img, cov, col):
    return img * (1 - cov[:, :, None]) + col * cov[:, :, None]


def ellipse(cy, cx, ay, ax):
    e = np.sqrt(((xx + 0.5 - cx) / ax) ** 2 + ((yy + 0.5 - cy) / ay) ** 2); return np.clip((1 - e) * min(ax, ay) + 0.5, 0, 1)


def seg_d(P, A, B):
    v = B - A; t_ = np.clip(((P[..., 0] - A[0]) * v[0] + (P[..., 1] - A[1]) * v[1]) / (v @ v), 0, 1)
    return np.hypot(P[..., 0] - A[0] - t_ * v[0], P[..., 1] - A[1] - t_ * v[1])


def erase_mask(img, mask, n=3000):
    """mask の画素だけを、まわり（mask の外）の色からならす（ラプラスの式）。箱の角や切り口ができないので、まわりへ滑らかにつながる"""
    out = img.copy(); m = mask.copy(); m[0] = m[-1] = m[:, 0] = m[:, -1] = False
    ring = np.zeros_like(m)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): ring |= np.roll(np.roll(m, dy, 0), dx, 1)
    out[m] = out[ring & ~m].mean(0)
    for _ in range(n):
        avg = (np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 4; out[m] = avg[m]
    return out


def round_poly(T, r):
    """角の丸い凸の多角形（T: 点 (行, 列) の並び、r: 角の丸みの半径）。辺を r だけ内へ寄せた多角形から r の距離までを塗る"""
    T = np.array(T, np.float64); n = len(T); c = T.mean(0); L = []
    for i in range(n):
        a, b = T[i], T[(i + 1) % n]; d = (b - a) / np.linalg.norm(b - a); nn = np.array([-d[1], d[0]])
        if (c - a) @ nn < 0: nn = -nn
        L.append((a + nn * r, d))
    Ti = []
    for i in range(n):
        (p1, d1), (p2, d2) = L[i - 1], L[i]
        t = np.linalg.solve(np.array([d1, -d2]).T, p2 - p1)[0]; Ti.append(p1 + d1 * t)
    Ti = np.array(Ti); P = np.dstack([yy + 0.5, xx + 0.5])
    d = np.min([seg_d(P, Ti[i], Ti[(i + 1) % n]) for i in range(n)], 0)
    cc = Ti.mean(0); ins = np.ones(d.shape, bool)
    for i in range(n):
        a, b = Ti[i], Ti[(i + 1) % n]; cr = lambda q0, q1: (b[1] - a[1]) * (q0 - a[0]) - (b[0] - a[0]) * (q1 - a[1])
        ins &= np.sign(cr(P[..., 0], P[..., 1])) == np.sign(cr(cc[0], cc[1]))
    d = np.where(ins, 0, d); return np.clip(r - d + 0.5, 0, 1)


def round_tri(T, r):
    """角の丸い三角（T: 3 点 (行, 列)、r: 角の丸みの半径）。内心へ縮めた三角から r の距離までを塗る"""
    T = np.array(T, np.float64); L = np.array([np.linalg.norm(T[(i + 1) % 3] - T[(i + 2) % 3]) for i in range(3)])
    I = (L[:, None] * T).sum(0) / L.sum(); s_ = L.sum() / 2; area = abs(np.cross(T[1] - T[0], T[2] - T[0])) / 2; rho = area / s_
    Ti = I + (T - I) * max(rho - r, 0.5) / rho
    P = np.dstack([yy + 0.5, xx + 0.5]); d = np.minimum(np.minimum(seg_d(P, Ti[0], Ti[1]), seg_d(P, Ti[1], Ti[2])), seg_d(P, Ti[2], Ti[0]))
    sg = [np.sign((Ti[(i + 1) % 3][1] - Ti[i][1]) * (P[..., 0] - Ti[i][0]) - (Ti[(i + 1) % 3][0] - Ti[i][0]) * (P[..., 1] - Ti[i][1])) for i in range(3)]
    ins = ((sg[0] >= 0) & (sg[1] >= 0) & (sg[2] >= 0)) | ((sg[0] <= 0) & (sg[1] <= 0) & (sg[2] <= 0))
    d = np.where(ins, 0, d); return np.clip(r - d + 0.5, 0, 1)


# 地: 目・鼻・口の跡を消す（箱のまわりの色から中をならす）
bare = cell
for b in EB: bare = erase(bare, b, PAD)
bare = erase(bare, MB, PAD)
# 生成の絵の鼻は、暗いところを太らせた形だけをまわりの色からならす（箱でならすと、箱の上の明るい帯が中へ広がって輪に見えた。2026-11-26）
nmask = np.zeros((CH_, CW), bool)
if bl: nmask[bl[0][:, 0], bl[0][:, 1]] = True
nm0 = nmask.copy()
for dy in range(-PAD, PAD + 1):
    for dx in range(-PAD, PAD + 1):
        if dy * dy + dx * dx <= PAD * PAD: nmask |= np.roll(np.roll(nm0, dy, 0), dx, 1)
bare = erase_mask(bare, nmask)
# 鼻（形の盛り上がりに合わせた、角の丸い逆の五角形）と口（ω の滑らかな線）を描く。どのこまも同じ
# 鼻の形: 既定は角の丸い逆の五角形（しば）。face.nose.shape = 'oval' なら横長のだ円（くま: 元の絵の鼻。2026-11-26）。色は face.nose_color（無ければ区分けの鼻の色）
k_ = CW / (X1 - X0)
nose_draw = np.array(FC.get('nose_color', CFG['repaint']['colors']['nose']), np.float32) / 255
mouth_c = np.array(FC.get('mouth_color', CFG['repaint']['colors']['nose']), np.float32) / 255
# 口元の明るい所（face.muzzle があれば）: ふちをぼかしただ円を、鼻と口の下に敷く（くま 2026-11-26）
if 'muzzle' in FC:
    M_ = FC['muzzle']
    e_ = np.sqrt(((xx + 0.5 - to_px(NS['cx'], 0)[0]) / (M_['hw'] * k_)) ** 2 + ((yy + 0.5 - to_px(0, M_['cz'])[1]) / (M_['hh'] * k_)) ** 2)
    bare = fill(bare, np.clip((1 - e_) / M_.get('soft', 0.35), 0, 1) * M_.get('alpha', 0.8), np.array(M_['color'], np.float32) / 255)
# ほほ（face.blush があれば）: ふちのぼけた丸いピンクを描く（生成の色のまだらな形を写さない。くま 2026-11-26）
if 'blush' in FC:
    B_ = FC['blush']
    for cx_, cz_, rx_, rz_ in B_['spots']:
        e_ = np.sqrt(((xx + 0.5 - to_px(cx_, 0)[0]) / (rx_ * k_)) ** 2 + ((yy + 0.5 - to_px(0, cz_)[1]) / (rz_ * k_)) ** 2)
        bare = fill(bare, np.clip((1 - e_) / B_.get('soft', 0.6), 0, 1) * B_.get('alpha', 0.8), np.array(B_['color'], np.float32) / 255)
if NS.get('shape') == 'oval':
    ncov = ellipse(to_px(0, NS['cz'])[1], to_px(NS['cx'], 0)[0], NS['hh'] * k_, NS['hw'] * k_)
else:
    ncov = round_poly(NPOLY, NS['round'] * k_)
face = bare if FC.get('ref_marks') else fill(bare, ncov, nose_draw)
mh_, mw_ = MB[2] - MB[0] + 1, MB[3] - MB[1] + 1; tm = th * FC['mouth_w']
us = np.linspace(0, 1, 49); mxs = MB[1] + tm / 2 + (mw_ - tm) * us; mys = MB[0] + tm / 2 + (mh_ - tm) * np.abs(np.sin(2 * np.pi * us))
face = face if FC.get('ref_marks') else stroke(face, list(zip(mys, mxs)), tm, mouth_c)
# 元の絵の画素を使う（くま 2026-11-30 リーダー決定: 目・鼻・口を手で描かず、キャラ自身の元の絵から切り抜く）
# ref_img = 元の絵（キャラのフォルダから）。ref_eyes = [[x0, y0, x1, y1] 元の絵の画素, ...]（eye_boxes と同じ順。左右を写し替えない）:
#   箱に内接するだ円（ref_feather 画素ぼかす）で切り抜き、目の箱の大きさにして こま 0 に貼る（半分とじは こま 0 の下を使う）。
# ref_marks = [{px: [x0, y0, x1, y1], to: [x0, z0, x1, z1] m}, ...]: 鼻・口のように地より暗い印を、まわりとの暗さの差を透明度にして貼る（どのこまも）
REFI = None
if FC.get('ref_img'):
    REFI = load_png(os.path.join(CH, FC['ref_img']))[::-1, :, :3].copy()
def ref_resample(img, box, h_, w_):
    x0_, y0_, x1_, y1_ = box; ys_ = y0_ + (np.arange(h_) + 0.5) / h_ * (y1_ - y0_ + 1) - 0.5; xs_ = x0_ + (np.arange(w_) + 0.5) / w_ * (x1_ - x0_ + 1) - 0.5
    yi = np.clip(np.floor(ys_).astype(int), 0, img.shape[0] - 2); xi = np.clip(np.floor(xs_).astype(int), 0, img.shape[1] - 2); fy = (ys_ - yi)[:, None, None]; fx = (xs_ - xi)[None, :, None]
    g = lambda a, b: img[a][:, b]
    return (g(yi, xi) * (1 - fx) + g(yi, xi + 1) * fx) * (1 - fy) + (g(yi + 1, xi) * (1 - fx) + g(yi + 1, xi + 1) * fx) * fy
if REFI is not None and FC.get('ref_marks'):
    for mk in FC['ref_marks']:
        x0_, y0_, x1_, y1_ = mk['px']; crop = REFI[y0_:y1_ + 1, x0_:x1_ + 1]; lum = crop.mean(2)
        border = np.concatenate([lum[0], lum[-1], lum[:, 0], lum[:, -1]]); bgl = np.median(border); mkl = np.percentile(lum, 3)
        al = np.clip((bgl - lum) / max(bgl - mkl, 1e-3) * mk.get('gain', 1.15), 0, 1)
        if mk.get('floor'): al = np.clip((al - mk['floor']) / (1 - mk['floor']), 0, 1)   # しば 2026-12-01: 地のゆるい陰（あごへ暗くなる）を透明にする。無ければ今までどおり
        pa_, pb_ = to_px(mk['to'][0], mk['to'][3]), to_px(mk['to'][2], mk['to'][1])
        r0_, c0_, r1_, c1_ = int(round(pa_[1])), int(round(pa_[0])), int(round(pb_[1])), int(round(pb_[0]))
        src = np.dstack([crop, al])
        rs_ = ref_resample(src, [0, 0, crop.shape[1] - 1, crop.shape[0] - 1], r1_ - r0_ + 1, c1_ - c0_ + 1)
        a_ = rs_[:, :, 3:4]; colr = np.array(mk['color'], np.float32) / 255 if 'color' in mk else rs_[:, :, :3]
        face[r0_:r1_ + 1, c0_:c1_ + 1] = face[r0_:r1_ + 1, c0_:c1_ + 1] * (1 - a_) + colr * a_
# 目（ふつう）: こげ茶のだ円＋白い丸の光（config face.shine = [右へ, 下へ, 半径]、目の幅に対する割合。両目で同じ向き）
shine_c = np.array(CFG['repaint']['colors']['shine'], np.float32) / 255
cell0 = face.copy()
if REFI is not None and FC.get('ref_eyes'):
    FE = FC.get('ref_feather', 1.5)
    for (r0, c0, r1, c1), (x0_, y0_, x1_, y1_) in zip(EB, FC['ref_eyes']):
        crop = REFI[y0_:y1_ + 1, x0_:x1_ + 1]; hh_, ww_ = crop.shape[:2]
        gy, gx = np.mgrid[0:hh_, 0:ww_] + 0.5; ax_, ay_ = ww_ / 2, hh_ / 2
        e_ = np.sqrt(((gx - ax_) / ax_) ** 2 + ((gy - ay_) / ay_) ** 2); dpx = (1 - e_) * min(ax_, ay_)
        al = np.clip(dpx / FE + 0.5, 0, 1)
        rs_ = ref_resample(np.dstack([crop, al]), [0, 0, ww_ - 1, hh_ - 1], r1 - r0 + 1, c1 - c0 + 1)
        a_ = rs_[:, :, 3:4]; cell0[r0:r1 + 1, c0:c1 + 1] = cell0[r0:r1 + 1, c0:c1 + 1] * (1 - a_) + rs_[:, :, :3] * a_
for r0, c0, r1, c1 in ([] if (REFI is not None and FC.get('ref_eyes')) else EB):
    ay, ax = (r1 - r0 + 1) / 2, (c1 - c0 + 1) / 2; cy, cx = r0 + ay, c0 + ax
    ecov = ellipse(cy, cx, ay, ax); ecol = ink
    # eye_lower = {color, from, to}（くま 2026-11-30 元の絵）: 目の下の方を明るい茶へ縦にぼかす（from・to = 目の高さに対する割合、上から）
    if 'eye_lower' in FC:
        EL = FC['eye_lower']; tt = sstep((yy + 0.5 - (r0 + EL['from'] * 2 * ay)) / ((EL['to'] - EL['from']) * 2 * ay))[:, :, None]
        ecol = ink * (1 - tt) + np.array(EL['color'], np.float32) / 255 * tt
    cell0 = fill(cell0, ecov, ecol)
    # shine の 1 つ = [右へ, 下へ, 半径] か [右へ, 下へ, 横の半径, 縦の半径, ふちのぼかし(割合), 濃さ]（目の幅に対する割合）
    for sh in FC['shine']:
        dx_, dy_ = sh[0], sh[1]; rx_ = sh[2]; ry_ = sh[3] if len(sh) > 3 else sh[2]
        sc = ellipse(cy + dy_ * 2 * ax, cx + dx_ * 2 * ax, ry_ * 2 * ax, rx_ * 2 * ax)
        if len(sh) > 4:
            e2 = np.sqrt(((xx + 0.5 - (cx + dx_ * 2 * ax)) / (rx_ * 2 * ax)) ** 2 + ((yy + 0.5 - (cy + dy_ * 2 * ax)) / (ry_ * 2 * ax)) ** 2)
            sc = np.clip((1 - e2) / sh[4], 0, 1) * (sh[5] if len(sh) > 5 else 1)
        cell0 = fill(cell0, sc, shine_c)
# 1 半分とじ: 目の下半分だけ残して、切り口にまぶたの線
half = face.copy()
for r0, c0, r1, c1 in EB:
    mid = int(r0 + (r1 - r0) * FC['half_cut']); half[mid:r1 + PAD + 1, c0 - PAD:c1 + PAD + 1] = cell0[mid:r1 + PAD + 1, c0 - PAD:c1 + PAD + 1]
    if FC.get('ref_eyes'):   # 元の絵の目（くま 2026-11-30）: まぶたの弧の下まで目を残す（まっすぐな切り口と弧のあいだに地の色のすじが出たため）
        top_ = int(mid - (r1 - r0) * 0.06) - 1
        xa_, xb_ = c0 + (c1 - c0) * 0.08, c1 - (c1 - c0) * 0.08   # arc() と同じ弧
        ay_ = (r0 + (r1 - r0) * FC['half_cut']) - (r1 - r0) * 0.06 * np.sin(np.pi * np.clip((xx - xa_) / (xb_ - xa_), 0, 1))
        blk = (yy >= top_) & (yy < mid) & (xx >= c0 - PAD) & (xx <= c1 + PAD); bel = blk & (yy + 0.5 >= ay_)
        half[bel] = cell0[bel]
    half = stroke(half, arc((r0, c0, r1, c1), FC['half_cut'], 0.06, True), th, ink)
# 2 とじ: 下向きの弧
closed = face.copy()
for b in EB: closed = stroke(closed, arc(b, FC['closed_y'], FC['closed_h'], False), th, ink)
# 3 うれしい: 上向きの弧 ∩ ＋口を少し開ける（仮）
happy = face.copy()
for b in EB: happy = stroke(happy, arc(b, FC['happy_y'], FC['happy_h'], True), th * 1.15, ink)
mcx = (MB[1] + MB[3]) / 2; mw = (MB[3] - MB[1]) * FC['open_w']; mtop = MB[0] + (MB[2] - MB[0]) * FC['open_top']; mh = mw * FC['open_h']
e = ((xx + 0.5 - mcx) / (mw / 2)) ** 2 + ((yy + 0.5 - mtop) / mh) ** 2
inside = np.clip((1 - e) * mh / 2, 0, 1) * (yy + 0.5 >= mtop)
tongue = np.array(FC['tongue'], np.float32) / 255
et = ((xx + 0.5 - mcx) / (mw * 0.3)) ** 2 + ((yy + 0.5 - (mtop + mh)) / (mh * 0.55)) ** 2
mcol = np.where((et < 1)[:, :, None], tongue, mouth_c)
# happy_open = false（くま 2026-11-30 オーナー「口の開け方がきもい」）: うれしい顔でも口を開けず、ふつうの顔と同じ口（元の絵の ω）のまま
if FC.get('happy_open', True): happy = happy * (1 - inside[:, :, None]) + mcol * inside[:, :, None]
OPEN = [int(mtop) - 1, int(mcx - mw / 2) - 1, int(mtop + mh) + 2, int(mcx + mw / 2) + 2]; LOG['mouth_open'] = OPEN
# 目・口の箱の外が こま 0 と同じか（1 画素も違わない）
keep = np.ones((CH_, CW), bool)
for r0, c0, r1, c1 in EB: keep[r0 - PAD - 1:r1 + PAD + 2, c0 - PAD - 1:c1 + PAD + 2] = False
keep3 = keep.copy(); keep3[OPEN[0]:OPEN[2] + 1, OPEN[1]:OPEN[3] + 1] = False
for i, (img, k) in enumerate(((half, keep), (closed, keep), (happy, keep3)), 1):
    LOG[f'cell{i}_changed_outside'] = int((np.abs(img - cell0).max(2)[k] > 0).sum())
keep0 = keep.copy(); keep0 &= ~nmask
for b in (NBOX, MB): keep0[b[0] - PAD - 1:b[2] + PAD + 2, b[1] - PAD - 1:b[3] + PAD + 2] = False
LOG['cell0_changed_outside_vs_body'] = int((np.abs(cell0 - cell).max(2)[keep0] > 0).sum())
atlas = np.clip(np.concatenate([cell0, half, closed, happy], 1), 0, 1)
aimg = bpy.data.images.new('face4', CW * 4, CH_, alpha=False)
aimg.pixels.foreach_set(np.dstack([atlas, np.ones((CH_, CW * 4))])[::-1].astype(np.float32).ravel())
aimg.filepath_raw = wpath('face4.png'); aimg.file_format = 'PNG'; aimg.save(); aimg.pack()
fmat = bpy.data.materials.new('face'); fmat.use_nodes = True
bsdf = fmat.node_tree.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.9
tn = fmat.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = aimg; tn.interpolation = 'Linear'; tn.extension = 'EXTEND'
fmat.node_tree.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
me.materials.append(fmat); fi = len(me.materials) - 1
uvd = me.uv_layers.active.data
for f in np.nonzero(sel)[0]:
    p = me.polygons[int(f)]; p.material_index = fi
    for li in p.loop_indices:
        co = me.vertices[me.loops[li].vertex_index].co
        uvd[li].uv = (((co.x - X0) / (X1 - X0)) / 4, (co.z - Z0) / (Z1 - Z0))
# erase_gen_eyes = [[cx, cz, rx, rz], ...] m（くま 2026-11-30）: 体の絵（生成の色）の目の所を毛の色で塗る。顔の材質から外れた
# 目のふちの三角形に生成の暗い目が残り、斜めから筋に見えたため（生成の色は使わない・描いた顔の目だけが目）。毛の色 = だ円の 1〜1.4 倍の輪の画素の中央値。
# 無ければ何もしない（しばは変わらない）
if FC.get('erase_gen_eyes'):
    TXa = pixels(timg); TUV = UV * np.array([TW, TH])
    def tri_px(f, pad=1.5):
        a, b, c = TUV[f]; x0_, y0_ = np.floor(np.minimum(np.minimum(a, b), c) - pad).astype(int); x1_, y1_ = np.ceil(np.maximum(np.maximum(a, b), c) + pad).astype(int)
        xs_, ys_ = np.meshgrid(np.arange(max(x0_, 0), min(x1_ + 1, TW)), np.arange(max(y0_, 0), min(y1_ + 1, TH)))
        P_ = np.stack([xs_.ravel() + 0.5, ys_.ravel() + 0.5], 1); e = [(a, b), (b, c), (c, a)]
        ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); sg = 1 if ar >= 0 else -1; ok = np.ones(len(P_), bool)
        for p0, p1 in e:
            d = p1 - p0; L_ = max(np.hypot(*d), 1e-9); ok &= sg * (d[0] * (P_[:, 1] - p0[1]) - d[1] * (P_[:, 0] - p0[0])) / L_ > -pad
        return ys_.ravel()[ok], xs_.ravel()[ok]
    nE = 0
    for cx_, cz_, rx_, rz_ in FC['erase_gen_eyes']:
        rr = np.sqrt(((FCn[:, 0] - cx_) / rx_) ** 2 + ((FCn[:, 2] - cz_) / rz_) ** 2); fr = (FCn[:, 1] < 0) & (hw[TRI] > 0.999).all(1)
        ringc = [TXa[tri_px(f, 0)][:, :3] for f in np.nonzero(fr & (rr > 1) & (rr < 1.4))[0]]
        fur = np.median(np.concatenate([q for q in ringc if len(q)]), 0) if ringc else np.array(CFG['repaint']['colors']['fur']) / 255
        for f in np.nonzero(fr & (rr <= 1))[0]:
            yy, xx = tri_px(f); TXa[yy, xx, :3] = fur; nE += 1
        LOG.setdefault('erase_gen_eyes_fur', []).append([round(float(v) * 255) for v in fur])
    LOG['erase_gen_eyes_faces'] = nE
    timg.pixels.foreach_set(TXa.astype(np.float32).ravel()); timg.update()
    if timg.packed_file: timg.pack()
save('stage4.blend')
dump(LOG, wpath('stage4-log.json'))
print('STAGE4', json.dumps(LOG))
