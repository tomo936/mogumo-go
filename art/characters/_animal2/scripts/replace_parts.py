# 持ち物を作り直す（しば 2026-12-01。オーナーの決まり「形の簡単な持ち物は、はじめから作った部品にする。色は元の絵から測った平らな色。
# 小さい飾りはきれいな小さい形。持ち物の色を絵から写さない」）。config.replace_parts があるときだけ使う台本。
# 段 3 の後・stage4 の前（work/stage3.blend を読み、同じ名前で書く）。replace_disc.py（くまのクッキー）と同じ流れ:
#   ① 生成の形の持ち物の面を消す（labels の点を 1 つでも持つ面＋ cut の決まり）→ ② 小さいかけらを消す（keep_min 点以上の島は残す: しっぽ）
#   → ③ 穴をふさぐ（毛の色・へりの重み）→ ④ 部品を置く（重みは部品ごとの骨に 100%、色は平らな色の小さな絵の 1 マス）。
# 部品（parts の kind）:
#   pack   : リュック = 丸い箱（超楕円体）＋外側の下のポケット（丸い箱）＋上の持ち手（半分の輪）＋ファスナー（細い棒）と引き手（小さい丸い板）
#   pudding: プリン = 円すい台（下が太い）＋カラメルのふた（上の面とふちから垂れるしずく。しずくの先は丸い）
# 大きさ・場所は config に書く（m、身長 1。x 左右・y 前 − / 後ろ +・z 高さ）。
# 使い方: blender -b -P replace_parts.py -- config.json
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a2 import *
import bmesh

RP = CFG['replace_parts']; LOG = {}
bpy.ops.wm.open_mainfile(filepath=wpath('stage3.blend'))
ob = bpy.data.objects['avatar']; me = ob.data
V0 = np.array([v.co for v in me.vertices]); lab0 = np.array([a.value for a in me.attributes['lab'].data])

bm = bmesh.new(); bm.from_mesh(me)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
labL = bm.verts.layers.int.get('lab'); segL = bm.faces.layers.int.get('seg'); uvL = bm.loops.layers.uv.active; dfL = bm.verts.layers.deform.verify()

# ---- ① 消す
def kill_vert(p, l):
    for c in RP['cut']:
        if l not in [NI[n] for n in c['labels']]: continue
        ok = True
        if 'z' in c: ok &= c['z'][0] <= p[2] <= c['z'][1]
        if 'r' in c: ok &= np.hypot(p[0] - c['axis'][0], p[1] - c['axis'][1]) <= c['r']
        if ok: return True
    return False
dead = [f for f in bm.faces if any(kill_vert(np.array(v.co), v[labL]) for v in f.verts)]; LOG['faces_removed'] = len(dead)
bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
# ---- ② 小さいかけら
bm.verts.ensure_lookup_table(); seen = {}; comps = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; seen[v.index] = len(comps); mem = []
    while st:
        a_ = st.pop(); mem.append(a_)
        for e in a_.link_edges:
            b_ = e.other_vert(a_)
            if b_.index not in seen: seen[b_.index] = len(comps); st.append(b_)
    comps.append(mem)
KM = RP.get('keep_min', 50)
frag = [v for m in comps if len(m) < KM for v in m]; LOG['fragment_verts_removed'] = len(frag); LOG['islands_kept'] = sorted([len(m) for m in comps if len(m) >= KM], reverse=True)
if frag: bmesh.ops.delete(bm, geom=frag, context='VERTS')
# ---- ③ 穴をふさぐ（replace_disc.py と同じ）
FUR = NI[RP.get('fill_label', 'fur')]
from mathutils.kdtree import KDTree
kdo = KDTree(len(bm.verts)); uvo = []; uvl = []
for v in bm.verts:
    lf_ = [l2 for l2 in v.link_loops if l2.face[segL] == FUR] or list(v.link_loops)
    kdo.insert(v.co, len(uvo)); uvo.append(lf_[0][uvL].uv.copy() if lf_ else None); uvl.append(v[labL])
kdo.balance()
bE = set(e for e in bm.edges if e.is_boundary); loops_e = []
while bE:
    e0 = bE.pop(); grp = [e0]; vs_ = set(e0.verts); g_ = True
    while g_:
        g_ = False
        for e in list(bE):
            if e.verts[0] in vs_ or e.verts[1] in vs_: grp.append(e); vs_ |= set(e.verts); bE.discard(e); g_ = True
    loops_e.append(grp)
