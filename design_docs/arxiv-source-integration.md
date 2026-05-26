# arXiv Source Integration

## Goal

Add arXiv as a first-class ingestion source alongside X so the monitor can scan new preprints as part of normal source-group workflows.

## Approach

- Keep `SourceGroup` connector-agnostic.
- Add a new `Source.source_type`: `arxiv_query`.
- Use the public arXiv Atom API at `https://export.arxiv.org/api/query`.
- Preserve raw arXiv API payloads in `RawItem`.
- Normalize arXiv entries into `Document` rows with:
  - `document_type = "paper"`
  - `title = paper title`
  - `content = abstract`
  - `url = abs page`
  - metadata for authors, categories, PDF URL, DOI, and journal ref

## Query Model

`arxiv_query` stores:

- `query`: the user-entered topic or advanced arXiv syntax
- `query_mode`: `natural` or `manual`
- `categories`: optional comma-delimited category filter list
- `monitor_sort_by`: sync sort, currently `submittedDate`

Examples:

- `cat:cs.AI OR cat:cs.LG`
- `all:"test-time scaling"`
- `(cat:cs.AI OR cat:cs.CL) AND all:agent`

Natural-language examples:

- `reinforcement learning`
- `test-time scaling for reasoning models`
- `world models for robotics`

Natural-language mode rewrites user text into a stricter arXiv query before syncing.

## Sync Model

- arXiv sources fetch the most recent matches ordered by submission date descending.
- `sync_cursor` stores the most recent published timestamp seen for that source.
- Duplicate protection still relies on `RawItem.external_id`.
- Preview queries use `sortBy=relevance` while saved-source sync keeps recency-first ordering.

## Analysis Impact

The analysis layer must treat source-group documents as mixed-source inputs rather than assuming every item is a tweet. arXiv papers contribute novelty and technical signal even when social engagement metrics are absent.
