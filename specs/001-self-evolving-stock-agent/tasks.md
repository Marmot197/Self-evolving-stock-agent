---
description: "Task list for Self-Evolving Stock AI Agent"
---

# Tasks: Self-Evolving Stock AI Agent

**Input**: Design documents from `specs/001-self-evolving-stock-agent/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/ ✅

**Organization**: 유저 스토리별 독립 실행 가능 단위로 구성. 각 Phase는 이전 Phase 없이도 독립 테스트 가능.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 다른 파일, 의존성 없음 → 병렬 실행 가능
- **[US1~4]**: 어느 User Story에 속하는 태스크인지
- 모든 태스크에 정확한 파일 경로 포함

---

## Phase 1: Setup (프로젝트 초기화)

**Purpose**: 개발 환경 및 기본 디렉토리 구조 생성

- [x] T001 백엔드 디렉토리 구조 생성: `backend/src/agent/`, `backend/src/api/`, `backend/src/data/`, `backend/src/prompts/`, `backend/src/db/migrations/`, `backend/tests/unit/`, `backend/tests/integration/`
- [x] T002 백엔드 Python 환경 초기화: `backend/requirements.txt` 생성 (openai, fastapi, uvicorn, sqlalchemy, alembic, sentence-transformers, faiss-cpu, stable-baselines3, scikit-learn, yfinance, FinanceDataReader, pandas-ta, python-telegram-bot, apscheduler, duckduckgo-search, pytest, ruff, mypy)
- [x] T003 [P] 프론트엔드 Vite+React+TypeScript 초기화: `frontend/` 디렉토리에 `npm create vite@latest . -- --template react-ts` 실행 후 `frontend/src/components/ParameterPanel/`, `frontend/src/components/ChatPanel/`, `frontend/src/components/StoragePanel/`, `frontend/src/services/` 생성
- [x] T004 [P] 프론트엔드 의존성 추가: `frontend/package.json`에 tailwindcss, @radix-ui/react-*, lucide-react, clsx 추가 및 `frontend/tailwind.config.ts` 설정
- [x] T005 [P] 백엔드 ruff + mypy 설정: `backend/pyproject.toml`에 ruff, mypy 설정 추가
- [x] T006 [P] 환경 변수 템플릿 생성: `backend/.env.example` (OPENAI_API_KEY, DATABASE_URL, TELEGRAM_BOT_TOKEN, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY)

---

## Phase 2: Foundational (모든 User Story에 공통 필요한 기반)

**Purpose**: DB, Config, 주식 데이터 수집, FastAPI 앱 골격 — US1 시작 전 반드시 완료

**⚠️ CRITICAL**: 이 Phase가 완료되기 전까지 어떤 User Story 작업도 시작 불가

- [x] T007 SQLAlchemy ORM 모델 정의: `backend/src/db/models.py`에 Skill, MemoryEntry, Hardcase, Prediction, EvolutionLog, Subscription 6개 테이블 클래스 구현 (data-model.md 스키마 기준)
- [x] T008 Alembic 초기화 및 최초 마이그레이션: `backend/src/db/migrations/`에 `alembic init` 후 `backend/alembic.ini` 설정, 초기 스키마 마이그레이션 파일 생성
- [x] T009 DB 초기화 스크립트 구현: `backend/src/db/init_db.py`에 테이블 생성 및 FAISS 인덱스 파일 초기화 (`backend/data/memory_index.faiss`, `backend/data/memory_ids.json`) 로직 구현
- [x] T010 [P] 에이전트 설정 관리 구현: `backend/src/config.py`에 pydantic BaseSettings로 환경 변수 및 에이전트 파라미터(top_k_skills=3, top_k_memories=5, hardcase_threshold=10, ppo_learning_rate=0.0003, designer_priority_decay_steps=3, judge_failure_threshold=0.5, training_days=30) 정의
- [x] T011 주식 데이터 수집 구현: `backend/src/data/stock_fetcher.py`에 `fetch(ticker, end_date)` 함수 구현 (yfinance US 종목, FinanceDataReader KR 종목 자동 분기, `end_date` 이후 데이터 차단 강제, OHLCV + pandas_ta 기술적 지표 반환)
- [x] T012 [P] 도메인 프롬프트 구현: `backend/src/prompts/executor_prompt.py` (주식 분석 Executor), `backend/src/prompts/judge_prompt.py` (예측 평가 Judge), `backend/src/prompts/designer_prompts.py` (Designer 분석/생성) — plan.md Adapted Prompts 섹션 기준
- [x] T013 FastAPI 앱 엔트리포인트 구현: `backend/src/main.py`에 FastAPI 앱 생성, CORS 설정 (localhost:5173 허용), `/api/v1` 라우터 마운트, `/ws/{session_id}` WebSocket 엔드포인트 등록
- [x] T014 FAISS + Contriever 유틸리티 구현: `backend/src/agent/memory_bank.py`에 facebook/contriever 모델 로드, FAISS flat index 빌드/검색/업데이트 로직 구현 (768-dim, top-k 검색)
- [x] T015 Skill Bank 구현: `backend/src/agent/skill_bank.py`에 Skill CRUD, 임베딩 생성(all-MiniLM-L6-v2), 유사도 기반 top-k 검색, priority_boost 관리(boost_remaining 감소 로직) 구현
- [x] T016 Hardcase 저장소 구현: `backend/src/agent/hardcase.py`에 Hardcase CRUD, `judge_score < judge_failure_threshold`인 경우만 저장, 클러스터 처리 후 삭제 기능 구현
- [x] T017 초기 Skill 시드 스크립트 구현: `backend/src/agent/seed_skills.py`에 PRE-SKILLS.md 기반 주식 도메인 5개 초기 Skill (technical_analysis, sentiment_analysis, fundamental_analysis, macro_context, historical_pattern) DB 삽입 로직 구현

**Checkpoint**: DB 마이그레이션 완료, config 로드 확인, `python -c "from src.data.stock_fetcher import fetch; print(fetch('AAPL', '2026-04-30').tail())"` 성공

---

## Phase 3: User Story 1 - 초기 부트스트래핑 및 기초 진화 (Priority: P1) 🎯 MVP

**Goal**: Agent 최초 실행 시 과거 N일 데이터로 Memory·Skill을 자동 누적하고, 대시보드에서 학습 진행 상황을 실시간 확인

**Independent Test**: `POST /api/v1/agent/start-training` 호출 후 WebSocket에서 `training_progress` 이벤트 수신, 학습 완료 후 skills·memories 테이블에 데이터 존재 확인

### Implementation for User Story 1

- [x] T018 [P] [US1] Executor 구현: `backend/src/agent/executor.py`에 OpenAI API 호출(GPT-4o), Skill·Memory context 조합, 응답 JSON 파싱, `memory_to_store` 필드 추출 후 MemoryEntry 저장 로직 구현
- [x] T019 [P] [US1] Judge 구현: `backend/src/agent/judge.py`에 LLM-as-a-Judge OpenAI 호출, score(0.0/0.5/1.0) + failure_type 파싱, Hardcase 저장 조건 분기 구현
- [x] T020 [P] [US1] Controller PPO 구현: `backend/src/agent/controller.py`에 stable-baselines3 PPO 모델 초기화, all-MiniLM-L6-v2 쿼리 임베딩(chunk=512), Skill softmax 선택(top-k), Contriever Memory retrieval, PPO reward 업데이트(judge_score 기반) 구현
- [x] T021 [US1] Pipeline 오케스트레이션 구현: `backend/src/agent/pipeline.py`에 Controller→Executor→Judge→RL업데이트 전체 흐름 구현, 각 단계 결과를 WebSocket 이벤트로 emit하는 콜백 인터페이스 포함
- [x] T022 [US1] 학습 시뮬레이션 루프 구현: `backend/src/data/training.py`에 `run_training(tickers, training_days, start_date, end_date, session_id, ws_callback)` 구현 — 거래일 슬라이딩(D→D+1), `stock_fetcher.fetch(ticker, end_date=D)` date-gated 호출, 예측→Judge→RL 순서 실행
- [x] T023 [US1] 학습 시작 API 라우트 구현: `backend/src/api/routes.py`에 `POST /agent/start-training` 구현 (contracts/api.md 기준, training_days·start_date·end_date 우선순위 로직 포함, 백그라운드 Task로 training.py 실행)
- [x] T024 [US1] 학습 진행 WebSocket 구현: `backend/src/api/websocket.py`에 세션별 WebSocket 연결 관리, `training_progress`, `judge_result`, `rl_update`, `mode_changed` 이벤트 emit 구현
- [x] T025 [P] [US1] ParameterPanel 컴포넌트 구현: `frontend/src/components/ParameterPanel/index.tsx`에 학습 종목 입력(멀티 태그 입력), training_days 슬라이더(1~3650, 기본 30), top_k_skills·hardcase_threshold 등 파라미터 폼, [학습 시작] 버튼 구현
- [x] T026 [US1] ParameterPanel API 연결: `frontend/src/services/api.ts`에 REST 클라이언트 구현, ParameterPanel에서 `POST /agent/start-training` 호출 및 session_id 수신 로직 구현
- [x] T027 [US1] ChatPanel 학습 진행 표시 구현: `frontend/src/components/ChatPanel/index.tsx`에 WebSocket 연결(`frontend/src/services/websocket.ts`), `training_progress` 이벤트 수신 → 날짜/종목/예측/Judge점수/정확도/진행률 카드 렌더링 구현

**Checkpoint**: 학습 시작 → 대시보드에서 날짜별 예측 결과가 실시간으로 표시되고, 학습 완료 후 `GET /skills`, `GET /memories` 응답에 데이터 존재 확인

---

## Phase 4: User Story 2 - 주식 분석 질의 응답 (Priority: P2)

**Goal**: 학습 완료 후 사용자가 자연어로 종목 분석을 질의하면, 사용된 Skill·Memory·Judge 점수가 포함된 상세 응답을 수신

**Independent Test**: 학습 완료 상태에서 `POST /agent/query {"query":"AAPL 이번 주 전망은?"}` 호출 시 prediction·confidence·reasoning이 포함된 응답 수신

### Implementation for User Story 2

- [x] T028 [US2] 질의 응답 API 라우트 구현: `backend/src/api/routes.py`에 `POST /agent/query`, `GET /agent/status`, `POST /agent/stop` 3개 엔드포인트 추가 (contracts/api.md 기준)
- [x] T029 [US2] 질의 응답 WebSocket 이벤트 구현: `backend/src/api/websocket.py`에 `query_response_chunk` (스트리밍), `query_response_complete`, `judge_result` 이벤트 emit 추가
- [x] T030 [US2] ChatPanel 질의 입력 구현: `frontend/src/components/ChatPanel/index.tsx`에 텍스트 입력창 + 전송 버튼, `POST /agent/query` 호출 후 WebSocket 스트리밍 응답 표시 구현
- [x] T031 [US2] 상세 보기 토글 구현: `frontend/src/components/ChatPanel/DetailToggle.tsx`에 각 응답 항목별 "자세히 보기" 토글 구현 — Judge 점수·설명, 사용된 Skill 목록(이름+정확도), 사용된 Memory 목록(내용+출처일) 표시

**Checkpoint**: 질의 입력 → 응답 스트리밍 표시 → "자세히 보기"에서 Skill·Memory·Judge 내용 확인

---

## Phase 5: User Story 3 - 정기 텔레그램 보고서 구독 (Priority: P3)

**Goal**: 사용자가 종목과 주기(일간/주간)를 지정하면, 설정된 시간에 Telegram으로 분석 보고서가 자동 전송

**Independent Test**: 구독 등록 후 설정 시간에 Telegram 메시지 수신, 구독 취소 후 메시지 중단 확인

### Implementation for User Story 3

- [x] T032 [US3] 구독 API 라우트 구현: `backend/src/api/routes.py`에 `POST /subscriptions`, `DELETE /subscriptions/{id}` 엔드포인트 추가 (contracts/api.md 기준)
- [x] T033 [US3] Telegram 봇 서비스 구현: `backend/src/services/telegram.py`에 python-telegram-bot Bot 클래스 래핑, `/start` 명령 핸들러(chat_id 등록), 보고서 포매팅 + `send_message` 구현
- [x] T034 [US3] 정기 발송 스케줄러 구현: `backend/src/services/scheduler.py`에 APScheduler CronTrigger로 Subscription 테이블 조회 → 구독 종목별 `pipeline.run_single_query()` 호출 → Telegram 전송 구현 (일간/주간, KST/ET 타임존 분기)
- [x] T035 [US3] 스케줄러 FastAPI 시작 시 연동: `backend/src/main.py` lifespan 이벤트에 APScheduler start/shutdown 연결

**Checkpoint**: Telegram 봇 `/start` → chat_id 확인 → `POST /subscriptions` 등록 → 설정 시간에 Telegram 메시지 수신

---

## Phase 6: User Story 4 - 자동 자가 진화 사이클 (Priority: P4)

**Goal**: Hardcase가 임계값에 도달하면 Designer가 자동으로 클러스터링→웹 검색→Skill 생성을 수행하고, 전 과정이 대시보드에 실시간 표시

**Independent Test**: Hardcase 10개 저장 후 Designer 자동 시작 → 대시보드에 클러스터링·웹 검색·Skill 생성 단계 메시지 표시 → `GET /skills`에 신규 Skill 존재 확인

### Implementation for User Story 4

- [x] T036 [US4] Designer 구현: `backend/src/agent/designer.py`에 KMeans 클러스터링(scikit-learn), 클러스터별 우선순위 점수(avg_failure × frequency), 상위 클러스터 선별, duckduckgo-search 웹 검색, GPT-4o로 신규 Skill JSON 생성, Skill Bank 저장 + priority_boost 설정 구현
- [x] T037 [US4] Designer 트리거 연결: `backend/src/agent/pipeline.py`에 Hardcase 저장 후 카운트 확인 → `config.hardcase_threshold` 도달 시 비동기로 designer.run() 호출 로직 추가
- [x] T038 [US4] Designer WebSocket 이벤트 구현: `backend/src/api/websocket.py`에 `designer_started`, `designer_clustering`, `designer_web_search`, `designer_skill_created`, `designer_completed` 이벤트 emit 추가 (contracts/websocket.md 기준)
- [x] T039 [US4] Evolution Log API 구현: `backend/src/api/routes.py`에 `GET /evolution-logs` 엔드포인트 추가
- [x] T040 [US4] ChatPanel Designer 활동 로그 표시 구현: `frontend/src/components/ChatPanel/DesignerLog.tsx`에 Designer 단계별 이벤트(시작/클러스터링/웹검색/Skill생성/완료) 인라인 카드로 표시, 각 단계 아이콘·타임스탬프·상세 내용 포함

**Checkpoint**: 학습 중 Hardcase 10개 도달 → ChatPanel에 "🔄 Designer 진화 시작" 메시지 → 클러스터·검색쿼리·신규 Skill 순서대로 표시 → Skill Bank에 신규 항목 확인

---

## Phase 7: StoragePanel — Skill Bank + Hardcase 뷰어 (Cross-Cutting)

**Purpose**: 모든 User Story 완료 후 저장된 데이터를 대시보드에서 열람하는 공통 패널

- [x] T041 [P] Storage 조회 API 라우트 구현: `backend/src/api/routes.py`에 `GET /skills`, `GET /skills/{id}`, `GET /memories`, `GET /hardcases`, `GET /params`, `PATCH /params`, `GET /evolution-logs` 엔드포인트 구현 (contracts/api.md 기준)
- [x] T042 [P] StoragePanel Skill Bank 뷰 구현: `frontend/src/components/StoragePanel/SkillBankView.tsx`에 Skill 목록(이름·정확도·사용횟수·priority_boost·생성경로) 테이블, Skill 상세 모달(purpose·when_to_use·how_to_apply·constraints) 구현
- [x] T043 [P] StoragePanel Hardcase 뷰 구현: `frontend/src/components/StoragePanel/HardcaseView.tsx`에 Hardcase 목록(질의·Judge점수·failure_type·설명·처리여부) 테이블 구현
- [x] T044 [P] StoragePanel REST 연결: `frontend/src/services/api.ts`에 skills/memories/hardcases/params GET 요청 함수 추가, StoragePanel 컴포넌트에서 데이터 로드 + 자동 새로고침(30초) 구현

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: 단일 페이지 대시보드 통합, 모드 전환 표시, 최종 검증

- [x] T045 App.tsx 통합: `frontend/src/App.tsx`에 3개 패널(ParameterPanel, ChatPanel, StoragePanel)을 단일 페이지 레이아웃으로 배치 (좌측: ParameterPanel+StoragePanel, 우측: ChatPanel)
- [x] T046 [P] mode_changed 이벤트 표시 구현: `frontend/src/components/ChatPanel/index.tsx`에 `mode_changed` WebSocket 이벤트 수신 시 "✅ 학습 완료 → 테스트 모드 전환" 배너 + 최종 통계(정확도·Skill수·Memory수·진화횟수) 표시
- [x] T047 [P] 에러 처리 구현: `backend/src/api/websocket.py`에 data_fetch_failed, agent_error 등 recoverable 에러를 `error` WebSocket 이벤트로 emit, 프론트엔드에서 토스트 알림 표시
- [x] T048 파라미터 실시간 수정 연결: `frontend/src/components/ParameterPanel/index.tsx`에서 `PATCH /params` 호출로 idle 상태 시 파라미터 즉시 업데이트 기능 구현
- [ ] T049 종단간 통합 검증: quickstart.md 기준으로 전체 흐름 수동 검증 — 학습 시작(30일) → ChatPanel 진행 표시 → 완료 후 질의 → 상세 보기 → StoragePanel 확인
- [x] T050 [P] quickstart.md 최종 경로 업데이트: 실제 명령어·포트·파일 경로가 구현과 일치하도록 `specs/001-self-evolving-stock-agent/quickstart.md` 업데이트

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 의존성 없음 — 즉시 시작 가능
- **Foundational (Phase 2)**: Phase 1 완료 후 시작 — 모든 US 차단
- **US1 (Phase 3)**: Phase 2 완료 후 시작 (에이전트 전 컴포넌트 필요)
- **US2 (Phase 4)**: US1 완료 후 시작 (pipeline이 실행 가능해야 함)
- **US3 (Phase 5)**: Phase 2 완료 후 US1과 병렬 가능 (Telegram은 pipeline 독립)
- **US4 (Phase 6)**: US1 완료 후 시작 (Designer는 pipeline 내 비동기 트리거)
- **StoragePanel (Phase 7)**: Phase 2 완료 후 API 구현은 병렬 가능, 프론트엔드는 US1 후
- **Polish (Phase 8)**: Phase 3~7 완료 후

### User Story Dependencies

- **US1 (P1)**: Foundational 완료 → 시작. 다른 Story 의존 없음
- **US2 (P2)**: US1 완료 (pipeline.run_single_query 사용)
- **US3 (P3)**: Foundational 완료 → US1과 병렬 가능
- **US4 (P4)**: US1 완료 (Hardcase 누적 필요), US2와 병렬 가능

### Within Each User Story

- 백엔드 모델/DB → 백엔드 서비스 → 백엔드 API → WebSocket → 프론트엔드 컴포넌트 → 연결

### Parallel Opportunities

- T001~T006 (Phase 1): T003, T004, T005, T006은 모두 병렬 실행 가능
- T010~T017 (Phase 2): T010, T011, T012, T014~T017은 T007~T009 완료 후 병렬
- T018~T020 (Phase 3): 서로 다른 파일, 병렬 구현 가능
- T025, T027 (Phase 3): 프론트 컴포넌트 — 병렬 구현 가능
- T042, T043, T044 (Phase 7): 모두 병렬

---

## Parallel Example: Phase 2 (Foundational)

```bash
# T007~T009 완료 후:
Task: "backend/src/config.py 파라미터 관리 (T010)"
Task: "backend/src/data/stock_fetcher.py date-gated 수집 (T011)"
Task: "backend/src/prompts/*.py 도메인 프롬프트 (T012)"
# 모두 병렬 실행 가능
```

## Parallel Example: User Story 1 Agent Components

```bash
# T014~T017 완료 후:
Task: "backend/src/agent/executor.py 구현 (T018)"
Task: "backend/src/agent/judge.py 구현 (T019)"
Task: "backend/src/agent/controller.py PPO 구현 (T020)"
# 세 파일 모두 독립, 병렬 구현 가능
```

---

## Implementation Strategy

### MVP First (US1만으로 동작 확인)

1. Phase 1: Setup 완료
2. Phase 2: Foundational 완료 (CRITICAL)
3. Phase 3: US1 완료
4. **STOP & VALIDATE**: `POST /agent/start-training` → WebSocket 진행 표시 → 완료 후 skills/memories 데이터 확인
5. 검증 성공 시 US2 진행

### Incremental Delivery

1. Setup + Foundational → 에이전트 기반 준비
2. US1 → 학습 루프 동작 확인 (MVP)
3. US2 → 실시간 질의 응답 (핵심 UX)
4. US3 → Telegram 자동화 (편의 기능)
5. US4 → Designer 시각화 (차별화 기능)
6. StoragePanel + Polish → 완성도

---

## Notes

- [P] = 다른 파일, 의존성 없음
- [US] 레이블은 어느 User Story에 기여하는지 추적용
- 각 Phase Checkpoint에서 독립 테스트 후 다음 Phase 진행
- 학습 모드: stock_fetcher는 항상 `end_date` 파라미터로 date-gate 강제 적용
- Contriever + FAISS는 T014에서 구현하고, T018~T020이 이를 의존
- Designer(T036)는 pipeline(T021) 완료 후 연결(T037)

---

## Summary

| 구분 | 태스크 수 |
|------|----------|
| Phase 1: Setup | 6 |
| Phase 2: Foundational | 11 |
| Phase 3: US1 (P1) 🎯 | 10 |
| Phase 4: US2 (P2) | 4 |
| Phase 5: US3 (P3) | 4 |
| Phase 6: US4 (P4) | 5 |
| Phase 7: StoragePanel | 4 |
| Phase 8: Polish | 6 |
| **합계** | **50** |
