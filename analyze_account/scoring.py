from __future__ import annotations

import math
import re
from collections import Counter
from datetime import datetime, timezone
from typing import Any


AI_TERMS = {
    "ai", "artificial intelligence", "llm", "language model", "model", "models",
    "agent", "agents", "agentic", "reasoning", "inference", "eval", "evals",
    "benchmark", "benchmarks", "alignment", "post-training", "rlhf", "grpo",
    "reinforcement learning", "deep research", "mcp", "tool use", "computer use",
    "coding agent", "browser agent", "multimodal", "token", "transformer",
    "openai", "anthropic", "deepmind", "meta ai", "xai", "arxiv",
}

EMERGING_TECH_TERMS = {
    "startup", "startups", "founder", "founders", "company", "product", "launch",
    "launched", "release", "released", "platform", "api", "sdk", "developer",
    "developers", "devtool", "devtools", "workflow", "automation", "enterprise",
    "infra", "infrastructure", "compute", "gpu", "inference", "serving", "latency",
    "data", "security", "privacy", "browser", "coding", "robotics", "robot",
    "voice", "video", "multimodal", "open source", "oss", "market", "adoption",
    "revenue", "pricing", "customers", "funding", "seed", "series a", "a16z",
}

BREAKTHROUGH_TERMS = {
    "breakthrough", "sota", "state of the art", "new model", "frontier model",
    "benchmark", "eval", "paper", "research", "technical report", "dataset",
    "weights", "agents", "agent", "reasoning", "tool use", "computer use",
    "deep research", "mcp", "rlhf", "grpo", "post-training",
}

QUALITY_TERMS = {
    "paper", "preprint", "arxiv", "github", "repo", "release", "launched",
    "benchmark", "eval", "dataset", "technical report", "blog post", "docs",
    "open source", "weights", "api", "sdk", "inference", "latency",
}

OFF_TOPIC_TERMS = {
    "wedding", "married", "politics", "election", "sports", "football",
    "betting", "crypto airdrop", "giveaway", "follow back", "dating",
}

NETWORK_SEED_BOOST = 12
NETWORK_FOLLOWED_BY_SEED_BOOST = 10

FINAL_WEIGHTS = {
    "relevance": 0.28,
    "network": 0.04,
    "signal": 0.22,
    "posting_frequency": 0.10,
    "engagement_quality": 0.05,
    "source_quality": 0.15,
    "account_size": 0.04,
    "splash": 0.05,
    "penalty": 0.35,
}

ARTIFACT_DOMAINS = {
    "arxiv.org",
    "github.com",
    "huggingface.co",
    "openreview.net",
    "paperswithcode.com",
    "docs.google.com",
    "openai.com",
    "anthropic.com",
    "deepmind.google",
    "ai.google.dev",
    "developers.googleblog.com",
    "microsoft.com",
    "meta.com",
}

ARTIFACT_PATTERNS = (
    r"\barxiv:\d{4}\.\d{4,5}\b",
    r"\bdoi:\s*10\.",
    r"\bgithub\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",
    r"\bhuggingface\.co/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",
)


def _text_blob(profile: dict[str, Any], tweets: list[dict[str, Any]]) -> str:
    parts = [
        profile.get("name", ""),
        profile.get("username", ""),
        profile.get("description", ""),
    ]
    parts.extend(tweet.get("text", "") for tweet in tweets)
    return "\n".join(parts).lower()


def _term_density(text: str, terms: set[str]) -> float:
    if not text.strip():
        return 0.0
    hits = sum(text.count(term) for term in terms)
    approx_words = max(1, len(re.findall(r"\w+", text)))
    return min(1.0, hits / max(6, approx_words / 35))


def _weighted_term_score(text: str, weighted_terms: dict[str, float]) -> float:
    if not text.strip():
        return 0.0
    approx_words = max(1, len(re.findall(r"\w+", text)))
    hits = sum(text.count(term) * weight for term, weight in weighted_terms.items())
    return min(1.0, hits / max(5, approx_words / 45))


