from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class QueryLane:
    name: str
    terms: list[str]
    min_stars: int


@dataclass(slots=True)
class RepoCandidate:
    full_name: str
    html_url: str
    description: str | None
    created_at: str
    updated_at: str
    pushed_at: str | None
    stars: int
    forks: int
    open_issues: int
    primary_language: str | None
    topics: list[str]
    license: str | None
    is_fork: bool
    is_archived: bool
    is_mirror: bool
    default_branch: str
    query_lanes: list[str] = field(default_factory=list)
    first_seen_at: str | None = None
    last_seen_at: str | None = None
    initial_score: float = 0.0
    star_score: float = 0.0
    fork_score: float = 0.0
    recent_activity_bonus: float = 0.0
    topic_match_bonus: float = 0.0
    penalty_score: float = 0.0
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class RepoArtifacts:
    readme: str | None = None
    tree_paths: list[str] = field(default_factory=list)
    package_files: dict[str, str] = field(default_factory=dict)
    has_examples: bool = False
    has_docs: bool = False
    has_tests: bool = False
    has_ci: bool = False
    has_dockerfile: bool = False
    has_license_file: bool = False
    recent_release: bool = False
    contributor_count: int = 0
    recent_commit_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class EnrichedRepo:
    candidate: RepoCandidate
    artifacts: RepoArtifacts
    substance_score: float
    substance_reasons: list[str] = field(default_factory=list)
    rejection_reasons: list[str] = field(default_factory=list)
    is_rejected: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            **self.candidate.to_dict(),
            "artifacts": self.artifacts.to_dict(),
            "substance_score": self.substance_score,
            "substance_reasons": self.substance_reasons,
            "rejection_reasons": self.rejection_reasons,
            "is_rejected": self.is_rejected,
        }


@dataclass(slots=True)
class LLMReview:
    repo: str
    category: str
    summary: str
    why_high_signal: str
    possible_company_use: str
    substance_score: float
    momentum_score: float
    relevance_score: float
    novelty_score: float
    risk_score: float
    final_score: float
    recommendation: str
    integration_effort: str
    red_flags: list[str] = field(default_factory=list)
    files_that_matter: list[str] = field(default_factory=list)
    one_sentence_takeaway: str = ""
    model: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
