"""Memory Bank: CRUD + Contriever dense retrieval via FAISS."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, date
from pathlib import Path
from typing import Any

import numpy as np
from sqlalchemy.orm import Session

from src.db.models import MemoryEntry
from src.config import settings


DATA_DIR = Path(__file__).resolve().parents[3] / "data"
_FAISS_PATH = DATA_DIR / "memory_index.faiss"
_IDS_PATH = DATA_DIR / "memory_ids.json"

_contriever_model = None
_contriever_tokenizer = None
_faiss_index = None
_faiss_ids: list[str] = []


def _get_contriever():
    global _contriever_model, _contriever_tokenizer
    if _contriever_model is None:
        from transformers import AutoTokenizer, AutoModel
        _contriever_tokenizer = AutoTokenizer.from_pretrained(
            settings.memory_embedding_model)
        _contriever_model = AutoModel.from_pretrained(
            settings.memory_embedding_model)
        _contriever_model.eval()
    return _contriever_tokenizer, _contriever_model


def _encode_contriever(text: str) -> np.ndarray:
    import torch
    tokenizer, model = _get_contriever()
    inputs = tokenizer(text, return_tensors="pt", truncation=True,
                       max_length=512, padding=True)
    with torch.no_grad():
        outputs = model(**inputs)
    # Mean pool over token embeddings
    token_embs = outputs.last_hidden_state
    mask = inputs["attention_mask"].unsqueeze(-1).float()
    vec = (token_embs * mask).sum(1) / mask.sum(1)
    return vec[0].numpy().astype(np.float32)


def _load_index():
    global _faiss_index, _faiss_ids
    import faiss
    if _FAISS_PATH.exists():
        _faiss_index = faiss.read_index(str(_FAISS_PATH))
        _faiss_ids = json.loads(_IDS_PATH.read_text())
    else:
        _faiss_index = faiss.IndexFlatIP(768)  # inner product (cosine after normalise)
        _faiss_ids = []


def _save_index():
    import faiss
    faiss.write_index(_faiss_index, str(_FAISS_PATH))
    _IDS_PATH.write_text(json.dumps(_faiss_ids))


def _get_index():
    global _faiss_index
    if _faiss_index is None:
        _load_index()
    return _faiss_index


# ── CRUD ─────────────────────────────────────────────────────────────────────

def add_memory(db: Session, content: str, context_date: date,
               ticker: str | None = None,
               source_prediction_id: str | None = None) -> MemoryEntry:
    vec = _encode_contriever(content)
    # Normalise for cosine similarity via inner product
    norm_vec = vec / (np.linalg.norm(vec) + 1e-9)

    mem = MemoryEntry(
        id=str(uuid.uuid4()),
        content=content,
        embedding=norm_vec.tolist(),
        ticker=ticker,
        context_date=context_date,
        source_prediction_id=source_prediction_id,
    )
    db.add(mem)
    db.commit()
    db.refresh(mem)

    # Update FAISS index
    idx = _get_index()
    idx.add(norm_vec.reshape(1, -1))  # type: ignore[union-attr]
    _faiss_ids.append(mem.id)
    _save_index()
    return mem


def list_memories(db: Session, ticker: str | None = None,
                  limit: int = 20, offset: int = 0) -> tuple[list[MemoryEntry], int]:
    q = db.query(MemoryEntry)
    if ticker:
        q = q.filter(MemoryEntry.ticker == ticker)
    total = q.count()
    return q.offset(offset).limit(limit).all(), total


# ── Retrieval ─────────────────────────────────────────────────────────────────

def retrieve_top_k(db: Session, query_text: str, k: int = 5) -> list[MemoryEntry]:
    idx = _get_index()
    if idx.ntotal == 0:  # type: ignore[union-attr]
        return []

    qvec = _encode_contriever(query_text)
    qvec = qvec / (np.linalg.norm(qvec) + 1e-9)
    k_actual = min(k, idx.ntotal)  # type: ignore[union-attr]
    _, indices = idx.search(qvec.reshape(1, -1), k_actual)  # type: ignore[union-attr]

    result: list[MemoryEntry] = []
    for i in indices[0]:
        if i < 0 or i >= len(_faiss_ids):
            continue
        mem_id = _faiss_ids[i]
        mem = db.query(MemoryEntry).filter(MemoryEntry.id == mem_id).first()
        if mem:
            mem.usage_count += 1
            mem.last_used_at = datetime.utcnow()
            result.append(mem)
    db.commit()
    return result
