import bpy, sys, numpy as np
for p in sys.argv[sys.argv.index('--') + 1:]:
    im = bpy.data.images.load(p); W, H = im.size; a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(H, W, 4)[::-1, :, :3]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (r > 0.85) & (b > g + 0.04) & (r - g > 0.15)
    ys, xs = np.nonzero(m); print('PINK', p.split('/')[-1], 'x', np.percentile(xs, [1, 99]).round(), 'y', np.percentile(ys, [1, 99]).round(), 'n', m.sum())
    for y in range(700, 1160, 40):
        xx = np.nonzero(m[y])[0]; print('  row', y, (xx.min(), xx.max()) if len(xx) else None)
