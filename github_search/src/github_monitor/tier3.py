from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from github_monitor.llm.reviewer import review_repo
from github_monitor.models import EnrichedRepo, LLMReview, RepoArtifacts, RepoCandidate
from github_monitor.openai_client import OpenAIClient
from github_monitor.progress import ProgressCallback, null_progress
from github_monitor.storage.jsonl import read_jsonl


def load_enriched_repos(path: Path) -> list[EnrichedRepo]:
    repos: list[EnrichedRepo] = []
    for row in read_jsonl(path):
        candidate_data = {key: value for key, value in row.items() if key in RepoCandidate.__dataclass_fields__}
        artifacts_data = row.get("artifacts") or {}
        candidate = RepoCandidate(**candidate_data)
        artifacts = RepoArtifacts(**artifacts_data)
        repos.append(
            EnrichedRepo(
                candidate=candidate,
                artifacts=artifacts,
                substance_score=float(row.get("substance_score", 0)),
                substance_reasons=list(row.get("substance_reasons", [])),
                rejection_reasons=list(row.get("rejection_reasons", [])),
                is_rejected=bool(row.get("is_rejected", False)),
            )
        )
    return repos


def review_repos(
    client: OpenAIClient,
    repos: list[EnrichedRepo],
    company_stack_profile: str,
    *,
    limit: int = 25,
    include_rejected: bool = False,
    excluded_repos: set[str] | None = None,
    workers: int = 1,
    progress: ProgressCallback = null_progress,
) -> list[LLMReview]:
    excluded_repos = excluded_repos or set()
    selected = [
        repo
        for repo in sorted(repos, key=lambda item: (item.substance_score, item.candidate.initial_score), reverse=True)
        if (include_rejected or not repo.is_rejected) and repo.candidate.full_name.lower() not in excluded_repos
    ][:limit]
    worker_count = max(1, min(workers, len(selected) or 1))
    progress(f"Starting Tier 3 LLM review for {len(selected)} repos with {worker_count} worker(s)")

    if worker_count == 1:
        reviews: list[LLMReview] = []
        for index, repo in enumerate(selected, start=1):
            progress(f"[{index}/{len(selected)}] Reviewing {repo.candidate.full_name}")
            reviews.append(review_repo(client, repo, company_stack_profile, progress=progress))
    else:
        reviews = _review_repos_parallel(client, selected, company_stack_profile, worker_count, progress)

    progress(f"Tier 3 complete: reviewed {len(reviews)} repos")
    return sorted(reviews, key=lambda review: review.final_score, reverse=True)


def _review_repos_parallel(
    client: OpenAIClient,
    repos: list[EnrichedRepo],
    company_stack_profile: str,
    workers: int,
    progress: ProgressCallback,
) -> list[LLMReview]:
    reviews: list[LLMReview] = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        future_to_repo = {
            executor.submit(review_repo, client, repo, company_stack_profile, progress=progress): repo
            for repo in repos
        }
        for completed, future in enumerate(as_completed(future_to_repo), start=1):
            repo = future_to_repo[future]
            progress(f"[{completed}/{len(repos)}] Completed review for {repo.candidate.full_name}")
            reviews.append(future.result())
    return reviews
