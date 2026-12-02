# キリン v2: 毛のグラデーション（parts.md 14・3.1、リーダーの決め「測った色どうしをつなぐ頂点色のなだらかな色の移り」）。
# ① 体（材質 0）の UV を作り直す（v2/cut.py でふさいだ面にも正しい色を置くため。smart project）
# ② 控えの点（v2/anchors.py が元の立ち絵の決めた点で測った色）を、その絵の向きから体へ光線を当てて 3D の点にする
# ③ 点ごとの色 = 控えの点の色を、3D の距離のガウスの重みで混ぜた色（OKLab で混ぜる = ミントとピンクの間が灰色ににごらない）。
#    左右は鏡うつしにしない（絵のまま）。形の陰（AO）を薄く掛ける
# ④ 点の色を三角の中でなめらかにつないで（重心の座標）体の絵（2048px）に描く。絵の画素は写さない
# 入力 = work/stage3-cut.blend。出力 = work/stage3.blend（この後 stage4.py）。使い方: blender -b -P scripts/v2/tint.py -- config.json
import os, sys
sys.path.insert(0, '/home/otosa/mogumo-go/art/characters/_animal2/scripts')
from a2 import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector

LOG = {}
TC = CFG['tint']
bpy.ops.wm.open_mainfile(filepath=wpath('stage3-cut.blend'))
ob = bpy.data.objects['avatar']; me = ob.data
# ① UV（体の材質の面だけ。この時点で材質は体だけ）
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.047, island_margin=0.012, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode='OBJECT')
V, NV, TRI = mesh_arrays(me); nv = len(V)
BVH = BVHTree.FromPolygons([Vector(p) for p in V.tolist()], TRI.tolist())
# ② 控えの点
AN = json.load(open(wpath('v2-anchors.json'))); IB = TC['img_box']
lo, hi = V.min(0), V.max(0)
pts, cols, names = [], [], []
for a in AN:
    b = IB[a['view']]; c, r = a['col'], a['row']
    z = (b['bottom'] - r) / (b['bottom'] - b['top'])
    u = (c - b['left']) / (b['right'] - b['left'])
    if a['view'] == 'front': o = Vector((lo[0] + u * (hi[0] - lo[0]), -2.0, z)); d = Vector((0, 1.0, 0))
    elif a['view'] == 'back': o = Vector((hi[0] - u * (hi[0] - lo[0]), 2.0, z)); d = Vector((0, -1.0, 0))
    else: o = Vector((-2.0, hi[1] - u * (hi[1] - lo[1]), z)); d = Vector((1.0, 0, 0))   # よこの絵 = キャラの右（−x）から、前（−y）が絵の右
    h = BVH.ray_cast(o, d, 5.0)
    if h[0] is None: LOG.setdefault('missed', []).append(a['name']); continue
    pts.append(np.array(h[0])); cols.append(np.array(a['rgb'], float) / 255); names.append(a['name'])
for x in TC.get('extra', []):   # 見えない所（キャラの左がわ）の点: 決めた場所（x, y, z）にいちばん近い体の面
    q = BVH.find_nearest(Vector(x['p']))[0]; pts.append(np.array(q)); cols.append(np.array([int(x['hex'][i:i + 2], 16) for i in (0, 2, 4)], float) / 255); names.append(x['name'])
