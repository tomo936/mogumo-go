# コントラスト報告（自動生成）

`npm run check:contrast` が `scripts/ui/contrast.mjs` で書く。読むのは `src/ui/kit/tokens.css`（--kit-* の色）と `src/ui/kit/kit.css`（部品の color と background）。画面側の CSS（旧い直書き）は含まない。
基準: 通常の文字 4.5:1（WCAG AA）、大きい文字・アイコン・枠線 3:1。

- 計算した組み合わせ: 113 件（トークン表 94・kit.css の規則 19）
- **4.5:1 未満: 47 件**／**3:1 未満: 15 件**
- うち kit.css の実際の組み合わせ（規則）: 4.5:1 未満 5 件／3:1 未満 4 件（トークン表は「この文字をこの地に置いたら」の総当たりなので、実際に使っていない組み合わせも入る）
- 文字用の濃い橙 `--kit-accent-text`（第 1 段で tokens に足しただけ。まだどこにも使っていない。使うのは第 2 段）

## 3:1 未満

| 文字 | 地 | 比 | 場所 |
| --- | --- | --- | --- |
| --kit-orange-text #ffffff | --kit-orange-hi #ffb442 | 1.77 | ボタン（橙） |
| #ffffff | #ffb442 | 1.77 | .kit-btn--primary |
| #fff | #ffb442 | 1.77 | .kit-round--on |
| #fff | #ffb442 | 1.77 | .kit-seg button.is-on |
| --kit-orange-text #ffffff | --kit-orange-lo #fc9830 | 2.17 | ボタン（橙） |
| --kit-accent #e8742a | --kit-tint-lav #e6dcf8 | 2.29 | トークン表 |
| --kit-accent #e8742a | --kit-bronze-tint #f8dcc3 | 2.30 | トークン表 |
| --kit-accent #e8742a | --kit-groove #f3e2cc | 2.38 | トークン表 |
| --kit-accent #e8742a | --kit-silver-tint #e3e9f0 | 2.47 | トークン表 |
| --kit-accent #e8742a | --kit-cream-lo #fbe6cd | 2.48 | トークン表 |
| --kit-accent #e8742a | --kit-tint #fbe7d0 | 2.51 | トークン表 |
| --kit-accent #e8742a | --kit-gold-tint #fbebb4 | 2.53 | トークン表 |
| --kit-accent #e8742a | --kit-paper #fff8ef | 2.86 | トークン表 |
| #e8742a | #fff8ef（規則に地が無いので紙と仮定） | 2.86 | .kit-link |
| --kit-accent #e8742a | --kit-cream-hi #fffaf3 | 2.90 | トークン表 |

## 3:1 以上 4.5:1 未満

| 文字 | 地 | 比 | 場所 |
| --- | --- | --- | --- |
| #ffffff | --kit-new #f0643c | 3.19 | NEW の旗 |
| #fff | #f0643c | 3.19 | .kit-new |
| --kit-gold-ink #9a6a00 | --kit-tint-lav #e6dcf8 | 3.60 | トークン表 |
| --kit-gold-ink #9a6a00 | --kit-bronze-tint #f8dcc3 | 3.61 | トークン表 |
| --kit-gold-ink #9a6a00 | --kit-groove #f3e2cc | 3.73 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-tint-lav #e6dcf8 | 3.76 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-bronze-tint #f8dcc3 | 3.78 | トークン表 |
| --kit-gold-ink #9a6a00 | --kit-silver-tint #e3e9f0 | 3.87 | トークン表 |
| --kit-gold-ink #9a6a00 | --kit-cream-lo #fbe6cd | 3.90 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-groove #f3e2cc | 3.90 | トークン表 |
| #ffffff | --kit-alert #e5484d | 3.91 | 赤い点の数字 |
| --kit-gold-ink #9a6a00 | --kit-tint #fbe7d0 | 3.93 | トークン表 |
| --kit-gold-ink #9a6a00 | --kit-gold-tint #fbebb4 | 3.98 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-silver-tint #e3e9f0 | 4.05 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-cream-lo #fbe6cd | 4.08 | トークン表 |
| --kit-danger #b5462f | --kit-tint-lav #e6dcf8 | 4.11 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-tint #fbe7d0 | 4.11 | トークン表 |
| --kit-danger #b5462f | --kit-bronze-tint #f8dcc3 | 4.13 | トークン表 |
| --kit-silver-ink #5d6b7d | --kit-tint-lav #e6dcf8 | 4.13 | トークン表 |
| --kit-silver-ink #5d6b7d | --kit-bronze-tint #f8dcc3 | 4.14 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-gold-tint #fbebb4 | 4.16 | トークン表 |
| --kit-danger #b5462f | --kit-groove #f3e2cc | 4.27 | トークン表 |
| --kit-silver-ink #5d6b7d | --kit-groove #f3e2cc | 4.29 | トークン表 |
| --kit-accent-text #a84c0c | --kit-tint-lav #e6dcf8 | 4.31 | トークン表 |
| --kit-accent-text #a84c0c | --kit-bronze-tint #f8dcc3 | 4.32 | トークン表 |
| --kit-danger #b5462f | --kit-silver-tint #e3e9f0 | 4.43 | トークン表 |
| --kit-silver-ink #5d6b7d | --kit-silver-tint #e3e9f0 | 4.45 | トークン表 |
| --kit-danger #b5462f | --kit-cream-lo #fbe6cd | 4.46 | トークン表 |
| --kit-accent-text #a84c0c | --kit-groove #f3e2cc | 4.47 | トークン表 |
| --kit-silver-ink #5d6b7d | --kit-cream-lo #fbe6cd | 4.48 | トークン表 |
| --kit-gold-ink #9a6a00 | --kit-paper #fff8ef | 4.49 | トークン表 |
| --kit-danger #b5462f | --kit-tint #fbe7d0 | 4.49 | トークン表 |

