# ねこ v1: 絵を貼る部品（デカール）の絵の 1 枚（1024px、256px のマス 4×4）を作る。投影しない平らな絵。
# 0 いちご（ref/motif-strawberry.png）・1 黄色の点（ref/motif-seed.png）・2 あみ（白いひし形の格子、穴は透明）・3 地図がら（紙のクリームに緑のしま）・
# 4 いちごのシール（いちご＋白い縁）・5 牛乳パックの前（クリーム地にいちご・下にうすい線・上にピンクの帯）・6 肉球（大 1・小 3）・7 足の指の線（2 本）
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
def resample(img, size):
    """img（下からの行、RGBA）を size×size へ（面積の平均、2 倍ずつ縮める）"""
    H, W = img.shape[:2]; out = img
    while out.shape[0] >= 2 * size:
        out = (out[0::2, 0::2] + out[1::2, 0::2] + out[0::2, 1::2] + out[1::2, 1::2]) / 4
    if out.shape[0] != size:
        ys = (np.arange(size) + 0.5) * out.shape[0] / size; xs = (np.arange(size) + 0.5) * out.shape[1] / size
        out = out[np.clip(ys.astype(int), 0, out.shape[0] - 1)][:, np.clip(xs.astype(int), 0, out.shape[1] - 1)]
    return out
