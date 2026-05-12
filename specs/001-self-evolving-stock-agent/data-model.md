# Data Model: Self-Evolving Stock AI Agent

**Branch**: `001-self-evolving-stock-agent` | **Date**: 2026-05-11

---

## Entities

### 1. Skill

에이전트가 주식 분석에 사용하는 분석 기법. Controller가 선택하고 Executor가 적용한다.

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | 기본 키 |
| name | string | 스킬 식별자 (예: `technical_analysis`) |
| purpose | text | 이 스킬이 무엇을 하는지 |
| when_to_use | text | 언제 이 스킬을 적용해야 하는지 |
| how_to_apply | text | 적용 방법 단계별 지침 |
| constraints | text | 제약 조건 및 피해야 할 사항 |
| update_type | enum | `insert` / `update` / `delete` / `noop` |
| embedding | vector(384) | 임베딩 벡터 (Controller 유사도 계산용) |
| usage_count | int | 총 사용 횟수 |
| success_count | int | Judge 점수 ≥ 0.5인 사용 횟수 |
| accuracy | float | `success_count / usage_count` |
| priority_boost | float | Designer가 부여한 우선순위 부스트 값 |
| boost_remaining | int | 부스트 남은 쿼리 횟수 (0이면 비활성) |
| is_seed | bool | 초기 시드 스킬 여부 |
| created_by | enum | `seed` / `designer` |
| created_at | datetime | 생성 시각 |

**Relationships**: 1 Skill → N Prediction.skills_used

**Validation Rules**:
- `name`은 snake_case, unique
- `priority_boost` ≥ 0.0
- `accuracy` = 0.0 if usage_count = 0

**State Transitions**:
- `active`: 기본 상태, Controller가 선택 가능
- `deprecated`: 장기간 사용 안 되거나 정확도 < 0.1 → 자동 비활성 (향후 기능)

---

### 2. Memory Entry (기억 항목)

Executor가 분석 후 저장하는 시장 패턴이나 인사이트. Controller가 Contriever로 검색한다.

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | 기본 키 |
| content | text | 기억 내용 (예: "TSLA는 실적 발표 전주 평균 5% 상승 패턴") |
| embedding | vector(768) | Contriever 임베딩 벡터 |
| ticker | string | 관련 종목 코드 (NULL이면 범용) |
| context_date | date | 이 기억이 도출된 시점의 기준일 |
| source_prediction_id | UUID | 생성 근거 Prediction FK |
| usage_count | int | 총 검색/사용 횟수 |
| last_used_at | datetime | 마지막 사용 시각 |
| created_at | datetime | 생성 시각 |

**Relationships**: 1 Memory → 1 Prediction (source), N Prediction → M Memory (many-to-many via junction)

**Validation Rules**:
- `content`는 512자 이내 (Contriever 입력 제한 고려)
- `context_date`는 현재 날짜 이전이어야 함 (미래 데이터 금지)

---

### 3. Hardcase (실패 케이스)

Judge가 낮은 점수(< 0.5)를 부여한 실패 예측. Designer의 클러스터링 원본 데이터.

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | 기본 키 |
| query | text | 원본 사용자 질의 |
| query_embedding | vector(384) | 질의 임베딩 벡터 (Designer 클러스터링용) |
| response | text | Executor가 생성한 응답 |
| judge_score | float | Judge 점수 (0.0 ~ 1.0) |
| failure_type | enum | `direction_error` / `reasoning_gap` / `data_missing` / `unknown` |
| judge_explanation | text | Judge의 실패 이유 설명 |
| skills_used | JSON | 사용된 Skill ID 목록 |
| memories_used | JSON | 사용된 Memory ID 목록 |
| cluster_id | int | Designer 클러스터링 후 할당 (NULL이면 미처리) |
| is_processed | bool | Designer가 이미 처리한 케이스 여부 |
| created_at | datetime | 생성 시각 |

**Validation Rules**:
- `judge_score` < 0.5인 케이스만 저장
- Designer 처리 후 해당 cluster의 Hardcase 삭제

