# キリン v2: 毛のグラデーション（parts.md 14）の控えの点の色を、元の立ち絵から測る（点のまわり 15×15 の中央値）。手で決めた点だけ（絵は写さない）。
# 使い方: blender -b -P scripts/v2/anchors.py   → work/v2-anchors.json（名前・絵・列・行・色）
import bpy, json, os
import numpy as np
K = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PTS = {
 'front': [('head_mint_l', 560, 480), ('head_mint_cheek', 545, 620), ('head_upper_l', 700, 430), ('forehead', 800, 560), ('muzzle', 800, 650), ('lowface', 760, 760),
           ('chin', 800, 795), ('head_pink_top', 1000, 400), ('head_pink_side', 1060, 560), ('cheek_r_low', 990, 770), ('crown_blot', 760, 345),
           ('crown_blot2', 860, 340), ('head_top_l', 660, 330), ('head_top_r', 950, 330),
           ('ear_r_tip', 420, 330), ('ear_l_tip', 1180, 330), ('ear_l_root', 1030, 315),
           ('chest_l', 700, 930), ('chest_r', 880, 930), ('chest', 790, 1000), ('belly', 780, 1150), ('belly_l', 660, 1150), ('belly_r', 950, 1150),
           ('lowbelly', 800, 1300), ('lowbelly_l', 680, 1300), ('lowbelly_r', 940, 1280),
           ('shoulder_l', 545, 920), ('arm_l', 500, 1020), ('wrist_l', 485, 1085), ('shoulder_r', 1055, 920), ('arm_r', 1095, 1020), ('wrist_r', 1110, 1085),
           ('leg_l', 670, 1420), ('leg_r', 915, 1420)],
 'side': [('s_headback', 620, 500), ('s_face', 900, 550), ('s_cheek', 870, 700), ('s_head_top', 900, 330), ('s_head_up', 960, 450),
          ('s_side', 850, 1000), ('s_hip', 760, 1220), ('s_belly', 990, 1150), ('s_chest', 990, 950), ('s_leg', 800, 1400), ('s_arm', 800, 960)],
 'back': [('b_top', 800, 420), ('b_head_l', 600, 450), ('b_head_r', 1000, 450), ('b_head_ml', 690, 600), ('b_head_mr', 920, 600), ('b_nape', 800, 720),
          ('b_ear_l', 450, 330), ('b_ear_r', 1150, 330), ('b_shoulder_l', 600, 905), ('b_shoulder_r', 1000, 905), ('b_low_l', 680, 1290), ('b_low_r', 920, 1290),
          ('b_low', 800, 1340), ('b_leg_l', 650, 1420), ('b_leg_r', 950, 1420), ('b_arm_l', 505, 1040), ('b_arm_r', 1100, 1040)],
}
out = []
for v, pts in PTS.items():
    im = bpy.data.images.load(os.path.join(K, 'ref', f'stand-{v}.png')); W, H = im.size
    a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(H, W, 4)[::-1, :, :3]
    for n, c, r in pts:
        blk = a[r - 7:r + 8, c - 7:c + 8].reshape(-1, 3)
        mx = blk.max(1); sat = mx - blk.min(1)
        keep = (sat > 0.05) & (mx < 0.995)   # 白（背景・きらめき）をのぞく
        col = np.median(blk[keep] if keep.sum() > 20 else blk, 0)
        out.append(dict(name=n, view=v, col=c, row=r, rgb=[int(round(x * 255)) for x in col], hex='%02x%02x%02x' % tuple(int(round(x * 255)) for x in col)))
json.dump(out, open(os.path.join(K, 'work', 'v2-anchors.json'), 'w'), indent=1)
print('ANCHORS', len(out), ' '.join(f"{o['name']}={o['hex']}" for o in out))
