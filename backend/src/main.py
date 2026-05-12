"""FastAPI application entry point."""
from __future__ import annotations

import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import router
from src.api.websocket import manager
from src.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ───────────────────────────────────────────────────────────────
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from src.db.init_db import init_db
    from src.agent.seed_skills import seed_skills

    init_db(settings.database_url)

    engine = create_engine(settings.database_url,
                           connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(bind=engine)
    with SessionLocal() as db:
        seed_skills(db)

    # Start Telegram scheduler if token set
    if settings.telegram_bot_token:
        try:
            from src.services.scheduler import start_scheduler
            start_scheduler()
        except Exception as e:
            print(f"[main] Scheduler start failed: {e}")

    yield

    # ── Shutdown ──────────────────────────────────────────────────────────────
    if settings.telegram_bot_token:
        try:
            from src.services.scheduler import stop_scheduler
            stop_scheduler()
        except Exception:
            pass


app = FastAPI(title="Self-Evolving Stock AI Agent", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    await manager.connect(session_id, websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
                if msg.get("type") == "ping":
                    await manager.handle_ping(session_id)
            except Exception:
                pass
    except WebSocketDisconnect:
        manager.disconnect(session_id)


@app.get("/health")
def health():
    return {"status": "ok"}
