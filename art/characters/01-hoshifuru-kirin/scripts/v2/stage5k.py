# キリン v2 の段 5: 共通の stage5.py（_animal2）をそのまま読み、キリンの耳・しっぽの動き（2026-11-17-kirin-rig-design.md）だけを足して動かす。
# 共通の台本は書きかえない（読んだ文字列の 1 か所に、コマごとの耳・しっぽの角度を足す行を入れる）。apply_pose（rig.py）は耳・しっぽの骨があれば動かす。
#   しっぽ: 歩き・走り・うれしいで横に ±tail.swing（先は tail.lag 周おくれて ±tail.swing2、うれしいは 2 倍の速さ）、走りは tail.runLift 持ち上げ、待機は先だけ ±tail.idle2
#   耳: 待機で 1 周に 1 回ずつ左右がぴくっ（ear.twitch、ear.twitchLen 周）、走りで後ろへ ear.runBack、うれしいで上へ ear.joyUp
# 使い方: blender -b -P scripts/v2/stage5k.py -- config.json   （work/stage4.blend を読む。出力は stage5.py と同じ + work/v2-tailear-log.json）
import os, sys, math, json
SRC = '/home/otosa/mogumo-go/art/characters/_animal2/scripts/stage5.py'
sys.path.insert(0, os.path.dirname(SRC))
code = open(SRC).read()
OLD = "p, tg, st = frames[i % N]; p = dict(p); p['y'] = ys[i % N]"
assert code.count(OLD) == 1
code = code.replace(OLD, OLD + "; p.update(KIRIN_EXTRA(name, (i % N) / N)); KIRIN_LOG.setdefault(name, []).append({k: round(math.degrees(v), 2) for k, v in p.items() if k.startswith(('tail', 'ear'))})")
CF = json.load(open(os.path.abspath(sys.argv[sys.argv.index('--') + 1])))
TM = CF['motion']['tail']; EM = CF['motion']['ear']
KIRIN_LOG = {}


def KIRIN_EXTRA(name, ph):
    TAU = 2 * math.pi; e = {}
    if name in ('walk', 'run', 'joy'):
        k = 2 if name == 'joy' else 1
        e['tailSwing'] = TM['swing'] * math.sin(k * TAU * ph)
        e['tailSwing2'] = TM['swing2'] * math.sin(k * TAU * (ph - TM['lag']))
        if name == 'run': e['tailLift'] = TM['runLift']
    else:
        e['tailSwing2'] = TM['idle2'] * math.sin(TAU * ph)
    if name == 'run': e['earBack'] = EM['runBack']
    if name == 'joy': e['earUp'] = EM['joyUp']
    if name == 'idle':
        for s, c in (('L', 0.25), ('R', 0.72)):
            u = (ph - c) / EM['twitchLen']
            if 0 <= u <= 1: e['earUp' + s] = EM['twitch'] * math.sin(math.pi * u) ** 2
    return e


g = dict(__name__='__main__', __file__=SRC, KIRIN_EXTRA=KIRIN_EXTRA, KIRIN_LOG=KIRIN_LOG)
exec(compile(code, SRC, 'exec'), g)
W = g['wpath']
rng = {n: {k: [min(f.get(k, 0) for f in fr), max(f.get(k, 0) for f in fr)] for k in ('tailSwing', 'tailSwing2', 'tailLift', 'earBack', 'earUp', 'earUpL', 'earUpR')} for n, fr in KIRIN_LOG.items()}
json.dump(dict(range_deg=rng, frames=KIRIN_LOG), open(W('v2-tailear-log.json'), 'w'), ensure_ascii=False, indent=1)
print('TAILEAR', json.dumps(rng))
