from __future__ import annotations

from typing import Any


def candidate_to_source(candidate: dict[str, Any], *, max_total: int = 40) -> dict[str, Any]:
    display_name = candidate.get("display_name") or candidate.get("username")
    return {
        "name": display_name,
        "source_type": "x_account",
        "config": {
            "username": candidate["username"],
            "keywords": candidate.get("review_suggested_keywords") or candidate.get("recommended_keywords"),
            "max_total": max_total,
        },
        "score": candidate.get("final_score"),
        "reason": candidate.get("review_reason") or candidate.get("reason"),
    }

