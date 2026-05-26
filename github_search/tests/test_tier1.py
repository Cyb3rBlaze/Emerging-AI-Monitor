from __future__ import annotations

from datetime import date

from github_monitor.cli import _mask_token
from github_monitor.collectors.github_search import collect_candidates, repo_from_api
from github_monitor.config import load_excluded_repos, load_query_lanes, normalize_repo_name
from github_monitor.models import QueryLane
from github_monitor.progress import ConsoleProgress
from github_monitor.search_queries import build_search_query, build_term_search_query
from github_monitor.storage.csv import write_candidates_csv


def test_load_query_lanes() -> None:
    lanes = load_query_lanes(__import__("pathlib").Path("config/query_lanes.yaml"))

    assert lanes[0].name == "ai_agents"
    assert '"ai agent"' in lanes[0].terms
    assert lanes[0].min_stars == 5


def test_load_excluded_repos(tmp_path: object) -> None:
    path = tmp_path / "excluded_repos.txt"  # type: ignore[operator]
    path.write_text(
        "# known repo\n"
        "HuggingFace/Transformers\n"
        "https://github.com/vllm-project/vllm\n"
        "github.com/google-gemini/gemini-cli\n"
        "\n",
        encoding="utf-8",
    )

    excluded = load_excluded_repos(path)

    assert excluded == {
        "huggingface/transformers",
        "vllm-project/vllm",
        "google-gemini/gemini-cli",
    }


def test_normalize_repo_name_accepts_github_urls() -> None:
    assert normalize_repo_name("https://github.com/pandas-dev/pandas") == "pandas-dev/pandas"
    assert normalize_repo_name("github.com/google-gemini/gemini-cli") == "google-gemini/gemini-cli"
    assert normalize_repo_name("ollama/ollama") == "ollama/ollama"


def test_build_search_query() -> None:
    lane = QueryLane(name="agents", terms=["agent", '"tool calling"'], min_stars=5)

    query = build_search_query(lane, pushed_since="2026-04-01", created_since="2026-04-01")

    assert '(agent OR "tool calling")' in query
    assert "created:>=2026-04-01" in query
    assert "pushed:>=2026-04-01" in query
    assert "stars:>=5" in query
    assert "NOT is:fork" in query
    assert "NOT is:archived" in query


def test_build_term_search_query_avoids_boolean_operator_limit() -> None:
    query = build_term_search_query('"tool calling"', 5, pushed_since="2026-04-01")

    assert query == '"tool calling" pushed:>=2026-04-01 stars:>=5 fork:false archived:false'
    assert " OR " not in query
    assert " NOT " not in query


def test_repo_from_api_maps_required_metadata() -> None:
    candidate = repo_from_api(_repo("acme/toolkit"), "ai_agents", "2026-05-06")

    assert candidate.full_name == "acme/toolkit"
    assert candidate.html_url == "https://github.com/acme/toolkit"
    assert candidate.stars == 42
    assert candidate.forks == 7
    assert candidate.license == "MIT"
    assert candidate.query_lanes == ["ai_agents"]


def test_collect_candidates_dedupes_and_rejects_forks() -> None:
    class FakeClient:
        queries: list[str]

        def __init__(self) -> None:
            self.queries = []

        def search_repositories(self, query: str, **kwargs: object) -> list[dict[str, object]]:
            self.queries.append(query)
            return [_repo("acme/toolkit"), _repo("acme/toolkit"), _repo("fork/noise", fork=True)]

    client = FakeClient()
    candidates = collect_candidates(
        client,  # type: ignore[arg-type]
        [QueryLane(name="ai_agents", terms=["agent", "llm"], min_stars=5)],
        run_date=date(2026, 5, 6),
        pushed_since="2026-04-06",
    )

    assert [candidate.full_name for candidate in candidates] == ["acme/toolkit"]
    assert candidates[0].initial_score > 0
    assert candidates[0].star_score > 0
    assert candidates[0].fork_score > 0
    assert candidates[0].recent_activity_bonus > 0
    assert candidates[0].topic_match_bonus == 1.0
    assert candidates[0].penalty_score == 0.0
    assert client.queries == [
        "agent pushed:>=2026-04-06 stars:>=5 fork:false archived:false",
        "llm pushed:>=2026-04-06 stars:>=5 fork:false archived:false",
    ]


