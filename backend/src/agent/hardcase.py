"""Hardcase storage: failed predictions from Judge."""
from __future__ import annotations

import uuid
from sqlalchemy.orm import Session

from src.db.models import Hardcase, FailureType
from src.config import settings


def save_hardcase(db: Session, query: str, response: str,
                  judge_score: float, failure_type: str,
                  judge_explanation: str,
                  skills_used: list[str],
                  memories_used: list[str],
                  query_embedding: list[float] | None = None) -> Hardcase | None:
    """Save only if score < judge_failure_threshold."""
    if judge_score >= settings.judge_failure_threshold:
        return None

    hc = Hardcase(
        id=str(uuid.uuid4()),
        query=query,
        query_embedding=query_embedding,
        response=response,
        judge_score=judge_score,
        failure_type=FailureType(failure_type) if failure_type else FailureType.unknown,
        judge_explanation=judge_explanation,
        skills_used=skills_used,
        memories_used=memories_used,
    )
    db.add(hc)
    db.commit()
    db.refresh(hc)
    return hc


def count_unprocessed(db: Session) -> int:
    return db.query(Hardcase).filter(Hardcase.is_processed == False).count()


def get_unprocessed(db: Session) -> list[Hardcase]:
    return db.query(Hardcase).filter(Hardcase.is_processed == False).all()


def mark_processed(db: Session, hardcase_ids: list[str]) -> int:
    updated = (db.query(Hardcase)
               .filter(Hardcase.id.in_(hardcase_ids))
               .update({"is_processed": True}, synchronize_session=False))
    db.commit()
    return updated


def list_hardcases(db: Session, processed: bool | None = None,
                   limit: int = 20, offset: int = 0) -> tuple[list[Hardcase], int]:
    q = db.query(Hardcase)
    if processed is not None:
        q = q.filter(Hardcase.is_processed == processed)
    total = q.count()
    return q.order_by(Hardcase.created_at.desc()).offset(offset).limit(limit).all(), total
