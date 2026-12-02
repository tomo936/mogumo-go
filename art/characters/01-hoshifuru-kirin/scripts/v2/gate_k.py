# キリン v2 の関門 6 の足し: 耳・しっぽの骨が正しく動くか（共通の gate6.py の後に、gate/gate6.json へ kirin の項目を足す）。
# ① 骨の動き: 動きごとに しっぽ（tail1・tail2）・耳（earL・earR）の骨が、設計の角度で動いている（親の骨に対する回転の最大が 設計の 0.6〜1.25 倍。
#    待機のしっぽの根元・耳の後ろ倒しなど、設計で動かさない所は 0.5° 未満）
# ② めりこみ: 全コマで、しっぽの毛束・ひもの先（tail2 が主）が 体・リュック・ベルトの面と交わらない／耳（耳の骨が主）が 角・星・冠・頭の部品と交わらない

# 使い方: blender -b -P scripts/v2/gate_k.py -- config.json   （work/stage5.blend を読む）
import os, sys, math
sys.path.insert(0, '/home/otosa/mogumo-go/art/characters/_animal2/scripts')
from a2 import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector

bpy.ops.wm.open_mainfile(filepath=wpath('stage5.blend'))
rig = bpy.data.objects['rig']; ob = bpy.data.objects['avatar']; me = ob.data
MO = CFG['motion']; TM = MO['tail']; EM = MO['ear']
names = [g.name for g in ob.vertex_groups]; nv = len(me.vertices)
Wt = np.zeros((nv, len(names)))
for v in me.vertices:
    for g in v.groups: Wt[v.index, g.group] = g.weight
dom = np.array(names)[Wt.argmax(1)]
TRI = np.empty(len(me.polygons) * 3, np.int64); me.polygons.foreach_get('vertices', TRI); TRI = TRI.reshape(-1, 3)
MAT = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', MAT)
fdom = np.array([np.bincount(Wt[t].argmax(1), minlength=len(names)).argmax() for t in TRI]); fdn = np.array(names)[fdom]
V0 = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', V0); V0 = V0.reshape(-1, 3).astype(float)
C0 = V0[TRI].mean(1)
TB = CFG['kirin_bones']['tail']
tail_far = (fdn == 'tail2') | ((fdn == 'tail1') & (np.linalg.norm(C0 - np.array(TB['root']), axis=1) > 0.035))   # しっぽ（つけねの 3.5cm はお尻に入れてあるので外す）
body_f = np.isin(fdn, ['hips', 'chest', 'pack', 'thighL', 'thighR', 'shinL', 'shinR', 'footL', 'footR'])
ear_f = np.isin(fdn, ['earL', 'earR'])
headparts_f = (fdn == 'head') & (MAT == me.materials.find('parts')) & (C0[:, 2] > 0.9) & (np.abs(C0[:, 0]) < 0.2)   # 冠・角・星（耳のピンクの殻はのぞく）
earpink_v = np.nonzero((np.array([n.startswith('ear') for n in dom])) & (V0[:, 1] < 0))[0]


def posed():
    dg = bpy.context.evaluated_depsgraph_get(); oe = ob.evaluated_get(dg); m2 = oe.to_mesh()
    P = np.empty(nv * 3, np.float32); m2.vertices.foreach_get('co', P); oe.to_mesh_clear(); return P.reshape(-1, 3).astype(float)


def overlaps(P, fa, fb):
    a = np.nonzero(fa)[0]; b = np.nonzero(fb)[0]
    if not len(a) or not len(b): return 0
    Vl = [Vector(p) for p in P.tolist()]
    ta = BVHTree.FromPolygons(Vl, TRI[a].tolist()); tb = BVHTree.FromPolygons(Vl, TRI[b].tolist())
    return sum(1 for i, j in ta.overlap(tb) if not set(TRI[a[i]]) & set(TRI[b[j]]))


def rot_deg(pb):
    return math.degrees(pb.matrix_basis.to_quaternion().angle) if pb.rotation_mode == 'QUATERNION' else 0.0


