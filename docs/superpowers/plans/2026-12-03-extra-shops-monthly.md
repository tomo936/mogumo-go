# 追加のお店（洋菓子・甘味）を月 1 回入れ替える手順

設計: `docs/superpowers/specs/2026-11-28-sweets-shops-design.md`（案 B・月 1 回の手動。判断ボード B-35「毎月でいい」）。

## これは何
地図のタイル（OpenFreeMap）には、洋菓子・甘味の店（OpenStreetMap の `shop=pastry`。経堂の亀屋・浅草の九重など）が入っていません。
そこで、月に 1 回、日本全体の分（名前のある約 1,800 軒）を Overpass で 1 回だけ集めて、Supabase の表 `extra_shops` に入れ替えます。
アプリと 4 つの関数（checkin・towns・daily-hints・shops-osm）は、この表のお店を地図のタイルのお店に足して使います。
お茶の店（`shop=tea`）とチョコレートの店（`shop=chocolate`）は入れません（オーナー決定）。

## 最初に 1 回だけ
1. SQL `supabase/migrations/0020_extra_shops.sql` を SQL Editor で流す（表と、アプリが引く関数ができる）。
2. 変えた関数を出す: `checkin`・`towns`・`daily-hints`・`shops-osm`（Supabase の Edge Functions）。
3. 下の「毎月の手順」を 1 回流す。流すまでは表が空なので、今までと同じ見え方のまま（壊れません）。

## 毎月の手順（目安 15 分。月初めがおすすめ）
作業はリポジトリの根で行います。出力は `.extra-shops-out/`（Git に入れません）。

1. まず試し（何も書かない）。Overpass に 1 回だけ聞いて、件数だけ見ます。
   ```
   node scripts/extra-shops/build.ts --dry-run
   ```
   「件数: 1800 前後（pastry …）」と出れば正常です。1,000 件に満たないときは、Overpass が混んでいた可能性があるので、10 分以上あけてやり直してください（自動ではやり直しません。Overpass は共用なので、続けて聞かないでください）。
2. 本番の表を入れ替えます。サービスロールの鍵は、その場で環境変数として渡します（ファイルに書かない・画面に出さない・チャットに貼らない）。
   ```
   SUPABASE_URL=https://<プロジェクト>.supabase.co SUPABASE_SERVICE_ROLE_KEY=<鍵> node scripts/extra-shops/build.ts --apply
   ```
   - 入れてから、今回の集めに入っていない店（OpenStreetMap から消えた店）を表から消します。
   - 件数が 1,000 件に満たないと入れ替えません（問い合わせの失敗で表が空になるのを防ぐため）。
   - 先に送らず確かめたいときは `--apply --dry-run`。
3. 聞き直さずにやり直したいとき（入れ替えだけ失敗したとき）は、前に作った JSON を使います。
   ```
   SUPABASE_URL=… SUPABASE_SERVICE_ROLE_KEY=… node scripts/extra-shops/build.ts --apply --from .extra-shops-out/extra-shops.json
   ```
4. 鍵を渡さずに入れたいとき: `.extra-shops-out/extra-shops.sql`（`--apply` なしで流すと作られます）を SQL Editor に貼って Run しても、同じ入れ替えになります。
5. 確かめ: SQL Editor で `select count(*) from public.extra_shops;`（約 1,800）。アプリで経堂の亀屋・浅草の九重が地図に出るか。

## 気をつけること
- 新しく OpenStreetMap に登録された店は、次の月の入れ替えまで出ません。
- 町のお店の数は、町ごとに 30 日ごとに数え直されるので、増えた分は少しずつ反映されます（もうクリアした町はクリアのまま。コンプリートの分母だけ増えます）。
- Overpass には決まった名前（`mogumo-go-extra-shops/1.0`）で 1 回だけ聞きます。個人の情報は入れていません。
- 無料の範囲です（Overpass は無料・表は数百 KB）。