---

### 4. Prediction (예측 기록)

에이전트가 수행한 모든 주식 예측의 완전한 기록.

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | 기본 키 |
| ticker | string | 종목 코드 (예: `AAPL`, `005930`) |
| market | enum | `KR` / `US` |
| query | text | 입력 질의 |
| prediction | enum | `UP` / `DOWN` / `SIDEWAYS` |
| confidence | float | 신뢰도 (0.0 ~ 1.0) |
| target_period | string | 예측 기간 (예: `1W`) |
| reasoning | text | 분석 근거 |
| key_factors | JSON | 핵심 요인 목록 |
| risk_factors | JSON | 리스크 요인 목록 |
| skills_used | JSON | 선택된 Skill ID 목록 |
| memories_used | JSON | 검색된 Memory ID 목록 |
| actual_outcome | enum | `UP` / `DOWN` / `SIDEWAYS` / NULL (미확인) |
| judge_score | float | Judge 평가 점수 (NULL이면 미평가) |
| mode | enum | `training` / `test` |
| prediction_date | date | 예측 기준일 (학습 모드: 과거 날짜) |
| evaluation_date | date | 실제 결과 확인 예정일 |
| created_at | datetime | 생성 시각 |

**Validation Rules**:
- `mode=training`이면 `prediction_date`는 현재일 이전
- `confidence` 범위: 0.0 ~ 1.0

---

### 5. Evolution Log (진화 이력)

Designer가 수행한 각 Skill 생성 사이클의 전체 기록.

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | 기본 키 |
| trigger_hardcase_count | int | 진화를 트리거한 Hardcase 수 |
| total_clusters | int | KMeans 클러스터 수 |
| selected_clusters | JSON | 선택된 클러스터 ID 및 우선순위 점수 |
| web_search_queries | JSON | 인터넷 검색에 사용된 쿼리 목록 |
| skills_created | JSON | 생성된 Skill ID 목록 |
| hardcases_removed | int | 처리 후 삭제된 Hardcase 수 |
| accuracy_before | float | 진화 전 최근 N회 예측 정확도 |
| accuracy_after | float | 진화 후 최근 N회 예측 정확도 (사후 업데이트) |
| duration_seconds | int | 진화 사이클 소요 시간 (초) |
| created_at | datetime | 진화 시작 시각 |

---

### 6. Subscription (구독)

사용자가 설정한 텔레그램 정기 보고서 구독 정보.

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | 기본 키 |
| chat_id | string | Telegram chat ID |
| tickers | JSON | 구독 종목 코드 목록 |
| frequency | enum | `daily` / `weekly` |
| send_time | time | 전송 시각 (HH:MM, 로컬 KST 또는 ET) |
| timezone | string | `Asia/Seoul` / `America/New_York` |
| active | bool | 활성 여부 |
| last_sent_at | datetime | 마지막 전송 시각 |
| created_at | datetime | 생성 시각 |

---

## Entity Relationship Diagram

```
Skill ──────────────────────── Prediction (N:M via skills_used JSON)
Memory ─────────────────────── Prediction (N:M via memories_used JSON)
Prediction ─────────────────── Memory (1:N source_prediction_id)
Prediction ─────────────────── Hardcase (1:1 source, if score < 0.5)
Hardcase ───────────────────── Evolution Log (N:1 via cluster_id)
Evolution Log ──────────────── Skill (1:N skills_created)
```

---

## FAISS Index Structure

Memory 임베딩 전용 벡터 인덱스 (별도 파일 관리):

```
data/
├── memory_index.faiss   # FAISS flat index (768-dim Contriever embeddings)
├── memory_ids.json      # FAISS 인덱스 순서 ↔ Memory UUID 매핑
└── skill_embeddings.pt  # PyTorch tensor (384-dim, Controller용)
```

- Memory 추가/삭제 시 FAISS 인덱스 재빌드 (소규모 데모에서 허용 가능)
- Skill 임베딩은 Controller PPO policy 입력으로 사용되므로 별도 관리
