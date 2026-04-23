# Kanata — 過去の悩みが、誰かの道標になる

## 概要
「3年前の悩みを持つ人（メンター）」と「今まさに同じ悩みを持つ人（相談者）」をAIがマッチングし、1対1の対話を繋ぐサービス。

## セットアップ

```bash
cd kanata
cp .env.example .env
# .envにANTHROPIC_API_KEYを設定

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
bash run.sh
```

ブラウザで http://localhost:8003 を開く。

## 機能
- 相談者登録 / メンター登録（カテゴリ・悩みの内容）
- カテゴリベースの自動マッチング
- マッチング時にClaude AIが導入メッセージを生成
- WebSocketリアルタイムチャット
- 4発言ごとにAIが返信の提案をチャットに流す

## ファイル構成
```
kanata/
├── app/
│   ├── main.py           # FastAPI + WebSocketチャット + マッチング
│   ├── database.py       # SQLite
│   └── claude_bridge.py  # Claude APIマッチング・AI提案
├── templates/
│   ├── index.html        # 登録フォーム
│   ├── waiting.html      # マッチング待ち
│   └── chat.html         # 対話画面
├── static/style.css
├── .env.example
└── run.sh
```
