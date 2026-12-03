-- =============================================================================
-- もぐもGO マイグレーション 0021（行きたいリスト F-1）
--
-- 決まり（設計 docs/uiux/2026-12-03-ui-audit.md の 6 章 F-1）:
--   - お店のシートの「行きたい」を押すと 1 行入る。チェックインしたらアプリが消す（行ってない店だけが並ぶ）。
--   - 本人だけが読める・入れる・消せる。更新は無し（入れ直す）。ほかの人には一切見えない。
--   - 1 人 500 軒まで（trigger で数える。ポリシーの中で数えると再帰するため）。
--   - 地図だけの店（osm:・osmx:）は shops に入っていないことがあるので、外部キーは付けず、店の名前・位置・種類を写して持つ。
--   - ゲスト（匿名ログイン）も使える。感想と違って公開しない自分用の印なので、0013 のような制限は付けない。
--     ゲストが Google をつなぐと同じ user_id のまま引き継がれる。
--   - 退会は profiles への on delete cascade で消える（delete-account の変更は不要）。
-- 適用: 0020 のあとに、Supabase SQL Editor に全体を貼って Run する（何度流しても同じ結果）。
--
-- 手で確かめる:
--   select policyname, cmd from pg_policies where tablename = 'want_to_go' order by cmd;  → delete・insert・select の 3 行（update は無い）
--   select tgname from pg_trigger where tgrelid = 'public.want_to_go'::regclass and not tgisinternal;  → want_to_go_cap_trg
-- =============================================================================

create table if not exists public.want_to_go (
  user_id    uuid             not null default auth.uid()
               references public.profiles (user_id) on delete cascade,
  shop_id    text             not null check (shop_id ~ '^(hp|osm|osmx):[A-Za-z0-9_-]{1,40}$'),
  name       text             not null check (btrim(name) <> '' and char_length(name) <= 80),
  lat        double precision not null check (lat between -90 and 90),
  lng        double precision not null check (lng between -180 and 180),
  kind       text             not null check (char_length(kind) between 1 and 20),
  created_at timestamptz      not null default now(),
  primary key (user_id, shop_id)
);

create index if not exists want_to_go_user_created_idx on public.want_to_go (user_id, created_at desc);

alter table public.want_to_go enable row level security;
revoke all on table public.want_to_go from public, anon, authenticated;
grant select, insert, delete on table public.want_to_go to authenticated; -- 更新は無し（入れ直す）

drop policy if exists want_to_go_select_own on public.want_to_go;
create policy want_to_go_select_own on public.want_to_go
  for select to authenticated using ((select auth.uid()) = user_id);

drop policy if exists want_to_go_insert_own on public.want_to_go;
create policy want_to_go_insert_own on public.want_to_go
  for insert to authenticated with check ((select auth.uid()) = user_id);

drop policy if exists want_to_go_delete_own on public.want_to_go;
create policy want_to_go_delete_own on public.want_to_go
  for delete to authenticated using ((select auth.uid()) = user_id);

-- 入れすぎ防止（1 人 500 軒まで）。アプリは want_to_go_full を見て「いっぱいです」と出す
create or replace function public.want_to_go_cap() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if (select count(*) from public.want_to_go where user_id = new.user_id) >= 500 then
    raise exception 'want_to_go_full' using errcode = 'P0001';
  end if;
  return new;
end $$;

revoke all on function public.want_to_go_cap() from public, anon, authenticated;

drop trigger if exists want_to_go_cap_trg on public.want_to_go;
create trigger want_to_go_cap_trg before insert on public.want_to_go
  for each row execute function public.want_to_go_cap();
