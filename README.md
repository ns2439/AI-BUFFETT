# DR. KNOW - ローカルAI・市場データ対応

`DR. KNOW` のローカルプロトタイプとGitHub Pages向け静的デモです。
GitHub Pagesでは `docs/` の静的サイトだけが配信されます。Streamlit版の実行や
外部AI・市場データ接続にはPython対応の実行環境が別途必要です。

## GitHub Pages

GitHub Actionsは `main` へのpush時に `docs/` をGitHub Pagesへ配信します。
リポジトリの Settings → Pages で「GitHub Actions」を選択してください。
初回デプロイ後、ActionsのDeploy jobまたはPages設定画面に公開URLが表示されます。
公開URL: `https://ns2439.github.io/AI-BUFFETT/`（初回デプロイ完了後にアクセスできます）
Pages版は固定市場データ・ルールベース対話の静的デモです。TradingViewチャートはTradingViewのウィジェットを読み込みますが、
Yahoo Financeや外部AIには接続しません。リアルな市場データや外部AIは、以下のローカルStreamlit版で利用します。

## 静的Webデモをローカルで表示

```bash
cd AI_BUFFETT
python3 -m http.server 8765 --directory docs
```

ブラウザで `http://127.0.0.1:8765/` を開いてください。終了するときはターミナルで `Ctrl+C` を押します。

## 価格シナリオ試算

ローカル版のチャート表示にはTradingViewウィジェットを使用します。Yahoo Financeの取引所情報をTradingView形式に変換し、日本株の末尾 `.T` は `TSE:` に対応させます。
シナリオはYahoo Financeから取得した調整後日次価格で計算するため、TradingViewチャートと価格・更新時刻が異なる場合があります。
GitHub Pages版ではTradingViewチャートを表示できますが、Yahoo Financeデータの取得とシナリオ予想は利用できません。
30件以上の価格から過去の日次対数リターンを計算し、1〜252営業日後の10・50・90パーセンタイルを試算します。
Yahoo Financeの調整後価格を使用しますが、モデルは配当込みの将来トータルリターンを算出するものではありません。
対数リターンの独立な正規分布を仮定する簡易モデルです。
最終終値が14日を超えて古い場合や入力が不正な場合は計算を保留します。
表示値は仮定に基づくシナリオで、将来価格の保証や売買推奨ではありません。

## Dr. Knowのビジュアル

Dr. Knowは架空のオリジナルキャラクターです。白髪を横に流した髪型、
大きめの眼鏡、穏やかな笑顔、濃色のスーツという一般的な特徴をもとに
独自のSVGイラストを作成しています。参考資料として確認した写真
[Warren Buffett KU-crop,flip.jpg](https://commons.wikimedia.org/wiki/File:Warren_Buffett_KU-crop,flip.jpg)
（Mark Hirschey、CC BY-SA 2.0）はサイトに転載していません。

## セットアップ

```bash
cd AI_BUFFETT
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
cp .env.example .env
```

`.env` の `OPENAI_API_KEY` にOpenAI Platformで発行したキーを設定してください。
APIキーをGitHubやチャットへ貼り付けないでください。`.env` はGit管理対象外です。
`OPENAI_MODEL` は利用可能なモデル名に変更できます。

## 起動

```bash
streamlit run app.py
```

ブラウザで表示されたローカルURLを開いてください。

## テスト

```bash
python3 -m pytest -q
```

## 外部サービス接続

- 市場データ: `yfinance`経由のYahoo Finance日次終値。日経225、TOPIX連動ETF（TOPIX指数そのものではありません）、S&P 500、NASDAQ、USD/JPYを表示し、価格シナリオでは銘柄コードから調整後終値を取得します。APIキーは不要です。
- AI: OpenAI Responses API。APIキーが未設定のときだけルールベースのデモ応答を表示します。キーを設定したあとのAPIエラーは明示し、デモ回答へ黙って切り替えません。
- 価格データはリアルタイムではありません。市場日付、取得時刻、出典を画面に表示し、取得できないデータはサンプル値で置き換えません。
- チャット内容はOpenAIへ送信されます。機密情報や個人情報を入力しないでください。Responses APIの保存は無効にしています。
- Yahoo Financeの提供条件、遅延、利用可能性を確認し、売買判断の唯一の根拠にしないでください。

## Phase 1の範囲

- CRT湾曲・走査線・発光・ノイズ・起動演出
- オリジナルのDr. Know静止画像
- OpenAI APIキー未設定時のデモチャット
- Yahoo Finance日次データ（ローカルStreamlit版）
- 低アニメーションモード

予測シナリオは過去リターンに基づく仮定であり、将来価格の保証や売買推奨ではありません。
GitHub Pages版では引き続き市場表示・対話はデモです。
