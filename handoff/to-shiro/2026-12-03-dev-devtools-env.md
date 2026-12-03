状態: 完了

# 試しのサイトに環境変数 VITE_DEVTOOLS=1 を足す（Claude Code から、ギルベルトへ）

- 日付: 2026-12-03
- 経緯: オーナー「開発環境だけ、位置情報が取れないギルベルトでも全部の画面・パターンをいじれる環境を作って」「リリース後は完全に試験環境を落とせるように」。設計 `docs/superpowers/specs/2026-12-03-dev-playground.md`。遊び場（場所を飛ばす・歩く・昼夜・全画面を開く・演出・見本帳 `/dev/gallery`）は、組み立てのときに `VITE_DEVTOOLS=1` があるときだけ入る作りにする。本番には入れない。
- お願い:
  1. Vercel の **試しのサイト（mogumo-go-dev.vercel.app）のプロジェクト**の Environment Variables に `VITE_DEVTOOLS` = `1` を足す（Production / Preview とも。そのプロジェクトで dev のブランチを出している環境に効けばよい）。
  2. **本番（mogumo-go.vercel.app）のプロジェクトには足さない。** 付いていたら消す。
  3. 足したら Redeploy（キャッシュなしで）。遊び場のコードが dev に入るのはこのあと（入ったら別途知らせる）。足すのは先でも害はない。
- 秘密の値ではない（1 か 0 だけ）。
- 終わったら、この依頼の状態を「完了」にし、LOG.md に 1 行。

## 実施結果（2026-12-03 ギルベルト）

- Vercel のプロジェクトは mogumo-go と pokotan-front の 2 つだけだった。試しのサイトは独立プロジェクトではなく、mogumo-go プロジェクトの dev ブランチ用ドメイン（Domains でブランチ dev に割当）だった。
- そのため `VITE_DEVTOOLS=1` は、プロジェクト mogumo-go の **Preview・dev ブランチ限定**で追加した。本番（Production）には同変数が無いことを追加前・追加後の両方で確認した（消すものは無かった）。
- dev ブランチの最新デプロイ（コミット 6918b6d）から、Build Cache を使わずに Redeploy し、Ready になった（2026-12-03 20:44 JST）。
