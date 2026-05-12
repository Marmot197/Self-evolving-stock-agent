import uuid
from datetime import datetime, date, time
from sqlalchemy import (
    Column, String, Float, Integer, Boolean, Text, Date, DateTime,
    Time, Enum as SAEnum, JSON, ForeignKey, create_engine
)
from sqlalchemy.orm import DeclarativeBase, relationship
import enum


class Base(DeclarativeBase):
    pass


class UpdateType(str, enum.Enum):
    insert = "insert"
    update = "update"
    delete = "delete"
    noop = "noop"


class PredictionDirection(str, enum.Enum):
    UP = "UP"
    DOWN = "DOWN"
    SIDEWAYS = "SIDEWAYS"


class Market(str, enum.Enum):
    KR = "KR"
    US = "US"


class AgentMode(str, enum.Enum):
    training = "training"
    test = "test"


class FailureType(str, enum.Enum):
    direction_error = "direction_error"
    reasoning_gap = "reasoning_gap"
    data_missing = "data_missing"
    unknown = "unknown"


class CreatedBy(str, enum.Enum):
    seed = "seed"
    designer = "designer"


class Frequency(str, enum.Enum):
    daily = "daily"
    weekly = "weekly"


def _uuid() -> str:
    return str(uuid.uuid4())


class Skill(Base):
    __tablename__ = "skills"

    id = Column(String(36), primary_key=True, default=_uuid)
    name = Column(String(100), unique=True, nullable=False)
    purpose = Column(Text, nullable=False)
    when_to_use = Column(Text, nullable=False)
    how_to_apply = Column(Text, nullable=False)
    constraints = Column(Text, nullable=False)
    update_type = Column(SAEnum(UpdateType), nullable=False, default=UpdateType.insert)
    # 384-dim embedding stored as JSON list
    embedding = Column(JSON, nullable=True)
    usage_count = Column(Integer, default=0, nullable=False)
    success_count = Column(Integer, default=0, nullable=False)
    priority_boost = Column(Float, default=0.0, nullable=False)
    boost_remaining = Column(Integer, default=0, nullable=False)
    is_seed = Column(Boolean, default=False, nullable=False)
    created_by = Column(SAEnum(CreatedBy), default=CreatedBy.seed, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    @property
    def accuracy(self) -> float:
        return self.success_count / self.usage_count if self.usage_count > 0 else 0.0


class MemoryEntry(Base):
    __tablename__ = "memories"

    id = Column(String(36), primary_key=True, default=_uuid)
    content = Column(Text, nullable=False)
    # 768-dim Contriever embedding stored as JSON list
    embedding = Column(JSON, nullable=True)
    ticker = Column(String(20), nullable=True)
    context_date = Column(Date, nullable=False)
    source_prediction_id = Column(String(36), nullable=True)
    usage_count = Column(Integer, default=0, nullable=False)
    last_used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Hardcase(Base):
    __tablename__ = "hardcases"

    id = Column(String(36), primary_key=True, default=_uuid)
    query = Column(Text, nullable=False)
    # 384-dim embedding for KMeans clustering
    query_embedding = Column(JSON, nullable=True)
    response = Column(Text, nullable=False)
    judge_score = Column(Float, nullable=False)
    failure_type = Column(SAEnum(FailureType), default=FailureType.unknown, nullable=False)
    judge_explanation = Column(Text, nullable=True)
    skills_used = Column(JSON, default=list)
    memories_used = Column(JSON, default=list)
    cluster_id = Column(Integer, nullable=True)
    is_processed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(String(36), primary_key=True, default=_uuid)
    ticker = Column(String(20), nullable=False)
    market = Column(SAEnum(Market), nullable=False)
    query = Column(Text, nullable=False)
    prediction = Column(SAEnum(PredictionDirection), nullable=False)
    confidence = Column(Float, nullable=False)
    target_period = Column(String(10), default="1W", nullable=False)
    reasoning = Column(Text, nullable=True)
    key_factors = Column(JSON, default=list)
    risk_factors = Column(JSON, default=list)
    skills_used = Column(JSON, default=list)
    memories_used = Column(JSON, default=list)
    actual_outcome = Column(SAEnum(PredictionDirection), nullable=True)
    judge_score = Column(Float, nullable=True)
    mode = Column(SAEnum(AgentMode), nullable=False)
    prediction_date = Column(Date, nullable=False)
    evaluation_date = Column(Date, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class EvolutionLog(Base):
    __tablename__ = "evolution_logs"

    id = Column(String(36), primary_key=True, default=_uuid)
    trigger_hardcase_count = Column(Integer, nullable=False)
    total_clusters = Column(Integer, nullable=False)
    selected_clusters = Column(JSON, default=list)
    web_search_queries = Column(JSON, default=list)
    skills_created = Column(JSON, default=list)
    hardcases_removed = Column(Integer, default=0, nullable=False)
    accuracy_before = Column(Float, nullable=True)
    accuracy_after = Column(Float, nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(String(36), primary_key=True, default=_uuid)
    chat_id = Column(String(50), nullable=False)
    tickers = Column(JSON, default=list)
    frequency = Column(SAEnum(Frequency), nullable=False)
    send_time = Column(String(5), nullable=False)  # "HH:MM"
    timezone = Column(String(50), default="Asia/Seoul", nullable=False)
    active = Column(Boolean, default=True, nullable=False)
    last_sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
