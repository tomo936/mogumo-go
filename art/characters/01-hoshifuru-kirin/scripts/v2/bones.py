# キリン v2: 段 3（stage3.py、18 本）のあとに、キリンの骨を足す（2026-11-17-kirin-rig-design.md を引きつぐ）。
#   耳 左右 1 本ずつ（earL・earR、頭の子）: 耳のつけね |x| = ear.root から外へ ear.band の帯で頭 → 耳の骨へ。つけねより内は頭 100%、先は耳 100%
#   しっぽ 2 本（tail1 根元 → tail2 毛束、tail1 は腰の子）: しっぽは手作りの部品なので、体の点には重みを付けない（v2/parts.py が部品に付ける）
#   角・星・冠は骨を足さない（頭 100%）
# 入力 = work/stage3.blend（stage3.py の出力）。出力 = work/stage3-raw.blend（この後 v2/cut.py）。使い方: blender -b -P scripts/v2/bones.py -- config.json
import os, sys
sys.path.insert(0, '/home/otosa/mogumo-go/art/characters/_animal2/scripts')
from a2 import *
from mathutils import Vector

LOG = {}
bpy.ops.wm.open_mainfile(filepath=wpath('stage3.blend'))
ob = bpy.data.objects['avatar']; me = ob.data; rig = bpy.data.objects['rig']; arm = rig.data
KB = CFG['kirin_bones']; EC = KB['ear']; TL = KB['tail']
V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype(np.float64)
GI = {g.name: g.index for g in ob.vertex_groups}
Wh = np.zeros(len(V))
for v in me.vertices:
    for g in v.groups:
        if g.group == GI['head']: Wh[v.index] = g.weight
# 耳の点: 頭の重み 100%・高さ ear.z の中・|x| > つけね
EARS = {}
for s, sg in (('L', 1), ('R', -1)):
    m = (Wh > 0.999) & (sg * V[:, 0] > EC['root']) & (V[:, 2] > EC['z'][0]) & (V[:, 2] < EC['z'][1])
    P = V[m]; tip = P[np.argmax(sg * P[:, 0])]
    rootp = np.array([sg * EC['root'], float(np.median(P[sg * P[:, 0] < EC['root'] + 0.02, 1])), float(np.median(P[sg * P[:, 0] < EC['root'] + 0.02, 2]))])
    EARS[s] = (m, rootp, tip)
    LOG['ear' + s] = dict(verts=int(m.sum()), root=np.round(rootp, 4).tolist(), tip=np.round(tip, 4).tolist())
bpy.context.view_layer.objects.active = rig; ob.select_set(False); rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); eb = arm.edit_bones
def bone(n, h, t, par):
    b = eb.new(n); b.head = Vector(h); b.tail = Vector(t); b.roll = 0; b.parent = eb[par]; b.use_connect = False; return b
for s in 'LR':
    _, rootp, tip = EARS[s]; bone('ear' + s, rootp, tip, 'head')
T0, T1, T2 = (np.array(TL[k]) for k in ('root', 'mid', 'tip'))
bone('tail1', T0, T1, 'hips'); bone('tail2', T1, T2, 'tail1')
bpy.ops.object.mode_set(mode='OBJECT')
for n in ('earL', 'earR', 'tail1', 'tail2'): ob.vertex_groups.new(name=n)
GI = {g.name: g.index for g in ob.vertex_groups}
for s, sg in (('L', 1), ('R', -1)):
    m, rootp, tip = EARS[s]
    f = sstep((sg * V[:, 0] - EC['root']) / EC['band'])
    idx = np.nonzero(m)[0]; ge = ob.vertex_groups['ear' + s]; gh = ob.vertex_groups['head']
    for i in idx:
        w = float(f[i])
        if w <= 1e-4: continue
        ge.add([int(i)], w, 'REPLACE')
        if w >= 0.9999: gh.remove([int(i)])
        else: gh.add([int(i)], 1.0 - w, 'REPLACE')
    LOG['ear' + s]['full'] = int((f[idx] > 0.9999).sum()); LOG['ear' + s]['band'] = int(((f[idx] > 1e-4) & (f[idx] < 0.9999)).sum())
LOG['bones'] = [b.name for b in arm.bones]
save('stage3-raw.blend')
dump(LOG, wpath('v2-bones-log.json')); print('BONES', json.dumps(LOG))
