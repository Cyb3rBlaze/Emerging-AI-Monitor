from __future__ import annotations

import argparse
import os
from datetime import date
from pathlib import Path

from github_monitor.collectors.github_search import collect_candidates
from github_monitor.config import load_excluded_repos, load_query_lanes
from github_monitor.env import load_dotenv
from github_monitor.github_client import GitHubClient
from github_monitor.openai_client import OpenAIClient
from github_monitor.progress import ConsoleProgress
from github_monitor.reports import (
    write_tier1_report,
    write_tier2_report,
    write_tier3_report,
)
from github_monitor.search_queries import default_since
from github_monitor.storage.csv import (
    write_candidates_csv,
    write_enriched_csv,
    write_reviews_csv,
)
from github_monitor.storage.jsonl import append_jsonl, write_jsonl
from github_monitor.storage.postgres import init_db, sync_jsonl_to_postgres
from github_monitor.tier2 import enrich_and_score, load_candidates
from github_monitor.tier3 import load_enriched_repos, review_repos


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(prog="github-monitor")
    subparsers = parser.add_subparsers(dest="command", required=True)

    collect = subparsers.add_parser(
        "collect", help="Collect Tier 1 GitHub candidates"
    )
    collect.add_argument("--date", default=date.today().isoformat())
    collect.add_argument("--pushed-since")
    collect.add_argument("--created-since")
    collect.add_argument("--config", default="config/query_lanes.yaml")
    collect.add_argument("--exclude-repos", default="config/excluded_repos.txt")
    collect.add_argument("--data-dir", default=os.getenv("DATA_DIR", "data"))
    collect.add_argument(
        "--report-dir", default=os.getenv("REPORT_OUTPUT_DIR", "reports")
    )
    collect.add_argument("--per-page", type=int, default=50)
    collect.add_argument("--max-pages", type=int, default=4)
    collect.add_argument("--github-timeout", type=float, default=15.0)
    collect.add_argument("--github-retries", type=int, default=3)
    collect.add_argument(
        "--quiet", action="store_true", help="Disable progress logging"
    )

    enrich = subparsers.add_parser(
        "enrich", help="Run Tier 2 enrichment and substance scoring"
    )
    enrich.add_argument("--date", default=date.today().isoformat())
    enrich.add_argument("--input")
    enrich.add_argument("--exclude-repos", default="config/excluded_repos.txt")
    enrich.add_argument("--data-dir", default=os.getenv("DATA_DIR", "data"))
    enrich.add_argument(
        "--report-dir", default=os.getenv("REPORT_OUTPUT_DIR", "reports")
    )
    enrich.add_argument("--limit", type=int, default=100)
    enrich.add_argument("--threshold", type=float, default=4.0)
    enrich.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Number of concurrent GitHub enrichment workers",
    )
    enrich.add_argument("--github-timeout", type=float, default=15.0)
    enrich.add_argument("--github-retries", type=int, default=3)
    enrich.add_argument(
        "--quiet", action="store_true", help="Disable progress logging"
    )

    review = subparsers.add_parser(
        "review", help="Run Tier 3 OpenAI LLM review"
    )
    review.add_argument("--date", default=date.today().isoformat())
    review.add_argument("--input")
    review.add_argument("--exclude-repos", default="config/excluded_repos.txt")
    review.add_argument("--profile", default="config/company_stack_profile.md")
    review.add_argument("--data-dir", default=os.getenv("DATA_DIR", "data"))
    review.add_argument(
        "--report-dir", default=os.getenv("REPORT_OUTPUT_DIR", "reports")
    )
    review.add_argument("--limit", type=int, default=25)
    review.add_argument("--include-rejected", action="store_true")
    review.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Number of concurrent OpenAI review workers",
    )
    review.add_argument(
        "--model", default=os.getenv("OPENAI_MODEL", "gpt-5-mini")
    )
    review.add_argument(
        "--quiet", action="store_true", help="Disable progress logging"
    )

    db_init = subparsers.add_parser(
        "db-init", help="Create/update the Postgres schema"
    )
    db_init.add_argument("--database-url", default=os.getenv("DATABASE_URL"))

    db_sync = subparsers.add_parser(
        "db-sync",
        help="Import JSONL pipeline outputs into Postgres with dedupe",
    )
    db_sync.add_argument("--date", default=date.today().isoformat())
    db_sync.add_argument("--input")
    db_sync.add_argument(
        "--stage",
        choices=["candidates", "enriched", "reviews"],
        default="enriched",
    )
    db_sync.add_argument("--data-dir", default=os.getenv("DATA_DIR", "data"))
    db_sync.add_argument("--database-url", default=os.getenv("DATABASE_URL"))

    args = parser.parse_args(argv)
    if args.command == "collect":
        return _collect(args)
    if args.command == "enrich":
        return _enrich(args)
    if args.command == "review":
        return _review(args)
    if args.command == "db-init":
        return _db_init(args)
    if args.command == "db-sync":
        return _db_sync(args)
    return 1


