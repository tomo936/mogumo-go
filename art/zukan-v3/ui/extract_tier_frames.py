# オーナーの金・銀・銅の枠の絵（tier-frames-owner.png 1536x1024）から、枠だけを透明つきで切り出す。
# 実行: blender -b --python art/zukan-v3/ui/extract_tier_frames.py
# 測った値（外のふちの濃い線の真ん中 / 内側の濃い細線の真ん中、列・行）:
#   金   外 x 14..504  y 117..883   内 x 52..465  y 161..840
#   銀   外 x 525..1013 y 117..883  内 x 564..974 y 161..840
#   銅   外 x 1032..1522 y 117..883 内 x 1071..1484 y 161..840
# 外のふちの線は約 5px。外側の端 = 線の真ん中 -1.5px（線の中に収めて、まわりの光が混ざらないようにする）。
# 内側は細い濃い線を残し、その内側（暗い光）を消す。端 = 細線の真ん中 +1.5px。
# 角の丸み: 外 r=85 / 内 r=58（対角の線の位置から測り、3 倍の拡大で目で確かめた値）
import bpy, numpy as np, os
SRC = '/home/otosa/mogumo-go/art/zukan-v3/ui/tier-frames-owner.png'
OUT = '/home/otosa/mogumo-go/art/zukan-v3/ui/'
FR = {
  'gold':   dict(o=(14, 504, 117, 883), i=(52, 465, 161, 840)),
  'silver': dict(o=(525, 1013, 117, 883), i=(564, 974, 161, 840)),
  'bronze': dict(o=(1032, 1522, 117, 883), i=(1071, 1484, 161, 840)),
}
RO, RI, IN_I, M = 85.0, 58.0, 1.5, 2
im = bpy.data.images.load(SRC); im.colorspace_settings.name = 'Non-Color'
W, H = im.size
a = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[::-1]  # 上から
def sdf(px, py, l, r, t, b, rad):  # 角丸の四角の符号つき距離（外が正）
    cx, cy, hx, hy = (l + r) / 2, (t + b) / 2, (r - l) / 2 - rad, (b - t) / 2 - rad
    qx, qy = np.abs(px - cx) - hx, np.abs(py - cy) - hy
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rad
for name, f in FR.items():
    l, r, t, b = f['o']; il, ir, it, ib = f['i']
    ol, orr, ot, ob = l + 0.5 - 0.5, r + 0.5 + 0.5, t + 0.5 - 0.5, b + 0.5 + 0.5  # 線の真ん中から 0.5px 外（= 線の中）
    hl, hr, ht, hb = il + 0.5 + IN_I, ir + 0.5 - IN_I, it + 0.5 + IN_I, ib + 0.5 - IN_I  # 穴
    x0, x1, y0, y1 = int(l) - M - 2, int(r) + M + 3, int(t) - M - 2, int(b) + M + 3
    ys, xs = np.mgrid[y0:y1, x0:x1]; px, py = xs + 0.5, ys + 0.5
    cov_o = np.clip(0.5 - sdf(px, py, ol, orr, ot, ob, RO), 0, 1)
    cov_h = np.clip(0.5 + sdf(px, py, hl, hr, ht, hb, RI), 0, 1)  # 穴の外 = 1
    alpha = cov_o * cov_h
    rgb = a[y0:y1, x0:x1, :3]
    out = np.dstack([rgb, alpha])
    # 余白を詰める
    ys_, xs_ = np.where(alpha > 0)
    out = out[ys_.min():ys_.max() + 1, xs_.min():xs_.max() + 1]
    h, w = out.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.colorspace_settings.name = 'Non-Color'; img.alpha_mode = 'STRAIGHT'
    img.pixels = out[::-1].astype(np.float32).ravel()
    img.filepath_raw = OUT + f'frame-{name}.png'; img.file_format = 'PNG'; img.save()
    print(name, w, h)