def test_collect_candidates_excludes_configured_repos() -> None:
    class FakeClient:
        def search_repositories(self, query: str, **kwargs: object) -> list[dict[str, object]]:
            return [_repo("huggingface/transformers"), _repo("acme/toolkit")]

    messages: list[str] = []
    candidates = collect_candidates(
        FakeClient(),  # type: ignore[arg-type]
        [QueryLane(name="ai_agents", terms=["agent"], min_stars=5)],
        run_date=date(2026, 5, 6),
        pushed_since="2026-04-06",
        excluded_repos={"huggingface/transformers"},
        progress=messages.append,
    )

    assert [candidate.full_name for candidate in candidates] == ["acme/toolkit"]
    assert any("Excluded configured repo: huggingface/transformers" in message for message in messages)


def test_write_candidates_csv_includes_score_breakdown(tmp_path: object) -> None:
    class FakeClient:
        def search_repositories(self, query: str, **kwargs: object) -> list[dict[str, object]]:
            return [_repo("acme/toolkit")]

    candidates = collect_candidates(
        FakeClient(),  # type: ignore[arg-type]
        [QueryLane(name="ai_agents", terms=["agent"], min_stars=5)],
        run_date=date(2026, 5, 6),
        pushed_since="2026-04-06",
    )
    path = tmp_path / "candidates.csv"  # type: ignore[operator]

    write_candidates_csv(path, candidates)

    text = path.read_text(encoding="utf-8")
    assert "full_name,html_url,description" in text
    assert "star_score,fork_score,recent_activity_bonus,topic_match_bonus,penalty_score,initial_score" in text
    assert "acme/toolkit" in text


def test_collect_candidates_emits_progress_messages() -> None:
    class FakeClient:
        def search_repositories(self, query: str, **kwargs: object) -> list[dict[str, object]]:
            progress = kwargs["progress"]
            progress("fake page progress")  # type: ignore[operator]
            return [_repo("acme/toolkit")]

    messages: list[str] = []

    collect_candidates(
        FakeClient(),  # type: ignore[arg-type]
        [QueryLane(name="ai_agents", terms=["agent"], min_stars=5)],
        run_date=date(2026, 5, 6),
        pushed_since="2026-04-06",
        progress=messages.append,
    )

    assert "Starting Tier 1 collection" in messages[0]
    assert any("fake page progress" in message for message in messages)
    assert any("Collection complete" in message for message in messages)


def test_console_progress_can_be_disabled(capsys: object) -> None:
    progress = ConsoleProgress(enabled=False)

    progress("hidden")

    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert captured.err == ""


def test_mask_token_keeps_secret_safe() -> None:
    assert _mask_token("ghp_1234567890abcdef") == "ghp_...cdef"
    assert _mask_token("short") == "***"


def _repo(full_name: str, fork: bool = False) -> dict[str, object]:
    return {
        "full_name": full_name,
        "html_url": f"https://github.com/{full_name}",
        "description": "Useful AI agent toolkit",
        "created_at": "2026-04-10T00:00:00Z",
        "updated_at": "2026-05-05T00:00:00Z",
        "pushed_at": "2026-05-05T00:00:00Z",
        "stargazers_count": 42,
        "forks_count": 7,
        "open_issues_count": 3,
        "language": "Python",
        "topics": ["agent", "llm"],
        "license": {"spdx_id": "MIT"},
        "fork": fork,
        "archived": False,
        "mirror_url": None,
        "default_branch": "main",
    }
