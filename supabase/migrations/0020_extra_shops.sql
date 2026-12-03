-- 0020 追加のお店（地図のタイルに入っていない種類のお店）。設計 docs/superpowers/specs/2026-11-28-sweets-shops-design.md
--   地図のタイル（OpenFreeMap）には shop=pastry（洋菓子・甘味の店）が入っていない。
--   月 1 回、台本 scripts/extra-shops/build.ts が OpenStreetMap から日本全体の分を集めてこの表に入れ替える。
--   shop_id は 'osmx:n<番号>'（点）・'osmx:w<番号>'（建物の形。位置は中心）。タイルの 'osm:<番号>' とは別の印。
--   読めるのはログインした人（ゲスト含む）。書けるのは service_role だけ（台本・Edge Function）。
--   何度流しても同じ結果。

create table if not exists public.extra_shops (
  shop_id    text             primary key check (shop_id ~ '^osmx:[nw][0-9]+$'),
  name       text             not null check (char_length(btrim(name)) > 0),
  lat        double precision not null check (lat between -90 and 90),
  lng        double precision not null check (lng between -180 and 180),
  osm_tag    text             not null check (char_length(osm_tag) between 1 and 32), -- 'pastry' など
  tile14     text             not null check (tile14 ~ '^[0-9]+/[0-9]+$'),           -- ズーム 14 のタイル 'x/y'（引くときの索引）
  updated_at timestamptz      not null default now()
);

create index if not exists extra_shops_tile14_idx on public.extra_shops (tile14);

alter table public.extra_shops enable row level security;

drop policy if exists extra_shops_select on public.extra_shops;
create policy extra_shops_select on public.extra_shops for select to authenticated using (true);

revoke all on table public.extra_shops from public, anon, authenticated;
grant select on table public.extra_shops to authenticated;
grant select, insert, update, delete on table public.extra_shops to service_role;

-- アプリ用: タイル（'x/y' の文字）のお店だけ返す。1 回 25 枚まで（地図の見える範囲より十分広い）
create or replace function public.extra_shops_in_tiles(tiles text[])
returns table (shop_id text, name text, lat double precision, lng double precision, osm_tag text)
language sql
stable
security definer
set search_path = ''
as $$
  select e.shop_id, e.name, e.lat, e.lng, e.osm_tag
  from public.extra_shops e
  where coalesce(array_length(tiles, 1), 0) between 1 and 25
    and e.tile14 = any (tiles);
$$;

revoke all on function public.extra_shops_in_tiles(text[]) from public, anon, authenticated;
grant execute on function public.extra_shops_in_tiles(text[]) to authenticated;
