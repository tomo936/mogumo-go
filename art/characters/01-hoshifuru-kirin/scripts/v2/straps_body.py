# ======== ⑦ 肩ベルト（34）・バックル（35）・わきの下〜腰のベルト（36）（chest 100%）。うさぎの v1_parts.py の帯を写して、キリンの道・幅・色にした
# ======== 肩ベルト（28）・バックル（29）・腰ベルト＋バックル（30）（chest 100%）: 体の軸から向き θ（0 = 前・90 = 左）と高さ z の所の胴の面へ寄せた道。
# はしはリュックの中（見えない所）で半円でとじる
AXO = np.array([0.0, 0.005])
FACEVS = {v.index for f in bm.faces if f.material_index == FACEMI for v in f.verts}   # 顔の材質の点（帯の下げで動かさない）
CTRL = [(165, 0.53), (140, 0.548), (115, 0.552), (90, 0.548), (66, 0.535), (48, 0.505), (40, 0.47), (37, 0.437), (38, 0.4), (42, 0.37),
        (52, 0.345), (68, 0.328), (90, 0.318), (110, 0.31), (130, 0.298), (150, 0.285), (164, 0.278)]
SPLIT = 10   # CTRL のこの点から先は腰ベルトの色
def inside_pack(p):
    if not (PZ - PHZ + 0.004 < p[2] < PZ + PHZ - 0.004): return False
    y_ = min(max(p[1], PYC - PHY + 0.002), PYC + PHY - 0.002)
    return abs(p[0]) < se(PK['c'], PK['h'], 0.3, TAP, y=y_, z=p[2]) - 0.004 and p[1] > PYC - PHY + 0.004
TKB = 0.008; SINK = 0.001
def band_row(c, tg, nn, W2, T2, n=8, e=0.18):
    wv = np.cross(tg, nn); return [c + W2 * sgnpow(np.cos(t), e) * wv + T2 * sgnpow(np.sin(t), e) * nn for t in np.linspace(-np.pi, np.pi, n, endpoint=False)]
def band(CEN, NRM, W2s, color, tag):
    rows = []; F = []
    for i in range(len(CEN)):
        tg = nrm(CEN[min(i + 1, len(CEN) - 1)] - CEN[max(i - 1, 0)]); nn = nrm(NRM[i] - (NRM[i] @ tg) * tg); F.append((tg, nn)); rows.append(band_row(CEN[i], tg, nn, W2s[i], TKB / 2))
    def cap(i, sgn):
        tg, nn = F[i]; return [band_row(CEN[i] + sgn * W2s[i] * np.sin(a) * tg, tg, nn, max(W2s[i] * np.cos(a), 0.0015), TKB / 2 * (1 - 0.35 * np.sin(a) ** 4)) for a in np.linspace(0, np.pi / 2, 4)[1:]]
    allr = cap(0, -1)[::-1] + rows + cap(len(CEN) - 1, 1)
    grid(allr, color, 'strap', 'chest', cap0=np.mean(allr[0], 0), cap1=np.mean(allr[-1], 0), tag=tag)
