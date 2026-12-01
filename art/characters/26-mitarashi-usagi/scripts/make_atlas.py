# うさぎ v1: 絵を貼る部品（デカール）の絵の 1 枚（1024px、256px のマス 4×4。ねこの make_atlas.py と同じ形）。投影しない平らな絵。
# 0 手の肉球（大 1・小 3）・1 足の肉球（小 3）・2 星の顔（点 2 つ＋小さな笑い）・3 たれのつや（白いだ円）・
# 4 リボンの地（茶 #b06743 にうすい茶のしま #e9a277 2 本、ふちに濃い茶 #8a4a2b。不透明）・5 ファスナーの歯（紫の点の列）・6 星のワッペン（星＋ふち）
# 色は parts.md の hex。透明度は 0/1 に近い形（アプリは alphaTest で切る）。
# 使い方: blender -b -P scripts/make_atlas.py -- config.json   → work/decal-atlas.png
import os, sys
sys.path.insert(0, '/home/otosa/mogumo-go/art/characters/_animal2/scripts')
from a2 import *

T = 256; N = 4
A = np.zeros((T * N, T * N, 4), np.float32)   # 行 0 = 下（Blender の画素と同じ）
def hexc(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
def put(k, tile):
    r_, c_ = divmod(k, N); A[r_ * T:(r_ + 1) * T, c_ * T:(c_ + 1) * T] = tile
yy, xx = np.mgrid[0:T, 0:T] + 0.5   # yy = 下からの行
def sm(d, w=1.2): return np.clip(0.5 - d / w, 0, 1)   # 符号つき距離 d（内が負）→ 不透明度
def ell(cx, cy, rx, ry):
    q = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2); return (q - 1) * min(rx, ry)
def tile_of(col, alpha):
    t = np.zeros((T, T, 4), np.float32); t[..., :3] = hexc(col); t[..., 3] = alpha; return t
PINK = 'f2b8b6'
# 0 手の肉球: 下に大きな丸、上に小さな丸 3 つ（絵: 手のひらの肉球）
d = np.minimum.reduce([ell(128, 92, 58, 48), ell(62, 176, 26, 30), ell(128, 196, 26, 30), ell(194, 176, 26, 30)])
put(0, tile_of(PINK, sm(d)))
# 1 足の肉球: 横に小さなだ円 3 つ（足先の前）
d = np.minimum.reduce([ell(52, 128, 34, 44), ell(128, 128, 34, 44), ell(204, 128, 34, 44)])
put(1, tile_of(PINK, sm(d)))
# 2 星の顔: 点 2 つ・小さな笑い（口と同じ茶 #8c514e）
d = np.minimum(ell(92, 150, 16, 20), ell(164, 150, 16, 20))
r = np.hypot(xx - 128, yy - 128); ang = np.arctan2(yy - 128, xx - 128)
smile = np.abs(r - 42) - 7; smile = np.where((ang < -0.5) & (ang > -2.64), smile, 99)
put(2, tile_of('8c514e', sm(np.minimum(d, smile))))
# 3 たれのつや: 白いだ円（少し傾けた）
c_, s_ = np.cos(0.5), np.sin(0.5); u = (xx - 128) * c_ + (yy - 128) * s_; v = -(xx - 128) * s_ + (yy - 128) * c_
put(3, tile_of('ffffff', sm((np.sqrt((u / 100) ** 2 + (v / 60) ** 2) - 1) * 60)))
# 4 リボンの地（不透明）: v（行）= 帯の幅の向き、u（列）= 長さの向き
rb = np.ones((T, T, 4), np.float32); rb[..., :3] = hexc('b06743')
vv = yy / T
for c0 in (0.34, 0.66): rb[np.abs(vv - c0) < 0.075, :3] = hexc('e9a277')
rb[(vv < 0.07) | (vv > 0.93), :3] = hexc('8a4a2b')
put(4, rb)
# 5 ファスナーの歯: 紫の丸い点の列（縦に 8 つ、まん中の列）
d = np.min([ell(128, 16 + 32 * i, 30, 11) for i in range(8)], axis=0)
put(5, tile_of('c191ba', sm(d)))
# 6 星のワッペン: 5 つ角の星（角を丸める）＋紫がかったふち #d797aa
def star_d(R, r_in, rnd):
    th = np.arctan2(yy - 128, xx - 128) - np.pi / 2; rr = np.hypot(xx - 128, yy - 128)
    k = (th % (2 * np.pi / 5)) / (2 * np.pi / 5); k = np.abs(k - 0.5) * 2   # 0 = 谷・1 = 角
    return rr - (r_in + (R - r_in) * k ** 1.6) + rnd
st = np.zeros((T, T, 4), np.float32); st[..., :3] = hexc('d797aa'); st[..., 3] = sm(star_d(116, 62, 0))
inner = sm(star_d(98, 51, 0)); st[..., :3] = st[..., :3] * (1 - inner[..., None]) + hexc('fddc9c') * inner[..., None]
put(6, st)
# 透明の所の色を近い不透明の色で埋める（ふちに黒のにじみが出ないよう）
for k in range(N * N):
    r_, c_ = divmod(k, N); t = A[r_ * T:(r_ + 1) * T, c_ * T:(c_ + 1) * T]
    cov = t[..., 3] > 0.5
    if not cov.any(): continue
    rgb = t[..., :3]
    for _ in range(40):
        if cov.all(): break
        acc = np.zeros_like(rgb); cnt = np.zeros(cov.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            acc += np.roll(np.roll(rgb * cov[..., None], dy, 0), dx, 1); cnt += np.roll(np.roll(cov.astype(np.float32), dy, 0), dx, 1)
        g = (~cov) & (cnt > 0); rgb[g] = acc[g] / cnt[g][:, None]; cov = cov | g
img = bpy.data.images.new('decal', T * N, T * N, alpha=True); img.pixels.foreach_set(A.ravel()); img.update()
img.filepath_raw = wpath('decal-atlas.png'); img.file_format = 'PNG'; img.save()
print('ATLAS', wpath('decal-atlas.png'))
