from __future__ import annotations

from pathlib import Path

from github_monitor.enrichers.github_repo import enrich_repo
from github_monitor.models import RepoArtifacts, RepoCandidate
from github_monitor.storage.csv import write_enriched_csv
from github_monitor.storage.jsonl import write_jsonl
from github_monitor.substance_scoring import score_substance
from github_monitor.tier2 import enrich_and_score, load_candidates


def test_score_substance_keeps_real_repo() -> None:
    enriched = score_substance(_candidate(), _substantial_artifacts())

    assert enriched.substance_score >= 4
    assert not enriched.is_rejected
    assert "+2 examples" in enriched.substance_reasons
    assert "+2 multiple meaningful source files" in enriched.substance_reasons


def test_score_substance_rejects_readme_only_repo() -> None:
    enriched = score_substance(
        _candidate(license=None),
        RepoArtifacts(
            readme="Revolutionary demo",
            tree_paths=["README.md"],
            recent_commit_count=1,
        ),
    )

    assert enriched.is_rejected
    assert "README-only" in enriched.rejection_reasons
    assert any("substance_score <" in reason for reason in enriched.rejection_reasons)


def test_score_substance_keeps_strategic_skill_repo_without_install_or_license() -> None:
    candidate = _candidate(
        full_name="anthropics/skills",
        license=None,
        initial_score=37,
        stars=129_000,
        forks=15_000,
        topics=["agent-skills"],
    )
    artifacts = RepoArtifacts(
        readme="# Agent Skills\n\nA public repository for reusable agent skills." + ("A" * 700),
        tree_paths=[
            "README.md",
            "skills/pdf/SKILL.md",
            "skills/pdf/assets/config.json",
            "skills/code/SKILL.md",
            "skills/code/scripts/build.py",
            "skills/data/SKILL.md",
            "skills/data/metadata.yaml",
            "skills/design/SKILL.md",
            "skills/design/examples.md",
            "skills/research/SKILL.md",
            "skills/research/reference.md",
        ],
        has_examples=False,
        has_docs=False,
        has_tests=False,
        has_ci=False,
        has_dockerfile=False,
        has_license_file=False,
        recent_release=False,
        contributor_count=2,
        recent_commit_count=5,
    )

    enriched = score_substance(candidate, artifacts)

    assert not enriched.is_rejected
    assert enriched.substance_score >= 4
    assert "risk: no install instructions" in enriched.substance_reasons
    assert "risk: no license detected" in enriched.substance_reasons
    assert not any("substance_score <" in reason for reason in enriched.rejection_reasons)


def test_enrich_repo_detects_file_signals() -> None:
    artifacts = enrich_repo(FakeGitHubClient(), _candidate())

    assert artifacts.readme is not None
    assert artifacts.has_examples
    assert artifacts.has_docs
    assert artifacts.has_tests
    assert artifacts.has_ci
    assert artifacts.has_dockerfile
    assert artifacts.has_license_file
    assert artifacts.package_files["pyproject.toml"] == "[project]\nname='demo'\n"
    assert artifacts.recent_release
    assert artifacts.contributor_count == 2
    assert artifacts.recent_commit_count == 3


def test_enrich_repo_continues_after_artifact_timeout() -> None:
    messages: list[str] = []

    artifacts = enrich_repo(TimeoutGitHubClient(), _candidate(), progress=messages.append)

    assert artifacts.readme is None
    assert artifacts.tree_paths == []
    assert any("Skipping README" in message for message in messages)
    assert any("Skipping file tree" in message for message in messages)


def test_enrich_and_score_sorts_and_limits() -> None:
    first = _candidate(full_name="acme/first", initial_score=1)
    second = _candidate(full_name="acme/second", initial_score=10)

    enriched = enrich_and_score(FakeGitHubClient(), [first, second], limit=1)

    assert [repo.candidate.full_name for repo in enriched] == ["acme/second"]
    assert not enriched[0].is_rejected


def test_enrich_and_score_filters_excluded_repos() -> None:
    excluded = _candidate(full_name="huggingface/transformers", initial_score=100)
    kept = _candidate(full_name="acme/second", initial_score=10)

    enriched = enrich_and_score(
        FakeGitHubClient(),
        [excluded, kept],
        limit=10,
        excluded_repos={"huggingface/transformers"},
    )

    assert [repo.candidate.full_name for repo in enriched] == ["acme/second"]


def test_enrich_and_score_supports_multiple_workers() -> None:
    candidates = [
        _candidate(full_name="acme/one", initial_score=10),
        _candidate(full_name="acme/two", initial_score=9),
        _candidate(full_name="acme/three", initial_score=8),
    ]

    enriched = enrich_and_score(FakeGitHubClient(), candidates, limit=3, workers=2)

    assert len(enriched) == 3
    assert all(not repo.is_rejected for repo in enriched)


