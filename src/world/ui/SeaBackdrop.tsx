// 海の背景（止まった絵。動かさない）。うすい水色の地に、やわらかい波の線。
// 見本の気球と雲は、海の上に浮くものとして少しだけ残す（地図の下に置く）。
export function SeaWaves({ id }: { id: string }) {
  return (
    <svg className="wm-sea" aria-hidden="true" focusable="false" preserveAspectRatio="none">
      <defs>
        <pattern id={id} width="72" height="40" patternUnits="userSpaceOnUse">
          <path d="M2 12q9-8 18 0t18 0t18 0t16 0" fill="none" stroke="#fff" strokeOpacity=".55" strokeWidth="2.4" strokeLinecap="round" />
          <path d="M-16 32q9-8 18 0t18 0t18 0t18 0t18 0" fill="none" stroke="#fff" strokeOpacity=".35" strokeWidth="2.4" strokeLinecap="round" />
        </pattern>
      </defs>
      <rect width="100%" height="100%" fill={`url(#${id})`} />
    </svg>
  )
}

const Balloon = ({ a, b }: { a: string; b: string }) => (
  <svg viewBox="0 0 40 54" aria-hidden="true">
    <path d="M20 2C9 2 3 11 3 20c0 8 7 15 14 19h6c7-4 14-11 14-19C37 11 31 2 20 2z" fill={a} />
    <path d="M20 2c-6 5-8 12-8 19s3 13 5 18h6c2-5 5-11 5-18S26 7 20 2z" fill={b} />
    <path d="M17 39l-2 6M23 39l2 6" stroke="#8a5a32" strokeWidth="1.2" />
    <rect x="15" y="45" width="10" height="6" rx="2" fill="#c98f55" stroke="#8a5a32" strokeWidth="1.2" />
  </svg>
)

const Cloud = () => (
  <svg viewBox="0 0 60 28" aria-hidden="true">
    <path d="M10 26a9 9 0 0 1 2-17.8A13 13 0 0 1 37 6a10 10 0 0 1 11 9 7 7 0 0 1 1 11z" fill="#fff" />
  </svg>
)

export function SeaDecor() {
  return (
    <div className="wm-decor" aria-hidden="true">
      <i className="wm-decor__b1"><Balloon a="#f6c453" b="#f3a15a" /></i>
      <i className="wm-decor__b2"><Balloon a="#b9b4e8" b="#8f8ad0" /></i>
      <i className="wm-decor__c1"><Cloud /></i>
      <i className="wm-decor__c2"><Cloud /></i>
      <i className="wm-decor__c3"><Cloud /></i>
    </div>
  )
}
