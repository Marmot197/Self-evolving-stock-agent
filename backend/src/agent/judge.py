"""Judge: LLM-as-a-Judge evaluates predictions and stores hardcases."""
from __future__ import annotations

import json

from openai import OpenAI
from sqlalchemy.orm import Session

from src.config import settings
from src.prompts.judge_prompt import JUDGE_SYSTEM, JUDGE_USER_TEMPLATE
from src.agent import hardcase as hc_store
from src.agent import skill_bank as sb


def _client() -> OpenAI:
    return OpenAI(api_key=settings.openai_api_key)


def evaluate(db: Session, query: str, response_json: dict,
             actual_outcome: str | None = None,
             query_embedding: list[float] | None = None) -> dict:
    """
    Evaluate executor response. Returns judge result dict.
    Also handles:
    - Hardcase storage if score < threshold
    - RL reward propagation (returns score for Controller)
    - Skill usage recording
    """
    ground_truth = actual_outcome or "(테스트 모드: 실제 결과 미확인, 방법론 기반 평가)"
    model_answer = json.dumps(response_json, ensure_ascii=False, indent=2)

    client = _client()
    resp = client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": JUDGE_SYSTEM},
            {"role": "user", "content": JUDGE_USER_TEMPLATE.format(
                question=query,
                ground_truth=ground_truth,
                model_answer=model_answer,
            )},
        ],
        response_format={"type": "json_object"},
    )
    judge_result = json.loads(resp.choices[0].message.content or "{}")

    score = float(judge_result.get("score", 0.0))
    failure_type = judge_result.get("failure_type") or "unknown"
    explanation = judge_result.get("explanation", "")

    # Record skill usage outcomes
    for skill_id in response_json.get("skills_used", []):
        sb.record_usage(db, skill_id, success=(score >= 0.5))

    # Save hardcase if below threshold
    saved = hc_store.save_hardcase(
        db=db,
        query=query,
        response=model_answer,
        judge_score=score,
        failure_type=failure_type if score < settings.judge_failure_threshold else "null",
        judge_explanation=explanation,
        skills_used=response_json.get("skills_used", []),
        memories_used=response_json.get("memories_used", []),
        query_embedding=query_embedding,
    )

    return {
        "score": score,
        "failure_type": failure_type,
        "explanation": explanation,
        "saved_to_hardcase": saved is not None,
        "hardcase_id": saved.id if saved else None,
    }
