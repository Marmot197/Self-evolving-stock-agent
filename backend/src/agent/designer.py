"""Designer: KMeans clustering + web search + new Skill generation."""
from __future__ import annotations

import json
import time
import uuid
from datetime import datetime
from typing import Callable

import numpy as np
from openai import OpenAI
from sqlalchemy.orm import Session

from src.config import settings
from src.db.models import EvolutionLog, Hardcase
from src.prompts.designer_prompts import (
    DESIGNER_ANALYSIS_SYSTEM, DESIGNER_ANALYSIS_TEMPLATE,
    DESIGNER_REFINEMENT_SYSTEM, DESIGNER_REFINEMENT_TEMPLATE,
)
from src.agent import skill_bank as sb
from src.agent import hardcase as hc_store
from src.db.models import CreatedBy, UpdateType


def _client() -> OpenAI:
    return OpenAI(api_key=settings.openai_api_key)


def _web_search(query: str, max_results: int = 5) -> list[dict]:
    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        return results
    except Exception as e:
        print(f"[designer] Web search failed: {e}")
        return []


def _cluster_hardcases(hardcases: list[Hardcase]) -> tuple[np.ndarray, np.ndarray]:
    """Returns (embeddings, labels) after KMeans clustering."""
    from sklearn.cluster import KMeans

    embeddings = []
    for hc in hardcases:
        if hc.query_embedding:
            embeddings.append(hc.query_embedding)
        else:
            # Fallback: use skill_bank encoder
            vec = sb.encode_text(hc.query)
            embeddings.append(vec)

    X = np.array(embeddings, dtype=np.float32)
    n_clusters = max(1, min(3, len(hardcases) // 3))
    km = KMeans(n_clusters=n_clusters, random_state=42, n_init="auto")
    labels = km.fit_predict(X)
    return X, labels


def _score_clusters(hardcases: list[Hardcase],
                    labels: np.ndarray) -> list[tuple[int, float]]:
    """Score each cluster by avg_failure × frequency, return sorted list."""
    from collections import defaultdict
    cluster_scores: dict[int, list[float]] = defaultdict(list)
    for hc, label in zip(hardcases, labels):
        cluster_scores[int(label)].append(hc.judge_score)

    scored = []
    for cluster_id, scores in cluster_scores.items():
        avg_score = sum(scores) / len(scores)
        failure_rate = sum(1 for s in scores if s < 0.5) / len(scores)
        priority = (1.0 - avg_score) * failure_rate
        scored.append((cluster_id, priority))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def run(db: Session, emit: Callable[[str, dict], None] | None = None) -> EvolutionLog | None:
    """
    Full Designer evolution cycle:
    1. Cluster Hardcases
    2. Select highest-priority cluster
    3. Web search for new techniques
    4. Generate new Skill via LLM
    5. Store Skill + mark Hardcases processed
    6. Record EvolutionLog
    """
    hardcases = hc_store.get_unprocessed(db)
    if not hardcases:
        return None

    start_time = time.time()
    hardcase_count = len(hardcases)

    def _emit(event_type: str, data: dict):
        if emit:
            emit(event_type, data)

    _emit("designer_started", {
        "trigger_count": hardcase_count,
        "message": f"🔄 Designer 진화 사이클 시작 (Hardcase {hardcase_count}개 누적)",
    })

    # ── Step 1: Cluster ───────────────────────────────────────────────────────
    _, labels = _cluster_hardcases(hardcases)
    cluster_scores = _score_clusters(hardcases, labels)
    n_clusters = len(cluster_scores)

    best_cluster_id = cluster_scores[0][0]
    cluster_summary = f"클러스터 {best_cluster_id}: 우선순위 점수 {cluster_scores[0][1]:.2f}"
    cluster_hardcases = [hc for hc, lbl in zip(hardcases, labels)
                         if int(lbl) == best_cluster_id]

    _emit("designer_clustering", {
        "stage": "clustering_complete",
        "total_clusters": n_clusters,
        "selected_cluster_id": best_cluster_id,
        "cluster_summary": cluster_summary,
        "sample_queries": [hc.query[:80] for hc in cluster_hardcases[:3]],
    })

    # ── Step 2: Describe failure pattern for LLM ─────────────────────────────
    skill_desc = "\n".join(
        f"- {s.name}: {s.purpose}" for s in sb.list_skills(db)
    )
    failure_cases_text = "\n".join(
        f"{i+1}. Q: {hc.query[:100]}\n   Score: {hc.judge_score}\n"
        f"   Type: {hc.failure_type}\n   Judge: {hc.judge_explanation}"
        for i, hc in enumerate(cluster_hardcases)
    )

    # ── Step 3: Analysis ──────────────────────────────────────────────────────
    client = _client()
    analysis_resp = client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": DESIGNER_ANALYSIS_SYSTEM},
            {"role": "user", "content": DESIGNER_ANALYSIS_TEMPLATE.format(
                skill_bank_description=skill_desc,
                failure_cases=failure_cases_text,
                num_cases=len(cluster_hardcases),
            )},
        ],
        response_format={"type": "json_object"},
    )
    analysis = json.loads(analysis_resp.choices[0].message.content or "{}")
    summary = analysis.get("summary", "")

    # ── Step 4: Web search ────────────────────────────────────────────────────
    search_query = f"stock prediction improvement technique {summary[:80]} 2024 2025"
    search_results = _web_search(search_query)

    _emit("designer_web_search", {
        "search_query": search_query,
        "results_count": len(search_results),
        "top_result_title": search_results[0].get("title", "") if search_results else "",
    })

    web_findings = "\n".join(
        f"- {r.get('title', '')}: {r.get('body', '')[:200]}"
        for r in search_results[:3]
    )

    # ── Step 5: Generate new Skill ────────────────────────────────────────────
    refinement_resp = client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": DESIGNER_REFINEMENT_SYSTEM},
            {"role": "user", "content": DESIGNER_REFINEMENT_TEMPLATE.format(
                analysis_feedback=json.dumps(analysis, ensure_ascii=False),
                current_skills=skill_desc,
                web_findings=web_findings,
            )},
        ],
        response_format={"type": "json_object"},
    )
    refinement = json.loads(refinement_resp.choices[0].message.content or "{}")

    created_skill_ids: list[str] = []
    search_queries_used = [search_query]

    if refinement.get("action") == "apply changes":
        for change in refinement.get("changes", []):
            if change.get("action") == "add new":
                op = change.get("new_operation", {})
                template = op.get("instruction_template", "")
                try:
                    skill = sb.create_skill(
                        db=db,
                        name=op.get("name", f"auto_skill_{uuid.uuid4().hex[:6]}"),
                        purpose=op.get("description", "자동 생성 스킬"),
                        when_to_use=_extract_section(template, "When to use"),
                        how_to_apply=_extract_section(template, "How to apply"),
                        constraints=_extract_section(template, "Constraints"),
                        update_type=UpdateType.insert,
                        is_seed=False,
                        created_by=CreatedBy.designer,
                        priority_boost=0.5,
                        boost_remaining=settings.designer_priority_decay_steps,
                    )
                    created_skill_ids.append(skill.id)
                    _emit("designer_skill_created", {
                        "skill_id": skill.id,
                        "skill_name": skill.name,
                        "purpose": skill.purpose,
                        "when_to_use": skill.when_to_use,
                        "how_to_apply": skill.how_to_apply,
                        "constraints": skill.constraints,
                        "priority_boost": skill.priority_boost,
                        "boost_remaining": skill.boost_remaining,
                        "source_cluster_id": best_cluster_id,
                    })
                except Exception as e:
                    print(f"[designer] Skill creation failed: {e}")

    # ── Step 6: Mark Hardcases processed ─────────────────────────────────────
    processed_ids = [hc.id for hc in cluster_hardcases]
    hc_store.mark_processed(db, processed_ids)

    # ── Step 7: Save EvolutionLog ─────────────────────────────────────────────
    duration = int(time.time() - start_time)
    log = EvolutionLog(
        id=str(uuid.uuid4()),
        trigger_hardcase_count=hardcase_count,
        total_clusters=n_clusters,
        selected_clusters=[{"id": c, "score": s} for c, s in cluster_scores[:3]],
        web_search_queries=search_queries_used,
        skills_created=created_skill_ids,
        hardcases_removed=len(processed_ids),
        duration_seconds=duration,
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    _emit("designer_completed", {
        "evolution_log_id": log.id,
        "skills_created": len(created_skill_ids),
        "hardcases_removed": len(processed_ids),
        "duration_seconds": duration,
        "message": f"✅ 진화 완료. {len(created_skill_ids)}개 신규 Skill 추가됨",
    })

    return log


def _extract_section(template: str, section: str) -> str:
    """Extract a section from the skill instruction template text."""
    lines = template.split("\n")
    capturing = False
    result = []
    for line in lines:
        if line.strip().startswith(section):
            capturing = True
            continue
        if capturing:
            if any(line.strip().startswith(s) for s in [
                "Skill:", "Purpose:", "When to use:", "How to apply:",
                "Constraints:", "Action type:"
            ]):
                break
            if line.strip().startswith("-"):
                result.append(line.strip())
    return "\n".join(result) if result else template[:200]
