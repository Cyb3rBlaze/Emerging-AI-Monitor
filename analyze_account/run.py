from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import OUTPUT_DIR, RAW_DIR, ROOT, ensure_dirs, load_settings
from export_sources import candidate_to_source
from io_utils import read_json, read_seed_usernames, write_json
from openai_review import review_candidate
from progress import Progress, log
from scoring import score_candidate
from x_client import XApiError, XClient


PROFILES_PATH = RAW_DIR / "profiles.json"
TWEETS_PATH = RAW_DIR / "tweets.json"
GRAPH_PATH = RAW_DIR / "following_graph.json"
RANKED_JSON_PATH = OUTPUT_DIR / "ranked_accounts.json"
RANKED_CSV_PATH = OUTPUT_DIR / "ranked_accounts.csv"
REVIEWED_JSON_PATH = OUTPUT_DIR / "reviewed_accounts.json"
PROPOSED_SOURCES_PATH = OUTPUT_DIR / "proposed_sources.json"


def _save_ranked_csv(rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    fields = [
        "rank", "username", "display_name", "final_score", "score_trend",
        "relevance_score", "network_score", "signal_score",
        "posting_frequency_score", "engagement_quality_score",
        "account_size_score", "splash_score",
        "source_quality_score", "penalty_score", "followers",
        "posts_per_week_estimate", "followed_by_seed_count",
        "recommended_keywords", "relevance_query", "reason",
    ]
    with RANKED_CSV_PATH.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for rank, row in enumerate(rows, start=1):
            writer.writerow({"rank": rank, **{field: row.get(field) for field in fields if field != "rank"}})


def _previous_scores() -> dict[str, float]:
    existing = read_json(RANKED_JSON_PATH, [])
    return {
        str(row.get("username", "")).lower(): float(row.get("final_score", 0))
        for row in existing
        if row.get("username")
    }


def collect(args: argparse.Namespace) -> None:
    ensure_dirs()
    settings = load_settings()
    seeds = read_seed_usernames(ROOT / "seeds.txt")
    seed_set = {seed.lower() for seed in seeds}
    profiles: dict[str, dict[str, Any]] = read_json(PROFILES_PATH, {})
    tweets_by_username: dict[str, list[dict[str, Any]]] = read_json(TWEETS_PATH, {})
    graph: dict[str, list[str]] = read_json(GRAPH_PATH, {})
    followed_by: dict[str, set[str]] = defaultdict(set)

    log(
        "Collecting accounts "
        f"(seeds={len(seeds)}, cached_profiles={len(profiles)}, "
        f"cached_tweet_sets={len(tweets_by_username)}, max_candidates={args.max_candidates})"
    )
    client = XClient(settings.x_bearer_token)
    try:
        seed_progress = Progress("Seeds", len(seeds))
        for index, seed in enumerate(seeds, start=1):
            seed_progress.update(index, f"@{seed}")
            profile = profiles.get(seed.lower())
            if not profile:
                log(f"Looking up seed profile @{seed}")
                profile = client.lookup_user(seed)
                if not profile:
                    log(f"Seed profile not found @{seed}")
                    continue
                profiles[profile["username"].lower()] = profile
            username = profile["username"].lower()
            if args.refresh_tweets or username not in tweets_by_username:
                log(f"Fetching recent tweets for seed @{username}")
                tweets_by_username[username] = client.get_user_tweets(
                    profile["id"],
                    max_results=args.tweets_per_account,
                )
                log(f"Fetched {len(tweets_by_username[username])} tweets for seed @{username}")

            if args.max_following_per_seed > 0 and (args.refresh_graph or username not in graph):
                try:
                    log(f"Fetching following graph for @{username} (limit={args.max_following_per_seed})")
                    follows = client.get_following(profile["id"], max_results=args.max_following_per_seed)
                except XApiError as exc:
                    log(f"Skipping following graph for @{username}: {exc}")
                    follows = []
                graph[username] = [follow["username"].lower() for follow in follows if follow.get("username")]
                for follow in follows:
                    if follow.get("username"):
                        profiles[follow["username"].lower()] = follow
                log(f"Discovered {len(graph[username])} followed accounts from @{username}")

            for candidate_username in graph.get(username, []):
                followed_by[candidate_username].add(username)
        seed_progress.finish("seed pass complete")

        candidates = sorted(set(profiles) | seed_set)
        candidate_slice = candidates[: args.max_candidates]
        log(f"Fetching candidate tweet samples (candidates={len(candidate_slice)})")
        candidate_progress = Progress("Tweets", len(candidate_slice))
        for index, username in enumerate(candidate_slice, start=1):
            candidate_progress.update(index, f"@{username}")
            profile = profiles.get(username)
            if not profile:
                continue
            if args.refresh_tweets or username not in tweets_by_username:
                try:
                    log(f"Fetching recent tweets for candidate @{username}")
                    tweets_by_username[username] = client.get_user_tweets(
                        profile["id"],
                        max_results=args.tweets_per_account,
                    )
                    log(f"Fetched {len(tweets_by_username[username])} tweets for candidate @{username}")
                except XApiError as exc:
                    log(f"Skipping tweets for @{username}: {exc}")
                    tweets_by_username[username] = []
        candidate_progress.finish("tweet sampling complete")
    finally:
        client.close()

    log("Writing raw collection cache")
    write_json(PROFILES_PATH, profiles)
    write_json(TWEETS_PATH, tweets_by_username)
    write_json(GRAPH_PATH, graph)
    write_json(
        RAW_DIR / "run_meta.json",
        {
            "last_collected_at": datetime.now(timezone.utc).isoformat(),
            "seed_count": len(seeds),
            "profile_count": len(profiles),
            "tweet_profile_count": len(tweets_by_username),
        },
    )
    log(
        "Collection complete "
        f"(profiles={len(profiles)}, tweet_sets={len(tweets_by_username)}, graph_seeds={len(graph)})"
    )


def rank(args: argparse.Namespace) -> None:
    collect(args)
    log("Loading collection cache for scoring")
    settings = load_settings()
    seeds = read_seed_usernames(ROOT / "seeds.txt")
    seed_set = {seed.lower() for seed in seeds}
    profiles: dict[str, dict[str, Any]] = read_json(PROFILES_PATH, {})
    tweets_by_username: dict[str, list[dict[str, Any]]] = read_json(TWEETS_PATH, {})
    graph: dict[str, list[str]] = read_json(GRAPH_PATH, {})
    previous = _previous_scores()

    followed_by: dict[str, list[str]] = defaultdict(list)
    for seed_username, follows in graph.items():
        for candidate in follows:
            followed_by[candidate.lower()].append(seed_username.lower())

    rows = []
    scoring_items = list(profiles.items())
    scoring_progress = Progress("Scoring", len(scoring_items))
    for index, (username, profile) in enumerate(scoring_items, start=1):
        scoring_progress.update(index, f"@{username}")
        row = score_candidate(
            profile,
            tweets_by_username.get(username, []),
            seed_set,
            followed_by.get(username, []),
            relevance_query=settings.relevance_query,
            previous_score=previous.get(username),
        )
        rows.append(row)
    scoring_progress.finish("scoring complete")

    rows.sort(key=lambda row: row["final_score"], reverse=True)
    rows = rows[: args.max_candidates]
    log("Writing ranked outputs")
    write_json(RANKED_JSON_PATH, rows)
    _save_ranked_csv(rows)
    log(f"Wrote {len(rows)} ranked accounts to {RANKED_CSV_PATH}")


def review(args: argparse.Namespace) -> None:
    settings = load_settings()
    ranked = read_json(RANKED_JSON_PATH, [])
    tweets_by_username: dict[str, list[dict[str, Any]]] = read_json(TWEETS_PATH, {})
    reviewed = []
    review_slice = ranked[: args.top_n]
    log(f"Reviewing top accounts with OpenAI (top_n={len(review_slice)}, model={settings.openai_review_model})")
    review_progress = Progress("Review", len(review_slice))
    for index, candidate in enumerate(review_slice, start=1):
        username = candidate["username"].lower()
        review_progress.update(index, f"@{username}")
        result = review_candidate(
            candidate,
            tweets_by_username.get(username, []),
            settings.openai_api_key,
            settings.openai_review_model,
            settings.relevance_query,
        )
        merged = {
            **candidate,
            "review_decision": result.get("decision"),
            "review_confidence": result.get("confidence"),
            "review_reason": result.get("reason"),
            "review_suggested_keywords": result.get("suggested_keywords"),
        }
        reviewed.append(merged)
        log(f"Reviewed @{candidate['username']}: {merged['review_decision']} ({merged['review_confidence']})")
    review_progress.finish("review complete")
    log("Writing review output")
    write_json(REVIEWED_JSON_PATH, reviewed)


def export(args: argparse.Namespace) -> None:
    reviewed_rows = read_json(REVIEWED_JSON_PATH, None)
    source_name = REVIEWED_JSON_PATH if reviewed_rows else RANKED_JSON_PATH
    source_rows = reviewed_rows or read_json(RANKED_JSON_PATH, [])
    accepted = []
    log(
        "Exporting proposed sources "
        f"(input={source_name.name}, input_rows={len(source_rows)}, "
        f"top_n={args.top_n}, min_score={args.min_score})"
    )
    export_progress = Progress("Export", len(source_rows))
    processed = 0
    for index, row in enumerate(source_rows, start=1):
        processed = index
        export_progress.update(index, f"@{row.get('username', '?')}")
        if row.get("review_decision") == "skip":
            continue
        if float(row.get("final_score", 0)) < args.min_score:
            continue
        accepted.append(candidate_to_source(row, max_total=args.max_total))
        if len(accepted) >= args.top_n:
            break
    export_progress.update(processed, "export complete")
    print()
    write_json(PROPOSED_SOURCES_PATH, accepted)
    log(f"Wrote {len(accepted)} proposed sources to {PROPOSED_SOURCES_PATH}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Discover and rank high-signal X accounts.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    def add_collect_args(p: argparse.ArgumentParser) -> None:
        p.add_argument("--max-following-per-seed", type=int, default=100)
        p.add_argument("--max-candidates", type=int, default=250)
        p.add_argument("--tweets-per-account", type=int, default=30)
        p.add_argument("--refresh-tweets", action="store_true")
        p.add_argument("--refresh-graph", action="store_true")

    collect_parser = subparsers.add_parser("collect")
    add_collect_args(collect_parser)
    collect_parser.set_defaults(func=collect)

    rank_parser = subparsers.add_parser("rank")
    add_collect_args(rank_parser)
    rank_parser.set_defaults(func=rank)

    review_parser = subparsers.add_parser("review")
    review_parser.add_argument("--top-n", type=int, default=50)
    review_parser.set_defaults(func=review)

    export_parser = subparsers.add_parser("export")
    export_parser.add_argument("--top-n", type=int, default=50)
    export_parser.add_argument("--min-score", type=float, default=35)
    export_parser.add_argument("--max-total", type=int, default=40)
    export_parser.set_defaults(func=export)

    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
