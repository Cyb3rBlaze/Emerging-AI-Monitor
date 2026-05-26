from __future__ import annotations

import math
from datetime import datetime, timezone

from github_monitor.models import RepoCandidate


def initial_score(candidate: RepoCandidate, topic_terms: set[str], now: datetime | None = None) -> float:
    breakdown = score_breakdown(candidate, topic_terms, now=now)
    return breakdown["initial_score"]


def apply_initial_score(candidate: RepoCandidate, topic_terms: set[str], now: datetime | None = None) -> None:
    breakdown = score_breakdown(candidate, topic_terms, now=now)
    candidate.star_score = breakdown["star_score"]
    candidate.fork_score = breakdown["fork_score"]
    candidate.recent_activity_bonus = breakdown["recent_activity_bonus"]
    candidate.topic_match_bonus = breakdown["topic_match_bonus"]
    candidate.penalty_score = breakdown["penalty_score"]
    candidate.initial_score = breakdown["initial_score"]


def score_breakdown(candidate: RepoCandidate, topic_terms: set[str], now: datetime | None = None) -> dict[str, float]:
    now = now or datetime.now(timezone.utc)
    star_score = 2.0 * math.log1p(candidate.stars)
    fork_score = 1.5 * math.log1p(candidate.forks)
    recent_activity_bonus = _recent_activity_bonus(candidate.pushed_at, now)
    topic_match_bonus = 1.0 if topic_terms.intersection({topic.lower() for topic in candidate.topics}) else 0.0
    penalties = 0.0
    if not candidate.license:
        penalties += 1.0
    if candidate.is_fork or candidate.is_archived or candidate.is_mirror:
        penalties += 5.0

    return {
        "star_score": round(star_score, 3),
        "fork_score": round(fork_score, 3),
        "recent_activity_bonus": round(recent_activity_bonus, 3),
        "topic_match_bonus": round(topic_match_bonus, 3),
        "penalty_score": round(penalties, 3),
        "initial_score": round(star_score + fork_score + recent_activity_bonus + topic_match_bonus - penalties, 3),
    }


def _recent_activity_bonus(pushed_at: str | None, now: datetime) -> float:
    if not pushed_at:
        return 0.0
    pushed = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
    age_days = max((now - pushed).days, 0)
    if age_days <= 7:
        return 1.0
    if age_days <= 30:
        return 0.5
    return 0.0
