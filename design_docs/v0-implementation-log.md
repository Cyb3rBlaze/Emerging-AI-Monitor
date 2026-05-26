# V0 Implementation Log

Completed: 2026-03-28

## What was built

### Backend (Python / FastAPI / Postgres)

- FastAPI app at `backend/app/main.py` with 28 routes under `/api/v1`
- Async SQLAlchemy models: SourceGroup, Source, RawItem, Document, Finding, Agent
- Alembic migrations (initial schema with 7 tables + association table)
- CRUD routers for all entities with pagination, filtering
- Document search endpoint with keyword search (`ilike`), date range, source filter, paginated response with total count
- Document stats endpoint (totals by source, group, author, date range)
- X/Twitter connector (`app/services/x_connector.py`) using `httpx` with rate limit retry
- Ingestion service: `x_account` sources use `from:username (keywords)` via search API, `x_search` sources use raw queries
- Normalization service: tweet → Document with author, URL, metrics metadata
- Sync endpoints: `POST /sources/{id}/sync` and `POST /source-groups/{id}/sync`

### Frontend (Next.js / TypeScript / Tailwind)

- App Router with sidebar layout
- Pages: Dashboard, Source Groups, Sources, Documents, Findings, Agents
- Source Groups: create, edit inline, sync all, delete
- Sources: create (username + optional keywords, or keywords only), edit inline, sync, delete
- Documents: stats cards, live debounced keyword search with highlight, date range filter, source filter, pagination (50/page), delete
- Findings: list with importance/status badges, mark reviewed/dismissed
- Agents: read-only status table
- API client at `frontend/src/lib/api.ts` with typed interfaces

### Data seeded

- 2 source groups: AI Twitter, Bio Twitter
- 7 sources (5 AI accounts/searches, 2 Bio)
- 2 agents (one per group)
- ~196 documents ingested from @AndrewYNg on first sync

## Key decisions

- `x_account` sources route through `search/recent` API with `from:username` instead of user timeline endpoint — enables keyword filtering at API level
- Keywords field on account sources is optional — omit for all tweets, include to filter
- Sync is synchronous via API call (no background workers yet)
- Agent table exists but no LLM analysis logic — placeholder for Claude API integration
- No auth in V0

## What's deferred

- LLM agent analysis layer (Claude API calls to produce findings)
- Background workers / task queue for scheduled sync
- Full-text search (Postgres tsvector)
- Authentication
- Deployment
- arXiv, bioRxiv, and other connectors (V1+)
