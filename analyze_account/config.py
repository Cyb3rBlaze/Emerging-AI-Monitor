from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional convenience dependency
    load_dotenv = None


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
OUTPUT_DIR = ROOT / "output"


@dataclass(frozen=True)
class Settings:
    x_bearer_token: str
    openai_api_key: str
    openai_review_model: str = "gpt-5.4-mini"
    relevance_query: str = (
        "Identify X accounts that consistently surface emerging AI and frontier technology "
        "signals relevant to a16z venture investing: new models, agents, developer tools, "
        "AI infrastructure, research breakthroughs, open source projects, enterprise AI, "
        "AI-native applications, robotics, compute, evals, data, security, and startups."
    )


def load_settings() -> Settings:
    if load_dotenv:
        load_dotenv(ROOT / ".env")

    return Settings(
        x_bearer_token=os.getenv("X_BEARER_TOKEN", ""),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        openai_review_model=os.getenv("OPENAI_REVIEW_MODEL", "gpt-5.4-mini"),
        relevance_query=os.getenv(
            "RELEVANCE_QUERY",
            "Identify X accounts that consistently surface emerging AI and frontier technology "
            "signals relevant to a16z venture investing: new models, agents, developer tools, "
            "AI infrastructure, research breakthroughs, open source projects, enterprise AI, "
            "AI-native applications, robotics, compute, evals, data, security, and startups.",
        ),
    )


def ensure_dirs() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
