import { LocationOffScreen } from '../../ui/kit/States.tsx'
import type { LocationStatus } from '../domain/locationStatus.ts'

type Props = { status: LocationStatus; onRetry: () => void; onReload: () => void }

export function LocationOverlay({ status, onRetry, onReload }: Props) {
  switch (status) {
    case 'tracking':
      return null
    case 'searching':
      return <p className="location-banner">現在地を探しています…</p>
    case 'waiting':
      return <p className="location-banner">位置情報を待っています…</p>
    case 'denied':
      return (
        <LocationOffScreen
          title="位置情報がオフです"
          lead="現在地を使うために、iPhone の設定でオンにしてください。"
          steps={['「設定」を開く', '「プライバシーとセキュリティ」→「位置情報サービス」', '「Safari の Web サイト」を「使用中のみ」にする', 'このページにもどって「再読み込み」']}
          action={{ label: '再読み込み', onClick: onReload }}
        />
      )
    case 'notFound':
      return (
        <LocationOffScreen
          mood="worried"
          title="現在地が見つかりません"
          lead="電波のよい所や、空の見える所でためしてください。"
          action={{ label: 'もう一度さがす', onClick: onRetry }}
        />
      )
  }
}
