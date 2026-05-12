"""Initialize the database tables and FAISS index files."""
import json
import os
from pathlib import Path

from sqlalchemy import create_engine

from src.db.models import Base


DATA_DIR = Path(__file__).resolve().parents[3] / "data"


def init_db(database_url: str) -> None:
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    print(f"[init_db] Tables created for {database_url}")
    _init_faiss_files()


def _init_faiss_files() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ids_path = DATA_DIR / "memory_ids.json"
    if not ids_path.exists():
        ids_path.write_text(json.dumps([]))
    # FAISS index will be created on first memory insertion by memory_bank.py
    print(f"[init_db] Data directory ready: {DATA_DIR}")


if __name__ == "__main__":
    from src.config import settings
    init_db(settings.database_url)
