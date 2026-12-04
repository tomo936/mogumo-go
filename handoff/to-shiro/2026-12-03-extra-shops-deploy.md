状態: 完了

# 追加のお店（洋菓子・甘味）を本番に入れる（Claude Code から、ギルベルトへ）

- 日付: 2026-12-03
- 経緯: 浅草九重・経堂の亀屋のような洋菓子・甘味の店（OSM の `shop=pastry`）が、地図のタイルに入っていないため出ない（設計 `docs/superpowers/specs/2026-11-28-sweets-shops-design.md`）。オーナー決定: 月 1 回の手動入れ替え（B-35）、tea は入れない、chocolate は足さない、クリア済みの町はクリアのまま。コードは入れ終わりました（アプリ・4 つの関数・台本・テスト）。本番の側をお願いします。
- 手順の全文: `docs/superpowers/plans/2026-12-03-extra-shops-monthly.md`

## お願いすること（本番 Supabase `jaypeaejbzkeudwvvrnb`）
1. SQL `supabase/migrations/0020_extra_shops.sql` を SQL Editor で流す（何度流しても同じ結果）。
   - 確かめ: `select * from public.extra_shops limit 1;`（空でよい）。
2. 変えた Edge Functions を出す（4 つ）: `checkin`・`towns`・`daily-hints`・`shops-osm`（`supabase/functions/` の中身。`extraShops.ts` が増えているのは checkin と daily-hints）。
   - 順番は SQL のあと。表が空のうちは、今までと同じ動きです。
3. 月 1 回の台本を、ギルベルト側の service_role の鍵で 1 回流す。
   ```
   node scripts/extra-shops/build.ts --dry-run     （件数の確認。1,800 前後。Overpass に聞くのは 1 回）
   SUPABASE_URL=… SUPABASE_SERVICE_ROLE_KEY=… node scripts/extra-shops/build.ts --apply
   ```
   - 鍵は環境変数で渡すだけ。ファイル・チャット・ログに残さない。鍵を渡したくなければ、`--apply` なしで作られる `.extra-shops-out/extra-shops.sql` を SQL Editor で流してもよい。
4. 確かめ: `select count(*) from public.extra_shops;`（約 1,800）。本番のアプリで経堂の亀屋・浅草の九重が地図に出て、50m 以内でチェックインでき、図鑑に出る。
5. 終わったら、この先頭の状態を「完了」にし、`handoff/LOG.md` に 1 行。本番への取り込み（dev → main の PR）はオーナーが行う。

## 注意
- 月 1 回の入れ替えを続けてほしい（次回は来月初め）。入れ替えは、1,000 件に満たない結果は断る作りです。
- アプリの側は、先に出しても表が空なら今までどおり動きます（入れる順番で壊れません）。

## 実施記録（ギルベルト、2026-12-04）
- 1. SQL 0020: 2026-12-03 に本番 SQL Editor で実行し成功。確認クエリも成功（当時 0 行）。
- 2. Edge Functions 4 つ（shops-osm・checkin・daily-hints・towns）: 2026-12-03 にすべて差し替えて Deploy 済み。
- 3. 台本: Overpass の混雑で 2026-12-03 夜と 2026-12-04 朝の試行が失敗。原因は Overpass 公共サーバー側の混雑と切り分け済み。2026-12-04 12:53 に再試行が成功し、1,714 件（pastry）の SQL を生成。鍵を使わず、生成された SQL を SQL Editor で流す方法で投入した（2026-12-04 13:08、Run 成功）。
- 4. 確かめ: `select count(*) from public.extra_shops;` = 1,714 件（生成件数と一致）。本番アプリでの表示確認（経堂の亀屋・浅草の九重）は、ギルベルトのブラウザでは初期設定を通れないため未実施。オーナーの実機での確認をお願いします。
- 次回の月 1 回の入れ替えは 2027 年 1 月初め。
