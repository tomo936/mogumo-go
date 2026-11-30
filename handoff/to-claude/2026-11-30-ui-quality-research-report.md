# Claudeで画像・かわいいUI素材は作れるか — 調査レポート（2025–2026年時点の実践）

調査日: 2026-11-30（JST）。優先ソースは Anthropic 公式ドキュメント／ヘルプ、次いで実践者記事・ツール公式寄りのガイド。ベンダーブログ（Ludo、Scenario、Retro Diffusion 等）は「自社ツールの宣伝を含む」点に注意して引用した。

## Summary（結論先出し）

1. **Claude単体ではラスター画像（写真・イラスト・水彩画）は生成できない。** chat / API / Claude Code のいずれでも同じで、プラン変更でも解消しない。できるのは「画像の理解（入力）」と「コードで描く視覚物（SVG / HTML・CSS / Canvas / 図表）」である。
2. **インディーの実践はハイブリッドが標準。** 形・色・文字が正確でなければならないUI部品（ボタン、パネル、タブ、バー）は「空（から）・透明・テキストなし」で生成するかコードで作り、**テキストは常時コード側**に置く。伸縮する枠は **9-slice（Webでは CSS `border-image`）** で処理する。イラストらしい絵は画像モデルに任せ、**1枚のスタイル・アンカー（基準絵）を全生成に参照させる**ことで統一感を保つ。
3. **依頼ケース（React/TS、水彩絵本風、地図ベース、部品多数＋イラスト少数）への推奨は (a) CSS/SVG を主軸 + (c) の変形（装飾枠だけ1シート生成して9-slice）+ イラストだけ個別生成、の組み合わせ。** (b) 部品ごとに画像生成は色・形の再現性が低く非推奨、(d) アセットパックは試作・汎用部品のブートストラップとしては有効だが水彩絵本という独自スタイルとは一致しにくい。

---

## Findings

### 1. Claude（chat / API / Claude Code）はラスター画像・イラストUIアートをネイティブ生成できるか

**答え: できない。公式が明言している。**

- Anthropic ヘルプセンター「Can Claude produce images?」（2026-03-16更新）:
  > "Claude doesn't generate photos or illustrations the way image-generation tools do."
  代わりに「diagrams, charts, and interactive visuals」を会話内に作れるが、それは **HTMLとSVGで生成**されるものだと明記。もう一つの能力は「アップロードした画像の閲覧・分析」である。
  出典: https://support.claude.com/en/articles/9002504-can-claude-produce-images （verified live相当: 2026-11-30に直接取得）
- 開発者ドキュメント Vision ページは、画像を Claude へ**送る（入力）**方法だけを説明する構成で、対応形式は JPEG / PNG / GIF / WebP、入力としての画像理解が前提。同ページFAQの引用として実践者記事が伝える文言:
  > "No, Claude is an image understanding model only. It can interpret and analyze images, but it cannot generate, produce, edit, manipulate, or create images."
  出典: https://platform.claude.com/docs/en/build-with-claude/vision （2026-11-30に直接取得。取得テキストではFAQアコーディオン本文は展開されなかったため、FAQ文言自体は下記 dev.to 記事と Anthropic ドキュメントのミラー経由で確認）
  引用元: https://dev.to/tariqhassan/can-claude-generate-images-what-actually-works-in-2026-2mlg
- したがって **画像編集もできない**（切り抜き・色替え・インペイントをモデル自体はしない）。編集したい場合は「Claudeが Pillow 等のコードを書いて実行する」か「外部の画像モデル／ツールを使う」ことになる（同 dev.to 記事のFAQ）。

**UIの代わりにClaudeが正確にできること（コードで描く）**

| 手段 | 得られるもの | 得意 | 苦手 |
|---|---|---|---|
| インラインSVG | ベクター図形（テキストファイル） | アイコン、ロゴ、図、単純なイラスト。`viewBox`指定で拡大縮小自由、パレットを16進数で固定できる | 写真的な質感・光・顔。グラデーションは濁りやすい |
| HTML / CSS / Canvas | ブラウザが描画する画面 | UIモック、インタラクティブなデモ、生成パターン | ファイル化にはレンダリング工程が要る |
| 描画コード（Pillow / matplotlib等） | スクリプトが書き出すPNG | チャート、OGカード等のテンプレート画像、バッチ処理。再現性が高くコードをコミットできる | 有機的・絵画的な表現 |
| Mermaid / Graphviz | 図のソース | フローチャート等 | 見た目の polish |
| ツール呼び出し（MCP / CLI / API）→ 外部画像モデル | 本物のラスター画像 | ヒーロー画像、イラスト、テクスチャ | 有料、APIキー要、非決定的 |

