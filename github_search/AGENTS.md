# AGENTS.md

# AGENTS.md

This repo is a GitHub Emerging Tech Monitor.

Its purpose is to discover high-signal new or fast-growing GitHub repositories that may be useful for a company’s AI/tech stack.

Optimize for:

```text
substance
relevance
momentum
novelty
adoption potential
low noise
```

Do not optimize for raw volume or trendy titles.

---

## Product Goal

Build a daily monitor that:

1. Searches GitHub for new/recent AI and tech repos.
2. Enriches repos with metadata, README, file tree, package files, and activity.
3. Scores repos for substance, relevance, momentum, novelty, risk, and adoption potential.
4. Uses an LLM reviewer for top candidates.
5. Produces a concise daily Markdown report.

The system should answer:

> Which emerging repos are worth an engineer spending time on today?

---

## Core Rules

### 1. High signal over high volume

Prefer:

```text
5 excellent repos
10 decent watchlist repos
clear reasoning
```

Avoid:

```text
hundreds of weak matches
keyword-only results
generic repo lists
```

### 2. Search is only candidate generation

Pipeline:

```text
search candidates
→ dedupe
→ enrich repos
→ inspect files
→ score
→ LLM review
→ daily report
```

### 3. Aggressively penalize noise

Reject or downrank:

```text
README-only repos
archived repos
forks
mirrors
no license
no examples
no docs
no install instructions
no recent commits
thin wrappers
hype-only demos
generated boilerplate
```

### 4. Prefer practical adoption potential

Good signals:

```text
real source code
examples
docs
tests
package manifests
Dockerfile
CI workflows
recent releases
active maintainers
clear APIs
permissive license
```

---

## Suggested Project Structure

```text
.
├── AGENTS.md
├── VERSION_TIERS.md
├── README.md
├── pyproject.toml
├── .env.example
├── config/
│   ├── query_lanes.yaml
│   ├── company_stack_profile.md
│   └── scoring_weights.yaml
├── src/
│   └── github_monitor/
│       ├── __init__.py
│       ├── cli.py
│       ├── config.py
│       ├── models.py
│       ├── github_client.py
│       ├── search_queries.py
│       ├── collectors/
│       │   ├── github_search.py
│       │   ├── github_graphql.py
│       │   ├── trending.py
│       │   └── gh_archive.py
│       ├── enrichers/
│       │   ├── metadata.py
│       │   ├── readme.py
│       │   ├── file_tree.py
│       │   ├── package_files.py
│       │   └── activity.py
│       ├── scoring/
│       │   ├── substance.py
│       │   ├── momentum.py
│       │   ├── relevance.py
│       │   ├── novelty.py
│       │   └── final_score.py
│       ├── llm/
│       │   ├── reviewer.py
│       │   └── prompts.py
│       ├── reports/
│       │   └── markdown.py
│       └── storage/
│           ├── sqlite.py
│           ├── postgres.py
│           └── jsonl.py
├── data/
│   ├── raw/
│   ├── processed/
│   └── daily_candidates/
├── reports/
├── tests/
└── scripts/
```

---

## Environment Variables

Required:

```bash
GITHUB_TOKEN=
```

Optional:

```bash
OPENAI_API_KEY=
DATABASE_URL=
REPORT_OUTPUT_DIR=reports
DATA_DIR=data
```

Rules:

```text
never hardcode secrets
never commit .env
always provide .env.example
```

---

## GitHub API Usage

Use both REST and GraphQL.

REST is good for:

```text
repository search
README
file contents
releases
contributors
commits
languages
topics
```

GraphQL is good for:

```text
bulk metadata
topics
releases
issue/PR counts
default branch commit history
```

Always:

```text
read rate-limit headers
back off on 403/429
retry safely
avoid excessive concurrency
cache responses
```

---

## Query Lanes

Store in:

```text
config/query_lanes.yaml
```

Example:

```yaml
lanes:
  ai_agents:
    terms:
      - '"ai agent"'
      - '"agent framework"'
      - '"tool calling"'
      - '"function calling"'
      - '"multi-agent"'
      - '"agent runtime"'
      - '"computer use"'
      - '"browser agent"'
    min_stars: 5

  rag_retrieval:
    terms:
      - rag
      - retrieval
      - reranker
      - embeddings
      - '"semantic search"'
      - '"document parsing"'
      - '"knowledge graph"'
      - '"vector database"'
    min_stars: 10

  inference:
    terms:
      - inference
      - serving
      - quantization
      - vllm
      - '"openai compatible"'
      - '"model server"'
      - '"gpu inference"'
    min_stars: 10

  evals_observability:
    terms:
      - evals
      - '"llm evaluation"'
      - '"agent eval"'
      - tracing
      - observability
      - '"prompt management"'
      - '"llm monitoring"'
    min_stars: 5

  robotics:
    terms:
      - robotics
      - ros2
      - mujoco
      - isaac
      - sim2real
      - manipulation
      - '"vision language action"'
      - VLA
    min_stars: 5

  devtools:
    terms:
      - '"code agent"'
      - '"ai coding"'
      - '"developer tool"'
      - '"terminal agent"'
      - '"code review"'
      - '"repo analysis"'
    min_stars: 5

  security:
    terms:
      - '"ai security"'
      - '"prompt injection"'
      - sandbox
      - '"secrets scanning"'
      - '"supply chain"'
      - '"agent security"'
    min_stars: 5
```

