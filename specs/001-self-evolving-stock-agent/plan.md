# Implementation Plan: Self-Evolving Stock AI Agent

**Branch**: `001-self-evolving-stock-agent` | **Date**: 2026-05-11 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/001-self-evolving-stock-agent/spec.md`

## Summary

주가 예측을 위한 7-컴포넌트 자가 진화 AI Agent 시스템을 개발한다. PPO 기반 강화학습 Controller가 Skill Bank에서 적합한 분석 Skill을 선택하고, Contriever 기반 Memory Bank에서 관련 기억을 검색하여 LLM Executor에게 전달한다. Executor의 응답은 Judge가 평가하고, 실패 케이스는 Hardcase에 누적된다. Designer는 Hardcase가 임계값에 도달하면 클러스터링 후 인터넷 검색을 통해 새로운 Skill을 자동 생성한다. 전체 시스템은 FastAPI 백엔드 + React 단일 페이지 대시보드로 시각화된다. 학습 모드에서는 과거 1개월 데이터로 주가 예측 훈련을 진행하고, 테스트 모드에서는 사용자 실시간 질의에 응답한다.

## Technical Context

**Language/Version**: Python 3.11 (백엔드/에이전트), TypeScript/React 18 (프론트엔드)
**Primary Dependencies**:
- OpenAI API: GPT-4o (Executor, Judge, Designer LLM)
- Azure AI Foundry: 보조 모델 및 인프라 (Azure OpenAI 엔드포인트 포함)
- sentence-transformers: Controller 임베딩 인코더 (all-MiniLM-L6-v2, chunk=512)
- facebook/contriever: Memory Bank dense retrieval
- stable-baselines3: PPO 강화학습 구현
- scikit-learn: KMeans 클러스터링 (Designer)
- yfinance + FinanceDataReader: 한국/미국 주식 데이터
- FastAPI + uvicorn: 백엔드 REST API + WebSocket
- React 18 + Vite + TailwindCSS: 단일 페이지 대시보드
- SQLite (개발) / PostgreSQL (운영): Skill Bank, Memory Bank, Hardcase 저장소
- python-telegram-bot: Telegram 정기 보고서 전송
- duckduckgo-search 또는 SerpAPI: Designer 인터넷 검색

**Storage**: SQLite (개발), PostgreSQL (운영) — 세 가지 주요 테이블: skills, memories, hardcases
**Testing**: pytest (백엔드), Vitest (프론트엔드)
**Target Platform**: Linux 서버 / Docker (macOS 로컬 개발 병행)
**Project Type**: Web application (백엔드 API + 프론트엔드 SPA) + AI Agent 코어 모듈
**Performance Goals**: 쿼리 응답 60초 이내, 학습 모드 1개월 데이터 처리 30분 이내, Designer 사이클 2시간 이내
**Constraints**: 학습 모드에서 미래 데이터 절대 사용 금지 (date-gated retrieval), 안전 한도는 에이전트 외부에서 강제 적용
**Scale/Scope**: 단일 사용자 데모, 최대 20개 종목, 동시 학습 1회
**Training Period**: `training_days` 파라미터(기본 30, 최대 3650)로 제어. 또는 `start_date`/`end_date` 명시적 지정. 대시보드 Parameter Panel에서 변경 가능.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 원칙 | 상태 | 근거 |
|------|------|------|
| I. LLM 우선 설계 | ✅ PASS | Executor, Judge, Designer 모두 OpenAI API(GPT-4o) 사용. Controller는 임베딩+RL이며 매매 규칙 하드코딩 없음 |
| II. 자기 진화 | ✅ PASS | PPO RL 루프로 Controller 지속 학습. Designer가 Hardcase 기반 자동 Skill 생성. Memory Bank 누적 |
| III. 관찰 가능성 | ✅ PASS | 대시보드에서 모든 LLM 호출, Judge 점수, Skill 선택, Designer 과정 실시간 시각화 |
| IV. 안전 우선 | ✅ PASS | 데모는 실제 매매 없이 예측만 수행. 학습 모드 데이터 격리로 look-ahead bias 방지 |
| V. 데이터 무결성 | ✅ PASS | 학습 모드: 예측 기준일 이전 데이터만 사용. 데이터 수집 실패 시 해당 예측 스킵 |

**Gate 결과**: 모든 원칙 통과 — Phase 0 진행 가능

## Project Structure

### Documentation (this feature)

```text
specs/001-self-evolving-stock-agent/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── api.md           # REST API contracts
│   └── websocket.md     # WebSocket event contracts
└── tasks.md             # Phase 2 output (/speckit-tasks)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── agent/
│   │   ├── controller.py       # PPO RL + 임베딩 기반 Skill/Memory 선택
│   │   ├── executor.py         # LLM 응답 생성 + Memory 생성
│   │   ├── judge.py            # LLM-as-a-Judge 평가
│   │   ├── designer.py         # KMeans 클러스터링 + 웹 검색 + Skill 생성
│   │   ├── skill_bank.py       # Skill CRUD + 우선순위 관리
│   │   ├── memory_bank.py      # Memory CRUD + Contriever retrieval
│   │   ├── hardcase.py         # Hardcase CRUD
│   │   └── pipeline.py         # 7-컴포넌트 오케스트레이션
│   ├── api/
│   │   ├── routes.py           # FastAPI REST 라우터
│   │   └── websocket.py        # WebSocket 이벤트 핸들러
│   ├── data/
│   │   ├── stock_fetcher.py    # yfinance + FinanceDataReader
│   │   └── training.py         # 학습 모드 시뮬레이션 루프
│   ├── prompts/
│   │   ├── executor_prompt.py  # 주식 분석 Executor 프롬프트
│   │   ├── judge_prompt.py     # 주식 예측 Judge 프롬프트
│   │   └── designer_prompts.py # Designer 분석/생성 프롬프트
│   ├── db/
│   │   ├── models.py           # SQLAlchemy ORM 모델
│   │   └── migrations/         # Alembic 마이그레이션
│   ├── config.py               # 환경 변수 + 파라미터 관리
│   └── main.py                 # FastAPI 앱 엔트리포인트
└── tests/
    ├── unit/
    └── integration/