LOG['holes'] = [len(g) for g in loops_e]; NFL = 0
for grp in loops_e:
    bv_ = {v for e in grp for v in e.verts}; wsum = {}
    FL = int(np.bincount([v[labL] for v in bv_]).argmax()) if RP.get('fill_majority') else FUR   # へりの点にいちばん多い区分け（プリンの下 = カラメル）
    for v in bv_:
        for gk, w_ in v[dfL].items(): wsum[gk] = wsum.get(gk, 0) + w_ / len(bv_)
    before = set(bm.faces)
    fs = bmesh.ops.holes_fill(bm, edges=grp, sides=0)['faces']
    if not fs: continue
    fs = bmesh.ops.poke(bm, faces=fs)['faces']
    inner = [e for e in {e for f in fs for e in f.edges} if not (e.verts[0] in bv_ and e.verts[1] in bv_)]
    bmesh.ops.subdivide_edges(bm, edges=inner, cuts=RP.get('fill_cuts', 3), use_grid_fill=False)
    patch = [f for f in bm.faces if f not in before]
    tri = bmesh.ops.triangulate(bm, faces=patch)['faces']
    iv = list({v for f in tri for v in f.verts if v not in bv_})
    for v in iv:
        v[labL] = FL
        for gk, w_ in wsum.items(): v[dfL][gk] = w_
    for _ in range(RP.get('fill_relax', 200)):
        newp_ = [sum((e.other_vert(v).co for e in v.link_edges), v.co * 0) / len(v.link_edges) for v in iv]
        for v, q_ in zip(iv, newp_): v.co = v.co * 0.5 + q_ * 0.5
    for f in tri:
        f.material_index = 0; f[segL] = FL
        cands = [uvo[i_] for _, i_, _ in kdo.find_n(f.calc_center_median(), 12) if uvo[i_] is not None and (FL == FUR or uvl[i_] == FL)] or \
                [uvo[i_] for _, i_, _ in kdo.find_n(f.calc_center_median(), 4) if uvo[i_] is not None]
        if cands:
            for l in f.loops: l[uvL].uv = cands[0]
    NFL += len(iv)
LOG['fill_inner_verts'] = NFL; LOG['boundary_left'] = sum(1 for e in bm.edges if e.is_boundary)

