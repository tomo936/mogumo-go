// 見本帳の「サーバーにつながない」: Supabase の本物の窓口とネットワークを、見本の返事に差し替える。
// 本物に戻すのは setApiMode('real')。見本帳の画面を閉じる（ページを読み直す）と自然に戻る
import { supabase } from '../../lib/supabase.ts'

export type ApiMode = 'real' | 'empty' | 'error' | 'loading'

const makeProxy = (mode: () => ApiMode): unknown =>
  new Proxy(function () {}, {
    get(_t, k) {
      if (k === 'then') {
        return (res: (v: unknown) => void) => {
          const m = mode()
          if (m === 'loading') return
          res(m === 'error' ? { data: null, error: { message: 'dev-gallery: error' }, count: null } : { data: [], error: null, count: 0 })
        }
      }
      return makeProxy(mode)
    },
    apply: () => makeProxy(mode),
  })

let current: ApiMode = 'real'
const realFetch = window.fetch.bind(window)
const client = supabase as unknown as Record<string, unknown>
const proxy = makeProxy(() => current)
const patched = ['from', 'rpc', 'functions', 'storage', 'channel']
const proto = Object.getPrototypeOf(client) as object
for (const k of patched) {
  Object.defineProperty(client, k, { configurable: true, get: () => (current === 'real' ? Reflect.get(proto, k, client) : proxy) })
}

window.fetch = ((input: RequestInfo | URL, init?: RequestInit) => {
  const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url
  const base = import.meta.env.VITE_SUPABASE_URL as string | undefined
  if (current === 'real' || !base || !url.startsWith(base)) return realFetch(input, init)
  if (current === 'loading') return new Promise<Response>(() => {})
  if (current === 'error') return Promise.reject(new TypeError('dev-gallery: offline'))
  return Promise.resolve(new Response('[]', { status: 200, headers: { 'content-type': 'application/json' } }))
}) as typeof window.fetch

// 本物に戻すのはパネルの「画面を開く」用。見本帳では real にしない
export function setApiMode(mode: ApiMode): void {
  current = mode
}