P = np.array(pts); C = np.array(cols)
LOG['anchors'] = {n: np.round(p, 3).tolist() for n, p in zip(names, P)}
# ③ OKLab で混ぜる
def srgb2lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def lin2srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.7827717662, -0.8086757660]])
def to_lab(c): return np.cbrt(srgb2lin(c) @ M1.T) @ M2.T
def from_lab(L): lms = (L @ np.linalg.inv(M2).T) ** 3; return lin2srgb(lms @ np.linalg.inv(M1).T)
LAB = to_lab(C)
SG = TC['sigma']
D2 = ((V[:, None, :] - P[None, :, :]) ** 2).sum(-1)
Wg = np.exp(-D2 / (2 * SG * SG)) + 1e-12
vlab = (Wg @ LAB) / Wg.sum(1)[:, None]
vcol = from_lab(vlab)
# 形の陰（AO、うすく）: 上半球へ 24 本の光線
rng = np.random.default_rng(3); DIRS = rng.normal(size=(24, 3)); DIRS /= np.linalg.norm(DIRS, axis=1)[:, None]
ao = np.ones(nv)
for i in range(nv):
    n_ = NV[i]; occ = 0.0; cnt = 0
    for d in DIRS:
        if d @ n_ <= 0.05: d = -d
        hh = BVH.ray_cast(Vector((V[i] + n_ * 0.002).tolist()), Vector(d.tolist()), TC['ao_dist'])
        cnt += 1
        if hh[0] is not None: occ += 1 - hh[3] / TC['ao_dist']
    ao[i] = 1 - occ / cnt
nbr, E = vneighbors(me)
for _ in range(3): ao = 0.5 * ao + 0.5 * np.array([ao[nb].mean() if nb else ao[i] for i, nb in enumerate(nbr)])
vcol = vcol * (1 - TC['ao_strength'] * (1 - ao))[:, None]
LOG['ao_pct_1_50'] = [round(float(np.percentile(ao, 1)), 3), round(float(np.percentile(ao, 50)), 3)]
# ④ 絵に描く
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
        # 細い三角でも画素が抜けないよう、三角のふちから 1.5 画素までを入れる（抜けた画素はとなりの島の色になり、島のさかいに白っぽいぎざぎざが出た）
        ar2 = abs(den); e0 = np.hypot(bx - cx_, by - cy_); e1 = np.hypot(cx_ - ax_, cy_ - ay); e2 = np.hypot(ax_ - bx, ay - by)
        t0, t1, t2 = 1.5 * e0 / ar2, 1.5 * e1 / ar2, 1.5 * e2 / ar2
        ins = (w0 >= -t0) & (w1 >= -t1) & (w2 >= -t2)
        fid[y0:y1, x0:x1][ins] = f
        bar[y0:y1, x0:x1][ins] = np.clip(np.stack([w0, w1, w2], -1)[ins], 0, 1)
    return fid, bar
def dilate_fill(rgb, cov, maxit=300):
    rgb = rgb.copy(); cov = cov.copy()
    for _ in range(maxit):
        if cov.all(): break
        m_ = cov.astype(np.float32); acc = np.zeros_like(rgb); cnt = np.zeros_like(m_)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            acc += np.roll(np.roll(rgb * m_[:, :, None], dy, 0), dx, 1); cnt += np.roll(np.roll(m_, dy, 0), dx, 1)
        g_ = (~cov) & (cnt > 0); rgb[g_] = acc[g_] / cnt[g_][:, None]; cov |= g_
    if not cov.all(): rgb[~cov] = rgb[cov].mean(0)
    return rgb
img = tex_of(ob); W = H = TC['tex']
UVa = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', UVa); UVa = UVa.reshape(-1, 3, 2)
fid, bar = raster(range(len(TRI)), UVa * [W, H], W, H)
cov = fid >= 0; F = fid[cov]; Bc = bar[cov]; Bc /= np.maximum(Bc.sum(1, keepdims=True), 1e-6)
out = np.zeros((H, W, 3), np.float32); out[cov] = (vcol[TRI[F]] * Bc[:, :, None]).sum(1)
out = dilate_fill(out, cov)
new = bpy.data.images.new('body', W, H, alpha=True)
px = np.ones((H, W, 4), np.float32); px[..., :3] = out; new.pixels.foreach_set(px.ravel()); new.update()
new.filepath_raw = wpath('body-v2.png'); new.file_format = 'PNG'; new.save(); new.pack()
for m in me.materials:
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image == img: n.image = new
if img.users == 0: bpy.data.images.remove(img)
new.name = 'body'
LOG['tex'] = [W, H]; LOG['covered'] = round(float(cov.mean()), 3)
save('stage3.blend')
dump(LOG, wpath('v2-tint-log.json')); print('TINT', json.dumps({k: v for k, v in LOG.items() if k != 'anchors'}))