表の出典: https://dev.to/tariqhassan/can-claude-generate-images-what-actually-works-in-2026-2mlg （2026-10-07公開の実践者記事）。同記事の要点: 最初の4手段は「同じコード→同じ絵」で diff／レビュー／コミット可能、最後だけが非決定的で別モデル依存。SVGについては「レンダリング→スクリーンショットをClaudeに読み返させて修正するループ」が有効、とも述べる（Claudeの画像理解を生成側の検証に使う）。

**Claude Code の場合も同じ境界**で、単体では画像を出さないが、ツールを接続すれば話が変わる（§2のMCP参照）。OpenRouter の解説も同旨: 「Claude has no image model of its own. A connector lets it call one and return a real picture.」
出典: https://openrouter.ai/blog/tutorials/can-claude-generate-images/

> 注意: 2026年後半の二次記事には「Claude Design」等の製品名に触れるものがあるが、本レポートの能力境界の根拠は上記 Anthropic 公式ヘルプ／Visionドキュメントに置き、それら二次記事の製品詳細には依拠しない。

### 2. インディー開発者・小規模チームは「かわいい」イラストUI素材をどう作っているか（2025–2026）

#### 2-1. よく使われる画像モデル／サービス（用途別に分業するのが実態）

単一の「最強モデル」ではなく、素材タイプで使い分けるという記述が複数の2026年ガイドで一致する。

| 用途 | 代表的な選択肢 | 根拠 |
|---|---|---|
| 複雑なシーン、プロンプト忠実度、絵の中の文字 | GPT Image 系（OpenAI。2026年のガイドでは GPT Image 2 / 2.5 等） | UXMagic の用途別ピック: "Use GPT Image 2 for complex scenes and in-image text" https://uxmagic.ai/blog/best-ai-image-generators |
| 高速・安価な反復、画像編集、参照画像との一貫性 | Gemini / Nano Banana 系（Nano Banana Pro = Gemini 3 Pro Image、2025-11-20発表。最大14枚の参照画像ブレンド、最大4K、文字描画強化が公式発表の売り） | 同上 "Nano Banana 2 for fast, cheap iterations"、および Nano Banana Pro 発表まとめ https://www.neowin.net/news/google-announces-gemini-3-pro-image-nano-banana-pro-image-generation-and-editing-model/ |
| アートディレクション、ムードボード、コンセプトアート | Midjourney（`--sref` スタイル参照） | Ludo比較: "Midjourney (best raw illustration and concept art)" https://ludo.ai/compare/best-ai-image-generators-for-game-art |
| SVGアイコン・イラスト（編集可能なベクターが要る場合） | Recraft（真のSVG出力、カスタムスタイル、アイコンセットを一括で揃えられる） | UXMagic: "Recraft for SVG icons" / "Most image generators output PNG. Recraft outputs real SVG" https://uxmagic.ai/blog/best-ai-image-generators |
| 絵の中のタイポグラフィ | Ideogram | 同上 "Ideogram 4.0 for typography"（ただしラスターのみでSVGは出ないという指摘もあり） |
| ゲーム専用アセット（アイコン、UI、ポートレート、カード絵、タイル等のアセット種別＋透明PNG＋スタイル参照） | Ludo、Scenario、PixelLab（ピクセル系UI）、Retro Diffusion（ピクセル系）等のゲーム特化ツール | Ludo比較表（自社含む21アセット種別等） https://ludo.ai/compare/best-ai-image-generators-for-game-art ／ アイコン・UI特化ガイド https://www.vibestackweekly.com/ai-game-icon-and-ui-generator/ |
| ローカル・無課金・完全な再現性が要る場合 | Stable Diffusion / SDXL + ComfyUI（LoRA、ControlNet、IP-Adapter でスタイル固定、バッチ処理） | 実践チュートリアル: "Stable Diffusion remains the most powerful option for indie game developers who need control, volume, and zero recurring cost"、ComfyUI はノードグラフで再利用可能なワークフローを組める https://game.fengyuai.site/blog/stable-diffusion-game-art-tutorial （個人ブログ級ソース。方向性は他のLoRA言及と一致） |