## 全部（比の低い順）

| 文字 | 地 | 比 | 場所 |
| --- | --- | --- | --- |
| --kit-orange-text #ffffff | --kit-orange-hi #ffb442 | 1.77 | ボタン（橙） |
| #ffffff | #ffb442 | 1.77 | .kit-btn--primary |
| #fff | #ffb442 | 1.77 | .kit-round--on |
| #fff | #ffb442 | 1.77 | .kit-seg button.is-on |
| --kit-orange-text #ffffff | --kit-orange-lo #fc9830 | 2.17 | ボタン（橙） |
| --kit-accent #e8742a | --kit-tint-lav #e6dcf8 | 2.29 | トークン表 |
| --kit-accent #e8742a | --kit-bronze-tint #f8dcc3 | 2.30 | トークン表 |
| --kit-accent #e8742a | --kit-groove #f3e2cc | 2.38 | トークン表 |
| --kit-accent #e8742a | --kit-silver-tint #e3e9f0 | 2.47 | トークン表 |
| --kit-accent #e8742a | --kit-cream-lo #fbe6cd | 2.48 | トークン表 |
| --kit-accent #e8742a | --kit-tint #fbe7d0 | 2.51 | トークン表 |
| --kit-accent #e8742a | --kit-gold-tint #fbebb4 | 2.53 | トークン表 |
| --kit-accent #e8742a | --kit-paper #fff8ef | 2.86 | トークン表 |
| #e8742a | #fff8ef（規則に地が無いので紙と仮定） | 2.86 | .kit-link |
| --kit-accent #e8742a | --kit-cream-hi #fffaf3 | 2.90 | トークン表 |
| #ffffff | --kit-new #f0643c | 3.19 | NEW の旗 |
| #fff | #f0643c | 3.19 | .kit-new |
| --kit-gold-ink #9a6a00 | --kit-tint-lav #e6dcf8 | 3.60 | トークン表 |
| --kit-gold-ink #9a6a00 | --kit-bronze-tint #f8dcc3 | 3.61 | トークン表 |
| --kit-gold-ink #9a6a00 | --kit-groove #f3e2cc | 3.73 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-tint-lav #e6dcf8 | 3.76 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-bronze-tint #f8dcc3 | 3.78 | トークン表 |
| --kit-gold-ink #9a6a00 | --kit-silver-tint #e3e9f0 | 3.87 | トークン表 |
| --kit-gold-ink #9a6a00 | --kit-cream-lo #fbe6cd | 3.90 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-groove #f3e2cc | 3.90 | トークン表 |
| #ffffff | --kit-alert #e5484d | 3.91 | 赤い点の数字 |
| --kit-gold-ink #9a6a00 | --kit-tint #fbe7d0 | 3.93 | トークン表 |
| --kit-gold-ink #9a6a00 | --kit-gold-tint #fbebb4 | 3.98 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-silver-tint #e3e9f0 | 4.05 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-cream-lo #fbe6cd | 4.08 | トークン表 |
| --kit-danger #b5462f | --kit-tint-lav #e6dcf8 | 4.11 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-tint #fbe7d0 | 4.11 | トークン表 |
| --kit-danger #b5462f | --kit-bronze-tint #f8dcc3 | 4.13 | トークン表 |
| --kit-silver-ink #5d6b7d | --kit-tint-lav #e6dcf8 | 4.13 | トークン表 |
| --kit-silver-ink #5d6b7d | --kit-bronze-tint #f8dcc3 | 4.14 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-gold-tint #fbebb4 | 4.16 | トークン表 |
| --kit-danger #b5462f | --kit-groove #f3e2cc | 4.27 | トークン表 |
| --kit-silver-ink #5d6b7d | --kit-groove #f3e2cc | 4.29 | トークン表 |
| --kit-accent-text #a84c0c | --kit-tint-lav #e6dcf8 | 4.31 | トークン表 |
| --kit-accent-text #a84c0c | --kit-bronze-tint #f8dcc3 | 4.32 | トークン表 |
| --kit-danger #b5462f | --kit-silver-tint #e3e9f0 | 4.43 | トークン表 |
| --kit-silver-ink #5d6b7d | --kit-silver-tint #e3e9f0 | 4.45 | トークン表 |
| --kit-danger #b5462f | --kit-cream-lo #fbe6cd | 4.46 | トークン表 |
| --kit-accent-text #a84c0c | --kit-groove #f3e2cc | 4.47 | トークン表 |
| --kit-silver-ink #5d6b7d | --kit-cream-lo #fbe6cd | 4.48 | トークン表 |
| --kit-gold-ink #9a6a00 | --kit-paper #fff8ef | 4.49 | トークン表 |
| --kit-danger #b5462f | --kit-tint #fbe7d0 | 4.49 | トークン表 |
| --kit-silver-ink #5d6b7d | --kit-tint #fbe7d0 | 4.51 | トークン表 |
| --kit-danger #b5462f | --kit-gold-tint #fbebb4 | 4.55 | トークン表 |
| --kit-bronze-ink #9a4f1c | --kit-tint-lav #e6dcf8 | 4.55 | トークン表 |
| --kit-gold-ink #9a6a00 | --kit-cream-hi #fffaf3 | 4.56 | トークン表 |
| --kit-bronze-ink #9a4f1c | --kit-bronze-tint #f8dcc3 | 4.56 | トークン表 |
| --kit-silver-ink #5d6b7d | --kit-gold-tint #fbebb4 | 4.57 | トークン表 |
| --kit-accent-text #a84c0c | --kit-silver-tint #e3e9f0 | 4.64 | トークン表 |
| --kit-accent-text #a84c0c | --kit-cream-lo #fbe6cd | 4.67 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-paper #fff8ef | 4.70 | トークン表 |
| #8a6a4a | #fff8ef（規則に地が無いので紙と仮定） | 4.70 | .kit-seg button |
| #8a6a4a | #fff8ef（規則に地が無いので紙と仮定） | 4.70 | .kit-note |
| #8a6a4a | #fff8ef（規則に地が無いので紙と仮定） | 4.70 | .kit-tag--bare |
| #8a6a4a | #fff8ef（規則に地が無いので紙と仮定） | 4.70 | .kit-visitline |
| #8a6a4a | #fff8ef（規則に地が無いので紙と仮定） | 4.70 | .kit-state__text |
| --kit-accent-text #a84c0c | --kit-tint #fbe7d0 | 4.71 | トークン表 |
| --kit-bronze-ink #9a4f1c | --kit-groove #f3e2cc | 4.72 | トークン表 |
| --kit-accent-text #a84c0c | --kit-gold-tint #fbebb4 | 4.76 | トークン表 |
| --kit-ink-soft #8a6a4a | --kit-cream-hi #fffaf3 | 4.77 | トークン表 |
| --kit-bronze-ink #9a4f1c | --kit-silver-tint #e3e9f0 | 4.90 | トークン表 |
| --kit-bronze-ink #9a4f1c | --kit-cream-lo #fbe6cd | 4.93 | トークン表 |
| --kit-bronze-ink #9a4f1c | --kit-tint #fbe7d0 | 4.97 | トークン表 |
| --kit-bronze-ink #9a4f1c | --kit-gold-tint #fbebb4 | 5.03 | トークン表 |
| --kit-danger #b5462f | --kit-paper #fff8ef | 5.13 | トークン表 |
| #b5462f | #fff8ef | 5.13 | .kit-btn--danger |
| --kit-silver-ink #5d6b7d | --kit-paper #fff8ef | 5.16 | トークン表 |
| --kit-danger #b5462f | --kit-cream-hi #fffaf3 | 5.21 | トークン表 |
| --kit-silver-ink #5d6b7d | --kit-cream-hi #fffaf3 | 5.23 | トークン表 |
| --kit-accent-text #a84c0c | --kit-paper #fff8ef | 5.38 | トークン表 |
| --kit-accent-text #a84c0c | --kit-cream-hi #fffaf3 | 5.46 | トークン表 |
| --kit-icon-line #7a4a26 | --kit-tint-lav #e6dcf8 | 5.63 | トークン表 |
| --kit-icon-line #7a4a26 | --kit-bronze-tint #f8dcc3 | 5.65 | トークン表 |
| --kit-ink-lav #5d4a8c | --kit-tint-lav #e6dcf8 | 5.65 | トークン表 |
| --kit-ink-lav #5d4a8c | --kit-bronze-tint #f8dcc3 | 5.67 | トークン表 |
| --kit-bronze-ink #9a4f1c | --kit-paper #fff8ef | 5.68 | トークン表 |
| --kit-bronze-ink #9a4f1c | --kit-cream-hi #fffaf3 | 5.76 | トークン表 |
| --kit-icon-line #7a4a26 | --kit-groove #f3e2cc | 5.84 | トークン表 |
| --kit-ink-lav #5d4a8c | --kit-groove #f3e2cc | 5.87 | トークン表 |
| --kit-icon-line #7a4a26 | --kit-silver-tint #e3e9f0 | 6.06 | トークン表 |
| --kit-ink-lav #5d4a8c | --kit-silver-tint #e3e9f0 | 6.08 | トークン表 |
| --kit-icon-line #7a4a26 | --kit-cream-lo #fbe6cd | 6.10 | トークン表 |
| --kit-ink-lav #5d4a8c | --kit-cream-lo #fbe6cd | 6.13 | トークン表 |
| --kit-icon-line #7a4a26 | --kit-tint #fbe7d0 | 6.15 | トークン表 |
| --kit-ink-lav #5d4a8c | --kit-tint #fbe7d0 | 6.18 | トークン表 |
| --kit-icon-line #7a4a26 | --kit-gold-tint #fbebb4 | 6.22 | トークン表 |
| --kit-ink-lav #5d4a8c | --kit-gold-tint #fbebb4 | 6.25 | トークン表 |
| --kit-icon-line #7a4a26 | --kit-paper #fff8ef | 7.03 | トークン表 |
| --kit-ink-lav #5d4a8c | --kit-paper #fff8ef | 7.06 | トークン表 |
| #5d4a8c | #fff8ef（規則に地が無いので紙と仮定） | 7.06 | .kit-hint |
| --kit-icon-line #7a4a26 | --kit-cream-hi #fffaf3 | 7.13 | トークン表 |
| --kit-ink-lav #5d4a8c | --kit-cream-hi #fffaf3 | 7.16 | トークン表 |
| --kit-ink #5a3a1e | --kit-tint-lav #e6dcf8 | 7.75 | トークン表 |
| --kit-ink #5a3a1e | --kit-bronze-tint #f8dcc3 | 7.78 | トークン表 |
| --kit-ink #5a3a1e | --kit-groove #f3e2cc | 8.04 | トークン表 |
| --kit-ink #5a3a1e | --kit-silver-tint #e3e9f0 | 8.35 | トークン表 |
| --kit-ink #5a3a1e | --kit-cream-lo #fbe6cd | 8.40 | トークン表 |
| #5a3a1e | #fbe6cd | 8.40 | .kit-btn--secondary, .kit-round |
| --kit-ink #5a3a1e | --kit-tint #fbe7d0 | 8.47 | トークン表 |
| #5a3a1e | #fbe7d0 | 8.47 | .kit-tag |
| --kit-ink #5a3a1e | --kit-gold-tint #fbebb4 | 8.57 | トークン表 |
| --kit-ink #5a3a1e | --kit-paper #fff8ef | 9.68 | トークン表 |
| #5a3a1e | #fff8ef（規則に地が無いので紙と仮定） | 9.68 | .kit-panel |
| #5a3a1e | #fff8ef | 9.68 | .kit-plate |
| #5a3a1e | #fff8ef（規則に地が無いので紙と仮定） | 9.68 | .kit-heading |
| #5a3a1e | #fff8ef（規則に地が無いので紙と仮定） | 9.68 | .kit-state |
| --kit-ink #5a3a1e | --kit-cream-hi #fffaf3 | 9.82 | トークン表 |
| #fff | #5a3a1e | 10.20 | .kit-count |

<!-- 以下は手書き（台本は上だけを書き換える） -->

## Stylelint の警告（`npm run lint:css`。2026-12-04 第 1 段の時点）

警告だけ（エラーにしない。pre-commit・`npm run lint` は落とさない）。設定は `stylelint.config.mjs`。`tokens.css` は除く。

| 種類 | 件数 |
| --- | --- |
| 16 進の色の直書き | 923 |
| border-radius の直書き | 302 |
| box-shadow の直書き | 145 |
| **合計** | **1370**（34 ファイル。多い順に checkin.css 192・record.css 162・hints.css 110・worldmap.css 74・setup.css 67） |

減らし方は第 2 段以降（見本 → 判断ボード → 実装）。新しく書く CSS は var(--kit-…)・var(--…) を使い、警告を増やさない。
