#!/bin/bash
# 確認用: grid.sh "<qa-page の ? 以降>" <出力 png> <列の数>。撮った順（名前の順）に、列の数ずつ並べる
D=$(mktemp -d ${TMPDIR:-/tmp}/kqa-XXXX)
bash /home/otosa/mogumo-go/art/characters/14-cookie-kuma/scripts/qa.sh "$1" $D > /dev/null
C=$3; FILES=($(ls $D/*.png | sort)); N=${#FILES[@]}; ROWS=()
for ((r = 0; r * C < N; r++)); do
  ARGS=""; K=0
  for ((c = 0; c < C && r * C + c < N; c++)); do ARGS="$ARGS -i ${FILES[$((r * C + c))]}"; K=$((K + 1)); done
  if [ $K -lt $C ]; then for ((c = K; c < C; c++)); do ARGS="$ARGS -i ${FILES[0]}"; done; fi
  ffmpeg -v error -y $ARGS -filter_complex "hstack=inputs=$C" $D/row$r.png 2>/dev/null || cp ${FILES[$((r * C))]} $D/row$r.png
  ROWS+=($D/row$r.png)
done
if [ ${#ROWS[@]} -gt 1 ]; then ARGS=""; for f in "${ROWS[@]}"; do ARGS="$ARGS -i $f"; done; ffmpeg -v error -y $ARGS -filter_complex "vstack=inputs=${#ROWS[@]}" "$2"; else cp ${ROWS[0]} "$2"; fi
echo "saved $2 ($N shots)"