補足（透明背景）: ゲームUI素材では「透明PNGで出せるか」が選定条件になる。OpenAI APIリファレンスでは GPT Image 系に `background: transparent | opaque | auto` パラメータがあり、transparent時は PNG/WebP 出力が要ると明記。
出典: https://developers.openai.com/api/reference/ruby/resources/images/methods/edit

#### 2-2. 画像にせずコード／SVG／CSSで作る部分（実践者の一致した原則）

- **テキストは絶対に画像に焼かない。** Scenario のUIキット実践（2026-10）の3原則の筆頭が「Generate every part empty — Text in a UI must change with the language, the value and the player, so it never belongs in the image」。完成画面でも "All text is set in code; none of it was generated"。
  出典: https://learn.scenario.com/playbooks/game-ui-kit/article
- 同様に、数値・状態で変わるもの（HPバー中身、バッジの件数、タブの選択状態、hover/pressed/disabled）はコード側。画像側は「枠・地」だけにし、状態違いは承認済み部品を参照して別途生成するかCSSで表現する（Scenario の Variations 節: pressed状態は元ボタンを添付して生成）。
- アイコンや単純な図形は SVG（Claude生成でも Recraft生成でも）が第一候補。色をCSS変数／`currentColor`で差し替えられ、解像度非依存だからである（§1表）。
- Webゲームでは実ボタンは実DOM要素にすべきというアクセシビリティ観点もある（画像に描いたボタンはスクリーンリーダー／キーボード操作の対象にならない）。

#### 2-3. スライシング／9-slice ワークフロー（具体例2件）

**例A: Scenario「nine-slicing前提のゲームUIキット」（2026-10-16）**
1. スタイル・アンカー2枚（町の建物と主人公）を参照画像に添付し、GPT Image 2.5 Sunburst、`background: transparent`、`quality: high` で生成。
2. 大物（プライマリボタン 1536×512、ダイアログパネル 1024×1024）は**単独生成**（「border幅一定、四隅同一、中央は無地で均一な明るさ」とスライス前提をプロンプトに明記）。小物（閉じる／設定ボタン、プログレスバー枠と中身、トグル、スロット、肖像枠）は**1シートに間隔を空けてまとめて生成**。
3. ダウンロードしたPNGをスクリプトでアルファ形状ごとに自動切り分け（この回は8部品に分割成功）。
4. スライス境界を実測（パネル936×917 → 角装飾が約155pxで終わるので境界170px、ボタン1485×360 → キャップ210px）し、ファイル名／マニフェストに記録（例 `panel_border170.png`）。
5. 実テキストを載せた実寸モック画面で検証。合否基準: 文字が焼かれていない、四隅が同一、中央が伸ばしても汚れない、アルファ縁にハローがない。不合格パターンとして「角が互いに違う（スライスできない）」「中央のテクスチャが伸びて滲む」が挙げられている。
出典: https://learn.scenario.com/playbooks/game-ui-kit/article

**例B: Retro Diffusion「1枚の画像から全UI」（2026-11-09、ピクセルアート事例だが手法は汎用）**
- 256×256の1回の生成でUIキット一式（バー、アイコンボタン通常／ハイライト、スライダー、トグル、パネル枠）を出し、切り方は3種だけ: **単純クロップ**（固定サイズのボタン・アイコン）、**3-slice**（バー: 左右キャップ＋中央の伸縮）、**9-slice**（パネル: 四隅固定、辺と中央が伸縮）。
- 全シートが同一レイアウトなので、切り出しコードはそのままで別シートに差し替えるだけで全体リスキンが可能。
出典: https://retrodiffusion.ai/blog/game-ui-from-one-image

**Web実装では CSS `border-image` が9-sliceそのもの。** Coherent Labs のゲームUIガイドが、装飾枠付きツールチップ等を `border-image-source / border-image-slice / border-image-width / border-image-repeat: stretch` で実装する例を示している（Reactでも通常のCSSでそのまま使える）。
出典: https://guide.coherent-labs.com/layout-assets-and-styling/graphics--shapes/advanced-ui-shapes/

#### 2-4. スタイル統一の方法（「スタイル・バイブル／アンカー」方式）

複数ソースがほぼ同じ手順を推奨する。

1. **生成を量産する前にスタイル・バイブルを作る。** 候補を8–12個手作業で生成し、ベスト1枚をアンカーに決め、その性質を文章化する: 光の方向、パレット（4–6色の16進数値）、輪郭の扱い、背景、画角、ディテール量。
   出典: http://chuangyouweilai.games/news/consistent-ai-game-icons-at-scale-hsxxq （PlayForge「Style-Bible Methodology」）