Generate query variants:

```text
({terms}) pushed:>=YYYY-MM-DD stars:>={min_stars} NOT is:fork NOT is:archived
({terms}) created:>=YYYY-MM-DD pushed:>=YYYY-MM-DD stars:>=1 NOT is:fork NOT is:archived
topic:{topic} pushed:>=YYYY-MM-DD stars:>={min_stars} NOT is:fork NOT is:archived
```

Use multiple sorts:

```text
stars
updated
created windows
low-star early discovery windows
```

Do not rely only on stars.

---

## Candidate Rules

For each candidate:

```text
dedupe by owner/name
reject forks unless explicitly allowed
reject archived repos
reject mirrors
track query lanes that found it
save first_seen_at and last_seen_at
save raw API response
```

Required repo metadata:

```json
{
  "full_name": "owner/repo",
  "html_url": "https://github.com/owner/repo",
  "description": "...",
  "created_at": "...",
  "updated_at": "...",
  "pushed_at": "...",
  "stars": 0,
  "forks": 0,
  "open_issues": 0,
  "primary_language": "Python",
  "topics": [],
  "license": "MIT",
  "is_fork": false,
  "is_archived": false,
  "is_mirror": false,
  "default_branch": "main",
  "query_lanes": []
}
```

---

## Enrichment Rules

Use staged enrichment:

```text
Stage 1: metadata for all candidates
Stage 2: README + file tree for plausible candidates
Stage 3: package files + commits + LLM review for top candidates
```

Fetch:

```text
README
directory tree
package files
docs presence
examples presence
tests presence
CI presence
Dockerfile presence
releases
commits
contributors
languages
```

Do not fetch expensive content for every raw candidate.

---

## Substance Scoring

Implement in:

```text
src/github_monitor/scoring/substance.py
```

Positive:

```text
+2 detailed README
+2 examples/
+2 docs/
+2 tests/
+1 package manifest
+1 CI workflow
+1 Dockerfile
+1 license
+1 recent release
+2 multiple meaningful source files
+2 multiple contributors
```

Negative:

```text
-4 README-only
-3 no commits after initial creation
-3 generated boilerplate
-2 no usage example
-2 no install instructions
-2 vague hype language
-1 no license
```

Reject:

```text
is_archived = true
is_fork = true
is_mirror = true
substance_score < threshold
```

---

## Momentum Scoring

Implement in:

```text
src/github_monitor/scoring/momentum.py
```

Preferred features:

```text
stars_24h
stars_7d
forks_7d
commits_30d
contributors_30d
releases_30d
recent pushed date
```

Formula:

```text
momentum_score =
  2.0 * log1p(stars_24h)
+ 1.5 * log1p(stars_7d)
+ 1.2 * log1p(forks_7d)
+ 1.0 * log1p(unique_contributors_30d)
+ 0.8 * recent_release_bonus
```

If no history exists, use:

```text
stars
forks
recent pushed date
recent release
recent commits
```

---

## Relevance Scoring

Implement in:

```text
src/github_monitor/scoring/relevance.py
```

Inputs:

```text
description
README summary
topics
language
file tree
package names
company stack profile
```

Categories:

```text
agent-runtime
rag
retrieval
inference
evals
observability
robotics
devtools
security
data
frontend
infra
research
other
```

Prefer semantic relevance over raw keywords.

---

## Novelty Scoring

Implement in:

```text
src/github_monitor/scoring/novelty.py
```

Compare against:

```text
previously seen repos
known tools
internal stack
previous reports
rejected repos
```

Labels:

```text
new idea
known category, strong implementation
known category, normal implementation
duplicate
thin wrapper
paper implementation
commercial demo
```

Novelty cannot compensate for low substance.

---

## Final Scoring

Implement in:

```text
src/github_monitor/scoring/final_score.py
```

Formula:

```text
final_score =
  0.30 * relevance_score
+ 0.25 * momentum_score
+ 0.20 * substance_score
+ 0.10 * maintainer_score
+ 0.10 * novelty_score
+ 0.05 * adoption_score
- 0.20 * risk_score
```

Recommendations:

```text
>= 8.0  adopt / experiment immediately
6.5–8.0 experiment
5.0–6.5 watch
< 5.0  ignore
```

Allowed values:

```text
adopt
experiment
watch
ignore
```

---

## LLM Review

Only run LLM review after cheap filters.

Recommended flow:

```text
collect 500–1000 candidates
cheap-score top 100–200
enrich top 100
LLM-review top 25–50
report top 5–15
```