def test_load_candidates_from_tier1_jsonl(tmp_path: Path) -> None:
    path = tmp_path / "candidates.jsonl"
    write_jsonl(path, [_candidate().to_dict()])

    candidates = load_candidates(path)

    assert len(candidates) == 1
    assert candidates[0].full_name == "acme/toolkit"


def test_write_enriched_csv_includes_tier2_columns(tmp_path: Path) -> None:
    enriched = score_substance(_candidate(), _substantial_artifacts())
    path = tmp_path / "enriched.csv"

    write_enriched_csv(path, [enriched])

    text = path.read_text(encoding="utf-8")
    assert "substance_score,is_rejected,substance_reasons,rejection_reasons" in text
    assert "readme_chars,tree_file_count,package_files" in text
    assert "acme/toolkit" in text


class FakeGitHubClient:
    def get_readme(self, full_name: str) -> str:
        return "# Demo\n\nInstall with `pip install demo`.\n\n## Usage\n\n```python\nprint('hi')\n```\n" + ("A" * 1400)

    def get_tree_paths(self, full_name: str, branch: str) -> list[str]:
        return [
            "README.md",
            "LICENSE",
            "pyproject.toml",
            "Dockerfile",
            ".github/workflows/test.yml",
            "examples/basic.py",
            "docs/index.md",
            "tests/test_demo.py",
            "src/demo/__init__.py",
            "src/demo/core.py",
            "src/demo/client.py",
        ]

    def get_file_text(self, full_name: str, path: str, branch: str) -> str:
        return "[project]\nname='demo'\n"

    def get_releases(self, full_name: str, per_page: int = 10) -> list[dict[str, object]]:
        return [{"published_at": "2026-05-01T00:00:00Z"}]

    def get_contributors(self, full_name: str, per_page: int = 10) -> list[dict[str, object]]:
        return [{"login": "a"}, {"login": "b"}]

    def get_recent_commits(self, full_name: str, since_days: int = 30, per_page: int = 30) -> list[dict[str, object]]:
        return [{"sha": "1"}, {"sha": "2"}, {"sha": "3"}]


class TimeoutGitHubClient:
    def get_readme(self, full_name: str, **kwargs: object) -> str:
        raise RuntimeError("GitHub API request failed: timed out")

    def get_tree_paths(self, full_name: str, branch: str, **kwargs: object) -> list[str]:
        raise RuntimeError("GitHub API request failed: timed out")

    def get_releases(self, full_name: str, per_page: int = 10, **kwargs: object) -> list[dict[str, object]]:
        raise RuntimeError("GitHub API request failed: timed out")

    def get_contributors(self, full_name: str, per_page: int = 10, **kwargs: object) -> list[dict[str, object]]:
        raise RuntimeError("GitHub API request failed: timed out")

    def get_recent_commits(
        self,
        full_name: str,
        since_days: int = 30,
        per_page: int = 30,
        **kwargs: object,
    ) -> list[dict[str, object]]:
        raise RuntimeError("GitHub API request failed: timed out")


def _candidate(
    full_name: str = "acme/toolkit",
    license: str | None = "MIT",
    initial_score: float = 5,
    stars: int = 100,
    forks: int = 10,
    topics: list[str] | None = None,
) -> RepoCandidate:
    return RepoCandidate(
        full_name=full_name,
        html_url=f"https://github.com/{full_name}",
        description="Useful AI toolkit",
        created_at="2026-04-01T00:00:00Z",
        updated_at="2026-05-01T00:00:00Z",
        pushed_at="2026-05-01T00:00:00Z",
        stars=stars,
        forks=forks,
        open_issues=2,
        primary_language="Python",
        topics=topics or ["agent"],
        license=license,
        is_fork=False,
        is_archived=False,
        is_mirror=False,
        default_branch="main",
        query_lanes=["ai_agents"],
        initial_score=initial_score,
    )


def _substantial_artifacts() -> RepoArtifacts:
    return RepoArtifacts(
        readme="# Demo\n\npip install demo\n\n## Usage\n\n```python\nprint('hi')\n```\n" + ("A" * 1400),
        tree_paths=[
            "README.md",
            "pyproject.toml",
            "examples/basic.py",
            "docs/index.md",
            "tests/test_demo.py",
            ".github/workflows/test.yml",
            "Dockerfile",
            "src/demo/core.py",
            "src/demo/client.py",
            "src/demo/runner.py",
        ],
        package_files={"pyproject.toml": "[project]\nname='demo'\n"},
        has_examples=True,
        has_docs=True,
        has_tests=True,
        has_ci=True,
        has_dockerfile=True,
        has_license_file=False,
        recent_release=True,
        contributor_count=2,
        recent_commit_count=5,
    )
