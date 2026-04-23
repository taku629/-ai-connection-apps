# Tane — 同じ問いを持つ5人のサークル

## 概要
「同じ問い」を持つ最大5人が3週間だけ深く話し合う、クローズドな対話サービス。Claude AIがファシリテーターとして参加し、対話を深める問いかけをする。

## セットアップ

```bash
cd tane
cp .env.example .env
# .envにANTHROPIC_API_KEYを設定

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
bash run.sh
```

ブラウザで http://localhost:8002 を開く。

## 機能
- サークル作成（問いを設定）
- 最大5人参加・3週間の期限
- リアルタイムチャット（WebSocket）
- Claude AIファシリテーター（5発言ごとに介入）

## ファイル構成
```
tane/
├── app/
│   ├── main.py               # FastAPI + WebSocketチャット
│   ├── database.py           # SQLite
│   └── claude_facilitator.py # Claude APIファシリテーター
├── templates/
│   ├── index.html            # サークル一覧
│   └── circle.html           # チャット画面
├── static/style.css
├── .env.example
└── run.sh
```
