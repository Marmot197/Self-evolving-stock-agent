"""FastAPI REST routes — all agent control, skill/memory/hardcase APIs."""
from __future__ import annotations

import threading
import uuid
from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.config import settings
from src.db.models import AgentMode
from src.agent import skill_bank as sb
from src.agent import hardcase as hc_store
from src.agent.memory_bank import list_memories
from src.db.models import EvolutionLog, Subscription, Frequency

router = APIRouter(prefix="/api/v1")

# ── DB Session dependency ─────────────────────────────────────────────────────

_engine = None
_SessionLocal = None


def get_db():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    global _engine, _SessionLocal
    if _SessionLocal is None:
        _engine = create_engine(settings.database_url,
                                connect_args={"check_same_thread": False})
        _SessionLocal = sessionmaker(bind=_engine)
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Session state ─────────────────────────────────────────────────────────────

_sessions: dict[str, dict] = {}


# ── Agent control ─────────────────────────────────────────────────────────────

class TrainingRequest(BaseModel):
    tickers: list[str]
    training_days: int | None = None
    start_date: date | None = None
    end_date: date | None = None
    params: dict[str, Any] = Field(default_factory=dict)


@router.post("/agent/start-training", status_code=202)
def start_training(req: TrainingRequest, db: Session = Depends(get_db)):
    if any(s.get("mode") == "training" for s in _sessions.values()):
        raise HTTPException(409, {"error": "training_in_progress",
                                  "message": "이미 학습 중입니다."})

    session_id = str(uuid.uuid4())

    # Apply optional param overrides
    for k, v in req.params.items():
        if hasattr(settings, k):
            setattr(settings, k, v)

    # Resolve date range
    today = date.today()
    end = req.end_date or today
    if req.start_date:
        start = req.start_date
    else:
        days = req.training_days or settings.training_days
        start = end - timedelta(days=days)

    _sessions[session_id] = {"mode": "training", "stopped": False}

    from src.data.training import run_training
    from src.api.websocket import manager
    import asyncio

    def _thread():
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            def emit(event_type: str, data: dict):
                asyncio.run_coroutine_threadsafe(
                    manager.emit(session_id, event_type, data), loop
                )

            run_training(
                tickers=req.tickers,
                start_date=start,
                end_date=end,
                session_id=session_id,
                emit=emit,
            )
            _sessions[session_id]["mode"] = "test"
        except Exception as e:
            _sessions[session_id]["mode"] = "idle"
            print(f"[training] Error: {e}")

    t = threading.Thread(target=_thread, daemon=True)
    t.start()

    return {"session_id": session_id, "status": "started",
            "message": f"학습 시작. WebSocket /ws/{session_id} 에서 진행 상황 수신 가능",
            "start_date": str(start), "end_date": str(end)}


class QueryRequest(BaseModel):
    query: str
    session_id: str | None = None


@router.post("/agent/query")
def agent_query(req: QueryRequest, db: Session = Depends(get_db)):
    from src.agent.pipeline import run_query
    session_id = req.session_id or "test"

    result = run_query(
        db=db,
        query=req.query,
        context_date=date.today(),
        mode=AgentMode.test,
        actual_outcome=None,
        emit=None,
    )
    return result


@router.get("/agent/status")
def agent_status(db: Session = Depends(get_db)):
    active = next(
        ((sid, s) for sid, s in _sessions.items() if s.get("mode") == "training"),
        None,
    )
    mode = active[1]["mode"] if active else "idle"
    session_id = active[0] if active else None

    skill_count = len(sb.list_skills(db))
    _, mem_count = list_memories(db)
    hc_count = hc_store.count_unprocessed(db)
    evo_count = db.query(EvolutionLog).count()

    return {
        "mode": mode,
        "session_id": session_id,
        "stats": {
            "skill_count": skill_count,
            "memory_count": mem_count,
            "hardcase_count": hc_count,
            "evolution_count": evo_count,
        },
    }


@router.post("/agent/stop")
def agent_stop():
    for s in _sessions.values():
        s["stopped"] = True
        s["mode"] = "idle"
    return {"status": "stopped"}


# ── Skills ────────────────────────────────────────────────────────────────────

@router.get("/skills")
def get_skills(active_only: bool = False, db: Session = Depends(get_db)):
    skills = sb.list_skills(db, active_only=active_only)
    return {
        "skills": [
            {
                "id": s.id, "name": s.name, "purpose": s.purpose,
                "accuracy": s.accuracy, "usage_count": s.usage_count,
                "priority_boost": s.priority_boost,
                "boost_remaining": s.boost_remaining,
                "created_by": s.created_by.value,
                "created_at": s.created_at.isoformat(),
            }
            for s in skills
        ],
        "total": len(skills),
    }


