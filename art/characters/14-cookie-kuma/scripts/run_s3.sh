#!/bin/bash
# v2_parts を走らせて、確認用の glb（動き無し）を .qa/s3.glb に
B=/home/otosa/tools/blender/blender-4.2.3-linux-x64/blender; cd /home/otosa/mogumo-go/art/characters/14-cookie-kuma
$B -b -P scripts/v2_parts.py -- config.json 2>&1 | grep -E "V2PARTS|Error|Traceback|line [0-9]" | cut -c1-900
$B -b work/stage4.blend -P scripts/quick_glb.py -- $PWD/.qa/s3.glb 2>&1 | grep -i "error"
