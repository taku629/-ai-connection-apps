import uuid
import os
import json
from fastapi import FastAPI, Request, Form, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv

from .database import init_db, get_db
from .claude_bridge import CATEGORIES, generate_intro_message, ai_suggest_response

load_dotenv()

app = FastAPI(title="Kanata - 過去の悩みが誰かの道標になる")

BASE_DIR = os.path.dirname(__file__)
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "..", "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "..", "templates"))

# match_id -> list of WebSockets
active_connections: dict[str, list[tuple[WebSocket, str]]] = {}

@app.on_event("startup")
async def startup():
    init_db()

# ── Landing ──────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "categories": CATEGORIES})

# ── Seeker registration ───────────────────────────────────────────────
@app.post("/register/seeker")
async def register_seeker(worry: str = Form(...), category: str = Form(...)):
    sid = str(uuid.uuid4())[:8]
    db = get_db()
    db.execute("INSERT INTO seekers (id, past_worry, category) VALUES (?, ?, ?)", (sid, worry, category))
    db.commit()
    # Try auto-match
    mentor = db.execute(
        "SELECT * FROM mentors WHERE category=? AND status='available' ORDER BY created_at ASC LIMIT 1",
        (category,)
    ).fetchone()
    if mentor:
        match_id = str(uuid.uuid4())[:8]
        db.execute("INSERT INTO matches (id, seeker_id, mentor_id) VALUES (?, ?, ?)", (match_id, sid, mentor["id"]))
        db.execute("UPDATE seekers SET status='matched' WHERE id=?", (sid,))
        db.execute("UPDATE mentors SET status='matched' WHERE id=?", (mentor["id"],))
        intro = generate_intro_message(worry, mentor["past_worry"], mentor["resolution"])
        db.execute("INSERT INTO conversations (match_id, role, content) VALUES (?, 'ai', ?)", (match_id, intro))
        db.commit()
        db.close()
        return RedirectResponse(f"/chat/{match_id}?role=seeker", status_code=303)
    db.close()
    return templates.TemplateResponse("waiting.html", {"request": {}, "role": "seeker", "id": sid},
                                       headers={"content-type": "text/html; charset=utf-8"})

@app.post("/register/mentor")
async def register_mentor(worry: str = Form(...), category: str = Form(...), resolution: str = Form(...)):
    mid = str(uuid.uuid4())[:8]
    db = get_db()
    db.execute("INSERT INTO mentors (id, past_worry, category, resolution) VALUES (?, ?, ?, ?)",
               (mid, worry, category, resolution))
    db.commit()
    # Try auto-match
    seeker = db.execute(
        "SELECT * FROM seekers WHERE category=? AND status='waiting' ORDER BY created_at ASC LIMIT 1",
        (category,)
    ).fetchone()
    if seeker:
        match_id = str(uuid.uuid4())[:8]
        db.execute("INSERT INTO matches (id, seeker_id, mentor_id) VALUES (?, ?, ?)", (match_id, seeker["id"], mid))
        db.execute("UPDATE seekers SET status='matched' WHERE id=?", (seeker["id"],))
        db.execute("UPDATE mentors SET status='matched' WHERE id=?", (mid,))
        intro = generate_intro_message(seeker["past_worry"], worry, resolution)
        db.execute("INSERT INTO conversations (match_id, role, content) VALUES (?, 'ai', ?)", (match_id, intro))
        db.commit()
        db.close()
        return RedirectResponse(f"/chat/{match_id}?role=mentor", status_code=303)
    db.close()
    return templates.TemplateResponse("waiting.html", {"request": {}, "role": "mentor", "id": mid},
                                       headers={"content-type": "text/html; charset=utf-8"})

# ── Chat ──────────────────────────────────────────────────────────────
@app.get("/chat/{match_id}", response_class=HTMLResponse)
async def chat_page(request: Request, match_id: str, role: str = "seeker"):
    db = get_db()
    match = db.execute("SELECT * FROM matches WHERE id=?", (match_id,)).fetchone()
    if not match:
        db.close()
        return HTMLResponse("マッチが見つかりません。", status_code=404)
    seeker = db.execute("SELECT * FROM seekers WHERE id=?", (match["seeker_id"],)).fetchone()
    messages = db.execute(
        "SELECT * FROM conversations WHERE match_id=? ORDER BY created_at ASC", (match_id,)
    ).fetchall()
    db.close()
    return templates.TemplateResponse("chat.html", {
        "request": request,
        "match_id": match_id,
        "role": role,
        "worry": seeker["past_worry"],
        "messages": messages,
    })

@app.websocket("/ws/chat/{match_id}/{role}")
async def ws_chat(websocket: WebSocket, match_id: str, role: str):
    await websocket.accept()
    if match_id not in active_connections:
        active_connections[match_id] = []
    active_connections[match_id].append((websocket, role))

    try:
        while True:
            content = await websocket.receive_text()
            if not content.strip():
                continue

            db = get_db()
            db.execute("INSERT INTO conversations (match_id, role, content) VALUES (?, ?, ?)",
                       (match_id, role, content))
            db.commit()

            await broadcast_chat(match_id, {"role": role, "content": content, "is_ai": False})

            # AI suggestion every 4 messages
            count = db.execute("SELECT COUNT(*) as n FROM conversations WHERE match_id=? AND role!='ai'", (match_id,)).fetchone()["n"]
            if count % 4 == 0:
                seeker = db.execute(
                    "SELECT s.past_worry FROM matches m JOIN seekers s ON m.seeker_id=s.id WHERE m.id=?", (match_id,)
                ).fetchone()
                history = db.execute(
                    "SELECT role, content FROM conversations WHERE match_id=? ORDER BY created_at DESC LIMIT 6", (match_id,)
                ).fetchall()
                db.close()

                suggestion = ai_suggest_response([dict(h) for h in history], role, seeker["past_worry"])
                await broadcast_chat(match_id, {"role": "ai", "content": f"💡 AIより: {suggestion}", "is_ai": True})
            else:
                db.close()

    except WebSocketDisconnect:
        pass
    finally:
        active_connections[match_id] = [(ws, r) for ws, r in active_connections.get(match_id, []) if ws != websocket]

async def broadcast_chat(match_id: str, data: dict):
    for ws, _ in active_connections.get(match_id, []):
        try:
            await ws.send_text(json.dumps(data, ensure_ascii=False))
        except Exception:
            pass
