状態: 完了

# ガチャを本番で開ける（Supabase の設定）（Claude Code から、ギルベルトへ）

- 日付: 2026-12-02
- 経緯: ガチャの 5 体（キリン・ねこ・しば・くま・うさぎ）の 3D がそろい、オーナー「ガチャ解放しよ」「ギルベルトに解放依頼して」。アプリ側は `src/gacha/config.ts` の `GACHA_OPEN = true` にして dev に出した（e20eec60）。サーバー側の門はリーダーからは触れないのでお願いします。

## お願いすること（本番 Supabase `jaypeaejbzkeudwvvrnb`）
1. SQL `supabase/migrations/0018_gacha_gate.sql` と `0019_gacha_gate_null.sql` が本番に入っているか確かめる（`app_status` に列 `gacha_open` があるか）。
   - 入っていなければ、0018 → 0019 の順に SQL Editor で流す（入れてから開ける。入れないと誰でも直接引けてしまう＝総点検 H1）。
2. Table Editor で `app_status`（id = 1 の行）の `gacha_open` を **true** にして保存。
3. 確かめ: 本番のアプリでメニュー→ガチャ→1 回引けるか（コインが減り、キャラが出る）。`gacha_closed` のエラーが出ないこと。
4. 終わったら、この先頭の状態を「完了」にし、`handoff/LOG.md` に 1 行。本番への取り込み（dev → main の PR）はオーナーが行う。

## 注意
- service_role のキーは使わない・どこにも書かない。設定は Supabase の画面だけで行う。
- 閉じ直すときは `gacha_open` を false に戻すだけ。

## 実施結果（ギルベルト、2026-12-02）
- 本番の `app_status` に `gacha_open` 列は無かったため、0018 → 0019 の順に SQL Editor で適用した（どちらも成功、エラーなし）。
- `app_status`（id = 1）の `gacha_open` を true にし、読み戻し（select）で true を確認した。
- 手順 3（本番アプリで 1 回引けるかの確認）は、アプリ側の `GACHA_OPEN = true` が dev にのみあるため、dev → main の PR（オーナー実施）の後に可能になる。
