# V0 Architecture

## Goal

Build an internal web product that:

- ingests sources
- groups them into niches
- runs one focused monitoring agent per source group
- stores normalized outputs
- lets us review findings in a clean UI

Initial integration: X / Twitter only.

## Core Model

`Source -> RawItem -> Document -> Finding`

### Source

A configured input such as an X account list, arXiv query, or lab website.

### Source Group

A niche bucket such as `AI Twitter` or `Bio Twitter`.

Each source group has one dedicated monitoring agent.

### RawItem

Immutable fetched payload from a source.

### Document

Normalized content item used across the system.

### Finding

An agent-generated high-signal output backed by one or more documents.

## V0 Stack

- Python backend
- FastAPI
- Postgres
- background workers
- Next.js web app

## Core Services

### Source Registry

- manage sources
- manage source groups
- store source config and sync settings

### Ingestion

- fetch source updates
- support incremental sync
- preserve raw payloads

### Normalization

- convert raw source data into shared documents
- preserve provenance

### Agent Layer

- one agent per source group
- summarize recent documents
- produce candidate findings

### Web App

- source management
- source-group management
- findings review
- document search
- agent and sync status

## Agent Model

Agents are scoped by niche, not by connector.

Examples:

- AI Twitter agent
- Bio Twitter agent
- arXiv AI agent

Each agent should:

- monitor its source group
- keep focused context on that niche
- identify important developments
- emit structured findings

V0 coordination should stay simple:

- agents run independently
- outputs go into shared findings storage
- humans review overlap or conflicts

## Web Interface

V0 pages:

- dashboard
- sources
- source groups
- findings
- documents
- agents

## Build Order

1. source registry and core schema
2. ingestion framework
3. X / Twitter connector
4. document storage and search
5. source-group agents (Claude API)
6. findings review UI

## V0 Success

V0 is successful if we can:

- manage sources in the web UI
- ingest from X / Twitter
- normalize tweets into documents
- run one agent per source group
- review useful findings in the app
