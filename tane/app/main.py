import uuid
import os
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv

from .database import init_db, get_db
from .claude_facilitator import generate_facilitator_message

load_dotenv()

app = FastAPI(title="Tane - 同じ問いを持つ5人のサークル")

BASE_DIR = os.path.dirname(__file__)
STATIC_DIR = os.path.join(BASE_DIR, "..", "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "..", "templates")

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

MAX_MEMBERS = 5
CIRCLE_WEEKS = 3

# circle_id -> list of WebSocket
active_connections: dict[str, list[WebSocket]] = {}

@app.on_event("startup")
async def startup():
    init_db()

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    db = get_db()
    circles = db.execute(
        "SELECT c.*, (SELECT COUNT(*) FROM members WHERE circle_id=c.id) as member_count "
        "FROM circles c WHERE c.status='recruiting' ORDER BY c.created_at DESC LIMIT 20"
    ).fetchall()
    db.close()
    return templates.TemplateResponse("index.html", {"request": request, "circles": circles})

@app.post("/circles/create")
async def create_circle(question: str = Form(...), nickname: str = Form(...)):
    circle_id = str(uuid.uuid4())[:8]
    ends_at = datetime.now() + timedelta(weeks=CIRCLE_WEEKS)
    db = get_db()
    db.execute("INSERT INTO circles (id, question, ends_at) VALUES (?, ?, ?)",
               (circle_id, question, ends_at.isoformat()))
    db.execute("INSERT INTO members (circle_id, nickname) VALUES (?, ?)", (circle_id, nickname))
    db.commit()
    db.close()
    return RedirectResponse(f"/circles/{circle_id}?nickname={nickname}", status_code=303)

@app.post("/circles/{circle_id}/join")
async def join_circle(circle_id: str, nickname: str = Form(...)):
    db = get_db()
    count = db.execute("SELECT COUNT(*) as n FROM members WHERE circle_id=?", (circle_id,)).fetchone()["n"]
    if count >= MAX_MEMBERS:
        db.close()
        return HTMLResponse("このサークルは満員です。", status_code=400)
    db.execute("INSERT INTO members (circle_id, nickname) VALUES (?, ?)", (circle_id, nickname))
    db.commit()
    db.close()
    return RedirectResponse(f"/circles/{circle_id}?nickname={nickname}", status_code=303)

@app.get("/circles/{circle_id}", response_class=HTMLResponse)
async def circle_page(request: Request, circle_id: str, nickname: str = ""):
    db = get_db()
    circle = db.execute("SELECT * FROM circles WHERE id=?", (circle_id,)).fetchone()
    if not circle:
        db.close()
        return HTMLResponse("サークルが見つかりません。", status_code=404)
    messages = db.execute(
        "SELECT * FROM messages WHERE circle_id=? ORDER BY created_at ASC", (circle_id,)
    ).fetchall()
    members = db.execute("SELECT * FROM members WHERE circle_id=?", (circle_id,)).fetchall()
    member_count = len(members)
    db.close()
    return templates.TemplateResponse("circle.html", {
        "request": request,
        "circle": circle,
        "messages": messages,
        "members": members,
        "member_count": member_count,
        "max_members": MAX_MEMBERS,
        "nickname": nickname,
    })

@app.websocket("/ws/{circle_id}/{nickname}")
async def ws_circle(websocket: WebSocket, circle_id: str, nickname: str):
    await websocket.accept()
    if circle_id not in active_connections:
        active_connections[circle_id] = []
    active_connections[circle_id].append(websocket)

    try:
        while True:
            content = await websocket.receive_text()
            if not content.strip():
                continue

            # Save message
            db = get_db()
            db.execute("INSERT INTO messages (circle_id, sender, content) VALUES (?, ?, ?)",
                       (circle_id, nickname, content))
            db.commit()

            # Broadcast to all in circle
            await broadcast(circle_id, {"sender": nickname, "content": content, "is_ai": False})

            # Check if AI should respond (every 5 messages)
            count = db.execute("SELECT COUNT(*) as n FROM messages WHERE circle_id=? AND is_ai=0", (circle_id,)).fetchone()["n"]
            if count % 5 == 0:
                circle = db.execute("SELECT * FROM circles WHERE id=?", (circle_id,)).fetchone()
                recent = db.execute(
                    "SELECT sender, content FROM messages WHERE circle_id=? ORDER BY created_at DESC LIMIT 10",
                    (circle_id,)
                ).fetchall()
                db.close()

                ai_text = generate_facilitator_message(circle["question"], [dict(r) for r in recent])
                if ai_text.strip().upper() != "SKIP":
                    db2 = get_db()
                    db2.execute("INSERT INTO messages (circle_id, sender, content, is_ai) VALUES (?, ?, ?, 1)",
                               (circle_id, "Tane AI", ai_text))
                    db2.commit()
                    db2.close()
                    await broadcast(circle_id, {"sender": "Tane AI", "content": ai_text, "is_ai": True})
            else:
                db.close()

    except WebSocketDisconnect:
        pass
    finally:
        active_connections[circle_id].remove(websocket)

async def broadcast(circle_id: str, data: dict):
    import json
    for ws in active_connections.get(circle_id, []):
        try:
            await ws.send_text(json.dumps(data, ensure_ascii=False))
        except Exception:
            pass
