# Quickstart: Self-Evolving Stock AI Agent

**Branch**: `001-self-evolving-stock-agent` | **Date**: 2026-05-11

---

## 사전 요구 사항

- Python 3.11+
- Node.js 20+
- Git
- OpenAI API 키
- (선택) Azure AI Foundry 접근 권한
- (선택) Telegram Bot 토큰

---

## 1. 저장소 클론

```bash
git clone <repo-url>
cd self-evolving-stock-agent
```

---

## 2. 환경 변수 설정

```bash
cp backend/.env.example backend/.env
```

`backend/.env` 파일 편집:

```env
# 필수
OPENAI_API_KEY=sk-...

# 선택 (Azure AI Foundry 사용 시)
AZURE_OPENAI_ENDPOINT=https://...
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_DEPLOYMENT=gpt-4o

# 선택 (Telegram 보고서 사용 시)
TELEGRAM_BOT_TOKEN=...

# 선택 (뉴스 검색 강화)
SERP_API_KEY=...

# 데이터베이스 (기본: SQLite)
DATABASE_URL=sqlite:///./data/agent.db
```

---

## 3. 백엔드 설치 및 실행

```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 데이터베이스 초기화
python -m src.db.init_db

# 서버 실행 (DB 초기화 + Skill 시드는 앱 startup에서 자동 수행)
uvicorn src.main:app --reload --port 8000
```

백엔드 확인: `http://localhost:8000/docs` (Swagger UI)

---

## 4. 프론트엔드 설치 및 실행

```bash
cd frontend
npm install
npm run dev
```

대시보드 접속: `http://localhost:5173`

---

## 5. 학습 모드 실행 (데모)

대시보드에서:

1. **Parameter Panel** → 학습 종목 입력: `AAPL, TSLA, 005930`
2. 파라미터 확인 (기본값 사용 가능):
   - Skill 선택 수 (k): 3
   - Memory 검색 수: 5
   - Hardcase 임계값: 10
3. **[학습 시작]** 버튼 클릭

또는 API로 직접 시작:

```bash
## 기간 지정 방법 (training_days 또는 start_date)

# 방법 1: 최근 N일 학습 (권장, 간단)
curl -X POST http://localhost:8000/api/v1/agent/start-training \
  -H "Content-Type: application/json" \
  -d '{
    "tickers": ["AAPL", "TSLA", "005930"],
    "training_days": 30,
    "params": {"top_k_skills": 3, "hardcase_threshold": 10}
  }'

# 방법 2: 100일 학습
curl -X POST http://localhost:8000/api/v1/agent/start-training \
  -H "Content-Type: application/json" \
  -d '{
    "tickers": ["AAPL", "TSLA", "005930"],
    "training_days": 100
  }'

# 방법 3: 특정 날짜 구간 명시
curl -X POST http://localhost:8000/api/v1/agent/start-training \
  -H "Content-Type: application/json" \
  -d '{
    "tickers": ["AAPL", "TSLA", "005930"],
    "start_date": "2025-01-01",
    "end_date": "2026-05-11"
  }'
```

학습 진행 상황은 **Chat Panel**에서 실시간으로 확인 가능.

---

## 6. 테스트 모드 질의

학습 완료 후 Chat Panel에서 자유롭게 질의:

```
AAPL 이번 주 전망은?
005930 삼성전자 내일 주가 분석해줘
TSLA와 AAPL 중 어디에 더 주목해야 하나?
```

**자세히 보기** 토글로 Judge 평가, 사용된 Skill, Memory 확인 가능.

---

## 7. Telegram 구독 설정 (선택)

1. Telegram에서 `@BotFather`로 봇 생성 후 토큰을 `.env`에 입력
2. 봇과 채팅을 시작하고 `/start` 입력 → chat_id 확인
3. 대시보드 또는 API로 구독 등록:

```bash
curl -X POST http://localhost:8000/api/v1/subscriptions \
  -H "Content-Type: application/json" \
  -d '{
    "chat_id": "YOUR_CHAT_ID",
    "tickers": ["AAPL", "005930"],
    "frequency": "daily",
    "send_time": "09:00",
    "timezone": "Asia/Seoul"
  }'
```

---

## 8. 개발 테스트 실행

```bash
# 백엔드 단위 테스트
cd backend
pytest tests/unit/ -v

# 통합 테스트 (OpenAI API 필요)
pytest tests/integration/ -v --run-integration

# 프론트엔드 테스트
cd frontend
npm run test
```

---

## 주요 파일 위치

| 파일 | 설명 |
|------|------|
| `backend/src/agent/pipeline.py` | 7-컴포넌트 에이전트 오케스트레이션 |
| `backend/src/agent/controller.py` | PPO RL + Skill/Memory 선택 |
| `backend/src/prompts/` | 주식 도메인 맞춤 프롬프트 |
| `backend/src/config.py` | 전체 파라미터 관리 |
| `backend/data/agent.db` | SQLite 데이터베이스 |
| `backend/data/memory_index.faiss` | Memory FAISS 인덱스 |
| `frontend/src/components/` | 대시보드 3개 패널 |

---

## 문제 해결

**백엔드 시작 오류**: `DATABASE_URL` 또는 `OPENAI_API_KEY` 미설정 확인
**Contriever 모델 다운로드 오류**: HuggingFace 인터넷 연결 확인 또는 `HF_HUB_OFFLINE=0` 설정
**yfinance 데이터 없음**: 주말/공휴일 날짜는 데이터 없을 수 있음 — 자동으로 다음 거래일로 이동
**WebSocket 연결 끊김**: CORS 설정 확인 (`backend/src/main.py` `allow_origins`)