@router.get("/skills/{skill_id}")
def get_skill(skill_id: str, db: Session = Depends(get_db)):
    skill = sb.get_skill(db, skill_id)
    if not skill:
        raise HTTPException(404, "Skill not found")
    return {
        "id": skill.id, "name": skill.name, "purpose": skill.purpose,
        "when_to_use": skill.when_to_use, "how_to_apply": skill.how_to_apply,
        "constraints": skill.constraints, "update_type": skill.update_type.value,
        "accuracy": skill.accuracy, "usage_count": skill.usage_count,
        "success_count": skill.success_count,
    }


# ── Memories ──────────────────────────────────────────────────────────────────

@router.get("/memories")
def get_memories(ticker: str | None = None, limit: int = 20, offset: int = 0,
                 db: Session = Depends(get_db)):
    mems, total = list_memories(db, ticker=ticker, limit=limit, offset=offset)
    return {
        "memories": [
            {
                "id": m.id, "content": m.content, "ticker": m.ticker,
                "context_date": str(m.context_date), "usage_count": m.usage_count,
            }
            for m in mems
        ],
        "total": total,
    }


# ── Hardcases ─────────────────────────────────────────────────────────────────

@router.get("/hardcases")
def get_hardcases(processed: bool | None = None, limit: int = 20, offset: int = 0,
                  db: Session = Depends(get_db)):
    cases, total = hc_store.list_hardcases(db, processed=processed,
                                           limit=limit, offset=offset)
    return {
        "hardcases": [
            {
                "id": c.id, "query": c.query[:200],
                "judge_score": c.judge_score,
                "failure_type": c.failure_type.value,
                "judge_explanation": c.judge_explanation,
                "is_processed": c.is_processed,
                "created_at": c.created_at.isoformat(),
            }
            for c in cases
        ],
        "total": total,
    }


# ── Evolution Logs ────────────────────────────────────────────────────────────

@router.get("/evolution-logs")
def get_evolution_logs(db: Session = Depends(get_db)):
    logs = db.query(EvolutionLog).order_by(EvolutionLog.created_at.desc()).all()
    return {
        "logs": [
            {
                "id": log.id,
                "trigger_hardcase_count": log.trigger_hardcase_count,
                "total_clusters": log.total_clusters,
                "skills_created": log.skills_created,
                "hardcases_removed": log.hardcases_removed,
                "accuracy_before": log.accuracy_before,
                "accuracy_after": log.accuracy_after,
                "duration_seconds": log.duration_seconds,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ]
    }


# ── Params ────────────────────────────────────────────────────────────────────

@router.get("/params")
def get_params():
    return {
        "top_k_skills": settings.top_k_skills,
        "top_k_memories": settings.top_k_memories,
        "hardcase_threshold": settings.hardcase_threshold,
        "ppo_learning_rate": settings.ppo_learning_rate,
        "designer_priority_decay_steps": settings.designer_priority_decay_steps,
        "judge_failure_threshold": settings.judge_failure_threshold,
        "training_days": settings.training_days,
    }


class ParamsUpdate(BaseModel):
    top_k_skills: int | None = None
    top_k_memories: int | None = None
    hardcase_threshold: int | None = None
    ppo_learning_rate: float | None = None
    designer_priority_decay_steps: int | None = None
    judge_failure_threshold: float | None = None
    training_days: int | None = None


@router.patch("/params")
def update_params(upd: ParamsUpdate):
    for field, val in upd.model_dump(exclude_none=True).items():
        setattr(settings, field, val)
    return get_params()


# ── Subscriptions ─────────────────────────────────────────────────────────────

class SubscriptionCreate(BaseModel):
    chat_id: str
    tickers: list[str]
    frequency: str = "daily"
    send_time: str = "09:00"
    timezone: str = "Asia/Seoul"


@router.post("/subscriptions", status_code=201)
def create_subscription(req: SubscriptionCreate, db: Session = Depends(get_db)):
    sub = Subscription(
        id=str(uuid.uuid4()),
        chat_id=req.chat_id,
        tickers=req.tickers,
        frequency=Frequency(req.frequency),
        send_time=req.send_time,
        timezone=req.timezone,
        active=True,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return {"id": sub.id, "status": "active"}


@router.delete("/subscriptions/{subscription_id}", status_code=204)
def delete_subscription(subscription_id: str, db: Session = Depends(get_db)):
    sub = db.query(Subscription).filter(Subscription.id == subscription_id).first()
    if not sub:
        raise HTTPException(404, "Subscription not found")
    db.delete(sub)
    db.commit()
