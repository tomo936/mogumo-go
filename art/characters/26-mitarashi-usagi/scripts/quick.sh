#!/bin/bash
# 部品を作り直して、動き無しの確かめ用 glb（アプリの見た目の印つき）を書く: quick.sh <名前>  → work/<名前>.glb
cd /home/otosa/mogumo-go/art/characters/26-mitarashi-usagi
B=/home/otosa/tools/blender/blender-4.2.3-linux-x64/blender
python3 scripts/make_parts.py > /dev/null
$B -b -P scripts/v1_parts.py -- config.json 2>&1 | grep -E "Error|Trace|line [0-9]" | cut -c1-400
$B -b work/stage4.blend -P ../06-purin-shiba/scripts/quick_glb.py -- $PWD/work/$1raw.glb 2>&1 | grep Error
python3 scripts/set_look.py work/$1raw.glb work/$1.glb > /dev/null; rm work/$1raw.glb