2. **アートバイブル先行**も同旨: 「Start with an art bible, not a prompt」— パレット、カメラ、線の太さ、照明、スケール、禁止事項を先に固定し、プロンプトテンプレートは「対象物だけ差し替える」形にする。バッチ（8–16候補）で生成して選別、後処理、エンジン内テストまでがパイプライン。
   出典: https://www.seeles.ai/resources/blogs/consistent-ai-game-assets-workflow
3. 以後の生成はすべてそのアンカーをスタイル参照として渡し（Midjourney `--sref`、Ludo の Generate with Style、Scenario の参照添付など）、テキストでは題材だけを述べる。ドリフトした素材は再生成でなく画像編集で直す。
   出典: https://ludo.ai/docs/image-generator/consistent-style
4. アイコンが約50個を超える規模では、自分の確定素材20–40枚で **LoRA を学習させる方がプロンプト調整より効く**（PlayForge記事。SD/ComfyUI系の話）。

#### 2-5. Claude Code + MCP／外部ツールで画像生成する構成

- 仕組み: Claude Code に画像生成MCPサーバーを `claude mcp add` で登録すると、Claudeがプロンプト作成・パラメータ選択・ファイル保存までを担い、ピクセルは外部モデルが作る（§1の dev.to 記事 Route 3 が CLI方式（Vercel `ai-cli` の `image` コマンド）とMCP方式の両方を実例付きで説明）。
- 具体的な公開サーバーの例:
  - **shinpr/mcp-image**: Nano Banana（Gemini）、OpenAI GPT Image、Seedream に対応し、プロンプトの自動補強と品質プリセット付き。Claude Code向け設定は `claude mcp add mcp-image --env GEMINI_API_KEY=...` 形式。出典: https://github.com/shinpr/mcp-image
  - **gemini-image-mcp**: Gemini（Nano Banana系）専用の軽量サーバー。生成＋背景除去で透明PNGを1コールで返し、画像データをコンテキストに流さずファイル保存する設計を謳う。画像は約$0.03–0.24/枚、無料枠では画像生成クォータ0のため課金有効化が必要という注意書きあり。出典: https://glama.ai/mcp/servers/JimothySnicket/gemini-image-mcp （Glama掲載のREADME転載）
  - **OpenRouter MCP**: Claude（アプリ／Code）から多数の画像モデル（Seedream、GPT Image等）を呼ぶコネクタ方式。出典: https://openrouter.ai/blog/tutorials/can-claude-generate-images/
- 実務上の位置づけ: MCP経由は「生成→プロジェクト内へ保存→ClaudeがそのままUIコードに組み込む→レンダリングして目視確認」というループを1セッションで回せるのが利点。反面、APIキー管理・従量課金・非決定性は残る。

### 3. ソロ開発者向け推奨ワークフロー（React/TS、水彩絵本風マップゲーム、部品多数＝タブ／カード／タグ／バッジ、色と形は正確に、イラストは少数）

#### 3-1. 選択肢 (a)–(d) の長所・短所

