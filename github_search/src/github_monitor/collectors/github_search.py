from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from github_monitor.config import normalize_repo_name
from github_monitor.github_client import GitHubClient
from github_monitor.models import QueryLane, RepoCandidate
from github_monitor.progress import ProgressCallback, null_progress
from github_monitor.scoring import apply_initial_score, score_breakdown
from github_monitor.search_queries import build_term_search_query


def collect_candidates(
    client: GitHubClient,
    lanes: list[QueryLane],
    *,
    run_date: date,
    pushed_since: str,
    created_since: str | None = None,
    per_page: int = 50,
    max_pages: int = 2,
    excluded_repos: set[str] | None = None,
    progress: ProgressCallback = null_progress,
) -> list[RepoCandidate]:
    found: dict[str, RepoCandidate] = {}
    excluded_repos = excluded_repos or set()
    seen_at = run_date.isoformat()
    total_terms = sum(len(lane.terms) for lane in lanes)
    completed_terms = 0
    rejected_count = 0
    duplicate_count = 0
    excluded_count = 0

    progress(
        f"Starting Tier 1 collection across {len(lanes)} lanes and {total_terms} term queries "
        f"(pushed_since={pushed_since})"
    )

    for lane_index, lane in enumerate(lanes, start=1):
        topic_terms = _topic_terms(lane)
        progress(f"Lane {lane_index}/{len(lanes)} {lane.name}: {len(lane.terms)} terms")

        for term_index, term in enumerate(lane.terms, start=1):
            completed_terms += 1
            query = build_term_search_query(
                term,
                lane.min_stars,
                pushed_since=pushed_since,
                created_since=created_since,
            )
            progress(
                f"[{completed_terms}/{total_terms}] {lane.name} term {term_index}/{len(lane.terms)}: {term}"
            )
            raw_items = client.search_repositories(
                query,
                sort="stars",
                per_page=per_page,
                max_pages=max_pages,
                progress=progress,
            )
            added_before = len(found)
            duplicate_before = duplicate_count
            rejected_before = rejected_count

            for item in raw_items:
                candidate = repo_from_api(item, lane.name, seen_at)
                normalized_name = normalize_repo_name(candidate.full_name)
                if normalized_name in excluded_repos:
                    excluded_count += 1
                    progress(f"Excluded configured repo: {candidate.full_name}")
                    continue
                if candidate.is_fork or candidate.is_archived or candidate.is_mirror:
                    rejected_count += 1
                    continue
                existing = found.get(candidate.full_name)
                if existing:
                    duplicate_count += 1
                    if lane.name not in existing.query_lanes:
                        existing.query_lanes.append(lane.name)
                    if score_breakdown(existing, topic_terms)["initial_score"] > existing.initial_score:
                        apply_initial_score(existing, topic_terms)
                    continue

                apply_initial_score(candidate, topic_terms, now=datetime.now(timezone.utc))
                found[candidate.full_name] = candidate
            progress(
                f"Term complete: +{len(found) - added_before} new, "
                f"{duplicate_count - duplicate_before} duplicates, "
                f"{rejected_count - rejected_before} rejected, "
                f"{excluded_count} configured exclusions total; {len(found)} unique total"
            )

    progress(
        f"Collection complete: {len(found)} unique candidates, {duplicate_count} duplicates, "
        f"{rejected_count} rejected, {excluded_count} configured exclusions"
    )
    return sorted(found.values(), key=lambda repo: repo.initial_score, reverse=True)


def repo_from_api(item: dict[str, Any], lane_name: str, seen_at: str) -> RepoCandidate:
    license_info = item.get("license") or {}
    return RepoCandidate(
        full_name=item["full_name"],
        html_url=item["html_url"],
        description=item.get("description"),
        created_at=item["created_at"],
        updated_at=item["updated_at"],
        pushed_at=item.get("pushed_at"),
        stars=int(item.get("stargazers_count") or 0),
        forks=int(item.get("forks_count") or 0),
        open_issues=int(item.get("open_issues_count") or 0),
        primary_language=item.get("language"),
        topics=list(item.get("topics") or []),
        license=license_info.get("spdx_id") or license_info.get("key"),
        is_fork=bool(item.get("fork")),
        is_archived=bool(item.get("archived")),
        is_mirror=bool(item.get("mirror_url")),
        default_branch=item.get("default_branch") or "main",
        query_lanes=[lane_name],
        first_seen_at=seen_at,
        last_seen_at=seen_at,
        raw=item,
    )


def _topic_terms(lane: QueryLane) -> set[str]:
    return {term.strip('"').lower() for term in lane.terms if " " not in term.strip('"')}
