#!/bin/bash
# 確認用の撮影: shots.sh <glb（/art/... のパス）> <出力 png> <spec（cap-page の s=…）> [横に並べる数]
O=$(mktemp -d /home/otosa/mogumo-go/art/characters/_animal2/.cap-XXXX)
bash /home/otosa/mogumo-go/art/characters/_animal2/scripts/cap.sh "glb=$1&what=shots&s=$3" $O > /dev/null
N=$(ls $O/*.png | wc -l); ARGS=""; for f in $(ls $O/*.png | sort); do ARGS="$ARGS -i $f"; done
ffmpeg -v error -y $ARGS -filter_complex "hstack=inputs=$N" "$2" 2>/dev/null || cp $O/*.png "$2"
rm -rf $O