| | (a) 純CSS/SVG部品をAIコーディングエージェントに書かせる | (b) 部品ごとにAI画像生成 | (c) スタイル基準イラスト1枚を生成し部品を切り出し／編集 | (d) アセットパック購入 |
|---|---|---|---|---|
| 色・形の正確さ | ◎ CSS変数で16進数固定、寸法は数値指定。再現性100%（同じコード→同じ見た目） | × 生成ごとに色味・輪郭が揺れる。Scenario記事が不合格例に挙げる「四隅が互いに違う」「縁のハロー」が頻発 | △ 元絵の範囲内では統一するが、切り出した部品の寸法・境界は実測と手直しが要る | ◎ パック内ではプロが揃えている。ただし指定色への変更は再着色作業が要る場合あり |
| 伸縮・レスポンシブ | ◎ タブ／カード／タグは内容（文字長）で伸びるのが自然。多言語・長文でも破綻しない | × 固定サイズ画像は文字長・画面幅に追従しない。9-slice化できる絵柄でないと歪む | ○ 枠系は9-slice化できれば伸縮可。ただし「中央が無地・四隅同一」で生成した場合に限る | ○ 9-slice前提で作られたパックなら可。そうでないものは固定サイズ運用 |
| 水彩・絵本の質感 | △ 弱点。ベタ＋グラデ＋SVGフィルタ（にじみ、紙テクスチャのオーバーレイ等）で寄せる工夫はできるが、本物の水彩の滲み・筆致は出ない（SVGは質感・光・顔が苦手という指摘と同根） | ◎ 質感は最も絵本らしくなる | ◎ アンカー絵の質感を全体に波及させる狙いは正しい | × 水彩絵本風という具体的な画風に合うパックが見つかるとは限らず、合っても「他でも見る絵」になりやすい |
| 文字・状態・a11y | ◎ テキストはDOM、hover/focus/disabledはCSS、実ボタン要素でキーボード対応可 | × 文字を焼くと多言語・値変更で全滅（§2-2の原則違反）。状態ごとに再生成が要る | △ 切り出すのは「空の地・枠」だけに限定すれば回避可 | ○ 素材は地・枠中心のパックが多く、テキストは自前実装が前提 |
| コスト・速度 | ◎ 追加課金なし。Claude Codeに一括生成させ、以後は修正もコード一箇所 | × 部品数×再生成回数で課金と待ち時間が膨らむ。小物シート一括生成なら緩和可 | ○ 初回数枚＋切り出しスクリプト。以後の部品追加は同じアンカー参照で | ◎ 安い／無料もある。例: Kenney UI Pack は400+スプライト×5色＋ベクター原ファイル、CC0。All-in-1は60,000点超（価格は変動するため購入時に確認） |
| 保守性 | ◎ テーマ変更は変数の差し替え。Gitでdiff可能 | × 画像の差し替え・再生成のたびに目視確認。バージョン管理はバイナリ | △ スライス境界などの数値をマニフェスト管理すれば再現可（Scenario方式） | △ パックの更新・差し替えに追従する必要。ライセンス確認は必須 |

(d) の出典: https://kenney-assets.itch.io/ui-pack および https://kenney.itch.io/kenney-game-assets （CC0、商用可・クレジット不要と各ページに明記。ただしKenneyの画風はフラットで水彩絵本ではない点が、この案件では最大の不整合）

#### 3-2. 推奨: ハイブリッド（実践者の手順をこの案件に当てたもの）

1. **スタイル・アンカーを1枚だけ丁寧に作る。** Nano Banana Pro（参照ブレンドと編集に強い）か GPT Image で「水彩絵本風の地図／場面」イラストを生成し、気に入った1枚を確定する。そこから **パレットを16進数で抽出してCSS変数化**（例: 紙色、川の青、森の緑、差し色）し、線の太さ・角丸の傾向までメモした簡易スタイル・バイブルを作る（§2-4の手順そのまま）。
2. **タブ／カード／タグ／バッジ等の「部品」は (a) で作る。** Claude Code に Reactコンポーネント＋CSS（変数、角丸、影、破線ステッチ風ボーダー、波形・ギザギザ縁はSVGマスク／背景）として実装させる。色と形はここで完全固定でき、テキスト・状態・レスポンシブは自動的に解決する。水彩感は「紙テクスチャPNGを薄く重ねる」「SVGフィルタでにじみを足す」等の**質感レイヤーだけ**を画像に任せ、形はコードが持つ、という分担が現実的。
3. **装飾枠・パネルだけ (c) の限定版を使う。** どうしても絵筆の枠が欲しいパネル類は、Scenario方式で「空・透明・四隅同一・中央は無地（または中央はコードで色を敷く）」でボタンとパネルを各1枚＋小物を1シート生成し、実測して **CSS `border-image` で9-slice** 実装する。中央にテクスチャの特徴があると伸ばしたときに滲むので、「flat, untextured center」を明記するのが同記事の助言。
4. **イラスト（地図の見どころ、ヘッダー絵、空状態の絵など少数）は個別生成。** 毎回アンカーを参照画像として渡し、題材だけを変える。ドリフトしたら再生成より画像編集（Nano Banana / GPT Image の編集）で寄せる。生成は Claude Code + MCP（mcp-image 等）に繋ぐと、生成→`public/assets` へ保存→コンポーネント組み込み→スクリーンショット確認までを一続きで回せる。
5. **アイコンはSVGで統一。** 単純なものはClaudeにSVGで書かせ、絵本タッチのものが要れば Recraft のベクター生成＋カスタムスタイルで揃え、色はCSS側で差し替える。
6. **(d) は保険として使う。** 試作段階のプレースホルダー、効果音、汎用カーソル等、画風に響かないものは Kenney 等のCC0パックで済ませ、本番の目立つ部品には使わない／使うなら水彩テクスチャを重ねて馴染ませる。

