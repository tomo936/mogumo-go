# ねこ v1: 元の立ち絵（ref/stand-*.png）から、いちご柄（いちご・へた・黄色の点）の場所を拾う（リーダーの決め 1: 絵のとおりの位置に置く）。
# いちご = 赤（毛のピンクより色の濃い赤）のかたまり。向き = 赤の中心 → 同じいちごのへた（緑）の中心。点 = 黄色の小さいかたまり（いちごの中のつぶは除く）。
# 体の毛（ピンク）の近くだけ（リュックのシール・牛乳パックの絵は数えない）。
# 使い方: blender -b -P scripts/detect_motifs.py -- config.json   → work/motifs.json（絵ごとの [列, 行, 大きさ, 上の向き]）・work/motifs-<絵>.png（確かめ）
import os, sys
sys.path.insert(0, '/home/otosa/mogumo-go/art/characters/_animal2/scripts')
from a2 import *

def comps(mask):
    H, W = mask.shape; lab = -np.ones((H, W), np.int32); out = []
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if lab[y0, x0] >= 0: continue
        k = len(out); st = [(y0, x0)]; lab[y0, x0] = k; pts = []
        while st:
            y, x = st.pop(); pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and lab[yy, xx] < 0: lab[yy, xx] = k; st.append((yy, xx))
        out.append(np.array(pts))
    return out, lab

def dil(m, n):
    for _ in range(n): m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    return m

OUT = {}
for view in ('front', 'side', 'back'):
    P = load_png(os.path.join(CH, 'ref', f'stand-{view}.png'))[::-1, :, :3] * 255   # 上の行から
    r, g, b = P[..., 0], P[..., 1], P[..., 2]
    chroma = (r - g) / np.maximum(r, 1)
    pink = (chroma > 0.3) & (chroma < 0.47) & (r > 150) & (b > 0.85 * g)
    red = (chroma > 0.5) & (r > 140) & (r > b + 40) & (b > 0.6 * g)
    green = (g > r + 15) & (g > b + 10)
    yellow = (r > 200) & (g > 150) & (r - b > 95) & (r - g < 70)
    near = dil(pink, 12)
    reds, _ = comps(red & near); greens, glab = comps(green & near); yel, _ = comps(yellow & near)
    gc = [p.mean(0) for p in greens]; gs = [len(p) for p in greens]
    berries = []
    redfill = np.zeros(red.shape, bool)
    for p in reds:
        if len(p) < 250: continue
        c = p.mean(0); y0, x0 = p.min(0); y1, x1 = p.max(0)
        redfill[y0:y1 + 1, x0:x1 + 1] = True
        # いちばん近いへた（中心が赤の箱の上のはしから 60px 以内）
        best = None
        for gi, q in enumerate(gc):
            d = np.hypot(*(q - c))
            if gs[gi] > 40 and d < 70 and (best is None or d < best[0]): best = (d, q)
        up = (best[1] - c) / max(best[0], 1e-6) if best else np.array([-1.0, 0.0])
        # まわりの輪（箱の外 6〜16px）がピンクの毛か（リュックのシール・牛乳パックの絵・かげは除く）。へたが無いかたまりは、大きくて詰まっているものだけ
        H_, W_ = red.shape; ring = np.zeros((H_, W_), bool); ring[max(y0 - 16, 0):y1 + 17, max(x0 - 16, 0):x1 + 17] = True; ring[max(y0 - 6, 0):y1 + 7, max(x0 - 6, 0):x1 + 7] = False
        ring &= ~red
        bgw = (P.min(-1) > 235)
        pk = (pink[ring].sum() + 1) / (ring.sum() - bgw[ring].sum() + 1)
        fill = len(p) / ((x1 - x0 + 1) * (y1 - y0 + 1))
        if pk < 0.45: continue
        if not best and not (len(p) > 1500 and fill > 0.6): continue
        berries.append(dict(c=[float(c[1]), float(c[0])], area=int(len(p)), ring_pink=round(float(pk), 2), fill=round(float(fill), 2), w=int(x1 - x0 + 1), h=int(y1 - y0 + 1), up=[float(up[1]), float(up[0])], stem=best is not None))
    seeds = []
    for p in yel:
        c = p.mean(0)
        if len(p) < 40 or len(p) > 900 or redfill[int(c[0]), int(c[1])]: continue
        Q = p - c; ev, evec = np.linalg.eigh(np.cov(Q.T)); ax = evec[:, 1]
        seeds.append(dict(c=[float(c[1]), float(c[0])], area=int(len(p)), axis=[float(ax[1]), float(ax[0])], len=float(4 * np.sqrt(ev[1])), wid=float(4 * np.sqrt(ev[0]))))
    OUT[view] = dict(berries=berries, seeds=seeds)
    # 確かめの絵: いちご = 青い点、へたの向き = 線、点 = 水色
    D = P.copy() / 255
    for bb in berries:
        cx, cy = bb['c']; D[int(cy) - 6:int(cy) + 6, int(cx) - 6:int(cx) + 6] = (0, 0, 1)
        for t in range(0, 40, 2):
            yy, xx = int(cy + bb['up'][1] * t), int(cx + bb['up'][0] * t); D[yy - 2:yy + 2, xx - 2:xx + 2] = (0, 0, 1)
    for s_ in seeds:
        cx, cy = s_['c']; D[int(cy) - 4:int(cy) + 4, int(cx) - 4:int(cx) + 4] = (0, 0.8, 1)
    im = bpy.data.images.new('m', D.shape[1], D.shape[0]); A = np.ones(D.shape[:2] + (4,), np.float32); A[..., :3] = D[::-1]
    im.pixels.foreach_set(A.ravel()); im.filepath_raw = wpath(f'motifs-{view}.png'); im.file_format = 'PNG'; im.save()
    print('MOTIFS', view, len(berries), 'berries', len(seeds), 'seeds', sum(not b_['stem'] for b_ in berries), 'no stem')
dump(OUT, wpath('motifs.json'))