def _query_terms(relevance_query: str) -> dict[str, float]:
    terms: dict[str, float] = {}
    stopwords = {
        "identify", "accounts", "account", "that", "consistently", "surface",
        "surfaces", "relevant", "venture", "investing", "signals", "signal",
        "into", "with", "from", "this", "your", "over", "time", "and", "the",
        "for", "such", "like",
    }
    tokens = [
        token
        for token in re.findall(r"[a-z0-9][a-z0-9+.#/-]*", relevance_query.lower())
        if len(token) >= 3 and token not in stopwords
    ]
    for token in tokens:
        terms[token] = max(terms.get(token, 0), 0.75)
    for size, weight in ((2, 1.25), (3, 1.45)):
        for index in range(len(tokens) - size + 1):
            phrase = " ".join(tokens[index : index + size])
            terms[phrase] = max(terms.get(phrase, 0), weight)
    return terms


def _relevance_score(
    profile: dict[str, Any],
    tweets: list[dict[str, Any]],
    relevance_query: str,
) -> float:
    profile_text = " ".join(
        [
            profile.get("name", ""),
            profile.get("username", ""),
            profile.get("description", ""),
        ]
    ).lower()
    tweet_text = "\n".join(tweet.get("text", "") for tweet in tweets).lower()
    full_text = f"{profile_text}\n{tweet_text}"

    core_terms = {term: 1.0 for term in AI_TERMS}
    emerging_terms = {term: 1.15 for term in EMERGING_TECH_TERMS}
    breakthrough_terms = {term: 1.25 for term in BREAKTHROUGH_TERMS}
    query_terms = _query_terms(relevance_query)

    core_score = _weighted_term_score(full_text, core_terms)
    emerging_score = _weighted_term_score(full_text, emerging_terms)
    breakthrough_score = _weighted_term_score(full_text, breakthrough_terms)
    query_score = _weighted_term_score(full_text, query_terms)
    profile_score = _weighted_term_score(profile_text, {**core_terms, **emerging_terms, **query_terms})

    # Require AI relevance as an anchor, then reward emerging-tech and investment-thesis matches.
    anchored_relevance = min(1.0, core_score * 0.55 + min(core_score, emerging_score + breakthrough_score) * 0.45)
    return 100 * (
        0.35 * anchored_relevance
        + 0.25 * emerging_score
        + 0.20 * breakthrough_score
        + 0.15 * query_score
        + 0.05 * profile_score
    )


def _tweet_metrics(tweets: list[dict[str, Any]]) -> dict[str, float]:
    if not tweets:
        return {
            "tweet_count": 0,
            "avg_engagement": 0.0,
            "recent_days_span": 999.0,
            "posts_per_week": 0.0,
            "original_ratio": 0.0,
            "link_ratio": 0.0,
        }

    engagements: list[int] = []
    dates: list[datetime] = []
    originals = 0
    links = 0
    for tweet in tweets:
        metrics = tweet.get("public_metrics", {}) or {}
        engagements.append(
            int(metrics.get("like_count", 0))
            + 2 * int(metrics.get("retweet_count", 0))
            + 2 * int(metrics.get("quote_count", 0))
            + int(metrics.get("reply_count", 0))
            + int(metrics.get("bookmark_count", 0))
        )
        if not tweet.get("referenced_tweets"):
            originals += 1
        if (tweet.get("entities") or {}).get("urls"):
            links += 1
        created_at = tweet.get("created_at")
        if created_at:
            dates.append(datetime.fromisoformat(created_at.replace("Z", "+00:00")))

    newest = max(dates) if dates else datetime.now(timezone.utc)
    oldest = min(dates) if dates else newest
    span_days = max(1.0, (newest - oldest).total_seconds() / 86400)
    return {
        "tweet_count": len(tweets),
        "avg_engagement": sum(engagements) / max(1, len(engagements)),
        "recent_days_span": span_days,
        "days_since_latest": max(0.0, (datetime.now(timezone.utc) - newest).total_seconds() / 86400),
        "posts_per_week": len(tweets) / span_days * 7,
        "original_ratio": originals / max(1, len(tweets)),
        "link_ratio": links / max(1, len(tweets)),
    }


def _expanded_urls(tweet: dict[str, Any]) -> list[str]:
    entities = tweet.get("entities") or {}
    urls = []
    for item in entities.get("urls") or []:
        expanded = item.get("expanded_url") or item.get("unwound_url") or item.get("url")
        if expanded:
            urls.append(expanded.lower())
    return urls