Prompt:

```text
You are evaluating GitHub repositories for possible incorporation into a company's AI/tech stack.

Avoid hype. Identify repos that are actually useful.

Given repo metadata, README, directory tree, package files, activity stats, and company stack profile, evaluate:

1. What does this repo actually do?
2. Is it substantive or mostly hype/boilerplate?
3. What internal use case could it support?
4. What stack category does it belong to?
5. Is it mature enough to experiment with?
6. What are the main risks?
7. Should we adopt, experiment, watch, or ignore?

Favor real code, examples, docs, active maintainers, clear APIs, recent releases, practical usefulness, and stack relevance.

Penalize README-only repos, vague claims, no examples, no tests, no license, abandoned repos, thin wrappers, and generic boilerplate.

Return JSON only.
```

Required schema:

```json
{
  "repo": "owner/name",
  "category": "agent-runtime | rag | inference | evals | robotics | devtools | security | data | other",
  "summary": "...",
  "why_high_signal": "...",
  "possible_company_use": "...",
  "substance_score": 0.0,
  "momentum_score": 0.0,
  "relevance_score": 0.0,
  "novelty_score": 0.0,
  "risk_score": 0.0,
  "final_score": 0.0,
  "recommendation": "adopt | experiment | watch | ignore",
  "integration_effort": "low | medium | high",
  "red_flags": [],
  "files_that_matter": [],
  "one_sentence_takeaway": "..."
}
```

Validate JSON. Retry once if parsing fails.

---

## Report Generation

Generate Markdown reports.

Path:

```text
reports/YYYY-MM-DD.md
```

Structure:

```markdown
# Emerging GitHub Monitor — YYYY-MM-DD

## Executive Summary

## Top 5 Worth Exploring

### 1. owner/repo

Category:
Recommendation:
Final score:
Why it matters:
Possible internal use:
Evidence:
Risks:
Link:

## Fastest Rising

## Best Match for Our Stack

## Research / Experimental

## Watchlist

## Ignored but Notable

## Query Coverage

## Feedback Requested
```

Each repo should explain:

```text
what it does
why it is relevant
why it is high signal
risks
recommended next action
```

Avoid vague summaries.

---

## CLI Commands

Suggested commands:

```bash
github-monitor collect --date YYYY-MM-DD
github-monitor enrich --date YYYY-MM-DD
github-monitor score --date YYYY-MM-DD
github-monitor review --date YYYY-MM-DD
github-monitor report --date YYYY-MM-DD
github-monitor run-daily
```

Optional:

```bash
github-monitor inspect owner/repo
github-monitor backfill --days 7
github-monitor feedback owner/repo --label useful
```

---

## Testing

Add tests for:

```text
query generation
API response parsing
deduplication
substance scoring
momentum scoring
final scoring
report rendering
LLM JSON parsing
rejection rules
```

Tests must not call live APIs by default.

Use fixtures.

Gate live tests behind an environment variable.

---

## Code Style

Prefer:

```text
typed Python
small modules
dataclasses or Pydantic models
config files
deterministic scoring
structured logs
safe retries
testable pure functions
```

Avoid:

```text
giant scripts
hardcoded secrets
hidden global state
hardcoded query strings everywhere
printing instead of logging
swallowing exceptions
requiring paid APIs for basic functionality
```

---

## Storage

MVP:

```text
JSONL
SQLite
```

Production:

```text
Postgres
object storage for raw README/file snapshots
optional vector DB
```

Suggested tables:

```text
repos
repo_snapshots
repo_artifacts
repo_scores
daily_candidates
human_feedback
```

---

## Human Feedback

Labels:

```text
useful
not_useful
already_known
explore_this_week
watch
ignore
integrated
```

Use feedback to tune:

```text
query terms
scoring weights
category definitions
LLM prompts
ignore rules
```

---

## Safety

Never automatically install or execute code from discovered repos.

Never clone and run arbitrary scripts without sandboxing.

Never send private company data to external repos or demos.

Never recommend adoption solely because of stars.

Never recommend unclear-license repos for production use.

Always separate:

```text
interesting to read
safe to experiment with
safe to adopt
```

---

## MVP Definition of Done

MVP is done when:

```bash
github-monitor run-daily
```

creates:

```text
reports/YYYY-MM-DD.md
data/daily_candidates/YYYY-MM-DD.jsonl
```

and the report includes:

```text
top repos
scores
category
why it matters
possible internal use
risks
recommendation
```

The system should filter obvious junk and track previously seen repos.

---

## Build Order

1. Config-driven query lanes.
2. GitHub REST search collector.
3. Repo metadata storage.
4. README and file-tree enrichment.
5. Substance scoring.
6. Markdown report generation.
7. LLM review.
8. Momentum snapshots.
9. Semantic relevance / novelty.
10. Human feedback loop.

---

## North Star

The daily report should make a busy technical founder or engineering lead say:

> “These are actually worth looking at.”
