# Analyze Account

`analyze_account` discovers and ranks X accounts that are likely to produce useful inputs for the Emerging AI Monitor.

The pipeline is intentionally separate from the backend database. It writes ranked outputs first, then exports proposed source records only after the scoring is inspectable.

## Flow

1. Start from trusted seed accounts in `seeds.txt`.
2. Fetch seed profiles, recent tweets, and following accounts when X API access allows it.
3. Build candidate account profiles from seeds plus discovered follows.
4. Fetch recent tweets for each candidate.
5. Compute relevance, network, signal, posting-frequency, source-quality, and penalty features.
6. Rank candidates into `output/ranked_accounts.csv` and `output/ranked_accounts.json`.
7. Optionally ask OpenAI to review top candidates semantically.
8. Export proposed backend source records to `output/proposed_sources.json`.

## Setup

Create `analyze_account/.env`:

```env
X_BEARER_TOKEN=...
OPENAI_API_KEY=...
OPENAI_REVIEW_MODEL=gpt-5.4-mini
RELEVANCE_QUERY=Identify X accounts that consistently surface emerging AI and frontier technology signals relevant to a16z venture investing: new models, agents, developer tools, AI infrastructure, research breakthroughs, open source projects, enterprise AI, AI-native applications, robotics, compute, evals, data, security, and startups.
```

Install dependencies from the backend env or directly:

```bash
pip install httpx python-dotenv
```

## Run

Rank seed accounts and discovered follows:

```bash
python run.py rank --max-following-per-seed 100 --max-candidates 250 --tweets-per-account 30
```

Run optional OpenAI review on the top ranked accounts:

```bash
python run.py review --top-n 50
```

Export proposed `x_account` source configs:

```bash
python run.py export --top-n 50
```

Each command prints timestamped logs plus compact progress bars for slow loops, including seed lookup, following expansion, candidate tweet sampling, scoring, OpenAI review, and source export.

## Scoring

The score is a weighted model, not just popularity. The relevance model is guided by `RELEVANCE_QUERY` in `.env`, so you can tune the investment thesis over time without changing code.

- `relevance_score`: weighted match against the editable a16z emerging-tech thesis, anchored by AI terms and boosted by emerging technology, startup, infrastructure, developer-tool, research, and breakthrough signals.
- `network_score`: how many seed accounts expose this candidate through following or seed status.
- `signal_score`: engagement normalized by follower count and original-post ratio.
- `posting_frequency_score`: enough recent posting without rewarding spam volume.
- `account_size_score`: log-scaled follower count, giving larger accounts a small boost.
- `splash_score`: log-scaled raw average engagement, giving widely discussed accounts a small boost.
- `source_quality_score`: verified evidence of papers, repos, docs, official links, launches, benchmarks, evals, and technical language.
- `penalty_score`: off-topic, politics-heavy, spammy, inactive, or mostly repost behavior.

Current final-score weights:

```text
final_score =
  0.28 * relevance_score
+ 0.04 * network_score
+ 0.22 * signal_score
+ 0.10 * posting_frequency_score
+ 0.05 * engagement_quality_score
+ 0.15 * source_quality_score
+ 0.04 * account_size_score
+ 0.05 * splash_score
- 0.35 * penalty_score
```

Network influence is intentionally light: seed accounts add `12` network points, and each seed account following a candidate adds `10`, capped at `100`.
Source quality is now a smaller term and is stricter: top scores require concrete artifacts such as arXiv/OpenReview links, GitHub or Hugging Face repos, docs, official release links, or explicit paper/report identifiers.
Account size and splash are intentionally small terms: they help large/high-attention accounts surface, but they should not overpower relevance or verified source quality.

The output includes component scores and a short reason so rankings can be inspected before anything is promoted into the main app.
