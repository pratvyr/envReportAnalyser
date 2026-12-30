"""Configuration. Secrets come only from environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class Config:
    provider: str = "mock"            # mock | claude | openai
    model: str = ""                   # provider default if empty
    max_chars: int = 200_000          # guard against absurdly long input
    cluster_threshold: float = 0.45   # TF-IDF cosine cut-off
    summary_sentences: int = 3
    anthropic_api_key: str = ""
    openai_api_key: str = ""

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            provider=os.environ.get("LLM_PROVIDER", "mock").strip().lower() or "mock",
            model=os.environ.get("LLM_MODEL", "").strip(),
            anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
            openai_api_key=os.environ.get("OPENAI_API_KEY", ""),
        )
