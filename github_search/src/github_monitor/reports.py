from __future__ import annotations

from pathlib import Path

from github_monitor.models import EnrichedRepo, LLMReview, RepoCandidate


def write_tier1_report(path: Path, run_date: str, candidates: list[RepoCandidate]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# Emerging GitHub Monitor - {run_date}",
        "",
        "## Tier 1 Candidate Collection",
        "",
        f"Collected {len(candidates)} deduped candidates from GitHub Search.",
        "",
        "## Top Repos",
        "",
    ]

    for candidate in candidates[:25]:
        lines.extend(
            [
                f"### {candidate.full_name}",
                f"Score: {candidate.initial_score}",
                f"Stars: {candidate.stars}",
                f"Forks: {candidate.forks}",
                f"Language: {candidate.primary_language or 'unknown'}",
                f"License: {candidate.license or 'unknown'}",
                f"Pushed: {candidate.pushed_at or 'unknown'}",
                f"Query lanes: {', '.join(candidate.query_lanes)}",
                f"Link: {candidate.html_url}",
                "",
                candidate.description or "No description.",
                "",
            ]
        )

    path.write_text("\n".join(lines), encoding="utf-8")


def write_tier2_report(path: Path, run_date: str, repos: list[EnrichedRepo]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    kept = [repo for repo in repos if not repo.is_rejected]
    rejected = [repo for repo in repos if repo.is_rejected]
    lines = [
        f"# Emerging GitHub Monitor - {run_date}",
        "",
        "## Tier 2 Repo Substance Analysis",
        "",
        f"Enriched {len(repos)} repos. Kept {len(kept)} and rejected {len(rejected)}.",
        "",
        "## High Substance Repos",
        "",
    ]

    for repo in kept[:25]:
        candidate = repo.candidate
        lines.extend(
            [
                f"### {candidate.full_name}",
                f"Initial score: {candidate.initial_score}",
                f"Substance score: {repo.substance_score}",
                f"Stars: {candidate.stars}",
                f"Language: {candidate.primary_language or 'unknown'}",
                f"License: {candidate.license or 'unknown'}",
                f"Signals: {', '.join(repo.substance_reasons) or 'none'}",
                f"Link: {candidate.html_url}",
                "",
                candidate.description or "No description.",
                "",
            ]
        )

    lines.extend(["## Rejected", ""])
    for repo in rejected[:50]:
        lines.append(
            f"- {repo.candidate.full_name}: substance={repo.substance_score}; "
            f"{', '.join(repo.rejection_reasons)}"
        )

    path.write_text("\n".join(lines), encoding="utf-8")


def write_tier3_report(path: Path, run_date: str, reviews: list[LLMReview]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# Emerging GitHub Monitor - {run_date}",
        "",
        "## Tier 3 LLM-Assisted Review",
        "",
        f"Reviewed {len(reviews)} repos with OpenAI.",
        "",
        "## Top Reviewed Repos",
        "",
    ]

    for index, review in enumerate(reviews, start=1):
        lines.extend(
            [
                f"### {index}. {review.repo}",
                f"Category: {review.category}",
                f"Recommendation: {review.recommendation}",
                f"Final score: {review.final_score}",
                f"Integration effort: {review.integration_effort}",
                f"Why it matters: {review.why_high_signal}",
                f"Possible internal use: {review.possible_company_use}",
                f"Risks: {', '.join(review.red_flags) or 'none'}",
                f"Files that matter: {', '.join(review.files_that_matter) or 'none'}",
                "",
                review.one_sentence_takeaway,
                "",
            ]
        )

    path.write_text("\n".join(lines), encoding="utf-8")
