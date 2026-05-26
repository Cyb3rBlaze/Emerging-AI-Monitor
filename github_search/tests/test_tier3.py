from __future__ import annotations

import os
from pathlib import Path

from github_monitor.env import load_dotenv
from github_monitor.llm.prompts import REVIEW_SCHEMA, build_review_prompt
from github_monitor.llm.reviewer import review_repo
from github_monitor.models import EnrichedRepo, LLMReview, RepoArtifacts, RepoCandidate
from github_monitor.openai_client import _extract_output_text
from github_monitor.reports import write_tier3_report
from github_monitor.storage.csv import write_reviews_csv
from github_monitor.storage.jsonl import write_jsonl
from github_monitor.tier3 import load_enriched_repos, review_repos


def test_load_dotenv_sets_missing_values(tmp_path: Path, monkeypatch: object) -> None:
    path = tmp_path / ".env"
    path.write_text("OPENAI_API_KEY='test-key'\nOPENAI_MODEL=gpt-5-mini\n", encoding="utf-8")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)  # type: ignore[attr-defined]

    load_dotenv(path)

    assert os.environ["OPENAI_API_KEY"] == "test-key"


def test_build_review_prompt_contains_repo_evidence() -> None:
    prompt = build_review_prompt(_enriched_repo(), "# Company Stack\n- agents")

    assert "acme/toolkit" in prompt
    assert "readme_excerpt" in prompt
    assert "directory_tree" in prompt
    assert "company_stack_profile" in prompt
    assert REVIEW_SCHEMA["type"] == "object"


def test_extract_output_text_supports_responses_shape() -> None:
    text = _extract_output_text(
        {
            "output": [
                {
                    "content": [
                        {"type": "output_text", "text": '{"repo":"acme/toolkit"}'},
                    ]
                }
            ]
        }
    )

    assert text == '{"repo":"acme/toolkit"}'


def test_review_repo_uses_openai_client_response() -> None:
    review = review_repo(FakeOpenAIClient(), _enriched_repo(), "# Profile")  # type: ignore[arg-type]

    assert review.repo == "acme/toolkit"
    assert review.recommendation == "experiment"
    assert review.model == "fake-model"


def test_load_enriched_repos_from_tier2_jsonl(tmp_path: Path) -> None:
    path = tmp_path / "enriched.jsonl"
    write_jsonl(path, [_enriched_repo().to_dict()])

    repos = load_enriched_repos(path)

    assert len(repos) == 1
    assert repos[0].candidate.full_name == "acme/toolkit"
    assert repos[0].artifacts.has_examples


def test_review_repos_filters_rejected_and_sorts() -> None:
    kept = _enriched_repo("acme/kept", substance_score=7, is_rejected=False)
    rejected = _enriched_repo("acme/rejected", substance_score=10, is_rejected=True)

    reviews = review_repos(FakeOpenAIClient(), [rejected, kept], "# Profile", limit=10)  # type: ignore[arg-type]

    assert [review.repo for review in reviews] == ["acme/toolkit"]


def test_review_repos_filters_excluded_repos() -> None:
    excluded = _enriched_repo("huggingface/transformers", substance_score=10, is_rejected=False)
    kept = _enriched_repo("acme/kept", substance_score=7, is_rejected=False)

    reviews = review_repos(
        FakeOpenAIClient(),  # type: ignore[arg-type]
        [excluded, kept],
        "# Profile",
        limit=10,
        excluded_repos={"huggingface/transformers"},
    )

    assert [review.repo for review in reviews] == ["acme/toolkit"]


def test_review_repos_supports_multiple_workers() -> None:
    repos = [
        _enriched_repo("acme/one", substance_score=8, is_rejected=False),
        _enriched_repo("acme/two", substance_score=7, is_rejected=False),
        _enriched_repo("acme/three", substance_score=6, is_rejected=False),
    ]

    reviews = review_repos(FakeOpenAIClient(), repos, "# Profile", limit=3, workers=2)  # type: ignore[arg-type]

    assert len(reviews) == 3
    assert all(review.recommendation == "experiment" for review in reviews)


def test_write_reviews_outputs(tmp_path: Path) -> None:
    review = _review()
    csv_path = tmp_path / "reviews.csv"
    report_path = tmp_path / "tier3.md"

    write_reviews_csv(csv_path, [review])
    write_tier3_report(report_path, "2026-05-06", [review])

    assert "repo,category,recommendation" in csv_path.read_text(encoding="utf-8")
    report = report_path.read_text(encoding="utf-8")
    assert "Tier 3 LLM-Assisted Review" in report
    assert "acme/toolkit" in report


class FakeOpenAIClient:
    model = "fake-model"

    def create_json_response(self, **kwargs: object) -> dict[str, object]:
        return _review().to_dict()


def _review() -> LLMReview:
    return LLMReview(
        repo="acme/toolkit",
        category="agent-runtime",
        summary="A useful agent runtime.",
        why_high_signal="It has docs, tests, examples, and active development.",
        possible_company_use="Prototype internal tool-calling workflows.",
        substance_score=8.0,
        momentum_score=6.0,
        relevance_score=8.0,
        novelty_score=5.0,
        risk_score=2.0,
        final_score=7.5,
        recommendation="experiment",
        integration_effort="medium",
        red_flags=["young project"],
        files_that_matter=["src/demo/core.py"],
        one_sentence_takeaway="Worth a focused experiment.",
        model="fake-model",
    )


def _enriched_repo(
    full_name: str = "acme/toolkit",
    substance_score: float = 8,
    is_rejected: bool = False,
) -> EnrichedRepo:
    candidate = RepoCandidate(
        full_name=full_name,
        html_url=f"https://github.com/{full_name}",
        description="Useful AI toolkit",
        created_at="2026-04-01T00:00:00Z",
        updated_at="2026-05-01T00:00:00Z",
        pushed_at="2026-05-01T00:00:00Z",
        stars=100,
        forks=10,
        open_issues=2,
        primary_language="Python",
        topics=["agent"],
        license="MIT",
        is_fork=False,
        is_archived=False,
        is_mirror=False,
        default_branch="main",
        query_lanes=["ai_agents"],
        initial_score=6,
    )
    artifacts = RepoArtifacts(
        readme="# Demo\n\npip install demo\n\n```python\nprint('hi')\n```",
        tree_paths=["README.md", "pyproject.toml", "src/demo/core.py", "examples/basic.py"],
        package_files={"pyproject.toml": "[project]\nname='demo'\n"},
        has_examples=True,
        contributor_count=2,
        recent_commit_count=5,
    )
    return EnrichedRepo(
        candidate=candidate,
        artifacts=artifacts,
        substance_score=substance_score,
        substance_reasons=["+2 examples"],
        rejection_reasons=["low"] if is_rejected else [],
        is_rejected=is_rejected,
    )