def _collect(args: argparse.Namespace) -> int:
    run_date = date.fromisoformat(args.date)
    pushed_since = args.pushed_since or default_since(run_date)
    progress = ConsoleProgress(enabled=not args.quiet)

    progress(f"Loading query lanes from {args.config}")
    lanes = load_query_lanes(Path(args.config))
    progress(f"Loaded {len(lanes)} query lanes")
    excluded_repos = load_excluded_repos(Path(args.exclude_repos))
    progress(
        f"Loaded {len(excluded_repos)} configured repo exclusions from {args.exclude_repos}"
    )
    github_token = os.getenv("GITHUB_TOKEN")
    client = GitHubClient(
        token=github_token,
        timeout_seconds=args.github_timeout,
        max_retries=args.github_retries,
    )
    _log_github_auth_status(progress, github_token)

    candidates = collect_candidates(
        client,
        lanes,
        run_date=run_date,
        pushed_since=pushed_since,
        created_since=args.created_since,
        per_page=args.per_page,
        max_pages=args.max_pages,
        excluded_repos=excluded_repos,
        progress=progress,
    )

    data_dir = Path(args.data_dir)
    candidate_rows = [candidate.to_dict() for candidate in candidates]
    daily_path = data_dir / "daily_candidates" / f"{args.date}.jsonl"
    csv_path = data_dir / "daily_candidates" / f"{args.date}.csv"
    repos_path = data_dir / "repos.jsonl"
    report_path = Path(args.report_dir) / f"{args.date}.md"

    progress(f"Writing {len(candidate_rows)} candidates to {daily_path}")
    write_jsonl(daily_path, candidate_rows)
    progress(f"Writing CSV with score breakdown to {csv_path}")
    write_candidates_csv(csv_path, candidates)
    progress(f"Appending {len(candidate_rows)} rows to {repos_path}")
    append_jsonl(repos_path, candidate_rows)
    progress(f"Writing Markdown report to {report_path}")
    write_tier1_report(report_path, args.date, candidates)

    print(f"Collected {len(candidates)} candidates")
    print(f"Wrote {daily_path}")
    print(f"Wrote {csv_path}")
    print(f"Wrote {repos_path}")
    print(f"Wrote {report_path}")
    return 0


def _enrich(args: argparse.Namespace) -> int:
    progress = ConsoleProgress(enabled=not args.quiet)
    data_dir = Path(args.data_dir)
    input_path = (
        Path(args.input)
        if args.input
        else data_dir / "daily_candidates" / f"{args.date}.jsonl"
    )

    progress(f"Loading Tier 1 candidates from {input_path}")
    candidates = load_candidates(input_path)
    progress(f"Loaded {len(candidates)} candidates")
    excluded_repos = load_excluded_repos(Path(args.exclude_repos))
    progress(
        f"Loaded {len(excluded_repos)} configured repo exclusions from {args.exclude_repos}"
    )

    github_token = os.getenv("GITHUB_TOKEN")
    client = GitHubClient(
        token=github_token,
        timeout_seconds=args.github_timeout,
        max_retries=args.github_retries,
    )
    _log_github_auth_status(progress, github_token)

    enriched = enrich_and_score(
        client,
        candidates,
        limit=args.limit,
        threshold=args.threshold,
        excluded_repos=excluded_repos,
        workers=args.workers,
        progress=progress,
    )

    rows = [repo.to_dict() for repo in enriched]
    enriched_jsonl = data_dir / "processed" / f"{args.date}_enriched.jsonl"
    enriched_csv = data_dir / "processed" / f"{args.date}_enriched.csv"
    report_path = Path(args.report_dir) / f"{args.date}_tier2.md"

    progress(f"Writing enriched JSONL to {enriched_jsonl}")
    write_jsonl(enriched_jsonl, rows)
    progress(f"Writing enriched CSV to {enriched_csv}")
    write_enriched_csv(enriched_csv, enriched)
    progress(f"Writing Tier 2 report to {report_path}")
    write_tier2_report(report_path, args.date, enriched)

    kept = sum(1 for repo in enriched if not repo.is_rejected)
    print(f"Enriched {len(enriched)} candidates")
    print(f"Kept {kept}; rejected {len(enriched) - kept}")
    print(f"Wrote {enriched_jsonl}")
    print(f"Wrote {enriched_csv}")
    print(f"Wrote {report_path}")
    return 0


