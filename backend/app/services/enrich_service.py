import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.finding import Finding
from app.models.raw_item import RawItem
from app.services.normalization import _normalize_tweet
from app.services.x_connector import XClient

logger = logging.getLogger(__name__)

MAX_DOCS_PER_FINDING = 10


STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "will",
    "would", "could", "should", "may", "might", "can", "shall",
    "for", "and", "but", "or", "nor", "not", "so", "yet", "both",
    "to", "of", "in", "on", "at", "by", "with", "from", "into",
    "about", "as", "that", "this", "it", "its", "new", "more",
    "than", "how", "what", "when", "where", "who", "which",
    "shows", "reveals", "announces", "launches", "releases",
    "enables", "promises", "achieves", "demonstrates", "highlights",
    "without", "using", "through", "across", "between",
    "advanced", "major", "significant", "breakthrough", "frontier",
    "capabilities", "potential", "represents", "approach",
    "important", "critical", "novel", "key", "first",
}


def _is_proper_noun(word: str) -> bool:
    """Check if word looks like a proper noun or technical term."""
    return word[0].isupper() or any(c.isdigit() for c in word) or "-" in word


def _build_search_queries(finding: Finding) -> list[str]:
    """Build targeted search queries from the finding title.
    Prioritizes proper nouns and technical terms.
    """
    title = finding.title

    # Clean up
    for char in ['"', "'", "#", "@", "(", ")", "[", "]"]:
        title = title.replace(char, "")

    words = title.split()

    # Extract proper nouns / technical terms (capitalized, numbers, hyphens)
    proper_nouns = [
        w.rstrip(":,;.") for w in words
        if _is_proper_noun(w) and w.lower() not in STOPWORDS and len(w) > 1
    ]

    # Extract remaining meaningful words
    other_words = [
        w.rstrip(":,;.") for w in words
        if not _is_proper_noun(w) and w.lower() not in STOPWORDS and len(w) > 3
    ]

    queries = []

    # Query 1: proper nouns together (most specific, e.g. "Qwen3.5-Omni multimodal")
    if len(proper_nouns) >= 2:
        queries.append(" ".join(proper_nouns[:4]))

    # Query 2: first proper noun + first meaningful word
    if proper_nouns and other_words:
        queries.append(f"{proper_nouns[0]} {other_words[0]}")

    # Query 3: just the first proper noun (broadest useful query)
    if proper_nouns:
        queries.append(proper_nouns[0])

    # Fallback: first two meaningful words as AND
    if not queries and len(other_words) >= 2:
        queries.append(f"{other_words[0]} {other_words[1]}")

    # Last resort
    if not queries:
        all_meaningful = proper_nouns + other_words
        if all_meaningful:
            queries.append(all_meaningful[0])

    return queries


async def enrich_finding_docs(
    finding: Finding, db: AsyncSession
) -> int:
    """Search X for additional tweets related to a finding.
    Returns count of new documents added.
    """
    current_doc_count = len(finding.documents)
    if current_doc_count >= MAX_DOCS_PER_FINDING:
        logger.info(
            f"[ENRICH] '{finding.title}' already has "
            f"{current_doc_count} docs, skipping"
        )
        return 0

    slots = MAX_DOCS_PER_FINDING - current_doc_count
    queries = _build_search_queries(finding)
    logger.info(
        f"[ENRICH] Searching for {slots} more docs with "
        f"{len(queries)} queries: {queries}"
    )

    # Get existing tweet IDs to avoid duplicates
    existing_tweet_ids: set[str] = set()
    for doc in finding.documents:
        tweet_id = (doc.metadata_ or {}).get("tweet_id")
        if not tweet_id and doc.url:
            parts = doc.url.rstrip("/").split("/")
            if len(parts) >= 2 and parts[-2] == "status":
                tweet_id = parts[-1]
        if tweet_id:
            existing_tweet_ids.add(tweet_id)

    client = XClient()
    try:
        all_tweets: list[dict] = []
        seen_ids: set[str] = set(existing_tweet_ids)

        # Try each query, collect tweets
        for query in queries:
            if len(all_tweets) >= slots:
                break
            remaining = slots - len(all_tweets)
            try:
                logger.info(f"[ENRICH] Trying: \"{query}\"")
                tweets = await client.search_recent(
                    query,
                    max_results=min(remaining * 3, 100),
                )
                new_count = 0
                for tweet in tweets:
                    if tweet["id"] not in seen_ids:
                        seen_ids.add(tweet["id"])
                        all_tweets.append(tweet)
                        new_count += 1
                logger.info(
                    f"[ENRICH] Got {len(tweets)} results, "
                    f"{new_count} new"
                )
            except Exception as e:
                logger.warning(f"[ENRICH] Query failed: {e}")

        # Sort by engagement (likes) descending, take top N
        all_tweets.sort(
            key=lambda t: t.get("public_metrics", {}).get(
                "like_count", 0
            ),
            reverse=True,
        )
        all_tweets = all_tweets[:slots]

        logger.info(
            f"[ENRICH] Found {len(all_tweets)} new tweets"
        )

        # Need a source_id — use the first linked doc's source, or
        # fall back to any source in the group
        source_id = None
        if finding.documents:
            source_id = finding.documents[0].source_id
        if not source_id:
            from app.models.source import Source
            src_result = await db.execute(
                select(Source).where(
                    Source.source_group_id == finding.source_group_id
                ).limit(1)
            )
            src = src_result.scalar_one_or_none()
            if src:
                source_id = src.id
        if not source_id:
            logger.warning("[ENRICH] No source found to attach docs")
            return 0

        added = 0
        for tweet in all_tweets:
            # Check if raw item already exists
            existing = await db.execute(
                select(RawItem).where(
                    RawItem.external_id == tweet["id"]
                )
            )
            raw_item = existing.scalar_one_or_none()

            if not raw_item:
                raw_item = RawItem(
                    source_id=source_id,
                    external_id=tweet["id"],
                    source_type="x",
                    payload=tweet,
                )
                db.add(raw_item)
                await db.flush()

            # Check if document already exists for this raw item
            existing_doc = await db.execute(
                select(Document).where(
                    Document.raw_item_id == raw_item.id
                )
            )
            doc = existing_doc.scalar_one_or_none()

            if not doc:
                doc = _normalize_tweet(raw_item)
                doc.source_id = source_id
                db.add(doc)
                await db.flush()

            # Link to finding
            if doc not in finding.documents:
                finding.documents.append(doc)
                added += 1

        await db.flush()
        logger.info(
            f"[ENRICH] Added {added} docs to "
            f"'{finding.title}'"
        )
        return added
    finally:
        await client.close()
