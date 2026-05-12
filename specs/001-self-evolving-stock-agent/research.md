# Research: Self-Evolving Stock AI Agent

**Branch**: `001-self-evolving-stock-agent` | **Date**: 2026-05-11

## 1. Controller: PPO 강화학습 + 임베딩 기반 Skill 선택

**Decision**: `stable-baselines3`의 PPO 구현 사용 + `sentence-transformers`의 `all-MiniLM-L6-v2` 임베딩 인코더

**Rationale**:
- PPO는 sparse reward 환경에서 안정적. 매 쿼리 후 Judge 점수(0/0.5/1.0)가 reward로 사용
- `all-MiniLM-L6-v2`는 chunk 512 토큰 처리에 적합하며 속도/품질 균형 우수
- Controller 상태(state): 쿼리 임베딩 (512-dim) + 현재 Skill 선택 이력 → policy network → k개 Skill softmax 선택

**RL 구조**:
- State: `[query_embedding(384), skill_selection_history(k*384)]`
- Action: Skill Bank에서 k=3개 선택 (multi-discrete action space)
- Reward: Judge score (0.0/0.5/1.0) + 신규 Skill 우선순위 boost
- Policy: MLP 2층 (256, 128), Actor-Critic 구조

**Alternatives considered**:
- DQN: action space가 클 경우 수렴 불안정 → PPO 채택
- 순수 LLM 라우팅: 피드백 루프 없어 동일 실수 반복 → 배제

---

## 2. Memory Retrieval: Contriever (Dense Retrieval)

**Decision**: `facebook/contriever` 오픈소스 모델 사용 (HuggingFace hub)

**Rationale**:
- Contriever는 비지도 방식으로 학습되어 도메인별 파인튜닝 없이도 높은 의미 검색 품질
- 주식 시장 패턴 같은 추상적 기억을 키워드가 아닌 의미 기반으로 검색
- FAISS 인덱스와 결합하여 Memory Bank가 커져도 검색 속도 유지

**Retrieval 구조**:
- Memory Bank: FAISS flat index + SQLite 메타데이터
- Top-k retrieval: 기본값 5개 Memory 반환
- Memory 임베딩: Contriever encoder로 사전 계산 후 저장

**Alternatives considered**:
- BM25 sparse retrieval: 추상적 시장 패턴 기억에 부적합
- OpenAI text-embedding-3-small: API 비용 및 외부 의존성 증가 → 로컬 Contriever 채택

---

## 3. Designer: KMeans 클러스터링 + 인터넷 검색 기반 Skill 생성

**Decision**: `scikit-learn` KMeans + `duckduckgo-search` 라이브러리 (무료, API 키 불필요)

**Rationale**:
- Hardcase 쿼리들의 임베딩을 KMeans로 클러스터링하여 실패 패턴 그룹화
- 클러스터별 평균 Judge 점수 + 실패 빈도로 우선순위 산정
- duckduckgo-search: rate limit 없이 사용 가능한 무료 검색 API

