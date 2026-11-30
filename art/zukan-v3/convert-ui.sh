#!/bin/bash
# 図鑑 v3 一覧の部品を、アプリ用の WebP にする。使い方: bash art/zukan-v3/convert-ui.sh
# 大きさは表示の 3 倍（iPhone）。9 分割で伸ばす部品（card・card-locked・panel-count・tab・tab-on・pill・pill-locked）は元の大きさのまま。
set -e
cd "$(dirname "$0")/../.."
out=src/assets/zukan-v3
mkdir -p $out
conv() { ffmpeg -y -loglevel error -i "art/zukan-v3/ui/$1.png" -vf "scale=$2:$3:flags=lanczos" -c:v libwebp -lossless 0 -quality ${4:-82} -compression_level 6 "$out/$1.webp"; }
conv card 560 700 78
conv card-locked 560 700 72
conv panel-count 1100 200
conv tab 360 130
conv tab-on 360 130
conv pill 460 110
conv pill-locked 460 110
conv ribbon 900 270
conv badge-new 240 160
conv bubble-complete 420 200
conv mark-done 96 96
conv mark-lock 96 112
conv visit 60 60
conv hint 60 60
conv tab-next 120 120
conv crown 54 45
# 背景の町（852×1846。カードの後ろにくっきり出す）
ffmpeg -y -loglevel error -i art/zukan-v3/bg-town.png -c:v libwebp -quality 68 -compression_level 6 "$out/bg-town.webp"
