// 霧の調整値。何も import しない。
export const CELL_M = 25 // 霧のセルの一辺
export const REF_LAT_DEG = 35 // セルの経度幅を決める基準緯度
export const HOME_CLEAR_RADIUS_M = 200 // 自宅まわりの最初から晴れている半径
export const FOG_FAR_HALF_M = 3500 // 遠くの雲（大きな塊）を置く範囲の半幅。斜めに引いたとき、遠くの地面がむき出しに見えないように
export const FOG_FAR_STEP_M = 150 // 遠くの雲の格子の間隔（近くの 30m より粗い）
export const FOG_HALF_M = 1200 // 雲の塊を置く範囲の半幅（現在地から）
export const FOG_REBUILD_M = 700 // 雲の塊を置き直す移動距離
export const CLUMP_STEP_M = 30 // 雲の塊の格子の間隔（六角格子）
export const CLUMP_JITTER = 0.35 // 格子からのずれ（間隔に対する割合）
export const CLUMP_MIN_M = 24 // 塊の半幅の最小
export const CLUMP_MAX_M = 40 // 塊の半幅の最大
export const CLUMP_EDGE_M = 8 // 晴れたセルの中心から雲の端までの最小距離
export const FOG_RESORT_DEG = 2 // 地図がこれだけ回ったら重ね順を並べ直す
export const WAVE_SPEED_MPS = 210 // 霧が晴れる波が広がる速さ
export const POP_S = 0.55 // 塊がふくらんで縮む（はじける）時間
export const THIN_RADIUS_M = 35 // 薄くなる範囲の半径（お店から）
export const THIN_FULL_M = 30 // 薄さが最大になる距離。薄さの式（wave.ts の thinAmount）が使う
export const THIN_START_M = 50 // 霧の中のお店で、この距離から薄くなり始める
// 自分のキャラの前の雲を透かす帯（2026-12-03。値は身長に対する割合。足元 0・頭 1）。腰から下は雲に埋まって見える
// 透かす所は楕円（四角だとふちが見えた。2026-12-04 オーナー「雲中もおかしい」）。下のふちは腰
export const ME_HOLE_BOTTOM = -0.08 // 楕円の下（ぼかしの外側）。ぼかしの内側が身長の 0.15 ほどで、腰から上（上 6 割強）は必ず見える
export const ME_HOLE_TOP = 1.35 // 楕円の上（頭の上）
export const ME_HOLE_HALF_W = 0.55 // 楕円の横の半径（腕・髪が収まる幅）
export const ME_HOLE_FEATHER = 0.28 // ふちのぼかし（楕円の半径に対する割合。大きいほどふわっと消える）
// 雲の厚み（m）。雲の奥行きを塊の真ん中のこの高さの点にする。雲の中や雲のすぐ後ろの建物・キャラは、下のこの高さぶんが雲に沈む
// （2026-12-04 オーナー「建物がまだ雲の中じゃなくて上にある、中にして欲しい」）
export const CLOUD_THICK_M = 3