for sg in (1, -1):
    P0 = [np.array([AXO[0] + sg * np.sin(np.radians(t)) * 0.2, AXO[1] - np.cos(np.radians(t)) * 0.2, z]) for t, z in CTRL]
    C_, I_ = catmull(P0, 4)
    NRM_ = np.zeros_like(C_); HIT = np.zeros(len(C_), bool)
    for i, p in enumerate(C_):
        o = np.array([AXO[0], AXO[1], p[2]]); d = nrm(p - o)
        h = BVH_T.ray_cast(Vector(o.tolist()), Vector(d.tolist()), 1.0)
        if h[0] is None:
            q, nq, _, dq = BVH_NH.find_nearest(Vector(p.tolist()), 0.1)
            if q is None: continue
            h = (q, nq)
        q = np.array(h[0])
        if inside_pack(q): C_[i] = q; NRM_[i] = d; continue
        n_ = nrm(np.array(h[1])); C_[i] = q; NRM_[i] = n_ if n_ @ d > 0 else -n_; HIT[i] = True
    hi = np.where(HIT)[0]
    for i in np.where(NRM_.any(1) == False)[0]: NRM_[i] = NRM_[hi[np.argmin(np.abs(hi - i))]]
    for it in range(30):
        NRM_[1:-1] = (NRM_[:-2] + 2 * NRM_[1:-1] + NRM_[2:]) / 4; NRM_ /= np.linalg.norm(NRM_, axis=1)[:, None]
        if it < 9: C_[1:-1] = (C_[:-2] + 2 * C_[1:-1] + C_[2:]) / 4
    for it in range(2):
        dd_ = np.zeros(len(C_))
        for i in hi:
            q, nq, _, _ = BVH_T.find_nearest(Vector(C_[i])); dd_[i] = (C_[i] - np.array(q)) @ NRM_[i]
        for _ in range(8): dd_[1:-1] = np.where(HIT[1:-1], (dd_[:-2] + 2 * dd_[1:-1] + dd_[2:]) / 4, dd_[1:-1])
        C_ -= NRM_ * np.where(HIT, dd_, 0.0)[:, None]
    CEN = C_ + NRM_ * (TKB / 2 - SINK) * HIT[:, None]
    W2s = np.full(len(CEN), 0.046 / 2)
    TG = np.array([CEN[min(i + 1, len(CEN) - 1)] - CEN[max(i - 1, 0)] for i in range(len(CEN))]); TG /= np.linalg.norm(TG, axis=1)[:, None]
    NN = NRM_ - (NRM_ * TG).sum(1)[:, None] * TG; NN /= np.linalg.norm(NN, axis=1)[:, None]; WV = np.cross(TG, NN)
    INP = np.array([inside_pack(p) for p in C_]); oi = np.where(~INP)[0]
    out_ = np.zeros(len(C_), bool); out_[max(oi.min() - 1, 0):min(oi.max() + 2, len(C_))] = True
    ks = int(np.searchsorted(I_, SPLIT))
    # 2026-12-01 修正（独立の検査: 胸の前の下のはしが角ばったくさび・そばに白い毛のとげ）: 前は肩ベルトが腕の根もとの中へ入って、腕の毛との交わりの線が
    # はしに見えた（腕の毛も帯の下へ押し下げてとげが出た）。→ 帯の上の面から外へ光線を出し、3cm 以内で体（腕）に当たる点を「腕の下」とし、
    # 肩ベルトは腕の下に入る前で、腰ベルトは腕の下から出た所で、半円のはしでとじる（はしは胸・わきの毛の面の上で終わる。腕の下は見えないので帯を作らない）
    def covered(i):
        for a_ in (-0.8, 0.0, 0.8):   # 帯の上の面の 3 点から外へ
            o_ = CEN[i] + NN[i] * (TKB / 2 + 0.0005) + WV[i] * a_ * W2s[i]
            if BVH.ray_cast(Vector(o_.tolist()), Vector(NN[i].tolist()), 0.03)[0] is not None: return True
        return False
    COV = np.array([bool(HIT[i] and out_[i] and covered(i)) for i in range(len(CEN))])
    ib0 = int(np.argmin(np.abs(C_[:, 2] - 0.437) + 10 * (I_ > SPLIT) + 10 * (~HIT)))   # 肩ベルトのバックルの点
    e1 = ks; w0 = ks
    after = [i for i in range(ib0 + 2, len(CEN)) if COV[i]]
    if after and after[0] <= ks + 1:
        e1 = after[0] - 2   # 半円のはし（帯の幅の半分）が腕に届かないよう 1 点手前
        run = after[0]
        while True:   # 腰ベルトは、腕の下から出て 4 点以上つづけて見える所から（すき間の小さな窓には作らない）
            while run + 1 < len(CEN) and COV[run + 1]: run += 1
            nxt = [i for i in range(run + 1, min(run + 5, len(CEN))) if COV[i]]
            if not nxt: break
            run = nxt[0]
        w0 = run + 2
        # はしが腕の手前の空中で終わって見えないよう、腕の下（覆われた所）へ 2 点まで入れる。ただし帯の上の面が体（腕）にめりこむ点には入れない
        def pen(i):
            for a_ in (-0.8, 0.0, 0.8):
                o_ = CEN[i] + NN[i] * (TKB / 2) + WV[i] * a_ * W2s[i]; q_, nq_, _, _ = BVH.find_nearest(Vector(o_.tolist()))
                if q_ is not None and (o_ - np.array(q_)) @ np.array(nq_) < -0.0005: return True
            return False
        for k_ in range(3):
            if not pen(w0 - 1): w0 -= 1
            else: break
    if COV[ks] and w0 > ks:   # 色の切りかえの点が腕の下なら、腰ベルトは前と同じく腕の下から（はしは腕の下 2 点の奥にかくす）
        w0 = ks + 2 if COV[min(ks + 2, len(CEN) - 1)] else ks
    # 2026-12-02 修正（独立の検査: 手の近くで肩ベルトのはしがくさびの形・肩ベルトに薄いピンクのまだら（さかいが破れた形））: 前は肩ベルトのはしと
    # 腰ベルトのはじめが同じ点・同じ高さで重なり、2 つの半円のはしが交わってちらついた（まだら）。肩ベルトのはしは腕の根もとの折れに入ってくさびに見えた。
    # → 肩ベルトは腕の手前 3 点で終え、はしの 5 点を外へ 3mm 持ち上げて、腰ベルトの上にのる半円のはしにする（腰ベルトは 1 点手前から、肩ベルトの下ではじまる）
    if w0 == ks and e1 == ks:
        e1 = ks - 3; w0 = e1 - 1
    m1 = out_.copy(); m1[e1 + 1:] = False; m2 = out_.copy(); m2[:w0] = False
    LIFT = np.zeros(len(CEN)); kk_ = np.arange(len(CEN)); LIFT[kk_ <= e1] = 0.003 * np.clip((kk_[kk_ <= e1] - (e1 - 5)) / 4.0, 0, 1)
    LOG.setdefault('strap_cover', []).append(dict(side=sg, covered=[int(i) for i in np.nonzero(COV)[0]], ks=ks, ib=ib0, pink_end=int(e1), waist_start=int(w0), n=len(CEN)))
    # 帯の下・へりの毛を下げる（帯のある所だけ）: 帯の幅の中は帯の下面より 0.8mm 下、へりの外 1.5〜8mm で帯の上面の高さまでなだらかに（毛が帯を突き抜けない・へりが毛に埋もれない）。
    # 2026-12-01 修正（検査: 首の後ろ・肩・腕の根もとで帯のへりが欠けて毛が突き抜けた）: 前は頭の点を動かさず、へりの外は下げなかった。
    # 頭の点も（顔の材質の点はのぞく）帯の上 6mm までの毛は下げる。はしの先も同じ（半円の外 8mm まで）
    VIS = np.nonzero((m1 | m2) & HIT)[0]
    ENDS = {}
    for seg_ in (np.nonzero(m1 & HIT)[0], np.nonzero(m2 & HIT)[0]):
        if len(seg_): ENDS[int(seg_[0])] = -1; ENDS[int(seg_[-1])] = 1
    kdc = KDTree(len(VIS))
    for k_, i in enumerate(VIS): kdc.insert(CEN[i], k_)
    kdc.balance(); ntuck = 0
    for v in BODYV:
        if v.index in FACEVS: continue
        hd_ = v[dfL].get(HEADG, 0) > 0.01
        co = np.array(v.co); _, k_, dd = kdc.find(co)
        if dd > 0.05: continue
        i = int(VIS[k_]); r_ = co - CEN[i]; h_ = r_ @ NN[i]; w = r_ @ WV[i]; tt = r_ @ TG[i]
        if abs(tt) > 0.025 or h_ > (0.006 if hd_ else 0.012) or h_ < -TKB / 2 - 0.004: continue
        aw = abs(w) - W2s[i]
        if i in ENDS and tt * ENDS[i] > 0: aw = np.hypot(w, tt) - W2s[i]
        elif abs(tt) > 0.012: continue
        if aw > 0.008: continue
        hmax = -TKB / 2 - 0.0008 + max(aw - 0.0015, 0.0) / 0.0065 * (TKB + 0.0015)
        if h_ > hmax: v.co = Vector(co - NN[i] * (h_ - hmax)); ntuck += 1
    band(CEN[m1] + NN[m1] * LIFT[m1][:, None], NRM_[m1], W2s[m1], 'strap', 'strap')
    # 腰ベルト: 腕の下（覆われた所）に入る前で半円のはしでとじ（腕の根もとの面に当てる）、腕の後ろから出た所で また半円のはしではじめる
    #（前は腕の下へそのまま通して、腕の面との交わりがくさびの形に見えた。腕は動かさないので、腕の下のすき間は見えない）
    cv_ = [i for i in np.nonzero(COV)[0] if i > w0]
    if cv_:
        c0_ = cv_[0]; run = c0_
        while True:
            while run + 1 < len(CEN) and COV[run + 1]: run += 1
            nxt = [i for i in range(run + 1, min(run + 5, len(CEN))) if COV[i]]
            if not nxt: break
            run = nxt[0]
        m2a = m2.copy(); m2a[c0_:] = False; m2b = m2.copy(); m2b[:run + 2] = False
        LOG['strap_cover'][-1].update(waist_front_end=int(c0_ - 1), waist_back_start=int(run + 2))
        for mm_ in (m2a, m2b):
            if mm_.sum() >= 2: band(CEN[mm_], NRM_[mm_], W2s[mm_] * 0.92, 'waist', 'waist_belt')
    else:
        band(CEN[m2], NRM_[m2], W2s[m2] * 0.92, 'waist', 'waist_belt')
    # 肩ベルトのバックル（29）: 胸の前（z 0.365 の点）の紫の四角い枠（盛り上がりの板＋横棒）
    ib = int(np.argmin(np.abs(C_[:, 2] - 0.437) + 10 * (I_ > SPLIT) + 10 * (~HIT)))
    tg, nn = TG[ib], NN[ib]; wv = np.cross(tg, nn); c0 = CEN[ib] + nn * (TKB / 2 + 0.0015)
    Rm = np.c_[wv, nn, tg]
    P_ = rbox_rows([0, 0, 0], [0.027, 0.003, 0.024], 0.25, 20, 6)
    grid([[c0 + Rm @ p for p in row] for row in P_[0]], 'buckle', 'strap', 'chest', cap0=c0 + Rm @ P_[1], cap1=c0 + Rm @ P_[2], tag='buckle')
    stube([c0 + nn * 0.0034 - wv * 0.021, c0 + nn * 0.0034 + wv * 0.021], [nn, nn], 0.0026, 0.0018, 'buckle', 'strap', 'chest', segs=8, tag='buckle_bar')
    LOG.setdefault('strap', []).append(dict(side=sg, hit=int(HIT.sum()), n=len(C_), tucked=ntuck))

