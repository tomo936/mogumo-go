#!/bin/bash
# アプリと同じ見た目で撮って横に並べる: shots.sh <glb（/art/... のパス）> <出力 png> <spec（くまの qa-page の s=…）> [mode]
O=$(mktemp -d ${TMPDIR:-/tmp}/nkshot-XXXX)
bash /home/otosa/mogumo-go/art/characters/14-cookie-kuma/scripts/qa.sh "glb=$1&what=shots&mode=${4:-look}&s=$3" $O > $O.log 2>&1
grep -i "error" $O.log | head -3
N=$(ls $O/*.png | wc -l); ARGS=""; for f in $(ls $O/*.png | sort); do ARGS="$ARGS -i $f"; done
if [ $N -gt 4 ]; then H=$(( (N+1)/2 )); ffmpeg -v error -y $ARGS -filter_complex "$(for i in $(seq 0 $((N-1))); do printf "[$i]"; done; echo "xstack=inputs=$N:layout=$(for i in $(seq 0 $((N-1))); do r=$((i/H)); c=$((i%H)); printf "%s" "$( [ $i -gt 0 ] && echo '|')"; printf "%s_%s" "$( [ $c -eq 0 ] && echo 0 || echo $(for k in $(seq 1 $c); do printf 'w0+'; done | sed 's/+$//'))" "$( [ $r -eq 0 ] && echo 0 || echo h0)"; done):fill=white")" "$2"; else ffmpeg -v error -y $ARGS -filter_complex "hstack=inputs=$N" "$2"; fi
rm -rf $O $O.log
