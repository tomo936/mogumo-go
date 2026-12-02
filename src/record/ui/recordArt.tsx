// 記録の画面の絵（CSS／SVG。見本 art/reference/record-v2/record-1201.png から色を測って描いた止まった絵。動かさない）。
const S = '#8a4f27' // 絵の縁の茶
export const ChevronR = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" fill="none" stroke="currentColor" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" /></svg>
)
// 看板の絵: 折りたたんだ地図とピン
export const SignArt = () => (
  <svg viewBox="0 0 52 52" aria-hidden="true">
    <path d="M4 14l14-5 16 5 14-5v30l-14 5-16-5-14 5z" fill="#fbe39a" stroke={S} strokeWidth="2.4" strokeLinejoin="round" />
    <path d="M18 9v30M34 14v30" stroke={S} strokeWidth="1.6" />
    <path d="M10 28q6-6 10 0M38 22q-4 6-8 2" fill="none" stroke="#f0a64a" strokeWidth="2" strokeLinecap="round" />
    <path d="M27 8c-5 0-8 3.4-8 7.5 0 5 8 12 8 12s8-7 8-12C35 11.400 32 8 27 8z" fill="#ff8a29" stroke="#fff" strokeWidth="2" />
    <circle cx="27" cy="15.500" r="3" fill="#fff" />
  </svg>
)
export const TabPin = () => (
  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 21.500s-6.500-5.500-6.500-11a6.500 6.500 0 1 1 13 0c0 5.500-6.500 11-6.500 11z" /><circle cx="12" cy="10.500" r="2.300" /></svg>
)
export const TabStar = () => (
  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" aria-hidden="true"><path d="M12 3l2.700 5.700 6.200.8-4.500 4.300 1.100 6.200L12 17l-5.500 3 1.100-6.200L3.100 9.500l6.200-.8z" /></svg>
)
export const RouteIcon = () => (
  <svg width="26" height="26" viewBox="0 0 28 28" aria-hidden="true">
    <circle cx="14" cy="14" r="12.500" fill="#fff3e0" stroke="#ff8a29" strokeWidth="2" />
    <path d="M5.500 20l6-8 3.500 4 3-3.500 4.500 7.500z" fill="#7bbf6a" stroke="#4f9a4a" strokeWidth="1.400" strokeLinejoin="round" />
    <circle cx="19" cy="9" r="2" fill="#ffb347" />
  </svg>
)
export const ShopIcon = () => (
  <svg width="26" height="26" viewBox="0 0 28 28" aria-hidden="true">
    <path d="M3 11l2.500-6.500h17L25 11z" fill="#ff9b3d" stroke="#d96a12" strokeWidth="1.800" strokeLinejoin="round" />
    <path d="M3 11q2.800 3.500 5.500 0 2.800 3.500 5.500 0 2.800 3.500 5.500 0 2.800 3.500 5.500 0" fill="#fff3e0" stroke="#d96a12" strokeWidth="1.800" />
    <path d="M5 14v10h18V14" fill="#ffe2b8" stroke="#d96a12" strokeWidth="1.800" strokeLinejoin="round" />
    <rect x="11" y="17" width="6" height="7" rx="1" fill="#ff9b3d" />
  </svg>
)
export const SneakerIcon = () => (
  <svg width="46" height="34" viewBox="0 0 46 34" aria-hidden="true">
    <path d="M3 22c0-4 2-6 5-7l7-2 4 3c4 1 9 2 14 5 4 1 6 3 6 6H3z" fill="#ffd25a" stroke="#d98a1c" strokeWidth="2" strokeLinejoin="round" />
    <path d="M3 25h40v4H4z" fill="#fff3e0" stroke="#d98a1c" strokeWidth="2" strokeLinejoin="round" />
    <path d="M17 16l3-3M22 18l3-3" stroke="#fff" strokeWidth="2.400" strokeLinecap="round" />
  </svg>
)
export const MedalIcon = () => (
  <svg width="40" height="44" viewBox="0 0 40 44" aria-hidden="true">
    <path d="M10 2h8l3 12h-8zM30 2h-8l-3 12h8z" fill="#ff7a3d" stroke="#c9501a" strokeWidth="1.800" strokeLinejoin="round" />
    <circle cx="20" cy="28" r="13" fill="#ffc94a" stroke="#d98a1c" strokeWidth="2.200" />
    <circle cx="20" cy="28" r="8.500" fill="#ffe08a" stroke="#d98a1c" strokeWidth="1.600" />
    <path d="M20 22l2 4.200 4.500.6-3.300 3.100.8 4.500L20 32l-4 2.400.8-4.500-3.300-3.100 4.500-.6z" fill="#ff8a29" />
  </svg>
)
export const VisitStar = () => (
  <svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true">
    <path d="M20 4l4.800 10 11 1.400-8 7.600 2 10.800L20 28.400 10.200 33.800l2-10.800-8-7.600 11-1.400z" fill="#ffc94a" stroke="#d98a1c" strokeWidth="2.400" strokeLinejoin="round" />
    <path d="M20 10l2.600 5.600-1.200 4" fill="none" stroke="#fff3c2" strokeWidth="2" strokeLinecap="round" />
  </svg>
)

// 画面の下の町並み（止まった絵。うすい色の家と緑の木。置かなくても使える飾り）
const HOUSES: [number, number, string, string][] = [
  [8, 54, '#c9c4ec', '#8f8ad0'], [54, 62, '#f2cbd0', '#d98a96'], [104, 50, '#f6e3a6', '#d9b04a'], [150, 58, '#bfe0f0', '#74b0d0'],
  [196, 52, '#f2cbd0', '#d98a96'], [242, 64, '#c9c4ec', '#8f8ad0'], [290, 52, '#f6e3a6', '#d9b04a'], [336, 60, '#bfe0f0', '#74b0d0'],
]
export const Scenery = () => (
  <svg className="rc__scenery" viewBox="0 0 390 150" preserveAspectRatio="xMidYMax slice" aria-hidden="true" focusable="false">
    <path d="M0 150V96q40-18 90-8t110 0 110-10 80 8v64z" fill="#cfe9b0" />
    {HOUSES.map(([x, h, wall, roof], i) => (
      <g key={i}>
        <rect x={x} y={118 - h * 0.5} width="38" height={h * 0.5 + 6} fill={wall} />
        <path d={`M${x - 3} ${118 - h * 0.5}l22-16 22 16z`} fill={roof} />
        <rect x={x + 14} y={106} width="10" height="12" rx="2" fill="#fff" fillOpacity=".7" />
      </g>
    ))}
    <path d="M0 150V124q30-14 70-6t60 10 40-6v28zM250 150v-24q40-14 80-8t60 6v26z" fill="#8cc974" />
    <path d="M0 150v-14q24-10 50-4t40 8v10zM300 150v-12q28-12 56-6t34 8v10z" fill="#6db35e" />
    <path d="M150 150v-16q45-8 90 0v16z" fill="#bfe3f4" />
  </svg>
)
