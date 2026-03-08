# Gia Research Lab BI App

Gia Research Lab 向けに文言調整した **Flask + Render + Looker Studio + PDF** 実データ版です。

## コンセプト
- SEO研究
- LP改善
- CTA / CVR分析
- 売上 / 利益の可視化
- Research / Case / Education の循環

## 想定フロー
GitHub
↓
Render上のFlaskアプリ
↓
実データ可視化
↓
CSV出力
↓
Google Sheets
↓
Looker Studio
↓
PDFダウンロード

## 主要URL
- `/` ダッシュボード
- `/api/summary` JSON API
- `/export/summary.csv` CSV出力
- `/report/pdf` PDFレポート

## ブランド名の反映
- アプリ名：Gia Research Lab BI App
- サブタイトル：SEO / LP / CTA / CVR / Revenue / Profit
- レポート名：Gia Research Lab Report

## 次に差し替えるとよい項目
- サイト名
- メール導線
- CTA名称
- 売上項目の名称
- CSV出力項目
- PDFタイトル

## Renderデプロイ
1. GitHubにアップロード
2. Renderで Web Service 作成
3. `gunicorn app:app` で起動
4. 公開完了