# ---- 平らな色の小さな絵（1 色 = 1 マス 8×8 画素、横に並べる）
COLS = RP['colors']; CN = list(COLS); CS = 8
T = np.ones((CS, CS * len(CN), 4), np.float32)
for i, n in enumerate(CN): T[:, i * CS:(i + 1) * CS, :3] = np.array(COLS[n], np.float32) / 255
img = bpy.data.images.new('parts', CS * len(CN), CS); img.pixels.foreach_set(T[::-1].ravel()); img.update()
img.filepath_raw = wpath('parts-tex.png'); img.file_format = 'PNG'; img.save(); img.pack()
mat = bpy.data.materials.new('parts'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes['Principled BSDF']
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; tn.interpolation = 'Closest'; nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 1.0; bs.inputs['Metallic'].default_value = 0.0
me.materials.append(mat); MI = len(me.materials) - 1
def cuv(n): return ((CN.index(n) + 0.5) / len(CN), 0.5)

NEWF = []; NV_ = [0]
def grid(P, color, label, bone, close_u=True, cap0=None, cap1=None, close_v=False):
    """P[i][k] = 点（i = 行、k = 周）。行どうしを四角でつなぐ。cap0・cap1 = 最初・最後の行をふさぐ点（無ければ開けたまま）"""
    gi = ob.vertex_groups[bone].index; L = NI[label]
    def nv(p):
        v = bm.verts.new([float(a) for a in p]); v[labL] = L; v[dfL][gi] = 1.0; NV_[0] += 1; return v
    R = [[nv(p) for p in row] for row in P]; nk = len(R[0]); fs = []
    for i in range(len(R) if close_v else len(R) - 1):
        i2 = (i + 1) % len(R)
        for k in range(nk if close_u else nk - 1):
            k2 = (k + 1) % nk; fs.append(bm.faces.new([R[i][k], R[i2][k], R[i2][k2], R[i][k2]]))
    for cp, row in ((cap0, R[0]), (cap1, R[-1])):
        if cp is None: continue
        c_ = nv(cp)
        for k in range(nk): fs.append(bm.faces.new([c_, row[(k + 1) % nk], row[k]]))
    for f in fs:
        f.material_index = MI; f[segL] = L; f.smooth = True
        for l in f.loops: l[uvL].uv = cuv(color)
    NEWF.extend(fs); return fs

def sgnpow(a, e): return np.sign(a) * np.abs(a) ** e

def rbox(c, h, e=0.3, nu=48, nv=24):
    """丸い箱（超楕円体）。c = 中心、h = 半分の大きさ (x, y, z)、e = 丸さ（小さいほど角ばる）。行 = 下→上"""
    th = np.linspace(-np.pi, np.pi, nu, endpoint=False); ph = np.linspace(-np.pi / 2, np.pi / 2, nv + 1)[1:-1]
    rows = [[c + h * np.array([sgnpow(np.cos(p), e) * sgnpow(np.cos(t), e), sgnpow(np.cos(p), e) * sgnpow(np.sin(t), e), sgnpow(np.sin(p), e)]) for t in th] for p in ph]
    return rows, c - [0, 0, h[2]], c + [0, 0, h[2]]

for part in RP['parts']:
    if part['kind'] == 'pack':
        bone = part['bone']; c = np.array(part['center'], float); h = np.array(part['half'], float)
        rows, b0, b1 = rbox(c, h, part.get('round', 0.3), *part.get('grid', [40, 20]))
        tp = part.get('taper', 0.0)   # 上ほど x を細く（上のはしで 1 − taper 倍）
        rows = [[c + (p_ - c) * [1 - tp * (p_[2] - c[2] + h[2]) / (2 * h[2]), 1, 1] for p_ in row] for row in rows]
        grid(rows, 'pack', 'pack', bone, cap0=b0, cap1=b1)
        for pk in part.get('pockets', []):
            pc = np.array(pk['center'], float); ph_ = np.array(pk['half'], float)
            rows, b0, b1 = rbox(pc, ph_, pk.get('round', 0.35), *pk.get('grid', [24, 12])); grid(rows, pk.get('color', 'pack'), 'pack', bone, cap0=b0, cap1=b1)
        # 持ち手: 上の面の上に、x の向きの半分の輪（管の太さ tube）
        hd = part['handle']; hc = np.array(hd['center'], float); th_ = np.linspace(0, np.pi, 17); tu = np.linspace(0, 2 * np.pi, 12, endpoint=False)
        rows = [[hc + np.array([hd['r'] * np.cos(a), 0, hd['r'] * np.sin(a)]) + hd['tube'] * (np.cos(b) * np.array([np.cos(a), 0, np.sin(a)]) + np.sin(b) * np.array([0, 1, 0])) for b in tu] for a in th_]
        grid(rows, 'pack', 'pack', bone, cap0=np.mean(rows[0], 0), cap1=np.mean(rows[-1], 0))
        # ファスナー（細い丸い棒、color）と引き手（小さい丸い箱）
        for z_ in part.get('zippers', []):
            a_, b_ = np.array(z_['from'], float), np.array(z_['to'], float); d_ = b_ - a_; L_ = np.linalg.norm(d_); d_ /= L_
            nrm = np.array(z_['normal'], float); u_ = nrm / np.linalg.norm(nrm); w_ = np.cross(d_, u_)
            tu = np.linspace(0, 2 * np.pi, 8, endpoint=False); ts = np.linspace(0, 1, max(int(L_ / 0.01), 2) + 1)
            rows = [[a_ + d_ * L_ * t + z_['w'] * (np.cos(b) * u_ * z_.get('flat', 0.5) + np.sin(b) * w_) for b in tu] for t in ts]
            grid(rows, z_.get('color', 'zipper'), 'pack', bone, cap0=a_ - d_ * z_['w'] * 0.5, cap1=b_ + d_ * z_['w'] * 0.5)
            if 'pull' in z_:
                pl = z_['pull']; pc = np.array(pl['center'], float)
                rows, b0, b1 = rbox(pc, np.array(pl['half'], float), 0.5, 12, 6); grid(rows, 'zipper', 'pack', bone, cap0=b0, cap1=b1)
        LOG['pack'] = dict(center=c.tolist(), half=h.tolist())
    elif part['kind'] == 'strap':
        # 肩ベルト: 生成の形のベルトの点（消す前）を、腕の付け根を回る輪の角度ごとにまとめ、中心線を低い次数のフーリエ級数で当てはめて、
        # 角の丸い四角の断面（幅 W は x の向き、厚み Tk は輪の外向き）で一周させる（リュックの中を通る所は隠れる）
        bone = part['bone']; sg = part['side']; yc, zc = part['loop_center']; K_ = part.get('harmonics', 3)
        m = (lab0 == NI[part.get('label', 'strap')]) & (sg * V0[:, 0] > 0); P = V0[m]
        ang = np.arctan2(P[:, 2] - zc, P[:, 1] - yc); bw = np.radians(part.get('bin_deg', 10)); A_, X_, R_ = [], [], []
        for a0 in np.arange(-np.pi, np.pi, bw):
            k_ = (ang >= a0) & (ang < a0 + bw)
            if k_.sum() >= part.get('bin_min', 5):
                A_.append(np.median(ang[k_])); X_.append(np.median(P[k_, 0])); R_.append(np.median(np.hypot(P[k_, 1] - yc, P[k_, 2] - zc)))
        A_ = np.array(A_); Bm = lambda a: np.stack([np.ones_like(a)] + [f(k * a) for k in range(1, K_ + 1) for f in (np.cos, np.sin)], 1)
        cx_ = np.linalg.lstsq(Bm(A_), np.array(X_), rcond=None)[0]; cr_ = np.linalg.lstsq(Bm(A_), np.array(R_), rcond=None)[0]
        NS_ = part.get('ns', 72); a_s = np.linspace(-np.pi, np.pi, NS_, endpoint=False); xs_ = Bm(a_s) @ cx_ + part.get('dx', 0) * sg; rs_ = Bm(a_s) @ cr_ + part.get('dr', 0)
        W2, T2 = part['W'] / 2, part['Tk'] / 2; e_ = part.get('round', 0.4); tu = np.linspace(-np.pi, np.pi, 16, endpoint=False)
        rows = []
        for a, xx_, rr_ in zip(a_s, xs_, rs_):
            rad = np.array([0, np.cos(a), np.sin(a)]); ctr = np.array([xx_, yc, zc]) + rr_ * rad
            rows.append([ctr + W2 * sgnpow(np.cos(t), e_) * np.array([1.0, 0, 0]) + T2 * sgnpow(np.sin(t), e_) * rad for t in tu])
        grid(rows, part.get('color', 'strap'), part.get('label', 'strap'), bone, close_v=True)
        LOG.setdefault('strap', []).append(dict(side=sg, bins=len(A_), fit_x_res_mm=round(float(np.abs(Bm(A_) @ cx_ - X_).max()) * 1000, 1), fit_r_res_mm=round(float(np.abs(Bm(A_) @ cr_ - R_).max()) * 1000, 1)))
    elif part['kind'] == 'pudding':
        bone = part['bone']; ax = np.array(part['axis'], float); z0, z1 = part['z']; r0, r1 = part['r']   # 下の z・上の z、下の半径・上の半径
        NU = part.get('nu', 64); th = np.linspace(0, 2 * np.pi, NU, endpoint=False); cs = np.stack([np.cos(th), np.sin(th)], 1)
        rz = lambda z: r0 + (r1 - r0) * (z - z0) / (z1 - z0)
        if 'tuck' in part:   # 生成の形の残り（プリンの根もとの白いかけら）が円すい台の外へ出ている所を、円すい台の内側へ押し込む（面は消さない）
            tk = part['tuck']; nt_ = 0
            for v in bm.verts:
                p_ = v.co; z_ = p_.z
                if z_ < tk['z0'] or z_ > z1: continue
                dx_, dy_ = p_.x - ax[0], p_.y - ax[1]; r_ = np.hypot(dx_, dy_); lim_ = rz(z_) - tk['inset']
                if lim_ < r_ < rz(z_) + tk['band']:
                    k_ = lim_ / r_; v.co.x = ax[0] + dx_ * k_; v.co.y = ax[1] + dy_ * k_; nt_ += 1
            LOG['tuck_verts'] = nt_
        P3 = lambda r, z, k: np.array([ax[0] + r * cs[k, 0], ax[1] + r * cs[k, 1], z])
        zs = np.linspace(z0, z1, 10)
        rows = [[P3(rz(z), z, k) for k in range(NU)] for z in zs]
        grid(rows, 'pudding', 'pudding', bone, cap0=np.array([ax[0], ax[1], z0]), cap1=np.array([ax[0], ax[1], z1]))
        # カラメル: 上の面（少しふくらむ）→ ふち → 横を垂れて、しずくの先は丸く内へ巻く。off = プリンからの浮き
        cm = part['caramel']; off = cm['off']; band = cm['band']
        NU = cm.get('nu', NU); th = np.linspace(0, 2 * np.pi, NU, endpoint=False); cs = np.stack([np.cos(th), np.sin(th)], 1)
        drip = np.zeros(NU)
        for k_, (a_, L_, w_) in enumerate(cm['drips']):        # [角度（度、0 = +x、90 = +y 後ろ）, 長さ m, 幅（度）]
            dd = (np.degrees(th) - a_ + 180) % 360 - 180; u_ = np.clip(np.abs(dd) / w_, 0, 1)
            drip = np.maximum(drip, L_ * np.clip(1 - u_ ** 2, 0, 1) ** 0.5 * (1 - 0.0 * u_))
        # しずくの根もとを丸く: となりへなじませる（drip_smooth 回）
        for _ in range(cm.get('drip_smooth', 3)): drip = np.maximum(drip, 0.5 * drip + 0.25 * (np.roll(drip, 1) + np.roll(drip, -1)))
        zedge = z1 - band - drip
        top = []
        for s in np.linspace(0, 1, cm.get('top_rows', 6) + 1)[1:]:
            top.append([P3((r1 + off) * s, z1 + off + cm.get('dome', 0.004) * (1 - s ** 2), k) for k in range(NU)])
        side = []
        for t in np.linspace(0, 1, cm.get('side_rows', 10)):
            row = []
            for k in range(NU):
                z = z1 - (z1 - zedge[k]) * t; r = rz(z) + off
                row.append(P3(r, z, k))
            side.append(row)
        lip = []
        for a_ in np.radians(cm.get('lip_deg', [30, 60, 90, 120, 150, 180])):   # しずくの先を丸く: off を半径にして内へ巻く
            lip.append([P3(rz(zedge[k]) + off * np.cos(a_), zedge[k] - off * np.sin(a_), k) for k in range(NU)])
        rows = top + side + lip
        grid(rows, 'caramel', 'caramel', bone, cap0=np.array([ax[0], ax[1], z1 + off + cm.get('dome', 0.004)]))
        if 'base_ring' in part:   # 下のふち: カラメルのたまりのふち（平たい輪）。プリンと頭の境を隠す
            br = part['base_ring']; tu = np.linspace(0, 2 * np.pi, 12, endpoint=False); NU2 = br.get('nu', 72); th2 = np.linspace(0, 2 * np.pi, NU2, endpoint=False)
            rows = [[np.array([ax[0] + (br['r'] + br['tr'] * np.cos(b)) * np.cos(a), ax[1] + (br['r'] + br['tr'] * np.cos(b)) * np.sin(a), br['z'] + br['tz'] * np.sin(b)]) for a in th2] for b in tu]
            grid(rows, 'caramel', 'caramel', bone, close_v=True)
        LOG['pudding'] = dict(axis=ax.tolist(), z=[z0, z1], r=[r0, r1], drip_max=float(drip.max()))
bmesh.ops.recalc_face_normals(bm, faces=NEWF)
bmesh.ops.triangulate(bm, faces=NEWF)
bm.to_mesh(me); me.update()
LOG['new_verts'] = NV_[0]; LOG['tris'] = sum(len(p.vertices) - 2 for p in me.polygons)
save('stage3.blend')
dump(LOG, wpath('replace-parts-log.json')); print('REPLACEPARTS', json.dumps(LOG))
