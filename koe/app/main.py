import asyncio
import json
import uuid
from typing import Dict, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import os

from .database import init_db

app = FastAPI(title="Koe - 声だけ匿名通話")

STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# user_id -> WebSocket
connections: Dict[str, WebSocket] = {}
# waiting queue (list of user_ids)
waiting_queue: list[str] = []
# user_id -> partner_id
pairs: Dict[str, str] = {}

CALL_DURATION = 300  # 5 minutes

@app.on_event("startup")
async def startup():
    init_db()

@app.get("/", response_class=HTMLResponse)
async def index():
    with open(os.path.join(STATIC_DIR, "index.html"), encoding="utf-8") as f:
        return f.read()

@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await websocket.accept()
    connections[user_id] = websocket

    try:
        # Try to match with waiting user
        if waiting_queue and waiting_queue[0] != user_id:
            partner_id = waiting_queue.pop(0)
            pairs[user_id] = partner_id
            pairs[partner_id] = user_id

            # Notify both: caller initiates
            await send_to(partner_id, {"type": "matched", "role": "caller", "partner": user_id})
            await send_to(user_id, {"type": "matched", "role": "callee", "partner": partner_id})
        else:
            waiting_queue.append(user_id)
            await send_to(user_id, {"type": "waiting"})

        # Main message loop
        while True:
            raw = await websocket.receive_text()
            msg = json.loads(raw)
            msg_type = msg.get("type")

            if msg_type in ("offer", "answer", "ice"):
                partner_id = pairs.get(user_id)
                if partner_id:
                    msg["from"] = user_id
                    await send_to(partner_id, msg)

            elif msg_type == "leave":
                await handle_leave(user_id)
                break

    except WebSocketDisconnect:
        pass
    finally:
        await handle_leave(user_id)
        connections.pop(user_id, None)

async def send_to(user_id: str, data: dict):
    ws = connections.get(user_id)
    if ws:
        try:
            await ws.send_text(json.dumps(data))
        except Exception:
            pass

async def handle_leave(user_id: str):
    # Remove from waiting queue
    if user_id in waiting_queue:
        waiting_queue.remove(user_id)

    # Notify partner
    partner_id = pairs.pop(user_id, None)
    if partner_id:
        pairs.pop(partner_id, None)
        await send_to(partner_id, {"type": "partner_left"})
