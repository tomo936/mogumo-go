# 2026-12-01 修正の確認シート: gate/fix/*.png（アプリと同じ見た目の撮影、1000px）を 4×4 に並べて gate/v1-fix-sheet.png にする（Blender の画像の道具だけ）
# 使い方: blender -b -P scripts/fix_sheet.py
import bpy, glob, os, numpy as np
D = '/home/otosa/mogumo-go/art/characters/06-purin-shiba/gate'
fs = sorted(glob.glob(os.path.join(D, 'fix', '*.png'))); T = 1000; G = 8; NC = 4; NR = (len(fs) + NC - 1) // NC
W, H = NC * T + (NC + 1) * G, NR * T + (NR + 1) * G
out = np.ones((H, W, 4), np.float32); out[:, :, :3] = np.array([0.89, 0.86, 0.80])
for i, f in enumerate(fs):
    im = bpy.data.images.load(f); a = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4)
    r, c = divmod(i, NC); y0 = H - G - (r + 1) * (T + G) + G; x0 = G + c * (T + G)
    out[y0:y0 + T, x0:x0 + T] = a[:T, :T]
img = bpy.data.images.new('sheet', W, H); img.pixels.foreach_set(out.ravel())
img.filepath_raw = os.path.join(D, 'v1-fix-sheet.png'); img.file_format = 'PNG'; img.save()
print('SHEET', len(fs), W, H)
