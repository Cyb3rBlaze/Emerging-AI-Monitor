from __future__ import annotations

from datetime import date, timedelta

from github_monitor.models import QueryLane


def default_since(run_date: date, days: int = 30) -> str:
    return (run_date - timedelta(days=days)).isoformat()


def build_search_query(lane: QueryLane, pushed_since: str, created_since: str | None = None) -> str:
    terms = " OR ".join(lane.terms)
    pieces = [
        f"({terms})",
        f"pushed:>={pushed_since}",
        f"stars:>={lane.min_stars}",
        "NOT is:fork",
        "NOT is:archived",
    ]
    if created_since:
        pieces.insert(1, f"created:>={created_since}")
    return " ".join(pieces)


def build_term_search_query(term: str, min_stars: int, pushed_since: str, created_since: str | None = None) -> str:
    pieces = [
        term,
        f"pushed:>={pushed_since}",
        f"stars:>={min_stars}",
        "fork:false",
        "archived:false",
    ]
    if created_since:
        pieces.insert(1, f"created:>={created_since}")
    return " ".join(pieces)
