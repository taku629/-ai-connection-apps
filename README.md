# AI Connection Apps

「AI時代の新しい交流」をテーマにした3つのWebアプリ。

---

## 🎙️ Koe — 声だけ・5分・完全匿名ランダム通話

名前も顔も要らない。ボタン一つでランダムな誰かと5分間だけ声で繋がる。

- WebRTC P2P音声通話（ブラウザネイティブ）
- WebSocketシグナリングサーバー（FastAPI）
- APIキー不要

**起動**: `cd koe && bash run.sh` → http://localhost:8001

---

## 🌱 Tane — 同じ問いを持つ5人のサークル

「同じ問い」を持つ最大5人が3週間だけ深く話し合うクローズドな場。Claude AIがファシリテーターとして参加する。

- リアルタイムチャット（WebSocket）
- 5発言ごとにClaude Haikuがファシリテーター介入
- SQLiteでサークル・メンバー・メッセージ管理

**起動**: `cd tane && cp .env.example .env && bash run.sh` → http://localhost:8002

---

## 彼方 Kanata — 過去の悩みが、誰かの道標になる

「3年前の悩みを持つ人（メンター）」と「今まさに同じ悩みを持つ人（相談者）」をAIがマッチング。

- カテゴリベース自動マッチング
- マッチング時にClaude AIが導入メッセージを生成
- 4発言ごとにAIが返信提案を流す

**起動**: `cd kanata && cp .env.example .env && bash run.sh` → http://localhost:8003

---

## セットアップ共通手順

```bash
# 各ディレクトリで
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Tane・KanataはANTHROPIC_API_KEYが必要:
```
ANTHROPIC_API_KEY=sk-ant-...
```
