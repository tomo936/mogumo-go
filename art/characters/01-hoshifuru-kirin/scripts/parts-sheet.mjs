// parts-sheet.png を作る（キリン）。使い方: PLAYWRIGHT_BROWSERS_PATH=/home/otosa/tools/browsers node parts-sheet.mjs
import { chromium } from '/home/otosa/tools/pw/node_modules/playwright/index.mjs'
import fs from 'fs'
import path from 'path'
const D = path.resolve(import.meta.dirname, '..')
const R = `file://${D}/ref/`
const names = {
 1:'頭（毛）',2:'耳（外がわの毛）',3:'耳の内がわ（ピンク）',4:'からだ（胴・おなか・おしり）',5:'うで（左右）',6:'足（左右）',7:'手のひづめ（左右）',8:'足のひづめ（左右）',9:'ひづめのわれ目',
 10:'頭の毛の冠',11:'角のくき（左右）',12:'角の星（左右）',13:'星のきらきら',14:'毛のグラデーション',15:'きらきらの点・小さな星',
 16:'目（左右）',17:'目の光',18:'鼻のあな',19:'口',20:'ほっぺ（左右）',21:'首の輪',22:'首の星',
 23:'リュック本体',24:'ふた',25:'星のワッペン',26:'前の大ポケット',27:'ポケットのボタン',28:'よこポケット（左右）',29:'上の持ち手',30:'よこのファスナー',31:'引き手と鎖',32:'月のチャーム',33:'コンパスのチャーム',
 34:'肩ベルト（左右）',35:'肩ベルトのバックル',36:'わきの下〜腰のベルト',37:'縫い目',38:'しっぽのくき',39:'しっぽの毛束',40:'しっぽのつけねの丸'}
const sw = [
 ['毛：ミント（右がわ・足）','#a9e4d6'],['毛：ミント（うで・足）','#b5e6cf'],['毛：水色（胸）','#a5e0e0'],['毛：水色の濃い（おなか）','#8adbe8'],['毛：青むらさき（左がわ）','#a3b3e3'],['毛：ラベンダー（肩・あご）','#b1add2'],
 ['毛：ピンク（頭の左）','#f5adcf'],['毛：ピンクむらさき','#d78ed6'],['毛：冠のむらさき','#c89fd8'],['毛：うしろの青','#7999bb'],['毛：口のまわりの白','#dff6e9'],['耳の内がわ','#f8afc3'],
 ['手のひづめ','#d49acf'],['足のひづめ（ピンク）','#da99c2'],['足のひづめ（むらさき）','#b391d0'],['角のくき','#dabbd8'],['星（金）','#fcdc8f'],['星のふち（こい金）','#d9963f'],
 ['目','#3f2a30'],['目の下','#9e5757'],['口','#a55e68'],['ほっぺ','#f7bcc3'],['首の輪','#a08dc3'],['リュックのピンク','#fcb7ca'],
 ['リュックのかげ','#e497b2'],['ボタン・つまみ','#b397c0'],['バックル・ファスナー','#9a70a8'],['縫い目','#c47a98'],['月（金）','#efbf77'],['コンパスの金','#d6a46b'],
 ['コンパスの文字ばん','#acb0d4'],['ワッペンの星','#fde5af'],['ワッペンのふち','#a793ad'],['しっぽの毛束（ピンク）','#df83d1'],['しっぽの毛束（先）','#7465be'],['しっぽのつけね','#c2c7db']]