def _quality_verification_score(text: str, tweets: list[dict[str, Any]], metrics: dict[str, float]) -> float:
    artifact_hits = 0
    technical_hits = sum(text.count(term) for term in QUALITY_TERMS)
    for tweet in tweets:
        tweet_text = tweet.get("text", "").lower()
        urls = _expanded_urls(tweet)
        if any(domain in url for domain in ARTIFACT_DOMAINS for url in urls):
            artifact_hits += 1
        if any(re.search(pattern, tweet_text) for pattern in ARTIFACT_PATTERNS):
            artifact_hits += 1

    sample_size = max(1, len(tweets))
    artifact_ratio = min(1.0, artifact_hits / min(sample_size, 8))
    technical_density = min(1.0, technical_hits / max(4, sample_size * 1.5))
    link_ratio = metrics["link_ratio"]

    # Require concrete artifacts for the top band; generic technical wording alone should not max out quality.
    return 100 * (
        0.55 * artifact_ratio
        + 0.25 * min(1.0, link_ratio * 1.5)
        + 0.20 * technical_density
    )


def _score_band(score: float, *, high: float = 70, medium: float = 40) -> str:
    if score >= high:
        return "strong"
    if score >= medium:
        return "moderate"
    return "weak"


def _account_size_score(followers: int) -> float:
    # Log-scaled so large accounts help, but smaller high-signal accounts can still win.
    return min(100.0, 100 * math.log10(max(1, followers)) / math.log10(5_000_000))


def _splash_score(avg_engagement: float) -> float:
    return min(100.0, 100 * math.log1p(max(0.0, avg_engagement)) / math.log1p(5_000))


def _build_reason_text(
    *,
    relevance_score: float,
    network_score: float,
    signal_score: float,
    posting_frequency_score: float,
    engagement_quality_score: float,
    account_size_score: float,
    splash_score: float,
    quality_score: float,
    penalty_score: float,
    posts_per_week: float,
    followed_by_count: int,
    is_seed: bool,
    relevance_query: str,
) -> str:
    reasons = [
        (
            f"{_score_band(relevance_score).title()} AI relevance "
            f"({relevance_score:.0f}/100) against the editable a16z emerging-tech thesis"
        )
    ]

    if quality_score >= 35:
        reasons.append(
            f"{_score_band(quality_score).title()} verified source quality "
            f"({quality_score:.0f}/100), based on concrete artifacts like papers, repos, docs, or official links"
        )
    else:
        reasons.append(
            f"Weak verified source-quality evidence ({quality_score:.0f}/100), so it may need manual review"
        )

    if posting_frequency_score >= 50:
        reasons.append(f"healthy posting cadence (~{posts_per_week:.1f} posts/week in the sample)")
    elif posting_frequency_score > 0:
        reasons.append(f"lighter posting cadence (~{posts_per_week:.1f} posts/week in the sample)")
    else:
        reasons.append("no recent posting signal in the sampled tweets")

    network_parts = []
    if is_seed:
        network_parts.append("seed account")
    if followed_by_count:
        network_parts.append(f"followed by {followed_by_count} seed account(s)")
    if network_parts:
        reasons.append(f"network signal is intentionally modest: {', '.join(network_parts)}")
    else:
        reasons.append("no seed-network boost; ranking is driven by content features")

    reasons.append(
        f"engagement has reduced influence here "
        f"({engagement_quality_score:.0f}/100 normalized engagement; signal {signal_score:.0f}/100)"
    )
    reasons.append(
        f"small account-size/splash boost "
        f"({account_size_score:.0f}/100 size, {splash_score:.0f}/100 average engagement splash)"
    )

    if penalty_score >= 25:
        reasons.append(f"penalized for off-topic/noisy patterns ({penalty_score:.0f}/100)")
    elif penalty_score > 0:
        reasons.append(f"minor noise penalty ({penalty_score:.0f}/100)")
    else:
        reasons.append("no meaningful off-topic penalty")

    return ". ".join(reasons) + "."


