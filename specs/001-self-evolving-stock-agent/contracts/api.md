# API Contracts: Self-Evolving Stock AI Agent

**Branch**: `001-self-evolving-stock-agent` | **Date**: 2026-05-11
**Base URL**: `http://localhost:8000/api/v1`

---

## 에이전트 제어

### POST `/agent/start-training`
학습 모드 시작. 지정 종목 + 기간으로 시뮬레이션 학습을 시작한다.

**기간 지정 방식**: `training_days` 또는 `start_date` 중 하나를 사용한다. 둘 다 제공하면 `start_date`가 우선한다. 둘 다 없으면 기본값 `training_days=30`이 적용된다.

**Request Body**:
```json
{
  "tickers": ["AAPL", "TSLA", "005930"],
  "training_days": 30,
  "start_date": null,
  "end_date": null,
  "params": {
    "top_k_skills": 3,
    "top_k_memories": 5,
    "hardcase_threshold": 10,
    "ppo_learning_rate": 0.0003,
    "designer_priority_decay_steps": 3
  }
}
```

| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| `tickers` | string[] | ✅ | 학습 대상 종목 코드 목록 |
| `training_days` | int | 선택 | 오늘 기준 몇 일 전부터 학습할지 (기본값: 30, 최대: 3650) |
| `start_date` | date | 선택 | 명시적 학습 시작일 (YYYY-MM-DD). 제공 시 `training_days` 무시 |
| `end_date` | date | 선택 | 명시적 학습 종료일 (기본: 오늘) |

**예시 1 — 100일 학습**:
```json
{ "tickers": ["AAPL"], "training_days": 100 }
```

**예시 2 — 특정 구간 지정**:
```json
{ "tickers": ["AAPL"], "start_date": "2025-01-01", "end_date": "2026-05-11" }
```

**Response** `202 Accepted`:
```json
{
  "session_id": "uuid",
  "status": "started",
  "message": "학습 모드 시작. WebSocket /ws/{session_id}에서 진행 상황 수신 가능"
}
```

---

### POST `/agent/query`
테스트 모드 질의. 현재 축적된 Memory + Skill로 주식 분석 응답을 반환한다.

**Request Body**:
```json
{
  "query": "AAPL 이번 주 전망은?",
  "session_id": "uuid"
}
```

**Response** `200 OK`:
```json
{
  "prediction_id": "uuid",
  "ticker": "AAPL",
  "prediction": "UP",
  "confidence": 0.72,
  "target_period": "1W",
  "reasoning": "기술적 분석 결과 RSI 45로 과매도 구간 탈출...",
  "key_factors": ["RSI 반등", "MACD 골든크로스"],
  "risk_factors": ["연준 금리 결정 예정"],
  "skills_used": [{"id": "uuid", "name": "technical_analysis"}],
  "memories_used": [{"id": "uuid", "content": "AAPL은 실적 발표 전 평균 3% 상승..."}],
  "judge_score": null,
  "mode": "test"
}
```

---

### GET `/agent/status`
현재 에이전트 상태 조회.

**Response** `200 OK`:
```json
{
  "mode": "training|test|idle",
  "session_id": "uuid|null",
  "training_progress": {
    "current_date": "2026-04-15",
    "total_predictions": 42,
    "accuracy": 0.61
  },
  "stats": {
    "skill_count": 8,
    "memory_count": 124,
    "hardcase_count": 7,
    "evolution_count": 2
  }
}
```

---

### POST `/agent/stop`
진행 중인 학습 또는 세션 중지.

**Response** `200 OK`:
```json
{ "status": "stopped", "session_id": "uuid" }
```

---

## Skill Bank

### GET `/skills`
전체 Skill 목록 조회.

**Query Params**: `?active_only=true`

**Response** `200 OK`:
```json
{
  "skills": [
    {
      "id": "uuid",
      "name": "technical_analysis",
      "purpose": "이동평균, RSI, MACD를 이용한 기술적 분석",
      "accuracy": 0.68,
      "usage_count": 45,
      "priority_boost": 0.3,
      "boost_remaining": 2,
      "created_by": "seed",
      "created_at": "2026-05-11T09:00:00Z"
    }
  ],
  "total": 8
}
```

---

### GET `/skills/{skill_id}`
특정 Skill 상세 조회 (when_to_use, how_to_apply, constraints 포함).