def bone_dir_change(n, P0d):
    pb = rig.pose.bones[n]; d = (pb.tail - pb.head).normalized(); return math.degrees(math.acos(max(-1, min(1, d.dot(P0d[n])))))


bpy.context.view_layer.update()
from rig import reset
reset(rig)
REST = {n: (rig.pose.bones[n].tail - rig.pose.bones[n].head).normalized() for n in ('tail1', 'tail2', 'earL', 'earR', 'hips', 'head')}
REST_REL = {}
for n, par in (('tail1', 'hips'), ('tail2', 'hips'), ('earL', 'head'), ('earR', 'head')): REST_REL[n] = (rig.pose.bones[par].matrix.inverted().to_3x3() @ REST[n])
res = {}; ok = True
for act in bpy.data.actions:
    if act.name not in ('idle', 'walk', 'run', 'joy'): continue
    rig.animation_data.action = act; f0, f1 = [int(x) for x in act.frame_range]
    mx = {n: 0.0 for n in REST_REL}; ov_t = 0; ov_e = 0; pinkd = 0.0; Pr = None
    for fr in range(f0, f1 + 1, 1 if act.name != 'idle' else 3):
        bpy.context.scene.frame_set(fr); bpy.context.view_layer.update()
        for n in mx: mx[n] = max(mx[n], rot_deg(rig.pose.bones[n]))   # 親の骨に対する回転（ポーズの回転の角度）
        P = posed()
        ov_t += overlaps(P, tail_far, body_f); ov_e += overlaps(P, ear_f, headparts_f)
    # 設計の角度（度）: しっぽは根元・先とも 横振り（＋走りの持ち上げ）。先（tail2）は根元の振りに足される
    exp = {}
    if act.name in ('walk', 'run', 'joy'):
        lift = math.degrees(TM['runLift']) if act.name == 'run' else 0.0
        exp['tail1'] = math.hypot(math.degrees(TM['swing']), lift); exp['tail2'] = math.degrees(TM['swing2'])
    else:
        exp['tail1'] = 0.0; exp['tail2'] = math.degrees(TM['idle2'])
    e_ = {'run': math.degrees(EM['runBack']), 'joy': math.degrees(EM['joyUp']), 'idle': math.degrees(EM['twitch'])}.get(act.name, 0.0)
    exp['earL'] = exp['earR'] = e_
    chk = {}
    for n in mx:
        if exp[n] < 0.5: chk[n] = mx[n] < 0.5
        else: chk[n] = 0.6 * exp[n] <= mx[n] <= 1.25 * exp[n]
    chk['tail_no_overlap'] = ov_t == 0; chk['ear_no_overlap'] = ov_e == 0
    res[act.name] = dict(max_deg={n: round(v, 2) for n, v in mx.items()}, expected_deg={n: round(v, 2) for n, v in exp.items()}, tail_overlap=ov_t, ear_overlap=ov_e, check=chk)
    ok &= all(chk.values())
rig.animation_data.action = None
gp = os.path.join(GATE, 'gate6.json'); G = json.load(open(gp))
G['kirin_tail_ear'] = res; G['pass_common'] = G.get('pass_common', G['pass_']); G['pass_'] = bool(G['pass_common'] and ok)
G['note_kirin'] = 'v2/gate_k.py: 耳・しっぽの骨の回転（親の骨に対するポーズの回転の最大、度）が設計の 0.6〜1.25 倍、動かさない所は 0.5° 未満。めりこみ = しっぽ（つけねの 3.5cm をのぞく）と 体・リュック・ベルト、耳と 角・星・冠 の面の交わり（全コマ）'
json.dump(G, open(gp, 'w'), ensure_ascii=False, indent=1)
print('GATEK', 'pass' if ok else 'FAIL', json.dumps({k: (v['max_deg'], v['tail_overlap'], v['ear_overlap'], [c for c, x in v['check'].items() if not x]) for k, v in res.items()}))
