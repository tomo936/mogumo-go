# 画像の、背景（白）でない画素の平均の色: blender -b -P imgstat.py -- a.png b.png ...
import bpy, sys, numpy as np
for p in sys.argv[sys.argv.index('--') + 1:]:
    im = bpy.data.images.load(p); W, H = im.size; a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(H, W, 4)[:, :, :3]
    m = (a.min(2) < 0.97)
    c = a[m]; lum = c @ [0.299, 0.587, 0.114]
    print('STAT', p.split('/')[-1], 'mean', (c.mean(0) * 255).round().tolist(), 'lum p10/p50/p90', np.percentile(lum, [10, 50, 90]).round(3).tolist())