**やってはいけない組み合わせ（根拠付き）**: 部品ごとに文字入り画像を生成する (b) の全面採用（多言語・値変更・伸縮で破綻、§2-2／§2-3）、アンカーなしで毎回ゼロからプロンプトだけで揃えようとすること（モデルは毎回解釈し直すため統一しない、§2-4）。

---

## Could not verify / 注意点

- Anthropic VisionドキュメントのFAQ文言（"image understanding model only..."）は、2026-11-30に公式ページを直接取得したテキストではアコーディオン内に含まれず展開できなかった。文言自体は複数の独立した二次ソース（dev.to、OpenRouter、各種2026年ガイド）が同一文で引用し、公式ヘルプの記述とも矛盾しないため採用したが、厳密には「公式ヘルプで直接確認＋FAQは二次引用」である。
- モデル名・バージョン（GPT Image 2.5、Nano Banana 2等）や価格は2026年後半のガイド類に基づく。変動が速いため、採用前に各公式ページで再確認が必要。特にベンダー運営の比較記事（Ludo、UXMagic等）は自社製品を1位に置く構成があり、順位ではなく「用途別の使い分け」という記述のみを根拠に使った。
- ComfyUI/SD系の実践詳細は個人ブログ級ソースが中心で、大手公式ドキュメントでの裏付けは取れていない（方向性はLoRA言及のある複数記事と一致）。
- 本調査中に、ページ側から何らかの作業を指示するようなコンテンツ（従うべきでないもの）は検出されなかった。

## Sources

公式（Anthropic / OpenAI / MDN系相当）:
- Claude Help Center「Can Claude produce images?」 https://support.claude.com/en/articles/9002504-can-claude-produce-images
- Claude Platform Docs「Vision」 https://platform.claude.com/docs/en/build-with-claude/vision
- OpenAI API Reference（Images edit、transparent background） https://developers.openai.com/api/reference/ruby/resources/images/methods/edit

実践者記事・ガイド:
- dev.to「Can Claude Generate Images? What Actually Works in 2026」 https://dev.to/tariqhassan/can-claude-generate-images-what-actually-works-in-2026-2mlg
- OpenRouter「Can Claude Generate Images? Yes, with a Connector」 https://openrouter.ai/blog/tutorials/can-claude-generate-images/
- Scenario Academy「Build a game UI kit ready for nine-slicing」 https://learn.scenario.com/playbooks/game-ui-kit/article
- Retro Diffusion「How to Make a Pixel Art Game UI From One Image (9-Slice Guide)」 https://retrodiffusion.ai/blog/game-ui-from-one-image
- Coherent Labs「Advanced UI Shapes: 9-Slice, Clipping, and Masking」 https://guide.coherent-labs.com/layout-assets-and-styling/graphics--shapes/advanced-ui-shapes/
- PlayForge「Consistent AI Game Icons at Scale: A Style-Bible Methodology」 http://chuangyouweilai.games/news/consistent-ai-game-icons-at-scale-hsxxq
- Seele「How to Create Consistent Game Assets with AI」 https://www.seeles.ai/resources/blogs/consistent-ai-game-assets-workflow
- Ludo Docs「How to Keep a Consistent Art Style Across AI Game Assets」 https://ludo.ai/docs/image-generator/consistent-style
- Stable Diffusion for Game Art tutorial https://game.fengyuai.site/blog/stable-diffusion-game-art-tutorial

ツール比較・MCP・アセットパック:
- Ludo「8 Best AI Image Generators for Game Art (2026)」 https://ludo.ai/compare/best-ai-image-generators-for-game-art
- UXMagic「Best AI Image Generator (2026): 11 Tools for UI Assets」 https://uxmagic.ai/blog/best-ai-image-generators
- VibeStackWeekly「AI Game Icon and UI Generators (2026)」 https://www.vibestackweekly.com/ai-game-icon-and-ui-generator/
- shinpr/mcp-image（GitHub） https://github.com/shinpr/mcp-image
- gemini-image-mcp（Glama） https://glama.ai/mcp/servers/JimothySnicket/gemini-image-mcp
- Kenney UI Pack（itch.io） https://kenney-assets.itch.io/ui-pack
- Kenney Game Assets All-in-1（itch.io） https://kenney.itch.io/kenney-game-assets
- Neowin（Nano Banana Pro発表まとめ） https://www.neowin.net/news/google-announces-gemini-3-pro-image-nano-banana-pro-image-generation-and-editing-model/
