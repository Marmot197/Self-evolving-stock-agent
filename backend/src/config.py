from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # OpenAI
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_model: str = "gpt-4o"

    # Azure OpenAI (optional fallback)
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_deployment: str = "gpt-4o"

    # Database
    database_url: str = "sqlite:///./data/agent.db"

    # Telegram
    telegram_bot_token: str = ""

    # Agent parameters (all runtime-configurable via PATCH /params)
    top_k_skills: int = 3
    top_k_memories: int = 5
    hardcase_threshold: int = 10
    ppo_learning_rate: float = 0.0003
    designer_priority_decay_steps: int = 3
    judge_failure_threshold: float = 0.5
    training_days: int = 30

    # Embedding models
    skill_embedding_model: str = "all-MiniLM-L6-v2"
    memory_embedding_model: str = "facebook/contriever"
    embedding_chunk_size: int = 512

    # Training
    prediction_horizon_days: int = 7  # predict N days forward


# Singleton accessed across the app
settings = Settings()
