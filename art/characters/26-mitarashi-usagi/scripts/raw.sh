#!/bin/bash
# 確かめ用の撮影（キリンのページ、アプリの見た目ではない）: raw.sh <glb（/art/... のパス）> <出力 png> <spec（名前:yaw:elev:px:見える高さ:x:y:z;...）> [列の数]
O=$(mktemp -d ${TMPDIR:-/tmp}/usraw-XXXX)
bash /home/otosa/mogumo-go/art/characters/01-hoshifuru-kirin/scripts/cap.sh "glb=$1&what=shots&s=$3" $O > /dev/null 2>&1
N=$(ls $O/*.png | wc -l); C=${4:-3}; ARGS=""; F=""; i=0
for f in $(ls $O/*.png | sort); do ARGS="$ARGS -i $f"; done
R=$(( (N + C - 1) / C )); L=""
for r in $(seq 0 $((R - 1))); do
  row=""; for c in $(seq 0 $((C - 1))); do k=$((r * C + c)); if [ $k -lt $N ]; then row="$row[$k]"; else row="$row[$((N-1))]"; fi; done
  F="$F${row}hstack=$C[r$r];"; L="$L[r$r]"
done
if [ $R -gt 1 ]; then F="$F${L}vstack=$R"; else F="${F%;}"; F="${F%\[r0\]}"; fi
ffmpeg -v error -y $ARGS -filter_complex "$F" "$2" && echo saved $2
rm -r $O
