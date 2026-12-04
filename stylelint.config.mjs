// Stylelint（UIUX 第 1 段・警告だけ）。型 docs/uiux/DESIGN.md の外の「直書き」を数える。エラーにはしない（pre-commit・npm run lint は落とさない）。
// 見るもの: 16 進の色・box-shadow・border-radius の直書き（var(--…) 経由・0・none・inherit は可）。tokens.css は決めの置き場なので除く。
const notVar = '/^(?!var\\(|0$|none$|inherit$|initial$|unset$|currentcolor$|transparent$)/i'
export default {
  ignoreFiles: ['**/tokens.css', 'dist/**', 'node_modules/**', 'art/**', 'public/**', '.towns-out/**'],
  defaultSeverity: 'warning',
  rules: {
    'color-no-hex': [true, { message: '色の 16 進の直書き。docs/uiux/DESIGN.md のトークン（var(--kit-…)）を使う' }],
    'declaration-property-value-disallowed-list': [
      { 'box-shadow': [notVar], 'border-radius': [notVar] },
      { message: (prop) => `${prop} の直書き。DESIGN.md のトークンを使う` },
    ],
  },
}
