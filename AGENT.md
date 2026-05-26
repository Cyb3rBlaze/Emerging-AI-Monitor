# AGENT.md

## Mission

Build an emerging technology monitor that ingests, organizes, ranks, and surfaces high-signal updates across:

- X / Twitter source groups such as AI Twitter, Bio Twitter, policy Twitter, and frontier-lab Twitter
- arXiv and bioRxiv
- top journals
- frontier lab websites
- web crawling and Google-discovered sources

The product should help us detect important developments early, not just collect links.

## Product Shape

The system has two core parts:

- a clean web interface for managing sources, reviewing findings, and reading outputs
- a swarm of specialized AI monitoring agents, each focused on a source group or niche

Examples of source groups:

- AI Twitter
- Bio Twitter
- frontier lab websites
- arXiv AI
- bioRxiv biotech
- top journals

Each source group should have a focused agent with persistent context about:

- the source set it owns
- the important entities in that niche
- what counts as signal vs noise
- recent developments and ongoing themes

These agents should work together to produce:

- ranked findings
- summaries
- theme tracking
- alerts
- digests

## Core Architecture

The system should follow a common pipeline:

1. source registry
2. ingestion
3. raw capture
4. normalization
5. enrichment
6. ranking
7. findings
8. storage and retrieval
9. web UI and delivery

Recommended canonical data flow:

`Source -> RawItem -> Document -> Finding -> Output`

## Core Entities

### Source

A configured monitored input.

Examples:

- X account list
- arXiv query
- journal feed
- lab blog
- crawl seed

### Source Group

A logical collection of related sources with one dedicated monitoring agent.

Examples:

- AI Twitter
- Bio Twitter
- Frontier Labs

### RawItem

Immutable fetched payload from an external source.

### Document

Normalized item used across the system.

Examples:

- post
- paper
- article
- announcement

### Agent

A specialized monitoring worker responsible for one source group or niche.

Responsibilities:

- monitor assigned sources
- maintain focused context
- summarize incoming items
- identify emerging themes
- escalate important developments
- collaborate with other agents through shared outputs

## Web Interface

The web app should support:

- source management
- source-group management
- agent status and health
- review queue
- search and filtering
- cluster or event views
- digest views
- alerts management
- admin and observability

The UI should be operationally clean and built for daily use, not just demo output.

## Feature Breakdown

### Source management

- add, edit, enable, disable, and organize sources
- group sources by niche
- track source quality and sync status

### Ingestion

- sync APIs, feeds, websites, and crawled pages
- support incremental sync, retries, and rate-limit handling

### Normalization

- convert source-specific payloads into shared document models
- preserve provenance and canonical URLs

### Agent monitoring

- assign one monitoring agent per source group
- maintain focused niche context
- generate summaries and candidate findings
- hand off important signals to downstream ranking and review

### Ranking and clustering

- rank importance, novelty, and confidence
- surface cross-source corroboration

### Delivery

- web dashboard
- alerts
- periodic digests
- searchable archive

## Build Priorities

### Phase 1

- source registry
- core data models
- ingestion framework
- web UI skeleton
- first agent orchestration layer

### Phase 2

- X / Twitter integration
- basic review interface
- Claude API analysis layer

### Phase 3

- arXiv and bioRxiv integrations
- ranking and clustering
- digest generation

### Phase 4

- frontier lab websites and journals
- alerts
- Google-assisted discovery
- source quality scoring
- stronger multi-agent coordination

## Working Rules

- Every new integration must fit the shared source and document model.
- Preserve raw payloads before normalization.
- Keep provenance on every derived output.
- Keep source-specific logic inside isolated connectors.
- Keep ranking logic separate from ingestion logic.
- Keep agent responsibilities scoped by source group or niche.
- Document every major integration in `design_docs/`.

## Current State (V0 complete)

- Backend: FastAPI + Postgres with full CRUD, ingestion, normalization
- Frontend: Next.js with source management, document browsing, findings review
- X/Twitter integration working — account sources use `from:username (keywords)` via search API
- Sync is manual (API call), no background workers yet
- Agent table exists, no LLM analysis logic yet
- See `design_docs/v0-implementation-log.md` for full details

## Current Direction

- build a clean internal web product, not just a backend collector
- use a swarm model with specialized niche agents
- V0 is X/Twitter only; add other integrations step by step starting V1
- optimize for high-signal monitoring and useful outputs

## Next Up

- Claude API integration for document analysis and finding generation
- Scheduled sync (cron or background workers)
