状態: 未対応

# 行きたいリスト（F-1）を本番に入れる（Claude Code から、ギルベルトへ）

- 日付: 2026-12-03
- 経緯: お店のシートの「行きたい」でお店を保存し、地図のピンの旗・図鑑の「行きたい」・記録の「行きたいリスト」で見られる機能（`docs/uiux/2026-12-03-ui-audit.md` の 6 章 F-1）。コードはブランチ `feat/want-to-go`（`feat/map-filter` の上）。オーナーが見てから dev に入れます。**オーナーの了承が出るまで、本番には流さないでください。** 了承後、アプリ（dev → main）と一緒に次をお願いします。

## お願いすること（本番 Supabase `jaypeaejbzkeudwvvrnb`）
1. SQL `supabase/migrations/0021_want_to_go.sql` を SQL Editor に全体貼って Run（何度流しても同じ結果。0020 のあと）。
   - 表 `want_to_go`（user_id, shop_id, name, kind, lat, lng, created_at。主キー (user_id, shop_id)）。RLS は本人の select・insert・delete だけ（update なし）。1 人 500 軒までを trigger で断る（`want_to_go_full`）。
   - ゲスト（匿名ログイン）も使えます（自分だけが見る印で、公開しないため。感想のような `is_guest()` の制限は付けていません）。
2. 確かめ:
   - `select policyname, cmd from pg_policies where tablename = 'want_to_go' order by cmd;` → delete・insert・select の 3 行（update は無い）。
   - `select tgname from pg_trigger where tgrelid = 'public.want_to_go'::regclass and not tgisinternal;` → `want_to_go_cap_trg`。
   - 余裕があれば `scripts/e2e/want-to-go-rls.mjs`（dev で、別人 2 人のトークンを環境変数で渡す）。
3. 終わったら、この先頭の状態を「完了」にし、`handoff/LOG.md` に 1 行。

## 注意
- Edge Functions の変更はありません。退会（`delete-account`）は `profiles` への `on delete cascade` で行も消えます。
- アプリを先に出して表が無いと、行きたいの読み込みが失敗して「行きたい」ボタンが出ないだけで、ほかは今までどおり動きます（SQL を先に流すのが順番どおり）。
- プライバシーポリシー（`src/legal/ui/PrivacyPolicy.tsx`）に行きたいリストを足しました（2026-12-03 改定）。
