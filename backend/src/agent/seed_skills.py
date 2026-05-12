"""Seed the Skill Bank with initial stock-domain skills."""
from sqlalchemy.orm import Session

from src.db.models import Skill, CreatedBy, UpdateType
from src.agent import skill_bank


SEED_SKILLS = [
    {
        "name": "technical_analysis",
        "purpose": "이동평균선(SMA20/50), RSI, MACD, 볼린저 밴드를 이용한 기술적 분석으로 가격 추세와 모멘텀을 평가한다.",
        "when_to_use": "주가 OHLCV 데이터가 충분히 존재할 때. 단기~중기 방향성 예측에 사용.",
        "how_to_apply": (
            "1. RSI 30 이하: 과매도(매수 신호), 70 이상: 과매수(매도 신호)\n"
            "2. MACD 골든크로스(MACD > Signal): 상승 신호\n"
            "3. SMA20이 SMA50을 상향 돌파: 상승 추세 전환\n"
            "4. 볼린저 밴드 하단 이탈 후 회귀: 반등 신호"
        ),
        "constraints": "강한 추세장에서는 RSI 과매수/과매도 신호가 지속될 수 있음. 단독 사용 금지.",
        "update_type": UpdateType.insert,
    },
    {
        "name": "sentiment_analysis",
        "purpose": "최근 뉴스 헤드라인과 시장 심리 지표를 분석하여 종목의 감성 방향(긍정/부정/중립)을 평가한다.",
        "when_to_use": "실적 발표, 주요 이벤트, 섹터 이슈가 있을 때. 기술적 분석의 보조 도구.",
        "how_to_apply": (
            "1. 긍정 키워드(사상최고, 호실적, 증가, 파트너십) → 상승 신호\n"
            "2. 부정 키워드(리콜, 소송, 하락, 감축) → 하락 신호\n"
            "3. 중립/불확실 → 예측 신뢰도 낮춤"
        ),
        "constraints": "감성 신호만으로 예측하지 말 것. 기술적 분석과 병행 필수.",
        "update_type": UpdateType.insert,
    },
    {
        "name": "fundamental_analysis",
        "purpose": "PER, PBR, 매출 성장률 등 재무 지표로 기업 가치 대비 현재 주가의 고평가/저평가를 판단한다.",
        "when_to_use": "중장기 예측. 분기 실적 발표 전후. 섹터 밸류에이션 비교 시.",
        "how_to_apply": (
            "1. PER이 섹터 평균 대비 낮으면 저평가 → 상승 가능성\n"
            "2. 매출/이익 성장률이 YoY 증가 중이면 긍정\n"
            "3. 부채비율 급등 → 리스크 신호"
        ),
        "constraints": "단기(1주) 예측에는 영향이 제한적. 단기 예측 시 가중치 낮춤.",
        "update_type": UpdateType.insert,
    },
    {
        "name": "macro_context",
        "purpose": "금리, 환율, 원자재 가격, 섹터 지수 등 거시경제 지표가 종목에 미치는 영향을 평가한다.",
        "when_to_use": "FOMC 회의, 경제지표 발표, 환율 급변 등 매크로 이벤트가 있을 때.",
        "how_to_apply": (
            "1. 금리 인상 → 성장주(기술주) 부정, 금융주 긍정\n"
            "2. 달러 강세 → 미국 수출기업 부정, 국내 대형주 영향 혼재\n"
            "3. 유가 상승 → 에너지주 긍정, 항공/화학 부정"
        ),
        "constraints": "매크로 효과는 시차가 있어 단기 예측에는 약한 신호일 수 있음.",
        "update_type": UpdateType.insert,
    },
    {
        "name": "historical_pattern",
        "purpose": "과거 유사한 가격 패턴, 계절성, 이벤트 전후 주가 행동을 메모리에서 검색하여 참조한다.",
        "when_to_use": "유사 패턴이 Memory Bank에 존재할 때. 반복적 이벤트(실적 발표, 배당락, 지수 리밸런싱) 전후.",
        "how_to_apply": (
            "1. Memory에서 동일 종목·유사 시기 패턴 검색\n"
            "2. 과거 동일 조건에서의 결과를 현재 예측에 반영\n"
            "3. 패턴 신뢰도(Memory usage_count)를 가중치로 활용"
        ),
        "constraints": "과거 패턴이 항상 반복되지 않음. 현재 컨텍스트와 충돌 시 현재 우선.",
        "update_type": UpdateType.insert,
    },
]


def seed_skills(db: Session) -> int:
    """Insert seed skills if they don't already exist. Returns count inserted."""
    inserted = 0
    for s in SEED_SKILLS:
        existing = db.query(Skill).filter(Skill.name == s["name"]).first()
        if existing:
            continue
        skill_bank.create_skill(
            db=db,
            name=s["name"],
            purpose=s["purpose"],
            when_to_use=s["when_to_use"],
            how_to_apply=s["how_to_apply"],
            constraints=s["constraints"],
            update_type=s["update_type"],
            is_seed=True,
            created_by=CreatedBy.seed,
        )
        inserted += 1
    print(f"[seed_skills] Inserted {inserted} seed skills")
    return inserted


if __name__ == "__main__":
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from src.config import settings

    engine = create_engine(settings.database_url)
    SessionLocal = sessionmaker(bind=engine)
    with SessionLocal() as session:
        seed_skills(session)