def premul_fix(t):
    """透明の所の色を、近い不透明の色で埋める（ふちに黒・白のにじみが出ないよう）"""
    rgb = t[..., :3].copy(); cov = t[..., 3] > 0.5
    for _ in range(40):
        if cov.all(): break
        acc = np.zeros_like(rgb); cnt = np.zeros(cov.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            acc += np.roll(np.roll(rgb * cov[..., None], dy, 0), dx, 1); cnt += np.roll(np.roll(cov.astype(np.float32), dy, 0), dx, 1)
        g = (~cov) & (cnt > 0); rgb[g] = acc[g] / cnt[g][:, None]; cov = cov | g
    t[..., :3] = rgb; return t
yy, xx = np.mgrid[0:T, 0:T] + 0.5   # yy = 下からの行
def sm(d, w=1.2): return np.clip(0.5 - d / w, 0, 1)   # 符号つき距離 d（内が負）→ 不透明度（ふち 1px でなめらか）

# 0 いちご・1 点（素材の絵そのまま。色は parts.md に寄せる: 赤 #e86468・緑 #4e9a4e・黄 #f7c87f）
ST = load_png(os.path.join(CH, 'ref', 'motif-strawberry.png')); SE = load_png(os.path.join(CH, 'ref', 'motif-seed.png'))
def recolor(t):
    rgb = t[..., :3]; r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    red = (r > g + 0.15) & (r > b + 0.1); grn = g > r + 0.05; yel = (r > 0.85) & (g > 0.7) & (b < 0.65)
    rgb[red] = hexc('e86468'); rgb[grn] = hexc('4e9a4e'); rgb[yel & ~red & ~grn] = hexc('f7c87f'); return t
st = premul_fix(recolor(resample(ST, T).copy())); se = resample(SE, T).copy(); se[..., :3] = hexc('f7c87f'); se = premul_fix(se)
put(0, st); put(1, se)
# 2 あみ: 白 #fbf8f5 のひし形の格子（線の太さ 7px・間 36px）。穴は透明（中のクリームとおにぎりが見える）
d1 = np.abs(((xx + yy) % 36) - 18); d2 = np.abs(((xx - yy) % 36) - 18)
line = np.maximum(sm(d1 - 15.5 + 0.0, 1.5) * 0 + (d1 > 14.5), (d2 > 14.5)).astype(np.float32)
net = np.zeros((T, T, 4), np.float32); net[..., :3] = hexc('fbf8f5'); net[..., 3] = np.maximum(sm(14.5 - d1), sm(14.5 - d2))
# 縁（上下左右の 8px）は白い帯
edge = (xx < 8) | (xx > T - 8) | (yy < 8) | (yy > T - 8); net[edge, 3] = 1
put(2, net)
# 3 地図がら: 紙のクリーム #f6d9b6 に、緑 #a8a682 のぼやけた島（なめらかなふち）
rng = np.random.default_rng(3); mp = np.ones((T, T, 4), np.float32); mp[..., :3] = hexc('f6d9b6')
fld = np.zeros((T, T), np.float32)
for _ in range(8):
    cx, cy, rx, ry = rng.uniform(0, T), rng.uniform(0, T), rng.uniform(30, 70), rng.uniform(16, 34)
    for ox in (-T, 0, T):   # 横はつながる（筒に巻く）
        fld += np.exp(-(((xx - cx - ox) / rx) ** 2 + ((yy - cy) / ry) ** 2) * 2)
gm = np.clip((fld - 0.5) * 6, 0, 1)
mp[..., :3] = mp[..., :3] * (1 - gm[..., None]) + hexc('a8a682') * gm[..., None]
put(3, mp)
# 4 いちごのシール: 白い縁 #fbe7de の丸い板（いちごの形を太らせた形）＋いちご
sti = np.zeros((T, T, 4), np.float32); a0 = resample(ST, 200)[..., 3]
pad = np.zeros((T, T)); pad[28:228, 28:228] = a0
grow = pad > 0.5
for _ in range(16): grow = grow | np.roll(grow, 1, 0) | np.roll(grow, -1, 0) | np.roll(grow, 1, 1) | np.roll(grow, -1, 1)
g_ = grow.astype(np.float32)
for _ in range(6): g_ = (g_ + np.roll(g_, 1, 0) + np.roll(g_, -1, 0) + np.roll(g_, 1, 1) + np.roll(g_, -1, 1)) / 5
sti[..., :3] = hexc('fbe7de'); sti[..., 3] = np.clip((g_ - 0.5) * 3 + 0.5, 0, 1)
s200 = recolor(resample(ST, 200).copy()); inner = np.zeros((T, T, 4), np.float32); inner[28:228, 28:228] = s200
al = inner[..., 3:4]; sti[..., :3] = sti[..., :3] * (1 - al) + inner[..., :3] * al
put(4, premul_fix(sti))
# 5 牛乳パックの前: クリーム #fdf0dc、まん中にいちご（下 60%）、下にうすいピンクの線、上にピンクの帯 #f29698
cf = np.ones((T, T, 4), np.float32); cf[..., :3] = hexc('fdf0dc')
cf[(yy > T - 30), :3] = hexc('f6c3bd')
cf[(yy > 40) & (yy < 46), :3] = hexc('f2d0c4')
s140 = recolor(resample(ST, 140).copy()); blk = cf[70:210, 58:198]; al = s140[..., 3:4]; cf[70:210, 58:198, :3] = blk[..., :3] * (1 - al) + s140[..., :3] * al
put(5, cf)
# 6 肉球: 大きいだ円 1（下）＋小さい丸 3（上）。色 #e08e8f
pp = np.zeros((T, T, 4), np.float32); pp[..., :3] = hexc('e08e8f')
dd = np.sqrt(((xx - 128) / 62) ** 2 + ((yy - 92) / 50) ** 2) - 1
for cx, cy in ((64, 178), (128, 204), (192, 178)): dd = np.minimum(dd, np.hypot(xx - cx, yy - cy) / 30 - 1)
pp[..., 3] = sm(dd * 30)
put(6, pp)
# 7 足の指の線: 2 本の短い縦の線（太さ 10px・長さ 110px、はしは丸い）。色 #d9bfb8
tl = np.zeros((T, T, 4), np.float32); tl[..., :3] = hexc('d9bfb8')
dl = np.full((T, T), 1e9)
for cx in (96, 160):
    t_ = np.clip(yy, 100, 210); dl = np.minimum(dl, np.hypot(xx - cx, yy - t_) - 6)
tl[..., 3] = sm(dl)
put(7, tl)
img = bpy.data.images.new('decal', T * N, T * N, alpha=True); img.pixels.foreach_set(np.clip(A, 0, 1).ravel())
img.filepath_raw = wpath('decal-atlas.png'); img.file_format = 'PNG'; img.save()
print('ATLAS ok')