**Designer 프로세스**:
1. Hardcase N개 도달 시 트리거 (기본=10)
2. 쿼리 임베딩 추출 → KMeans(k=min(3, N//3)) 클러스터링
3. 클러스터별 `(avg_failure_score × failure_frequency)` 점수 계산
4. 상위 1~2개 클러스터 선정
5. GPT-4o + web search tool로 새 Skill 생성
6. Skill Bank에 저장 + Controller 우선순위 boost 설정 (decay after t=3 queries)

**Alternatives considered**:
- DBSCAN: epsilon 파라미터 설정이 어렵고 초기 데이터 적을 때 불안정 → KMeans 채택
- SerpAPI: 유료, 추가 설정 필요 → duckduckgo-search 채택

---

## 4. 주식 데이터 소스

**Decision**: `yfinance` (미국 + 한국 KRX 일부) + `FinanceDataReader` (한국 KOSPI/KOSDAQ 전용)

**Rationale**:
- yfinance: 무료, 글로벌 커버리지, 분 단위 데이터 지원. 티커 형식: `AAPL`, `005930.KS`
- FinanceDataReader: 한국 KRX 데이터를 안정적으로 제공. 종목코드: `005930`
- 두 라이브러리 병용으로 한국/미국 양 시장 커버

**데이터 수집 항목**:
- OHLCV (Open, High, Low, Close, Volume) — 일봉 기본, 주봉 계산
- 주요 기술적 지표 (이동평균, RSI, MACD) — pandas_ta로 계산
- 뉴스 헤드라인 — yfinance `.news` 또는 NewsAPI (선택적)

**학습 모드 데이터 격리**:
- 각 예측 기준일(`prediction_date`)에 대해 해당일 이전 데이터만 쿼리
- `stock_fetcher.py`의 `fetch(ticker, end_date=prediction_date)` 인터페이스로 강제

**Alternatives considered**:
- Alpha Vantage: API key 필요, 분당 요청 제한 → 보조 소스로만 활용
- DART OpenAPI (한국 공시): 재무제표 데이터 보강용으로 추가 고려

---

## 5. 웹 대시보드 스택

**Decision**: React 18 + Vite + TailwindCSS + shadcn/ui (프론트엔드), FastAPI + WebSocket (백엔드)

**Rationale**:
- React + Vite: 빠른 HMR, 경량 번들
- TailwindCSS + shadcn/ui: 대시보드에 적합한 컴포넌트 라이브러리
- FastAPI WebSocket: 학습 과정, Designer 활동, 실시간 쿼리 응답을 스트리밍

**WebSocket 이벤트 설계**:
- `training_progress`: 학습 현황 (처리 날짜, 예측 수, 현재 정확도)
- `query_response`: Executor 응답 (텍스트 스트리밍)
- `designer_activity`: Designer 단계별 진행 (클러스터링 시작/완료, 웹 검색, Skill 생성)
- `rl_update`: PPO 업데이트 알림

**Alternatives considered**:
- Next.js: SSR 불필요한 단일 페이지 데모에서 over-engineering
- Vue.js: 팀 친숙도 기준 React 채택
- Socket.IO: FastAPI 네이티브 WebSocket으로 충분

---

## 6. Telegram 정기 보고서

**Decision**: `python-telegram-bot` v20 (asyncio 기반)

**Rationale**:
- 비동기 지원으로 FastAPI와 자연스럽게 통합
- Bot API를 통해 개인 채팅 또는 그룹 채널로 전송 가능
- APScheduler와 통합하여 일간/주간 정기 전송 스케줄 관리

**설정 방식**:
- 사용자가 BotFather로 Bot 토큰 생성 후 환경 변수 설정
- `/start` 명령으로 chat_id 등록
- 구독 설정은 대시보드 또는 Telegram 명령어 모두 지원

---

## 7. 저장소 설계

**Decision**: SQLite (개발/데모) → PostgreSQL (운영)

**Rationale**:
- SQLite: 설치 없이 바로 사용, 데모 환경에 적합
- 마이그레이션: Alembic으로 스키마 관리, SQLAlchemy ORM으로 DB 추상화
- FAISS 인덱스: Memory 임베딩 별도 파일로 저장 (`memory_index.faiss`)

**주요 테이블**:
- `skills`: id, name, purpose, when_to_use, how_to_apply, constraints, accuracy_history, priority_boost, boost_remaining_count, created_at
- `memories`: id, content, embedding_vector, ticker, context_date, usage_count, created_at
- `hardcases`: id, query, response, judge_score, failure_type, cluster_id, created_at
- `predictions`: id, ticker, query, prediction, confidence, actual_outcome, judge_score, skills_used, memories_used, mode, created_at
- `evolution_logs`: id, trigger_count, clusters_processed, skills_created, accuracy_before, accuracy_after, created_at
- `subscriptions`: id, chat_id, tickers, frequency, send_time, active, created_at
