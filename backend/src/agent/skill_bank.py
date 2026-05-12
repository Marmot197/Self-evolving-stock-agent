"""Skill Bank: CRUD, embedding, priority boost management."""
from __future__ import annotations

import uuid
from typing import Any

import numpy as np
from sqlalchemy.orm import Session

from src.db.models import Skill, CreatedBy, UpdateType
from src.config import settings


_encoder = None


def _get_encoder():
    global _encoder
    if _encoder is None:
        from sentence_transformers import SentenceTransformer
        _encoder = SentenceTransformer(settings.skill_embedding_model)
    return _encoder


def encode_text(text: str) -> list[float]:
    enc = _get_encoder()
    vec = enc.encode(text, show_progress_bar=False)
    return vec.tolist()


# ── CRUD ─────────────────────────────────────────────────────────────────────

def create_skill(db: Session, name: str, purpose: str, when_to_use: str,
                 how_to_apply: str, constraints: str,
                 update_type: UpdateType = UpdateType.insert,
                 is_seed: bool = False,
                 created_by: CreatedBy = CreatedBy.seed,
                 priority_boost: float = 0.0,
                 boost_remaining: int = 0) -> Skill:
    skill_text = f"{purpose} {when_to_use} {how_to_apply}"
    embedding = encode_text(skill_text)
    skill = Skill(
        id=str(uuid.uuid4()),
        name=name,
        purpose=purpose,
        when_to_use=when_to_use,
        how_to_apply=how_to_apply,
        constraints=constraints,
        update_type=update_type,
        embedding=embedding,
        is_seed=is_seed,
        created_by=created_by,
        priority_boost=priority_boost,
        boost_remaining=boost_remaining,
    )
    db.add(skill)
    db.commit()
    db.refresh(skill)
    return skill


def get_skill(db: Session, skill_id: str) -> Skill | None:
    return db.query(Skill).filter(Skill.id == skill_id).first()


def list_skills(db: Session, active_only: bool = False) -> list[Skill]:
    q = db.query(Skill)
    return q.all()


def record_usage(db: Session, skill_id: str, success: bool) -> None:
    skill = get_skill(db, skill_id)
    if skill:
        skill.usage_count += 1
        if success:
            skill.success_count += 1
        db.commit()


def decay_boost(db: Session, skill_id: str) -> None:
    """Decrement priority boost remaining counter after each query."""
    skill = get_skill(db, skill_id)
    if skill and skill.boost_remaining > 0:
        skill.boost_remaining -= 1
        if skill.boost_remaining == 0:
            skill.priority_boost = 0.0
        db.commit()


# ── Retrieval ─────────────────────────────────────────────────────────────────

def select_top_k(db: Session, query_text: str, k: int = 3) -> list[Skill]:
    """Select top-k skills by cosine similarity + priority boost."""
    skills = list_skills(db)
    if not skills:
        return []

    query_vec = np.array(encode_text(query_text), dtype=np.float32)
    scores: list[tuple[float, Skill]] = []
    for s in skills:
        if s.embedding is None:
            continue
        sv = np.array(s.embedding, dtype=np.float32)
        cos_sim = float(np.dot(query_vec, sv) / (
            np.linalg.norm(query_vec) * np.linalg.norm(sv) + 1e-9))
        boosted = cos_sim + s.priority_boost
        scores.append((boosted, s))

    scores.sort(key=lambda x: x[0], reverse=True)
    return [s for _, s in scores[:k]]
