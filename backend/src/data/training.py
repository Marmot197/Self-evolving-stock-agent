"""Training mode: date-gated simulation loop."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Callable

from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy import create_engine

from src.config import settings
from src.db.models import AgentMode
from src.agent.pipeline import run_query
from src.data.stock_fetcher import fetch


EmitFn = Callable[[str, dict], None]

_SESSIONS: dict[str, dict] = {}  # session_id → state


def _trading_days_between(start: date, end: date) -> list[date]:
    """Return weekdays (Mon–Fri) between start and end inclusive."""
    days = []
    current = start
    while current <= end:
        if current.weekday() < 5:  # Mon=0..Fri=4
            days.append(current)
        current += timedelta(days=1)
    return days


def _get_actual_outcome(ticker: str, prediction_date: date,
                        horizon_days: int = 7) -> str | None:
    """Fetch actual direction N days after prediction_date (training mode only)."""
    end = prediction_date + timedelta(days=horizon_days + 5)
    df = fetch(ticker, end_date=end, lookback_days=horizon_days + 10)
    if df.empty:
        return None
    future = df[df.index.date > prediction_date]
    if len(future) < 2:
        return None
    start_price = float(future.iloc[0]["close"])
    end_price = float(future.iloc[min(horizon_days - 1, len(future) - 1)]["close"])
    change = (end_price - start_price) / start_price
    if change > 0.01:
        return "UP"
    elif change < -0.01:
        return "DOWN"
    return "SIDEWAYS"


def run_training(
    tickers: list[str],
    training_days: int = 30,
    start_date: date | None = None,
    end_date: date | None = None,
    session_id: str = "default",
    database_url: str | None = None,
    emit: EmitFn | None = None,
) -> None:
    """
    Main training loop. Runs in a background thread.
    Iterates through trading days, generates predictions, evaluates, updates agent.
    """
    db_url = database_url or settings.database_url
    engine = create_engine(db_url)
    SessionLocal = sessionmaker(bind=engine)

    today = date.today()
    _end = end_date or today
    _start = start_date or (_end - timedelta(days=training_days))

    trading_days = _trading_days_between(_start, _end - timedelta(days=7))
    total_days = len(trading_days) * len(tickers)
    processed = 0
    correct = 0

    def _emit(event_type: str, data: dict):
        if emit:
            emit(event_type, data)

    _emit("training_progress", {
        "current_date": str(_start),
        "ticker": "",
        "prediction": "",
        "confidence": 0,
        "actual": "",
        "judge_score": 0,
        "total_predictions": 0,
        "accuracy_rolling_10": 0,
        "hardcase_count": 0,
        "memory_count": 0,
        "percent_complete": 0,
    })

    recent_scores: list[float] = []

    for pred_date in trading_days:
        for ticker in tickers:
            if _SESSIONS.get(session_id, {}).get("stopped"):
                _emit("error", {"code": "stopped", "message": "학습 중단됨", "recoverable": False})
                return

            try:
                with SessionLocal() as db:
                    df = fetch(ticker, end_date=pred_date)
                    if df.empty:
                        continue

                    query = f"{ticker} {pred_date} 기준 다음 주(1주일) 주가 방향 예측"
                    actual = _get_actual_outcome(ticker, pred_date,
                                                 settings.prediction_horizon_days)

                    result = run_query(
                        db=db,
                        query=query,
                        context_date=pred_date,
                        mode=AgentMode.training,
                        actual_outcome=actual,
                        emit=emit,
                    )

                    judge_score = result.get("judge", {}).get("score", 0.0)
                    recent_scores.append(judge_score)
                    if len(recent_scores) > 10:
                        recent_scores.pop(0)
                    if judge_score >= 0.5:
                        correct += 1
                    processed += 1

                    from src.agent.hardcase import count_unprocessed
                    from src.agent.memory_bank import list_memories
                    hc_count = count_unprocessed(db)
                    mem_count = list_memories(db)[1]

                    _emit("training_progress", {
                        "current_date": str(pred_date),
                        "ticker": ticker,
                        "prediction": result.get("prediction", ""),
                        "confidence": result.get("confidence", 0),
                        "actual": actual or "?",
                        "judge_score": judge_score,
                        "total_predictions": processed,
                        "accuracy_rolling_10": (
                            sum(1 for s in recent_scores if s >= 0.5) / len(recent_scores)
                            if recent_scores else 0
                        ),
                        "hardcase_count": hc_count,
                        "memory_count": mem_count,
                        "percent_complete": round(processed / total_days * 100, 1),
                    })

            except Exception as e:
                _emit("error", {
                    "code": "prediction_error",
                    "message": f"{ticker} {pred_date}: {e}",
                    "recoverable": True,
                })

    # Training complete
    final_accuracy = correct / processed if processed > 0 else 0.0
    with SessionLocal() as db:
        from src.agent.skill_bank import list_skills
        from src.agent.memory_bank import list_memories
        skill_count = len(list_skills(db))
        _, mem_count = list_memories(db)

    _emit("mode_changed", {
        "from": "training",
        "to": "test",
        "message": "학습 완료. 테스트 모드로 전환되었습니다.",
        "final_stats": {
            "total_predictions": processed,
            "final_accuracy": round(final_accuracy, 3),
            "skill_count": skill_count,
            "memory_count": mem_count,
        },
    })
