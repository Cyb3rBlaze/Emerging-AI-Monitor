import logging
import re
from typing import Any
from xml.etree import ElementTree

import httpx

logger = logging.getLogger(__name__)

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
WHITESPACE_RE = re.compile(r"\s+")
ARXIV_FIELD_RE = re.compile(r"\b(?:ti|au|abs|co|jr|cat|rn|id|all):", re.IGNORECASE)
NATURAL_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+_-]*")
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "in", "into", "is", "of", "on", "or", "that", "the", "to", "with",
}

DEFAULT_ARXIV_CATEGORIES = ["cs.AI", "cs.LG", "cs.CL", "cs.RO", "stat.ML"]


def _clean_text(value: str | None) -> str | None:
    if not value:
        return None
    return WHITESPACE_RE.sub(" ", value).strip()


def normalize_categories(categories: list[str] | str | None) -> list[str]:
    if categories is None:
        return []
    if isinstance(categories, str):
        values = categories.split(",")
    else:
        values = categories
    cleaned: list[str] = []
    for value in values:
        cat = _clean_text(value)
        if cat and cat not in cleaned:
            cleaned.append(cat)
    return cleaned


def resolve_query_mode(raw_query: str, explicit_mode: str | None = None) -> str:
    if explicit_mode in {"natural", "manual"}:
        return explicit_mode
    return "manual" if ARXIV_FIELD_RE.search(raw_query) else "natural"


def _quote_term(term: str) -> str:
    cleaned = term.replace('"', "").strip()
    if not cleaned:
        return ""
    if re.search(r"\s", cleaned):
        return f'"{cleaned}"'
    return cleaned


def _build_category_clause(categories: list[str]) -> str:
    if not categories:
        return ""
    return "(" + " OR ".join(f"cat:{cat}" for cat in categories) + ")"


def _tokenize_natural_query(raw_query: str) -> list[str]:
    tokens = []
    for token in NATURAL_TOKEN_RE.findall(raw_query.lower()):
        if token in STOPWORDS or len(token) < 3:
            continue
        if token not in tokens:
            tokens.append(token)
    return tokens


def build_arxiv_search_query(
    raw_query: str,
    *,
    query_mode: str | None = None,
    categories: list[str] | str | None = None,
) -> dict[str, Any]:
    cleaned_query = _clean_text(raw_query) or ""
    cleaned_categories = normalize_categories(categories)
    resolved_mode = resolve_query_mode(cleaned_query, query_mode)

    if resolved_mode == "manual":
        built_query = cleaned_query
    else:
        phrase = _quote_term(cleaned_query)
        tokens = _tokenize_natural_query(cleaned_query)
        phrase_clause = f"(ti:{phrase} OR abs:{phrase} OR all:{phrase})" if phrase else ""
        token_clause = ""
        if tokens:
            token_clause = "(" + " AND ".join(f'all:"{token}"' for token in tokens[:6]) + ")"

        if phrase_clause and token_clause and token_clause != phrase_clause:
            built_query = f"({phrase_clause} OR {token_clause})"
        else:
            built_query = phrase_clause or token_clause or cleaned_query

    category_clause = _build_category_clause(cleaned_categories)
    if category_clause:
        built_query = f"({built_query}) AND {category_clause}" if built_query else category_clause

    return {
        "raw_query": cleaned_query,
        "query_mode": resolved_mode,
        "categories": cleaned_categories,
        "built_query": built_query,
    }


class ArxivClient:
    BASE_URL = "https://export.arxiv.org"

    def __init__(self):
        self._client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers={"User-Agent": "Emerging-AI-Monitor/0.1"},
            timeout=60.0,
        )

    async def close(self):
        await self._client.aclose()

    async def search(
        self,
        query: str,
        *,
        max_results: int = 100,
        sort_by: str = "submittedDate",
        sort_order: str = "descending",
    ) -> list[dict[str, Any]]:
        resp = await self._client.get(
            "/api/query",
            params={
                "search_query": query,
                "start": 0,
                "max_results": min(max_results, 100),
                "sortBy": sort_by,
                "sortOrder": sort_order,
            },
        )
        if resp.is_error:
            logger.warning("arXiv API request failed: %s; body=%s", resp.status_code, resp.text[:500])
        resp.raise_for_status()
        return self._parse_feed(resp.text)

    def _parse_feed(self, xml_text: str) -> list[dict[str, Any]]:
        root = ElementTree.fromstring(xml_text)
        entries: list[dict[str, Any]] = []

        for entry in root.findall("atom:entry", ATOM_NS):
            id_url = entry.findtext("atom:id", default="", namespaces=ATOM_NS)
            raw_id = id_url.rsplit("/abs/", 1)[-1] if "/abs/" in id_url else id_url
            title = _clean_text(entry.findtext("atom:title", default="", namespaces=ATOM_NS)) or ""
            summary = _clean_text(entry.findtext("atom:summary", default="", namespaces=ATOM_NS)) or ""
            published = entry.findtext("atom:published", default=None, namespaces=ATOM_NS)
            updated = entry.findtext("atom:updated", default=None, namespaces=ATOM_NS)

            authors = [
                _clean_text(author.findtext("atom:name", default="", namespaces=ATOM_NS)) or ""
                for author in entry.findall("atom:author", ATOM_NS)
            ]
            authors = [author for author in authors if author]

            categories = [
                category.attrib.get("term", "")
                for category in entry.findall("atom:category", ATOM_NS)
                if category.attrib.get("term")
            ]

            pdf_url = None
            for link in entry.findall("atom:link", ATOM_NS):
                if link.attrib.get("title") == "pdf" or link.attrib.get("type") == "application/pdf":
                    pdf_url = link.attrib.get("href")
                    break

            entries.append(
                {
                    "id": raw_id,
                    "id_url": id_url.replace("http://", "https://"),
                    "title": title,
                    "summary": summary,
                    "published": published,
                    "updated": updated,
                    "authors": authors,
                    "categories": categories,
                    "primary_category": (
                        entry.find("arxiv:primary_category", ATOM_NS).attrib.get("term")
                        if entry.find("arxiv:primary_category", ATOM_NS) is not None
                        else None
                    ),
                    "pdf_url": pdf_url.replace("http://", "https://") if pdf_url else None,
                    "comment": _clean_text(entry.findtext("arxiv:comment", default=None, namespaces=ATOM_NS)),
                    "journal_ref": _clean_text(
                        entry.findtext("arxiv:journal_ref", default=None, namespaces=ATOM_NS)
                    ),
                    "doi": _clean_text(entry.findtext("arxiv:doi", default=None, namespaces=ATOM_NS)),
                }
            )

        return entries
