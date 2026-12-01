import bpy, sys, numpy as np
for p in sys.argv[sys.argv.index('--') + 1:]:
    im = bpy.data.images.load(p); W, H = im.size; a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(H, W, 4)[::-1]
    m = (a[:, :, :3].min(2) < 0.92) & (a[:, :, 3] > 0.5)
    for y in (300, 430, 600, 1240, 1450):
        xs = np.nonzero(m[y])[0]; print('EXT', p.split('/')[-1], y, xs.min() if len(xs) else None, xs.max() if len(xs) else None)
    ys = np.nonzero(m.any(1))[0]; print('EXT', p.split('/')[-1], 'yrange', ys.min(), ys.max())
