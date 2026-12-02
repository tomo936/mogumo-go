# キリン v2: 絵を貼る部品（デカール）の絵 1 枚（1024px、256px のマス 4×4。うさぎの make_atlas.py と同じ形）。投影しない平らな絵。色は parts.md の hex。
# 0 白い点（15）・1 白い 4 方向のきらめき（15）・2 金の小さな星（15、#fde19b）・3 青のしずく（15、#7a8fd0）・4 ひづめのわれ目（9、#8f6fa8）・
# 5 ファスナー（30、#9a70a8 の点の列）・6 縫い目（37、#c47a98 の破線）・7 ワッペンの星の顔（25、目の点・笑い #a55e68・ほっぺ #f7bcc3）・
# 8 コンパスの針（33、#6e5a8c）・9 角の星のきらきら（13、白の大きなきらめき＋小さな点 #fff6d0）
# 透明は 0/1 に近い形（アプリは alphaTest で切る）。使い方: blender -b -P scripts/v2/make_atlas.py -- config.json → work/decal-atlas.png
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
def seg(x0, y0, x1, y1, r):
    px, py = xx - x0, yy - y0; dx, dy = x1 - x0, y1 - y0; t = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(px - t * dx, py - t * dy) - r
def tile_of(col, alpha):
    t = np.zeros((T, T, 4), np.float32); t[..., :3] = hexc(col); t[..., 3] = alpha; return t
def star_d(cx, cy, R, r_in, rot=0.0):
    th = np.arctan2(yy - cy, xx - cx) - np.pi / 2 - rot; rr = np.hypot(xx - cx, yy - cy)
    k = (th % (2 * np.pi / 5)) / (2 * np.pi / 5); k = np.abs(k - 0.5) * 2
    return rr - (r_in + (R - r_in) * k ** 1.6)
def spark_d(cx, cy, R, w):   # 4 方向のきらめき（細いひし形 2 つ）
    ax, ay = np.abs(xx - cx), np.abs(yy - cy)
    a = ax / w + ay / R - 1; b = ax / R + ay / w - 1
    return np.minimum(a, b) * w
put(0, tile_of('ffffff', sm(ell(128, 128, 110, 110))))
put(1, tile_of('ffffff', sm(spark_d(128, 128, 122, 26))))
put(2, tile_of('fde19b', sm(star_d(128, 120, 120, 58))))
d = np.minimum(ell(128, 100, 80, 80), np.where(yy > 100, np.abs(xx - 128) - (1 - (yy - 100) / 150) * 80, 99))
put(3, tile_of('7a8fd0', sm(d)))
put(4, tile_of('8f6fa8', sm(seg(128, 30, 128, 226, 30))))
put(5, tile_of('9a70a8', sm(np.min([ell(128, 16 + 32 * i, 34, 11) for i in range(8)], axis=0))))
put(6, tile_of('c47a98', sm(np.min([seg(20 + 64 * i, 128, 44 + 64 * i, 128, 15) for i in range(4)], axis=0))))
# 7 星の顔: 目の点 2 つ・小さな笑い（口の茶 #a55e68）・ほっぺ（#f7bcc3）
fc = np.zeros((T, T, 4), np.float32)
bl = sm(np.minimum(ell(62, 104, 28, 18), ell(194, 104, 28, 18))); fc[..., :3] = hexc('f7bcc3'); fc[..., 3] = bl
r = np.hypot(xx - 128, yy - 132); ang = np.arctan2(yy - 132, xx - 128)
smile = np.abs(r - 40) - 8; smile = np.where((ang < -0.55) & (ang > -2.6), smile, 99)
ink = sm(np.minimum(np.minimum(ell(88, 150, 16, 20), ell(168, 150, 16, 20)), smile))
fc[..., :3] = fc[..., :3] * (1 - ink[..., None]) + hexc('a55e68') * ink[..., None]; fc[..., 3] = np.maximum(fc[..., 3], ink)
put(7, fc)
put(8, tile_of('6e5a8c', sm(np.minimum(seg(128, 128, 128, 226, 12), seg(128, 128, 196, 100, 10)))))
sp = np.maximum(sm(spark_d(110, 140, 110, 22)), np.maximum(sm(spark_d(200, 60, 44, 11)), sm(ell(60, 60, 14, 14))))
put(9, tile_of('ffffff', sp))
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
