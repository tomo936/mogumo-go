#!/bin/bash
# キリン v2 の通し（段 2 から）: stage2 → stage3 → v2/bones → v2/cut → v2/tint → stage4 → v2/make_atlas → v2/parts → v2/stage5k → gate6 → v2/gate_k → set_look → avatar.glb
# 入力の絵は input/erase_kirin.py、生成は ComfyUI run_char_mv.py kirinv 456 v456、色の点は scripts/v2/anchors.py（work/v2-anchors.json）

B=/home/otosa/tools/blender/blender-4.2.3-linux-x64/blender; cd /home/otosa/mogumo-go/art/characters/01-hoshifuru-kirin
A=../_animal2/scripts
F="Error|Trace|line [0-9]"
$B -b -P $A/stage2.py -- config.json 2>&1 | grep -E "$F|GATE2" | cut -c1-200
$B -b -P $A/stage3.py -- config.json 2>&1 | grep -E "$F|GATE3W" | grep -oE "$F|\"pass\": [a-z]+"
$B -b -P scripts/v2/bones.py -- config.json 2>&1 | grep -E "$F"
$B -b -P scripts/v2/cut.py -- config.json 2>&1 | grep -E "$F"
$B -b -P scripts/v2/tint.py -- config.json 2>&1 | grep -E "$F"
$B -b -P $A/stage4.py -- config.json 2>&1 | grep -E "$F"
cp work/stage4.blend work/stage4-face.blend
$B -b -P scripts/v2/make_atlas.py -- config.json 2>&1 | grep -E "$F"
python3 scripts/v2/make_parts.py > /dev/null
$B -b -P scripts/v2/parts.py -- config.json 2>&1 | grep -E "$F"
[ "$1" = "noanim" ] && exit 0
$B -b -P scripts/v2/stage5k.py -- config.json 2>&1 | grep -E "$F|TAILEAR" | cut -c1-400
python3 $A/gate6.py $PWD
[ -f scripts/v2/gate_k.py ] && $B -b -P scripts/v2/gate_k.py -- config.json 2>&1 | grep -E "$F|GATEK" | cut -c1-600
python3 ../26-mitarashi-usagi/scripts/set_look.py work/avatar.glb avatar.glb | cut -c1-200
