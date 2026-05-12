"""Executor: LLM generates stock analysis response and stores a memory."""
from __future__ import annotations

import json
from datetime import date

from openai import OpenAI
from sqlalchemy.orm import Session

from src.config import settings
from src.db.models import Skill, MemoryEntry, Prediction, AgentMode, Market, PredictionDirection
from src.prompts.executor_prompt import EXECUTOR_SYSTEM, EXECUTOR_USER_TEMPLATE
from src.agent import memory_bank

import uuid


def _client() -> OpenAI:
    return OpenAI(api_key=settings.openai_api_key)


def _format_memories(memories: list[MemoryEntry]) -> str:
    if not memories:
        return "(없음)"
    return "\n".join(
        f"[{i}] {m.content} (날짜: {m.context_date}, 종목: {m.ticker or '범용'})"
        for i, m in enumerate(memories)
    )


def _format_skills(skills: list[Skill]) -> str:
    if not skills:
        return "(없음)"
    return "\n".join(
        f"- {s.name}: {s.purpose}"
        for s in skills
    )


def _detect_market(ticker: str) -> Market:
    import re
    if re.match(r"^\d{6}", ticker.replace(".KS", "").replace(".KQ", "")):
        return Market.KR
    return Market.US


def run(db: Session, query: str, skills: list[Skill],
        memories: list[MemoryEntry], context_date: date,
        mode: AgentMode, stream_callback=None) -> dict:
    """
    Call GPT-4o with assembled context, parse JSON response, store memory.
    Returns dict with prediction fields + 'prediction_id'.
    stream_callback(chunk: str) is called for each streamed token if provided.
    """
    user_msg = EXECUTOR_USER_TEMPLATE.format(
        context_date=context_date.isoformat(),
        query=query,
        memories=_format_memories(memories),
        skills=_format_skills(skills),
    )

    client = _client()
    full_text = ""

    if stream_callback:
        stream = client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": EXECUTOR_SYSTEM},
                {"role": "user", "content": user_msg},
            ],
            stream=True,
            response_format={"type": "json_object"},
        )
        for chunk in stream:
            delta = chunk.choices[0].delta.content or ""
            full_text += delta
            stream_callback(delta)
    else:
        resp = client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": EXECUTOR_SYSTEM},
                {"role": "user", "content": user_msg},
            ],
            response_format={"type": "json_object"},
        )
        full_text = resp.choices[0].message.content or "{}"

    result = json.loads(full_text)

    # Store memory if present
    mem_text = result.get("memory_to_store", "").strip()
    if mem_text:
        memory_bank.add_memory(
            db=db,
            content=mem_text,
            context_date=context_date,
            ticker=result.get("ticker"),
        )

    # Persist prediction record
    ticker = result.get("ticker", query.split()[0].upper())
    pred = Prediction(
        id=str(uuid.uuid4()),
        ticker=ticker,
        market=_detect_market(ticker),
        query=query,
        prediction=PredictionDirection(result.get("prediction", "SIDEWAYS")),
        confidence=float(result.get("confidence", 0.5)),
        target_period=result.get("target_period", "1W"),
        reasoning=result.get("reasoning", ""),
        key_factors=result.get("key_factors", []),
        risk_factors=result.get("risk_factors", []),
        skills_used=[s.id for s in skills],
        memories_used=[m.id for m in memories],
        mode=mode,
        prediction_date=context_date,
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)

    result["prediction_id"] = pred.id
    return result
