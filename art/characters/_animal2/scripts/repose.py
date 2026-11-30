# 腕を下ろした休みの形（段 3 の骨を付ける前に、形そのものの腕を下ろす）。config の rig.repose があるときだけ stage3.py が呼ぶ（しばなどは無し = 何もしない）。
# 1) 重み w（0 = 胴・1 = 腕）: 腕の島（arm_zone）と持ち物（rig.repose.carry、例 クッキー）を 1、肩の内側（|x| < inner_x）・わきより下の胴・
#    頭・リュック・ベルト・反対側を 0 に固定し、そのあいだを面の上でなめらかにつなぐ（となりの平均をくり返す = 調和の重み）。肩とわきに曲がりが広がる。
# 2) 各点を肩の点（pivot）のまわりに 前後の軸（Y）で 角度 × w だけ回す（腕の先は形を変えずに回る）。
# 3) わきの帯（0 < w < 1 かつ わきの高さの帯）だけ Taubin のならし（縮まないならし）を relax 回。
# rig.repose: {"deg": {"L": 度, "R": 度}（下ろす量、+ で下ろす）, "pivot": [x, z], "inner_x", "outer_x", "side_x", "side_z", "armpit_band", "carry": [区分け], "rigid": [動かさない区分け、既定 strap], "relax", "iters"}
import numpy as np
from a2 import sstep


def harmonic(fix0, fix1, E, nv, iters):
    w = np.where(fix1, 1.0, 0.0); free = ~(fix0 | fix1)
    deg = np.zeros(nv); np.add.at(deg, E[:, 0], 1); np.add.at(deg, E[:, 1], 1)
    for _ in range(iters):
        s = np.zeros(nv); np.add.at(s, E[:, 0], w[E[:, 1]]); np.add.at(s, E[:, 1], w[E[:, 0]])
        w[free] = s[free] / np.maximum(deg[free], 1)
    return w


def rot_y(P, piv, ang):
    """前後の軸（Y）のまわりに ang（ラジアン、点ごと）だけ回す。+ で x が z の下向きへ（左腕を下ろす向き）"""
    d = P - piv; c, s = np.cos(ang), np.sin(ang)
    x = c * d[:, 0] + s * d[:, 2]; z = -s * d[:, 0] + c * d[:, 2]
    return np.stack([x, d[:, 1], z], 1) + piv


def taubin(P, mask, E, nv, n, lam=0.5, mu=-0.53):
    deg = np.zeros(nv); np.add.at(deg, E[:, 0], 1); np.add.at(deg, E[:, 1], 1)
    P = P.copy()
    for _ in range(n):
        for f in (lam, mu):
            s = np.zeros_like(P); np.add.at(s, E[:, 0], P[E[:, 1]]); np.add.at(s, E[:, 1], P[E[:, 0]])
            L = s / np.maximum(deg, 1)[:, None] - P
            P[mask] += f * L[mask]
    return P


def weights(V, lab, NI, E, RG, AZ, RP, s):
    """1 = 腕の外側（|x| > outer_x の腕の島）と持ち物、0 = 肩の内側（|x| < inner_x）・胴の横（z < side_z かつ |x| < side_x）・頭・リュック・ベルト・首より上・反対側。
    わきのつながった面（腕の内側と胴の横）は固定しないので、曲がりがわきと肩に広がる"""
    sg = 1 if s == 'L' else -1; nv = len(V)
    arm = (sg * V[:, 0] > RP['outer_x']) & (V[:, 2] > AZ['z'][0]) & (V[:, 2] < AZ['z'][1]) & (V[:, 1] > AZ['y'][0]) & (V[:, 1] < AZ['y'][1])
    carry = np.isin(lab, [NI[n] for n in RP.get('carry', [])]) & (sg * V[:, 0] > 0)
    fix1 = arm | carry
    rigid = np.isin(lab, [NI[n] for n in RG['head_labels'] + RG['pack_labels'] + RP.get('rigid', ['strap'])])
    fix0 = (sg * V[:, 0] < RP['inner_x']) | ((V[:, 2] < RP['side_z']) & (sg * V[:, 0] < RP['side_x'])) | rigid | (V[:, 2] > RG['neck'])
    return harmonic(fix0 & ~fix1, fix1, E, nv, RP.get('iters', 600)), fix1


def repose(V, lab, NI, E, RG, AZ, RP, deg=None):
    """V（元の形）→ (新しい形, 記録)。deg = {'L': 度, 'R': 度} で config の値を上書き（測り用）"""
    deg = deg or RP['deg']; nv = len(V); P = V.copy(); W = {}; band = np.zeros(nv, bool)
    for s, sg in (('L', 1), ('R', -1)):
        w, core = weights(V, lab, NI, E, RG, AZ, RP, s); W[s] = w
        piv = np.array([sg * RP['pivot'][0], float(np.median(V[core, 1])), RP['pivot'][1]])
        m = w > 1e-4
        P[m] = rot_y(V[m], piv, sg * np.radians(deg[s]) * w[m])
        band |= (w > 0.01) & (w < 0.99) & (V[:, 2] < RG['armpit'] + RP['armpit_band']) & (V[:, 2] > RG['armpit'] - RP['armpit_band'])
    if RP.get('relax', 0): P = taubin(P, band, E, nv, RP['relax'])
    return P, W, band