**Response** `200 OK`:
```json
{
  "id": "uuid",
  "name": "technical_analysis",
  "purpose": "...",
  "when_to_use": "...",
  "how_to_apply": "...",
  "constraints": "...",
  "update_type": "insert",
  "accuracy": 0.68,
  "usage_count": 45,
  "success_count": 31
}
```

---

## Memory Bank

### GET `/memories`
Memory Bank 내용 조회.

**Query Params**: `?ticker=AAPL&limit=20&offset=0`

**Response** `200 OK`:
```json
{
  "memories": [
    {
      "id": "uuid",
      "content": "AAPL 실적 발표 전 평균 3% 상승 패턴 (2023-2025 관찰)",
      "ticker": "AAPL",
      "context_date": "2026-04-20",
      "usage_count": 12
    }
  ],
  "total": 124
}
```

---

## Hardcase

### GET `/hardcases`
Hardcase 목록 조회.

**Query Params**: `?processed=false&limit=20`

**Response** `200 OK`:
```json
{
  "hardcases": [
    {
      "id": "uuid",
      "query": "TSLA 다음 주 전망",
      "judge_score": 0.0,
      "failure_type": "direction_error",
      "judge_explanation": "실제 방향이 반대였고 핵심 뉴스를 고려하지 않음",
      "is_processed": false,
      "created_at": "2026-05-10T14:30:00Z"
    }
  ],
  "total": 7
}
```

---

## Evolution Log

### GET `/evolution-logs`
진화 이력 조회.

**Response** `200 OK`:
```json
{
  "logs": [
    {
      "id": "uuid",
      "trigger_hardcase_count": 10,
      "total_clusters": 3,
      "skills_created": ["uuid1"],
      "hardcases_removed": 10,
      "accuracy_before": 0.55,
      "accuracy_after": 0.63,
      "duration_seconds": 1842,
      "created_at": "2026-05-09T22:00:00Z"
    }
  ]
}
```

---

## 파라미터 관리

### GET `/params`
현재 에이전트 파라미터 조회.

**Response** `200 OK`:
```json
{
  "top_k_skills": 3,
  "top_k_memories": 5,
  "hardcase_threshold": 10,
  "ppo_learning_rate": 0.0003,
  "designer_priority_decay_steps": 3,
  "judge_failure_threshold": 0.5,
  "training_days": 30
}
```

| 파라미터 | 기본값 | 설명 |
|----------|--------|------|
| `top_k_skills` | 3 | Controller가 선택할 Skill 수 |
| `top_k_memories` | 5 | Contriever가 검색할 Memory 수 |
| `hardcase_threshold` | 10 | Designer 트리거 Hardcase 누적 수 |
| `ppo_learning_rate` | 0.0003 | PPO 강화학습률 |
| `designer_priority_decay_steps` | 3 | 신규 Skill 우선순위 부스트 유지 쿼리 횟수 |
| `judge_failure_threshold` | 0.5 | Hardcase 저장 기준 Judge 점수 상한 |
| `training_days` | 30 | 기본 학습 기간 (일). start-training 시 `training_days` 미지정이면 이 값 사용 |

### PATCH `/params`
파라미터 업데이트 (idle 상태에서만 허용).

**Request Body**: 변경할 파라미터만 포함
```json
{ "top_k_skills": 5, "hardcase_threshold": 15, "training_days": 100 }
```

**Response** `200 OK`: 업데이트된 전체 파라미터 반환

---

## 구독 관리

### POST `/subscriptions`
텔레그램 정기 보고서 구독 등록.

**Request Body**:
```json
{
  "chat_id": "123456789",
  "tickers": ["AAPL", "005930"],
  "frequency": "daily",
  "send_time": "09:00",
  "timezone": "Asia/Seoul"
}
```

**Response** `201 Created`:
```json
{
  "id": "uuid",
  "status": "active",
  "next_send": "2026-05-12T00:00:00Z"
}
```

### DELETE `/subscriptions/{subscription_id}`
구독 취소.

**Response** `204 No Content`

---

## 공통 오류 응답

```json
{
  "error": "error_code",
  "message": "사람이 읽을 수 있는 오류 설명",
  "detail": {}
}
```

| Status Code | Error Code | 설명 |
|-------------|------------|------|
| 400 | `invalid_params` | 잘못된 요청 파라미터 |
| 409 | `training_in_progress` | 이미 학습 중 |
| 422 | `validation_error` | 요청 데이터 유효성 오류 |
| 500 | `agent_error` | 내부 에이전트 오류 |
