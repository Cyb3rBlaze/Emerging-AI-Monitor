from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from github_monitor.enrichers.github_repo import enrich_repo
from github_monitor.github_client import GitHubClient
from github_monitor.models import EnrichedRepo, RepoCandidate
from github_monitor.progress import ProgressCallback, null_progress
from github_monitor.substance_scoring import SUBSTANCE_THRESHOLD, score_substance
from github_monitor.storage.jsonl import read_jsonl


def load_candidates(path: Path) -> list[RepoCandidate]:
    candidates: list[RepoCandidate] = []
    for row in read_jsonl(path):
        raw_candidate = {key: value for key, value in row.items() if key in RepoCandidate.__dataclass_fields__}
        candidates.append(RepoCandidate(**raw_candidate))
    return candidates


def enrich_and_score(
    client: GitHubClient,
    candidates: list[RepoCandidate],
    *,
    limit: int = 100,
    threshold: float = SUBSTANCE_THRESHOLD,
    excluded_repos: set[str] | None = None,
    workers: int = 1,
    progress: ProgressCallback = null_progress,
) -> list[EnrichedRepo]:
    excluded_repos = excluded_repos or set()
    candidates = [candidate for candidate in candidates if candidate.full_name.lower() not in excluded_repos]
    selected = sorted(candidates, key=lambda candidate: candidate.initial_score, reverse=True)[:limit]
    worker_count = max(1, min(workers, len(selected) or 1))
    progress(f"Starting Tier 2 enrichment for {len(selected)} candidate repos with {worker_count} worker(s)")

    if worker_count == 1:
        enriched: list[EnrichedRepo] = []
        for index, candidate in enumerate(selected, start=1):
            progress(f"[{index}/{len(selected)}] Enriching {candidate.full_name}")
            enriched.append(_enrich_one(client, candidate, threshold, progress))
    else:
        enriched = _enrich_parallel(client, selected, threshold, worker_count, progress)

    kept = sum(1 for repo in enriched if not repo.is_rejected)
    progress(f"Tier 2 complete: {kept} kept, {len(enriched) - kept} rejected")
    return sorted(enriched, key=lambda repo: repo.substance_score, reverse=True)


def _enrich_one(
    client: GitHubClient,
    candidate: RepoCandidate,
    threshold: float,
    progress: ProgressCallback,
) -> EnrichedRepo:
    artifacts = enrich_repo(client, candidate, progress=progress)
    scored = score_substance(candidate, artifacts, threshold=threshold)
    status = "rejected" if scored.is_rejected else "kept"
    progress(f"{candidate.full_name}: substance={scored.substance_score} status={status}")
    return scored


def _enrich_parallel(
    client: GitHubClient,
    candidates: list[RepoCandidate],
    threshold: float,
    workers: int,
    progress: ProgressCallback,
) -> list[EnrichedRepo]:
    enriched: list[EnrichedRepo] = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        future_to_candidate = {
            executor.submit(_enrich_one, client, candidate, threshold, progress): candidate
            for candidate in candidates
        }
        for completed, future in enumerate(as_completed(future_to_candidate), start=1):
            candidate = future_to_candidate[future]
            progress(f"[{completed}/{len(candidates)}] Completed enrichment for {candidate.full_name}")
            enriched.append(future.result())
    return enriched
