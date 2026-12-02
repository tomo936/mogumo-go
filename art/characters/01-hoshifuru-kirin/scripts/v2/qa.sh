#!/bin/bash
# 検査シートの撮影: qa.sh "<? 以降>" <出力フォルダ>（キリンの vite 設定と撮影の台本 cap.mjs を使う）
cd /home/otosa/mogumo-go
K=art/characters/01-hoshifuru-kirin/scripts
npx vite --config $K/vite.cap.config.mjs > ${TMPDIR:-/tmp}/vite-qa-kirin.log 2>&1 &
VP=$!
for i in $(seq 1 60); do curl -s -o /dev/null http://localhost:5198/ && break; sleep 0.5; done
PLAYWRIGHT_BROWSERS_PATH=/home/otosa/tools/browsers node $K/cap.mjs "http://localhost:5198/art/characters/01-hoshifuru-kirin/scripts/v2/${PAGE:-sheet.html}?$1" "$2" 2>&1 | grep -v '\[vite\]' | head -20
kill $VP 2>/dev/null
