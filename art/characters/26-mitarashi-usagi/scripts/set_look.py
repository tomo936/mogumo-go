# glb の材質に「ふんわり」の印を付ける（ねこの set_look.py と同じ）。body → fur・face → face・parts → parts・decal（しま・肉球などの切り抜きの絵）→ parts。
# body → fur・face → face・parts → parts・decal（いちご柄などの切り抜きの絵）→ parts。使い方: python3 set_look.py <入力.glb> <出力.glb>
import json, struct, sys
src, dst = sys.argv[1], sys.argv[2]
d = open(src, 'rb').read()
jl = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + jl]); rest = d[20 + jl:]
LOOK = {'body': 'fur', 'face': 'face', 'parts': 'parts', 'decal': 'parts'}
for m in j['materials']:
    if m['name'] in LOOK: m.setdefault('extras', {})['mogumoLook'] = LOOK[m['name']]
    if m['name'] == 'decal' and m.get('alphaMode') != 'MASK': m['alphaMode'] = 'MASK'; m['alphaCutoff'] = 0.5
js = json.dumps(j, separators=(',', ':')).encode()
js += b' ' * ((4 - len(js) % 4) % 4)
out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + len(rest)) + struct.pack('<II', len(js), 0x4E4F534A) + js + rest
open(dst, 'wb').write(out)
print('LOOK', [(m['name'], m.get('extras'), m.get('alphaMode')) for m in j['materials']], len(out))