def score_candidate(
    profile: dict[str, Any],
    tweets: list[dict[str, Any]],
    seed_usernames: set[str],
    followed_by: list[str],
    relevance_query: str = "",
    previous_score: float | None = None,
) -> dict[str, Any]:
    text = _text_blob(profile, tweets)
    metrics = _tweet_metrics(tweets)
    public_metrics = profile.get("public_metrics", {}) or {}
    followers = int(public_metrics.get("followers_count", 0) or 0)
    username = profile.get("username", "").lower()

    relevance_score = _relevance_score(profile, tweets, relevance_query)
    quality_score = _quality_verification_score(text, tweets, metrics)
    followed_by_count = len(set(followed_by))
    is_seed = username in seed_usernames
    network_score = min(
        100.0,
        NETWORK_FOLLOWED_BY_SEED_BOOST * followed_by_count
        + (NETWORK_SEED_BOOST if is_seed else 0),
    )
    posting_frequency_score = 100 * min(1.0, metrics["posts_per_week"] / 8)
    if metrics.get("days_since_latest", 999) > 14:
        posting_frequency_score *= 0.35

    engagement_rate = metrics["avg_engagement"] / max(100.0, followers)
    engagement_quality_score = min(100.0, 100 * math.log1p(engagement_rate * 200) / math.log1p(20))
    account_size_score = _account_size_score(followers)
    splash_score = _splash_score(metrics["avg_engagement"])
    signal_score = 0.45 * engagement_quality_score + 45 * metrics["original_ratio"]

    penalty_score = 100 * _term_density(text, OFF_TOPIC_TERMS)
    if metrics["original_ratio"] < 0.25:
        penalty_score += 15
    if metrics["tweet_count"] == 0:
        penalty_score += 25

    final_score = (
        FINAL_WEIGHTS["relevance"] * relevance_score
        + FINAL_WEIGHTS["network"] * network_score
        + FINAL_WEIGHTS["signal"] * signal_score
        + FINAL_WEIGHTS["posting_frequency"] * posting_frequency_score
        + FINAL_WEIGHTS["engagement_quality"] * engagement_quality_score
        + FINAL_WEIGHTS["source_quality"] * quality_score
        + FINAL_WEIGHTS["account_size"] * account_size_score
        + FINAL_WEIGHTS["splash"] * splash_score
        - FINAL_WEIGHTS["penalty"] * penalty_score
    )
    final_score = round(max(0.0, min(100.0, final_score)), 2)

    trend = None if previous_score is None else round(final_score - previous_score, 2)
    reason = _build_reason_text(
        relevance_score=relevance_score,
        network_score=network_score,
        signal_score=signal_score,
        posting_frequency_score=posting_frequency_score,
        engagement_quality_score=engagement_quality_score,
        account_size_score=account_size_score,
        splash_score=splash_score,
        quality_score=quality_score,
        penalty_score=penalty_score,
        posts_per_week=metrics["posts_per_week"],
        followed_by_count=followed_by_count,
        is_seed=is_seed,
        relevance_query=relevance_query,
    )

    return {
        "username": profile.get("username"),
        "display_name": profile.get("name"),
        "user_id": profile.get("id"),
        "description": profile.get("description", ""),
        "followers": followers,
        "following": int(public_metrics.get("following_count", 0) or 0),
        "tweet_count_sampled": metrics["tweet_count"],
        "posts_per_week_estimate": round(metrics["posts_per_week"], 2),
        "followed_by_seed_count": followed_by_count,
        "followed_by_seeds": sorted(set(followed_by)),
        "final_score": final_score,
        "score_trend": trend,
        "relevance_score": round(relevance_score, 2),
        "network_score": round(network_score, 2),
        "signal_score": round(signal_score, 2),
        "posting_frequency_score": round(posting_frequency_score, 2),
        "engagement_quality_score": round(engagement_quality_score, 2),
        "account_size_score": round(account_size_score, 2),
        "splash_score": round(splash_score, 2),
        "source_quality_score": round(quality_score, 2),
        "penalty_score": round(penalty_score, 2),
        "recommended_keywords": recommend_keywords(text),
        "relevance_query": relevance_query,
        "reason": reason,
    }


def recommend_keywords(text: str) -> str:
    counts = Counter()
    for term in AI_TERMS:
        if term in text:
            counts[term] += text.count(term)
    preferred = [term for term, _ in counts.most_common(8)]
    if not preferred:
        preferred = ["AI", "agent", "model", "reasoning"]
    return " OR ".join(f'"{term}"' if " " in term or "-" in term else term for term in preferred)
