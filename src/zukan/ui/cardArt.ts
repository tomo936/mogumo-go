// 図鑑・感想の画面で使う、種類の絵と星の文字
import type { ShopKind } from '../../shops/domain/shop.ts'

const cards = import.meta.glob('../../assets/shops/cards/*.webp', { eager: true, query: '?url', import: 'default' }) as Record<string, string>
export const cardUrl = (kind: ShopKind) => cards[`../../assets/shops/cards/${kind}.webp`] ?? cards['../../assets/shops/cards/mystery.webp']

// 種類の食べ物の絵（ピンの枠なし。図鑑のタブ・札。作り方 art/prototypes/kind-icons.mjs）
const kinds = import.meta.glob('../../assets/kinds/*.webp', { eager: true, query: '?url', import: 'default' }) as Record<string, string>
export const kindIcon = (kind: ShopKind) => kinds[`../../assets/kinds/${kind}.webp`] ?? kinds['../../assets/kinds/mystery.webp']

export const starText = (n: number) => '★★★★★'.slice(0, n) + '☆☆☆☆☆'.slice(0, 5 - n)

// 図鑑 v3 の一覧のカードのお店の絵（種類 → 絵）。ギルベルトの種類ごとのイラストが届いたら
// src/assets/zukan-v3/shops/<種類>.webp に置くだけで差し替わる。無い種類は今のカードの家の絵
const listShops = import.meta.glob('../../assets/zukan-v3/shops/*.webp', { eager: true, query: '?url', import: 'default' }) as Record<string, string>
export const listArt = (kind: ShopKind) => listShops[`../../assets/zukan-v3/shops/${kind}.webp`] ?? cardUrl(kind)