frontend/
├── src/
│   ├── components/
│   │   ├── ParameterPanel/      # 모델 파라미터 조정 대시보드
│   │   ├── ChatPanel/           # 질의 응답 + Designer 활동 로그
│   │   └── StoragePanel/        # Skill Bank + Hardcase 뷰어
│   ├── services/
│   │   ├── api.ts               # REST API 클라이언트
│   │   └── websocket.ts         # WebSocket 클라이언트
│   ├── App.tsx
│   └── main.tsx
├── index.html
└── vite.config.ts
```

**Structure Decision**: Web application (Option 2). 백엔드(FastAPI)와 프론트엔드(React SPA)를 분리하여 WebSocket으로 실시간 업데이트를 처리한다. AI Agent 코어는 `backend/src/agent/`에 독립 모듈로 분리하여 API와 별도로 테스트 가능하도록 한다.

## Adapted Prompts & Skills

### 주식 도메인 적용 (PRE-PROMPTS.md 기반 수정)

`backend/src/prompts/`에 아래 프롬프트들을 주식 분석 도메인에 맞게 수정 적용한다.

#### Executor Prompt (주식 분석)
```
You are an expert stock market analysis agent for Korean (KOSPI/KOSDAQ) and US (NYSE/NASDAQ) markets.
Using the retrieved market memories and selected analytical skills below, analyze the query and provide a prediction.

User Query: {query}
Analysis Context Date: {context_date}  ← 학습 모드: 예측 기준일 / 테스트 모드: 오늘
Retrieved Memories: {memories}
Selected Skills: {skills}

Provide your analysis as JSON:
{
  "ticker": "[symbol]",
  "prediction": "UP|DOWN|SIDEWAYS",
  "confidence": 0.0-1.0,
  "target_period": "1W",
  "reasoning": "[상세 분석 근거]",
  "key_factors": ["factor1", "factor2"],
  "risk_factors": ["risk1", "risk2"],
  "memory_to_store": "[다음에 유용할 인사이트 요약]"
}
```

#### Judge Prompt (주식 예측 평가)
```
You are evaluating a stock prediction.
[Query]: {question}
[Actual Outcome (if training mode)]: {ground_truth}
[Predicted & Reasoning]: {model_answer}

Score:
- 1.0: 방향 맞음 + 핵심 근거 타당
- 0.5: 방향 맞으나 근거 불충분 / 근거 좋으나 방향 오류
- 0.0: 방향 오류 + 근거 불량

Output: {"explanation": "...", "score": 0.0|0.5|1.0, "failure_type": "direction_error|reasoning_gap|data_missing|null"}
```

#### Designer Analysis & Refinement Prompt
PRE-PROMPTS.md의 Designer 프롬프트를 기반으로, 주식 예측 실패 패턴 분석 및 신규 기술적/기본적 분석 Skill 생성에 특화되도록 수정. 출력 형식은 동일하게 유지.

### 초기 주식 분석 Skills (PRE-SKILLS.md 기반 확장)

`backend/src/agent/skill_bank.py` 초기 로드 시 아래 5개 Skill을 Seed로 등록:

1. **기술적 분석 (Technical Analysis)**: 이동평균선, RSI, MACD, 볼린저 밴드 패턴 인식
2. **뉴스/감성 분석 (Sentiment Analysis)**: 최근 뉴스 헤드라인 감성 점수 추출 및 시장 영향 평가
3. **펀더멘털 분석 (Fundamental Analysis)**: PER, PBR, 매출 성장률 등 재무 지표 해석
4. **시장 맥락 분석 (Macro Context)**: 금리, 환율, 섹터 트렌드, 지수 흐름 고려
5. **패턴 비교 분석 (Historical Pattern)**: 유사 과거 패턴 탐색 및 결과 비교

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| PPO RL + LLM 혼합 구조 | Controller의 Skill 선택은 LLM 단독으로는 최적화 어려움 | 순수 LLM 라우팅은 피드백 루프 없이 동일 실수 반복 |
| Contriever (오픈소스 dense retrieval) | 의미 기반 Memory 검색 품질이 키워드 검색 대비 우수 | BM25 등 sparse retrieval은 시장 패턴 같은 추상적 기억에 적합하지 않음 |
| WebSocket 실시간 스트리밍 | Designer 과정, 학습 진행 상황 실시간 시각화 필요 | 폴링 방식은 Designer의 멀티 스텝 과정 표현에 부적합 |
