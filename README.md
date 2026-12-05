# AI BUFFETT - Phase 1

`AI BUFFETT` のローカルプロトタイプとGitHub Pages向け静的デモです。
GitHub Pagesでは `docs/` の静的サイトだけが配信されます。Streamlit版の実行や
外部AI・市場データ接続にはPython対応の実行環境が別途必要です。

## GitHub Pages

GitHub Actionsは `main` へのpush時に `docs/` をGitHub Pagesへ配信します。
リポジトリの Settings → Pages で「GitHub Actions」を選択してください。
初回デプロイ後、ActionsのDeploy jobまたはPages設定画面に公開URLが表示されます。
公開URL: `https://ns2439.github.io/AI-BUFFETT/`（初回デプロイ完了後にアクセスできます）
Pages版の対話は固定ルールのブラウザ内デモで、外部APIを呼びません。

## 静的Webデモをローカルで表示

```bash
cd AI_BUFFETT
python3 -m http.server 8765 --directory docs
```

ブラウザで `http://127.0.0.1:8765/` を開いてください。終了するときはターミナルで `Ctrl+C` を押します。

## 価格シナリオ試算

ローカル版・Pages版の「投資予想」は、APIから銘柄価格を取得する機能ではありません。
利用者が日次終値を古い順に30件以上貼り付け、最終終値の日付と出典を入力すると、
過去の日次対数リターンから1〜252営業日後の10・50・90パーセンタイルを試算します。
欠損のない連続した営業日の終値を求めますが、欠損や分割・配当は自動検出・補正しません。
可能なら調整後終値を使用してください。配当を含むトータルリターンの計算ではありません。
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
```

## 起動

```bash
streamlit run app.py
```

ブラウザで表示されたローカルURLを開いてください。

## テスト

```bash
python3 -m pytest -q
```

## Phase 1の範囲

- CRT湾曲・走査線・発光・ノイズ・起動演出
- オリジナルのDr. Know静止画像
- デモチャット
- デモ市場情報（外部API未接続）
- 低アニメーションモード

株価・AI応答・画像はすべてデモ用途です。実データや投資助言ではありません。
