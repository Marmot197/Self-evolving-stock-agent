"""Pipeline: 7-component orchestration for a single query."""
from __future__ import annotations

import asyncio
from datetime import date
from typing import Callable

from sqlalchemy.orm import Session

from src.config import settings
from src.db.models import AgentMode
from src.agent import controller, executor, judge, designer
from src.agent import hardcase as hc_store


# Callable type: emit(event_type: str, data: dict)
EmitFn = Callable[[str, dict], None]


def run_query(
    db: Session,
    query: str,
    context_date: date,
    mode: AgentMode,
    actual_outcome: str | None = None,
    emit: EmitFn | None = None,
) -> dict:
    """
    Execute one full agent pipeline cycle:
    Controller → Executor → Judge → RL update → (optional) Designer trigger

    Returns the full result dict including judge scores.
    """
    def _emit(event_type: str, data: dict):
        if emit:
            emit(event_type, data)

    # ── 1. Controller: select skills + retrieve memories ─────────────────────
    skills, memories = controller.select_skills_and_memories(db, query)

    # ── 2. Executor: generate response ───────────────────────────────────────
    def stream_cb(chunk: str):
        _emit("query_response_chunk", {"chunk": chunk, "is_final": False})

    result = executor.run(
        db=db,
        query=query,
        skills=skills,
        memories=memories,
        context_date=context_date,
        mode=mode,
        stream_callback=stream_cb if emit else None,
    )
    result["skills_used"] = [s.id for s in skills]
    result["memories_used"] = [m.id for m in memories]
    result["mode"] = mode.value

    _emit("query_response_complete", {
        "prediction_id": result.get("prediction_id"),
        "ticker": result.get("ticker"),
        "prediction": result.get("prediction"),
        "confidence": result.get("confidence"),
        "reasoning": result.get("reasoning"),
        "key_factors": result.get("key_factors", []),
        "risk_factors": result.get("risk_factors", []),
        "skills_used": [{"id": s.id, "name": s.name} for s in skills],
        "memories_used": [{"id": m.id, "content": m.content[:100]} for m in memories],
    })

    # ── 3. Judge: evaluate ────────────────────────────────────────────────────
    # For embedding the query for hardcase clustering
    from src.agent.skill_bank import encode_text
    q_emb = encode_text(query)

    judge_result = judge.evaluate(
        db=db,
        query=query,
        response_json=result,
        actual_outcome=actual_outcome,
        query_embedding=q_emb,
    )
    result["judge"] = judge_result

    _emit("judge_result", {
        "prediction_id": result.get("prediction_id"),
        "score": judge_result["score"],
        "failure_type": judge_result["failure_type"],
        "explanation": judge_result["explanation"],
        "saved_to_hardcase": judge_result["saved_to_hardcase"],
        "hardcase_id": judge_result.get("hardcase_id"),
    })

    # ── 4. RL update ──────────────────────────────────────────────────────────
    controller.update_rl(reward=judge_result["score"])
    controller.decay_skill_boosts(db, [s.id for s in skills])

    _emit("rl_update", {
        "reward": judge_result["score"],
    })

    # ── 5. Designer trigger (async, non-blocking) ─────────────────────────────
    unprocessed = hc_store.count_unprocessed(db)
    if unprocessed >= settings.hardcase_threshold:
        # Run designer in background thread to avoid blocking the response
        import threading
        def _run_designer():
            designer.run(db=db, emit=emit)
        t = threading.Thread(target=_run_designer, daemon=True)
        t.start()

    return result