// 番号 [x, y]（元の絵 1600×1600 の座標）
const C = {
 front: {1:[800,470],2:[420,350],3:[480,410],4:[700,1210],5:[505,1010],6:[660,1400],7:[478,1150],8:[640,1475],9:[905,1488],10:[790,255],11:[962,268],12:[1040,215],13:[600,165],14:[900,1120],15:[648,372],16:[652,632],20:[603,699],21:[700,858],22:[792,882],34:[628,900],35:[624,978],36:[588,1075]},
 side: {1:[700,520],2:[788,400],4:[900,1220],5:[790,1020],6:[850,1400],7:[772,1122],9:[817,1168],12:[850,130],23:[610,850],25:[635,912],28:[555,1090],27:[603,1058],30:[622,970],31:[546,975],38:[605,1262],39:[485,1190],34:[880,950],35:[925,975],36:[715,1118],21:[935,840],22:[985,862],16:[1000,610],19:[1078,697]},
 back: {1:[800,520],2:[430,350],4:[600,1260],5:[510,1010],6:[900,1440],8:[920,1478],23:[665,1160],24:[780,850],25:[852,908],26:[760,1140],27:[797,1068],28:[602,1100],29:[800,765],30:[945,860],31:[928,950],32:[908,985],33:[962,1035],34:[634,845],37:[700,972],39:[725,1240],40:[822,1264],14:[950,1330]}
}
const face = {16:[652,632],17:[632,603],18:[792,678],19:[795,724],20:[603,699]}
const SC = 520/960, X0=320, Y0=60, VH = Math.round(1460*SC)
const dot = (n,x,y,sc,ox,oy)=>`<i style="left:${(x-ox)*sc-11}px;top:${(y-oy)*sc-11}px">${n}</i>`
let view = (v,title)=>{
  let d=''; for (const [n,[x,y]] of Object.entries(C[v])) d+=dot(n,x,y,SC,X0,Y0)
  return `<div class=col><h2>${title}</h2><div class=v style="width:520px;height:${VH}px"><img src="${R}stand-${v}.png" style="position:absolute;left:${-X0*SC}px;top:${-Y0*SC}px;width:${1600*SC}px">${d}</div></div>`}
let fd=''; for (const [n,[x,y]] of Object.entries(face)) fd+=dot(n,x,y,1,540,545)
const faceBox=`<div class=col><h2>かお（まえの絵のアップ）</h2><div class=v style="width:520px;height:240px"><img src="${R}stand-front.png" style="position:absolute;left:-540px;top:-545px;width:1600px">${fd}</div></div>`
const list = Object.entries(names).map(([n,t])=>`<div class=n><b>${n}</b> ${t}</div>`).join('')
const sws = sw.map(([t,h])=>`<div class=s><u style="background:${h}"></u><span>${t}<br><em>${h}</em></span></div>`).join('')
const html=`<!doctype html><meta charset=utf-8><style>
body{margin:0;width:1600px;background:#fff;font:15px/1.35 "Noto Sans CJK JP","Noto Sans JP",sans-serif;color:#333}
h1{font-size:22px;margin:10px 12px 4px}h2{font-size:17px;margin:2px;text-align:center;font-weight:400}
.row{display:flex;gap:12px;padding:0 6px}.col{width:520px}
.v{position:relative;overflow:hidden;border:1px solid #ccc;background:#fff}
i{position:absolute;width:22px;height:22px;border-radius:50%;background:#d6246b;color:#fff;font:bold 13px/22px sans-serif;text-align:center;font-style:normal;box-shadow:0 0 0 1.5px #fff}
.names{display:grid;grid-template-columns:repeat(5,1fr);gap:2px 8px;padding:6px 12px}.n b{color:#d6246b;display:inline-block;min-width:22px}
.sws{display:grid;grid-template-columns:repeat(6,1fr);gap:6px 8px;padding:6px 12px 12px}.s{display:flex;gap:6px;align-items:center;font-size:13px}.s u{width:30px;height:30px;border:1px solid #bbb;border-radius:4px;flex:none}.s em{color:#888;font-style:normal;font-size:12px}
</style><body><h1>01 星降るキリン パーツ一覧（番号は parts.md と同じ）</h1>
<div class=row>${view('front','まえ')}${view('side','よこ（右がわ）')}${view('back','うしろ')}</div>
<div class=row style="margin-top:6px">${faceBox}<div style="width:1068px"><div class=names style="grid-template-columns:repeat(4,1fr)">${list}</div></div></div>
<h1 style="font-size:16px">色（絵から測った平らな色。毛のグラデーションは控えの色を頂点色でなめらかにつなぐ）</h1><div class=sws>${sws}</div></body>`
fs.writeFileSync(`${process.env.TMPDIR}/ks/sheet.html`,html)
const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1600,height:900}})
await p.goto('file://'+process.env.TMPDIR+'/ks/sheet.html'); await p.waitForTimeout(500)
await p.screenshot({path:`${D}/parts-sheet.png`,fullPage:true}); await b.close()
console.log('ok')
