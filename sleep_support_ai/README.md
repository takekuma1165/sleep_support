# 睡眠セルフチェック ＋ AI睡眠サポート

既存 GitHub リポジトリ takekuma1165/sleep_support の
sleep_diagnosis2_app.py（mainの取得時点）をベースにした開発用ローカルアプリです。
既存の26問、合計100点、A〜D、分野別レーダーチャート、記録の比較を維持しています。
元のGitHubリポジトリは変更していません。

## ファイル
- sleep_diagnosis2_app.py：既存機能とAI画面を統合した起動ファイル
- sleep_ai.py：安全確認、AI API、行動候補、受診用メモ
- requirements.txt：必要ライブラリ
- test_sleep_ai.py：AI応答のモックと安全確認のユニットテスト
- .gitignore：CSVや秘密情報を新規コミットから除外するための設定

## Windows / VS Code での起動

1. ZIPを新しいフォルダに展開する（元のファイルはバックアップしてください）。
2. VS Codeの「フォルダーを開く」で展開先を選び、PowerShellターミナルを開く。
3. Python 3.12を使用する例：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run sleep_diagnosis2_app.py --server.address 127.0.0.1
```

APIキーなしでも従来のセルフチェックと参考プランは利用できます。

## AI機能の設定

OpenAI APIのアカウントを作成し、利用可能な予算を設定する。
ChatGPT Plusとは別のAPI利用料金が発生する場合があります。

- APIキー: https://platform.openai.com/api-keys
- APIのクイックスタート: https://developers.openai.com/api/docs/quickstart
- APIキーをGitHub、ソースコード、チャット、共有画面へ貼り付けない。

アプリ起動前に同じPowerShellターミナルで環境変数を設定します。
プレースホルダーを自身のキーに置き換えます。

```powershell
$env:OPENAI_API_KEY = "YOUR_API_KEY"
$env:OPENAI_MODEL = "gpt-5-mini"
.\.venv\Scripts\python.exe -m streamlit run sleep_diagnosis2_app.py --server.address 127.0.0.1
```

APIアクセス権のあるStructured Outputs対応モデルへ変更できます。
AIボタンは明示的な送信同意とAPIキーが揃ったときのみ有効です。
AI応答の保存指定はstore=Falseですが、API側の保持が一切ないことを保証するものではありません。

## 自分専用のローカル保存機能を使う場合

初期設定では氏名入力とCSV保存は無効です。
自分だけがアクセスする端末で必要な場合に限り、起動前に設定してください。

```powershell
$env:SLEEP_ENABLE_LOCAL_HISTORY = "1"
```

保存を選択して提出すると、従来通り sleep_results.csv に保存します。
既存CSVを使うなら自分専用端末で同じフォルダへコピーしてください。
このZIPには既存CSVを含めていません。
GitHubの既存リポジトリにCSVが登録されているため、実際の個人情報が含まれる場合は公開範囲や履歴を確認してください。
.gitignoreだけでは追跡済みのCSVやGit履歴は削除されません。
氏名で履歴を取得する既存方式は本人認証ではありません。
公開サイトや複数利用者に提供する場合、保存を無効にし、別途認証・認可・適切な健康データ保護・API濫用防止・利用者の同意管理を設計してください。

## AI機能の設計
- 成人向けの生活習慣の振り返り。医療診断、医師監修済みの治療、処方ではありません。
- 既存回答に加え、悩みの継続期間・生活への影響・緊急症状等を確認。
- 注意項目や長期化、強い支障など、専門家に相談すべきサインがある場合はAIを呼び出さず医療相談を案内。
- AIは許可済みの一般的な教育用行動候補から3つを選び、順序を構成する。自由生成された医療文は表示しない。
- 点数は独自のセルフチェックであり臨床診断指標ではない。治療効果も保証しない。
- 服薬指示・睡眠制限・診断を生成しない。AIのプランと実医師の助言は明確に分ける。
- 医療機関への相談メモを端末にダウンロード可能。医師への自動送信や予約機能はない。
- 送信される情報を事前表示し、氏名や日時、履歴は送らない。睡眠情報自体はセンシティブな健康情報。
- 本番で提供する前には、医療専門家による内容・安全性評価と適切なプライバシー対策が必要。

参考資料：
- NHS 不眠症 https://www.nhs.uk/conditions/insomnia/
- NHS 睡眠時無呼吸 https://www.nhs.uk/conditions/sleep-apnoea/
- NHS 日中の過度な眠気 https://www.nhs.uk/conditions/excessive-daytime-sleepiness-hypersomnia/
- AASM CBT-I ガイドライン概要 https://learn.aasm.org/AssetListing/Guidelines-at-a-Glance-2291/Guidelines-at-a-Glance-3212
- OpenAI Structured Outputs https://developers.openai.com/api/docs/guides/structured-outputs
- OpenAI API データ管理 https://developers.openai.com/api/docs/guides/your-data

## テスト

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

安全確認、候補の範囲、API異常応答、個人識別情報の非送信などをモックで確認。
実際のAPIキーを用いた通信とStreamlitのブラウザ上の操作テストはこの作成環境では未実施です。
