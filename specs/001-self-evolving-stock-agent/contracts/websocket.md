# WebSocket Contracts: Self-Evolving Stock AI Agent

**Branch**: `001-self-evolving-stock-agent` | **Date**: 2026-05-11
**Endpoint**: `ws://localhost:8000/ws/{session_id}`

---

## 연결 흐름

```
Client                          Server
  │                               │
  ├──── WS Connect ──────────────►│
  │◄─── {"type":"connected"} ─────┤
  │                               │
  │  (학습 또는 질의 진행 중)        │
  │◄─── 이벤트 스트림 ──────────────┤
  │                               │
  ├──── WS Close ────────────────►│
```

---

## 이벤트 타입

모든 이벤트는 다음 기본 구조를 따른다:
```json
{
  "type": "event_type",
  "session_id": "uuid",
  "timestamp": "2026-05-11T10:00:00Z",
  "data": { ... }
}
```

---

### `connected`
WebSocket 연결 성공 시 서버가 즉시 전송.

```json
{
  "type": "connected",
  "session_id": "uuid",
  "timestamp": "...",
  "data": {
    "mode": "training",
    "message": "연결 완료. 학습 진행 중..."
  }
}
```

---

### `training_progress`
학습 모드에서 각 예측/평가 완료 시 전송.

```json
{
  "type": "training_progress",
  "data": {
    "current_date": "2026-04-15",
    "ticker": "AAPL",
    "prediction": "UP",
    "confidence": 0.72,
    "actual": "UP",
    "judge_score": 1.0,
    "total_predictions": 42,
    "accuracy_rolling_10": 0.70,
    "hardcase_count": 3,
    "memory_count": 35,
    "percent_complete": 48.5
  }
}
```

---

### `query_response_chunk`
질의 응답을 스트리밍 청크로 전송 (Executor LLM 스트리밍 출력).

```json
{
  "type": "query_response_chunk",
  "data": {
    "prediction_id": "uuid",
    "chunk": "AAPL은 현재 RSI 45 수준으로",
    "is_final": false
  }
}
```

---

### `query_response_complete`
질의 응답 완료 및 전체 결과 전송.

```json
{
  "type": "query_response_complete",
  "data": {
    "prediction_id": "uuid",
    "ticker": "AAPL",
    "prediction": "UP",
    "confidence": 0.72,
    "reasoning": "RSI 반등 + MACD 골든크로스 + ...",
    "key_factors": ["RSI 반등", "MACD 골든크로스"],
    "risk_factors": ["연준 금리 결정"],
    "skills_used": [{"id": "uuid", "name": "technical_analysis"}],
    "memories_used": [{"id": "uuid", "content": "AAPL 실적 발표 전 평균 3% 상승..."}]
  }
}
```

---

### `judge_result`
Judge 평가 완료 후 전송.

```json
{
  "type": "judge_result",
  "data": {
    "prediction_id": "uuid",
    "score": 0.5,
    "failure_type": "reasoning_gap",
    "explanation": "방향은 맞았으나 핵심 뉴스 영향을 충분히 고려하지 않음",
    "saved_to_hardcase": true,
    "hardcase_id": "uuid"
  }
}
```

---

### `rl_update`
PPO 강화학습 업데이트 완료 시 전송.

```json
{
  "type": "rl_update",
  "data": {
    "episode": 42,
    "reward": 0.5,
    "policy_loss": 0.023,
    "value_loss": 0.041,
    "entropy": 0.87
  }
}
```

---

### `designer_started`
Designer 사이클 시작 알림.

```json
{
  "type": "designer_started",
  "data": {
    "trigger_count": 10,
    "message": "🔄 Designer 진화 사이클 시작 (Hardcase 10개 누적)"
  }
}
```

---

### `designer_clustering`
KMeans 클러스터링 진행 상황 전송.

```json
{
  "type": "designer_clustering",
  "data": {
    "stage": "clustering_complete",
    "total_clusters": 3,
    "selected_cluster_id": 2,
    "cluster_summary": "RSI/MACD 기반 기술적 분석 실패 패턴 (실패 빈도: 6/10, 평균 점수: 0.15)",
    "sample_queries": ["AAPL 이번 주 전망은?", "TSLA 단기 예측"]
  }
}
```

---

### `designer_web_search`
인터넷 검색 과정 실시간 전달.

```json
{
  "type": "designer_web_search",
  "data": {
    "search_query": "stock prediction failure RSI divergence correction techniques 2024",
    "results_count": 5,
    "top_result_title": "Hidden Divergence in RSI: A Contrarian Signal",
    "top_result_url": "..."
  }
}
```

---

### `designer_skill_created`
새 Skill 생성 완료 및 상세 정보 전송.

```json
{
  "type": "designer_skill_created",
  "data": {
    "skill_id": "uuid",
    "skill_name": "rsi_divergence_detection",
    "purpose": "RSI 다이버전스 패턴을 감지하여 반전 신호를 식별",
    "when_to_use": "가격과 RSI가 반대 방향으로 움직일 때",
    "how_to_apply": "가격 고점/저점과 RSI 고점/저점 비교...",
    "constraints": "추세가 강한 시장에서는 신호 약화",
    "priority_boost": 0.5,
    "boost_remaining": 3,
    "source_cluster_id": 2
  }
}
```

---

### `designer_completed`
Designer 사이클 완료 요약.

```json
{
  "type": "designer_completed",
  "data": {
    "evolution_log_id": "uuid",
    "skills_created": 1,
    "hardcases_removed": 10,
    "duration_seconds": 1842,
    "message": "✅ 진화 완료. 1개 신규 Skill 추가됨"
  }
}
```

---

### `mode_changed`
학습 모드 → 테스트 모드 전환 시 전송.

```json
{
  "type": "mode_changed",
  "data": {
    "from": "training",
    "to": "test",
    "message": "학습 완료. 테스트 모드로 전환되었습니다. 자유롭게 질의하세요.",
    "final_stats": {
      "total_predictions": 180,
      "final_accuracy": 0.67,
      "skill_count": 9,
      "memory_count": 312,
      "evolution_count": 3
    }
  }
}
```

---

### `error`
오류 발생 시 전송 (WebSocket 연결 유지).

```json
{
  "type": "error",
  "data": {
    "code": "data_fetch_failed",
    "message": "005930 종목 데이터 수집 실패. 다음 날짜로 건너뜁니다.",
    "recoverable": true
  }
}
```

---

## 프론트엔드 수신 메시지

대시보드 → 서버 방향 메시지 (클라이언트 → 서버):

### `ping`
연결 유지용 heartbeat.
```json
{ "type": "ping" }
```

서버 응답:
```json
{ "type": "pong", "timestamp": "..." }
```
