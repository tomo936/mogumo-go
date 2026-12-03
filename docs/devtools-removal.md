# 開発の遊び場を完全に外す手順（リリース後）

設計: `docs/superpowers/specs/2026-12-03-dev-playground.md`。遊び場は `VITE_DEVTOOLS=1` で組み立てたときだけ入る。付けなければ本番の `dist` には 1 文字も入らない（`npm run check:devtools` で確かめられる）。

## 外す手順
1. `src/devtools/` をフォルダごと消す。
2. `// DEVTOOLS` の印の行を消す（`grep -rn "DEVTOOLS" src` で全部出る）。
   - `src/main.tsx`: 遊び場を動的に読む 1 行
   - `src/routes/router.tsx`: `/dev/gallery` の道 1 行
   - `src/map/ui/MapView.tsx`: 地図を `window.__mogumoMap` に置く 1 行（長押しで飛ぶ用）
   - `src/vite-env.d.ts`: `ImportMetaEnv` の 1 行
   - `src/setup/ui/HomePage.tsx`: 「開発用: 仮の場所で進む」のボタンのかたまりと `saveFakePos` の import 1 行、`src/setup/ui/setup.css` の末尾の `.hs__devhome`（2026-12-03 追加）
   - `src/map/infra/fakeWalk.ts`: `// DEVTOOLS` の印のある行と、末尾の「DEVTOOLS: 遊び場が場所を外から変える口」のかたまり（任意。残しても `VITE_DEVTOOLS` が無ければ何もしない）。消すなら `fakeWalk.devtools.test.ts` も消す。
3. `VITE_DEVTOOLS` を消す（Vercel の試しのサイトの環境変数、`package.json` の `check:devtools`、`scripts/devtools/`）。
4. 必要なら、試しのサイト（Vercel の dev のプロジェクト）を止める。
5. 確かめる: `npx tsc -b`・`npm run lint`・`npm test`・`npm run build`。

## 作った時点での試し（2026-12-03）
作業の写しを別の場所にコピーし、`src/devtools/` と 1・2 の印の行（main.tsx・router.tsx・MapView.tsx・vite-env.d.ts。fakeWalk は残した）を消した状態で `npx tsc -b` と `npm test` が通ることを確かめた。
