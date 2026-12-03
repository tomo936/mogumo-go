// 表 extra_shops（SQL 0020）の 1 軒を、アプリが言う番号で確かめる（Deno 専用）。位置はアプリの言うことを信じず、この表の位置を使う。
// タイルを読む verifyOsm と同じ形の答えを返す。daily-hints/extraShops.ts と同じ中身にすること（keep in sync。テストで確かめる）。
import type { SupabaseClient } from 'npm:@supabase/supabase-js@2'
import { poiFromExtraRow } from './core.ts'

export async function verifyExtra(db: SupabaseClient, shopId: string): Promise<{ name: string; subclass: string; lng: number; lat: number } | null> {
  const { data, error } = await db.from('extra_shops').select('shop_id, name, lat, lng, osm_tag').eq('shop_id', shopId).maybeSingle()
  if (error) throw new Error('extra_shops read')
  return poiFromExtraRow(data, shopId)
}
