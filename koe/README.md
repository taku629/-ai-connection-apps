# Koe — 声だけ・5分・完全匿名ランダム通話

## 概要
名前も顔も不要。ボタン一つでランダムな誰かと5分間だけ声で繋がるアプリ。

## セットアップ

```bash
cd koe
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
bash run.sh
```

ブラウザで http://localhost:8001 を開く。

## 仕組み
- **シグナリング**: WebSocket (FastAPI) でSDP・ICE候補を中継
- **メディア転送**: ブラウザネイティブ WebRTC (P2P)
- **マッチング**: 待機キューにより先着順でペアリング
- **匿名性**: UUIDのみ使用、名前・アカウント不要

## ファイル構成
```
koe/
├── app/
│   ├── main.py        # FastAPI + WebSocketシグナリングサーバー
│   └── database.py    # SQLite初期化
├── static/
│   ├── index.html     # UI
│   ├── style.css      # スタイル
│   └── app.js         # WebRTCクライアント
├── requirements.txt
└── run.sh
```
