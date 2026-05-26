from __future__ import annotations

import csv
from pathlib import Path

from github_monitor.models import RepoCandidate
from github_monitor.models import EnrichedRepo, LLMReview


CSV_FIELDS = [
    "full_name",
    "html_url",
    "description",
    "created_at",
    "updated_at",
    "pushed_at",
    "stars",
    "forks",
    "open_issues",
    "primary_language",
    "topics",
    "license",
    "is_fork",
    "is_archived",
    "is_mirror",
    "default_branch",
    "query_lanes",
    "first_seen_at",
    "last_seen_at",
    "star_score",
    "fork_score",
    "recent_activity_bonus",
    "topic_match_bonus",
    "penalty_score",
    "initial_score",
]


def write_candidates_csv(path: Path, candidates: list[RepoCandidate]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for candidate in candidates:
            row = candidate.to_dict()
            row["topics"] = ";".join(candidate.topics)
            row["query_lanes"] = ";".join(candidate.query_lanes)
            writer.writerow({field: row.get(field) for field in CSV_FIELDS})


ENRICHED_CSV_FIELDS = CSV_FIELDS + [
    "substance_score",
    "is_rejected",
    "substance_reasons",
    "rejection_reasons",
    "readme_chars",
    "tree_file_count",
    "package_files",
    "has_examples",
    "has_docs",
    "has_tests",
    "has_ci",
    "has_dockerfile",
    "has_license_file",
    "recent_release",
    "contributor_count",
    "recent_commit_count",
]


def write_enriched_csv(path: Path, repos: list[EnrichedRepo]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=ENRICHED_CSV_FIELDS)
        writer.writeheader()
        for repo in repos:
            row = repo.candidate.to_dict()
            row["topics"] = ";".join(repo.candidate.topics)
            row["query_lanes"] = ";".join(repo.candidate.query_lanes)
            row["substance_score"] = repo.substance_score
            row["is_rejected"] = repo.is_rejected
            row["substance_reasons"] = "; ".join(repo.substance_reasons)
            row["rejection_reasons"] = "; ".join(repo.rejection_reasons)
            row["readme_chars"] = len(repo.artifacts.readme or "")
            row["tree_file_count"] = len(repo.artifacts.tree_paths)
            row["package_files"] = ";".join(repo.artifacts.package_files)
            row["has_examples"] = repo.artifacts.has_examples
            row["has_docs"] = repo.artifacts.has_docs
            row["has_tests"] = repo.artifacts.has_tests
            row["has_ci"] = repo.artifacts.has_ci
            row["has_dockerfile"] = repo.artifacts.has_dockerfile
            row["has_license_file"] = repo.artifacts.has_license_file
            row["recent_release"] = repo.artifacts.recent_release
            row["contributor_count"] = repo.artifacts.contributor_count
            row["recent_commit_count"] = repo.artifacts.recent_commit_count
            writer.writerow({field: row.get(field) for field in ENRICHED_CSV_FIELDS})


REVIEW_CSV_FIELDS = [
    "repo",
    "category",
    "recommendation",
    "final_score",
    "substance_score",
    "momentum_score",
    "relevance_score",
    "novelty_score",
    "risk_score",
    "integration_effort",
    "summary",
    "why_high_signal",
    "possible_company_use",
    "red_flags",
    "files_that_matter",
    "one_sentence_takeaway",
    "model",
]


def write_reviews_csv(path: Path, reviews: list[LLMReview]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=REVIEW_CSV_FIELDS)
        writer.writeheader()
        for review in reviews:
            row = review.to_dict()
            row["red_flags"] = "; ".join(review.red_flags)
            row["files_that_matter"] = "; ".join(review.files_that_matter)
            writer.writerow({field: row.get(field) for field in REVIEW_CSV_FIELDS})
