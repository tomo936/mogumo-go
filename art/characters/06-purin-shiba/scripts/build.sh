#!/bin/bash
# しば v1 の通し: 段 4（顔）の後から。v1_parts → stage5 → gate6 → ふんわりの印 → avatar.glb
B=/home/otosa/tools/blender/blender-4.2.3-linux-x64/blender; cd /home/otosa/mogumo-go/art/characters/06-purin-shiba
$B -b -P scripts/v1_parts.py -- config.json 2>&1 | grep -E "V1PARTS|Error|Trace|line [0-9]" | cut -c1-400
$B -b -P ../_animal2/scripts/stage5.py -- config.json 2>&1 | grep -E "Error|Trace|line [0-9]"
python3 ../_animal2/scripts/gate6.py $PWD
python3 scripts/set_look.py work/avatar.glb avatar.glb