def _review(args: argparse.Namespace) -> int:
    progress = ConsoleProgress(enabled=not args.quiet)
    data_dir = Path(args.data_dir)
    input_path = (
        Path(args.input)
        if args.input
        else data_dir / "processed" / f"{args.date}_enriched.jsonl"
    )
    profile_path = Path(args.profile)

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is required. Add it to github_search/.env or your shell environment."
        )

    progress(f"Loading Tier 2 enriched repos from {input_path}")
    repos = load_enriched_repos(input_path)
    progress(f"Loaded {len(repos)} enriched repos")
    excluded_repos = load_excluded_repos(Path(args.exclude_repos))
    progress(
        f"Loaded {len(excluded_repos)} configured repo exclusions from {args.exclude_repos}"
    )
    progress(f"Loading company stack profile from {profile_path}")
    company_stack_profile = profile_path.read_text(encoding="utf-8")
    progress(f"Using OpenAI model {args.model}")

    client = OpenAIClient(api_key=api_key, model=args.model)
    reviews = review_repos(
        client,
        repos,
        company_stack_profile,
        limit=args.limit,
        include_rejected=args.include_rejected,
        excluded_repos=excluded_repos,
        workers=args.workers,
        progress=progress,
    )

    rows = [review.to_dict() for review in reviews]
    review_jsonl = data_dir / "processed" / f"{args.date}_reviews.jsonl"
    review_csv = data_dir / "processed" / f"{args.date}_reviews.csv"
    report_path = Path(args.report_dir) / f"{args.date}_tier3.md"

    progress(f"Writing reviews JSONL to {review_jsonl}")
    write_jsonl(review_jsonl, rows)
    progress(f"Writing reviews CSV to {review_csv}")
    write_reviews_csv(review_csv, reviews)
    progress(f"Writing Tier 3 report to {report_path}")
    write_tier3_report(report_path, args.date, reviews)

    print(f"Reviewed {len(reviews)} repos")
    print(f"Wrote {review_jsonl}")
    print(f"Wrote {review_csv}")
    print(f"Wrote {report_path}")
    return 0


def _log_github_auth_status(
    progress: ConsoleProgress, token: str | None
) -> None:
    if token:
        progress(
            f"Using GitHub token for authenticated API requests ({_mask_token(token)})"
        )
    else:
        progress(
            "No GITHUB_TOKEN found; using unauthenticated GitHub API requests"
        )


def _mask_token(token: str) -> str:
    if len(token) <= 8:
        return "***"
    return f"{token[:4]}...{token[-4:]}"


def _db_init(args: argparse.Namespace) -> int:
    init_db(args.database_url)
    print("Postgres schema is ready")
    return 0


def _db_sync(args: argparse.Namespace) -> int:
    path = (
        Path(args.input)
        if args.input
        else _default_sync_path(Path(args.data_dir), args.date, args.stage)
    )
    count = sync_jsonl_to_postgres(path, args.database_url)
    print(f"Synced {count} rows from {path}")
    return 0


def _default_sync_path(data_dir: Path, run_date: str, stage: str) -> Path:
    if stage == "candidates":
        return data_dir / "daily_candidates" / f"{run_date}.jsonl"
    if stage == "reviews":
        return data_dir / "processed" / f"{run_date}_reviews.jsonl"
    return data_dir / "processed" / f"{run_date}_enriched.jsonl"


if __name__ == "__main__":
    raise SystemExit(main())
