// 行きたいリスト（0021_want_to_go.sql）の RLS を、本物の DB（dev / ローカル）で確かめる。
// 使い方: URL=http://127.0.0.1:54321 ANON=<anon キー> TOKEN_A=<ユーザー A の access_token> TOKEN_B=<ユーザー B の access_token> node scripts/e2e/want-to-go-rls.mjs
// 鍵はファイルに書かず、環境変数で渡す。ユーザー A・B は別人（B はゲストでもよい。ゲストも使えるのが決まり）。
const { URL: BASE, ANON, TOKEN_A, TOKEN_B } = process.env
if (!BASE || !ANON || !TOKEN_A || !TOKEN_B) throw new Error('URL / ANON / TOKEN_A / TOKEN_B を環境変数で渡してください')
const call = async (token, method, path, body) => {
  const r = await fetch(`${BASE}/rest/v1/${path}`, {
    method,
    headers: { apikey: ANON, Authorization: `Bearer ${token}`, 'Content-Type': 'application/json', Prefer: 'return=representation' },
    body: body ? JSON.stringify(body) : undefined,
  })
  return { status: r.status, text: await r.text() }
}
let bad = 0
const check = (name, ok, info = '') => {
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${ok ? '' : `  ${info}`}`)
  if (!ok) bad++
}
const row = (id) => ({ shop_id: id, name: 'テストの店', kind: 'ramen', lat: 35.65, lng: 139.63 })

await call(TOKEN_A, 'DELETE', 'want_to_go?shop_id=like.hp:rls*')
await call(TOKEN_B, 'DELETE', 'want_to_go?shop_id=like.hp:rls*')
const ins = await call(TOKEN_A, 'POST', 'want_to_go', row('hp:rls1'))
check('自分の行は入れられる', ins.status === 201, ins.text)
const dup = await call(TOKEN_A, 'POST', 'want_to_go', row('hp:rls1'))
check('同じ店の二重は断る（主キー）', dup.status === 409, dup.text)
const asB = await call(TOKEN_B, 'GET', 'want_to_go?shop_id=eq.hp:rls1')
check('他人の行は読めない', asB.status === 200 && asB.text === '[]', asB.text)
const forged = await call(TOKEN_B, 'POST', 'want_to_go', { ...row('hp:rls2'), user_id: JSON.parse(ins.text)[0].user_id })
check('他人の user_id では入れられない', forged.status === 403 || forged.status === 401, forged.text)
const delB = await call(TOKEN_B, 'DELETE', 'want_to_go?shop_id=eq.hp:rls1')
const still = await call(TOKEN_A, 'GET', 'want_to_go?shop_id=eq.hp:rls1')
check('他人の行は消せない', delB.status === 200 && JSON.parse(still.text).length === 1, delB.text)
const upd = await call(TOKEN_A, 'PATCH', 'want_to_go?shop_id=eq.hp:rls1', { name: '書き換え' })
check('更新はできない（権限なし）', upd.status === 403 || upd.status === 401, upd.text)
const badId = await call(TOKEN_A, 'POST', 'want_to_go', row('xx:1'))
check('shop_id の形が違うと断る', badId.status === 400 || badId.status === 409, badId.text)
const own = await call(TOKEN_A, 'DELETE', 'want_to_go?shop_id=eq.hp:rls1')
check('自分の行は消せる', own.status === 200 && JSON.parse(own.text).length === 1, own.text)
// 501 軒目は断る（500 軒まで入れる）
const many = Array.from({ length: 500 }, (_, i) => row(`hp:rls${1000 + i}`))
// trigger は行ごとに数えるので、まとめて入れても 501 軒目で止まる前に 500 軒は入る
for (let i = 0; i < many.length; i += 100) await call(TOKEN_A, 'POST', 'want_to_go', many.slice(i, i + 100))
const over = await call(TOKEN_A, 'POST', 'want_to_go', row('hp:rls9999'))
check('501 軒目は断る（want_to_go_full）', over.status === 400 && over.text.includes('want_to_go_full'), over.text)
await call(TOKEN_A, 'DELETE', 'want_to_go?shop_id=like.hp:rls*')
process.exit(bad ? 1 : 0)
