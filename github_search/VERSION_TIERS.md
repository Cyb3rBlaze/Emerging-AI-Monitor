# VERSION_TIERS.md

# GitHub Emerging Tech Monitor — Version Tiers

Goal: discover high-signal GitHub repos worth exploring for our company’s AI/tech stack. Optimize for **useful, substantive, emerging repos**, not noisy keyword matches.

---

## Tier 0 — Manual Prototype

**Goal:** prove the workflow manually.

Do daily:

1. Run curated GitHub searches.
2. Open top 20–50 repos.
3. Reject obvious noise:
   - README-only
   - no license
   - no examples
   - no recent commits
   - fork / mirror / archived
   - vague hype wrapper
4. Write a short daily note.

Output:

```markdown
# Emerging GitHub Monitor — YYYY-MM-DD

## Top Repos

### owner/repo
Category:
Recommendation:
Why it matters:
Possible internal use:
Risks:
Signal:
```

Success: find at least 1 repo/week worth serious exploration.

---

## Tier 1 — Scripted Candidate Collection

**Goal:** automate repo discovery with GitHub Search API.

Collect:

* full name
* URL
* description
* created date
* pushed date
* stars
* forks
* open issues
* language
* topics
* license
* fork/archive/mirror status

Example search lanes:

```text
(agent OR agents OR "ai agent" OR llm OR rag OR inference OR evals OR "computer use")
created:>=YYYY-MM-DD pushed:>=YYYY-MM-DD stars:>=5 NOT is:fork NOT is:archived

(rag OR retrieval OR reranker OR embeddings OR "semantic search")
pushed:>=YYYY-MM-DD stars:>=10 NOT is:fork NOT is:archived

(inference OR serving OR vllm OR quantization OR "openai compatible")
pushed:>=YYYY-MM-DD stars:>=10 NOT is:fork NOT is:archived

("tool calling" OR "function calling" OR "agent runtime" OR "multi-agent")
pushed:>=YYYY-MM-DD stars:>=5 NOT is:fork NOT is:archived

(robotics OR ros2 OR mujoco OR isaac OR sim2real OR manipulation OR "vision language action")
pushed:>=YYYY-MM-DD stars:>=5 NOT is:fork NOT is:archived
```

Initial score:

```text
score =
  2.0 * log1p(stars)
+ 1.5 * log1p(forks)
+ 1.0 * recent_activity_bonus
+ 1.0 * topic_match_bonus
- penalties
```

Output:

```text
reports/YYYY-MM-DD.md
data/daily_candidates/YYYY-MM-DD.jsonl
data/repos.jsonl
```

---

## Tier 2 — Repo Substance Analysis

**Goal:** remove empty/hype repos by inspecting files.

Check for:

```text
README.md
pyproject.toml
requirements.txt
package.json
Cargo.toml
go.mod
Dockerfile
docker-compose.yml
.github/workflows/*
examples/*
docs/*
tests/*
```

Substance score:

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
archived repos
forks
mirrors
README-only repos
repos below substance threshold
```

---

## Tier 3 — LLM-Assisted Review

**Goal:** classify relevance, novelty, risk, and possible company use.

Send the LLM:

* metadata
* README
* directory tree
* package files
* activity stats
* company stack profile

Create:

```text
config/company_stack_profile.md
```

Example profile:

```markdown
# Company Stack Profile

We care about:
- AI agents
- tool calling
- RAG
- retrieval
- evals
- observability
- inference
- model serving
- robotics
- perception
- multimodal AI
- browser automation
- code agents
- sandboxing
- data pipelines
- devtools

We prefer:
- Python
- TypeScript
- Docker
- Postgres
- Redis
- AWS
- Modal
- Vercel
- clean APIs
- active maintainers
- permissive licenses
- practical examples

We avoid:
- abandoned repos
- unclear licenses
- thin wrappers
- hype-only demos
- no docs
- no examples
```

LLM output schema:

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
  "one_sentence_takeaway": "..."
}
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

---

## Tier 4 — Momentum Tracking

**Goal:** detect repos gaining attention quickly.

Track daily:

```text
stars_24h
stars_7d
forks_7d
commits_30d
contributors_30d
releases_30d
issue activity
PR activity
```

Momentum score:

```text
momentum_score =
  2.0 * log1p(stars_24h)
+ 1.5 * log1p(stars_7d)
+ 1.2 * log1p(forks_7d)
+ 1.0 * log1p(unique_contributors_30d)
+ 0.8 * recent_release_bonus
```

Useful ratios:

```text
star_velocity_ratio = stars_7d / max(total_stars, 1)
fork_to_star_ratio = forks / max(stars, 1)
contributor_activity_ratio = contributors_30d / max(total_contributors, 1)
```

Use GitHub snapshots first. Add GH Archive / BigQuery later.

---

## Tier 5 — Semantic Relevance + Novelty

**Goal:** find relevant repos without obvious keywords.

Embed and compare:

* README summary
* repo description
* topics
* file tree
* package names
* LLM summary

Compare against:

* company stack profile
* previously seen repos
* rejected repos
* known internal needs
* current tech stack

Novelty labels:

```text
new idea
known category, strong implementation
known category, normal implementation
duplicate
thin wrapper
paper implementation
commercial demo
```

Novelty should never override low substance.

---

## Tier 6 — Human Feedback Loop

**Goal:** improve ranking from reviewer decisions.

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

Store:

```json
{
  "repo": "owner/name",
  "human_label": "useful",
  "reason": "...",
  "reviewed_at": "YYYY-MM-DD"
}
```

Use feedback to tune query terms, scoring weights, category definitions, prompts, and ignore rules.

---

## Tier 7 — Production Monitor

**Goal:** run daily and produce a concise report.

Components:

```text
scheduler
GitHub collector
external trend collector
enrichment workers
scoring pipeline
LLM reviewer
embedding index
Postgres or SQLite
report generator
Slack/email delivery
dashboard
```

Suggested stack:

```text
Python
GitHub REST API
GitHub GraphQL API
SQLite for MVP
Postgres for production
JSONL snapshots
OpenAI/local LLM for review
cron/GitHub Actions/Modal scheduled job
```

Daily report:

```markdown
# Emerging GitHub Monitor — YYYY-MM-DD

## Executive Summary
## Top 5 Worth Exploring
## Fastest Rising
## Best Fit for Our Stack
## Research / Experimental
## Watchlist
## Ignored but Notable
## Query Coverage
## Feedback Requested
```

---

## Final Ranking Formula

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

Thresholds:

```text
>= 8.0  adopt / experiment immediately
6.5–8.0 experiment
5.0–6.5 watch
< 5.0  ignore
```

---

## Recommended Build Order

Week 1:

```text
query lanes
GitHub search collector
metadata storage
README fetching
basic substance scoring
Markdown report
```

Week 2:

```text
LLM review
company stack profile
JSON evaluation
better report formatting
```

Week 3:

```text
daily snapshots
momentum score
star/fork deltas
watchlist
```

Week 4:

```text
embeddings
semantic relevance
novelty clustering
human feedback
```

---

## North Star

The daily report should make a busy technical founder or engineering lead say:

> “These are actually worth looking at.”
