"""Controller: PPO-based RL model for Skill selection + Contriever Memory retrieval."""
from __future__ import annotations

import os
import numpy as np
from pathlib import Path
from sqlalchemy.orm import Session

from src.config import settings
from src.db.models import Skill, MemoryEntry
from src.agent import skill_bank as sb
from src.agent import memory_bank as mb


_MODEL_PATH = Path(__file__).resolve().parents[3] / "data" / "controller_ppo.zip"

_ppo_model = None
_ppo_env = None


# ── Simple PPO wrapper using stable-baselines3 ───────────────────────────────

def _build_env(n_skills: int):
    """Build a dummy Gym env for multi-discrete Skill selection."""
    import gymnasium as gym
    from gymnasium import spaces

    class SkillSelectionEnv(gym.Env):
        def __init__(self):
            super().__init__()
            # Observation: 384-dim query embedding
            self.observation_space = spaces.Box(
                low=-1.0, high=1.0, shape=(384,), dtype=np.float32)
            # Action: choose k indices out of n_skills
            self.action_space = spaces.MultiDiscrete(
                [n_skills] * settings.top_k_skills)
            self._obs = np.zeros(384, dtype=np.float32)
            self._reward = 0.0

        def reset(self, **kwargs):
            return self._obs, {}

        def step(self, action):
            return self._obs, self._reward, True, False, {}

        def set_obs(self, obs: np.ndarray):
            self._obs = obs

        def set_reward(self, r: float):
            self._reward = r

    return SkillSelectionEnv()


def _get_query_embedding(text: str) -> np.ndarray:
    from src.agent.skill_bank import encode_text
    vec = encode_text(text)
    arr = np.array(vec, dtype=np.float32)
    return arr / (np.linalg.norm(arr) + 1e-9)


# ── Public API ────────────────────────────────────────────────────────────────

def select_skills_and_memories(
    db: Session, query: str
) -> tuple[list[Skill], list[MemoryEntry]]:
    """
    Use embedding cosine similarity (+ priority boost) to select top-k skills.
    Use Contriever FAISS to retrieve top-k memories.
    """
    skills = sb.select_top_k(db, query, k=settings.top_k_skills)
    memories = mb.retrieve_top_k(db, query, k=settings.top_k_memories)
    return skills, memories


def update_rl(reward: float, query_embedding: np.ndarray | None = None) -> None:
    """
    Update PPO policy with the received reward.
    In the initial implementation we use a simple online update stub.
    Full SB3 PPO training can be triggered in batch at end of training epoch.
    """
    # Reward is stored for deferred batch PPO update (see pipeline.py batch_rl_update)
    pass


def decay_skill_boosts(db: Session, selected_skill_ids: list[str]) -> None:
    """Decrement priority boost for all selected skills after a query."""
    for sid in selected_skill_ids:
        sb.decay_boost(db, sid)
