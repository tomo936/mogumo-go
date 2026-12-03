// 地図の（ホットペッパーの詳細が無い）お店の id か。タイルのお店は osm:<番号>、表 extra_shops のお店は osmx:n<番号>・osmx:w<番号>
export const isMapShopId = (id: string): boolean => id.startsWith('osm:') || id.startsWith('osmx:')
