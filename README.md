# ShiftWise — シフト管理Webアプリ

Python（FastAPI）を使ったサーバーサイドのWebアプリです。従業員名、日付、出退勤時間、休憩時間を入力すると、サーバーが実働時間を計算します。Excelファイルもサーバーで生成します。

## 機能
- シフト登録・編集・削除・集計（最大500件）
- 日付をまたぐ夜勤への対応（終了時刻が開始時刻より早い場合は翌日扱い）
- Excel出力（英語の列名、合計行、フィルター）
- Cookieを使ったダークモード設定
- サンプルデータ、スマートフォン対応、入力検証
- データはブラウザのlocalStorageに保存。データベースやログイン機能はありません。別のブラウザや端末への同期はされません。公開デモには架空の名前を使ってください。

## PCで起動する（Windows / macOS）
1. Python 3.13 をインストールする（Windowsでは PATH への追加を選択）。
2. ZIPを解凍して、app.py があるフォルダでターミナルを開く。
3. 以下を実行する。

```sh
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

4. ブラウザで http://127.0.0.1:8000 を開く。終了は Ctrl+C。

## GitHubとRenderに公開する
1. https://github.com/ にログインし、New repository を選び、名前を `shiftwise`（または任意の名前）にする。授業で指定がなければPublicを選択し、Create repository。
2. Add file → Upload files（空のリポジトリなら uploading an existing file）を選択。解凍した中身をアップロード。app.py、requirements.txt、render.yaml、README.md、staticフォルダがリポジトリの一番上に来るようにする。フォルダ構造を維持する。ZIP自体はアップロードしない。Commit changes。
3. https://dashboard.render.com/ にログインし、New → Web Service を選択。GitHubを接続し、作成したリポジトリを選択する。
4. Runtime/Language: Python。Build Command: `pip install -r requirements.txt`。Start Command: `uvicorn app:app --host 0.0.0.0 --port $PORT`。Root Directory は空欄（リポジトリ直下の場合）。利用可能であれば Free インスタンスを選択。料金を確認して作成する。
5. デプロイ成功後、Renderが表示する https のURLを開き、Load sample → Export Excel で動作を確認する。
6. Renderの公開URLとGitHubのリポジトリURLを提出する。無料サービスではスリープ後の初回アクセスが遅くなる場合があります。画面の名称・プラン条件は変更される可能性があります。

## サーバーサイドの仕組み
- `POST /api/calculate`: Pythonで時刻・休憩を検証し、実働分数を計算する。
- `POST /api/export`: Pythonで全シフトを再計算し、openpyxlでExcelファイルを作成して返す。
- HTML/CSS/JavaScriptは入力画面と表示を担当。JSONでサーバーと通信する。
- セキュリティ対策：サーバーで入力を検証、入力文字列をHTMLとして挿入しない、Excelの氏名を文字列として保存、CSPなどのレスポンスヘッダー。認証や共有データベースはない学習用デモであり、本番の労務管理用途には追加対策が必要。
- ダークモードCookieには勤務情報や認証情報は保存されない。
- 実働時間は入力した現地の時刻差で算出し、夏時間切替日の実際の経過時間や労働法・給与計算には対応しない。

## 提出例（実際に試して確認後、自分の言葉で調整）
作品名：ShiftWise（シフト管理アプリ）

作品名の説明：勤務時間や休憩時間を入力すると、実働時間を自動計算してExcelに出力できるWebアプリ。

工夫した所：夜勤にも対応させ、サーバー側で入力チェックと勤務時間の計算を行うようにした。ダークモードやExcel出力にも対応した。

WebアプリケーションのURL：（Renderで公開後の実際のURL）

GitHubのURL：（作成したリポジトリの実際のURL）
