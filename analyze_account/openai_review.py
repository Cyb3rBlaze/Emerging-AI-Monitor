from __future__ import annotations

import json
from typing import Any

import httpx


SYSTEM_PROMPT = """\
You review X accounts for an AI daily monitor.
Return only JSON with:
{
  "decision": "monitor" | "maybe" | "skip",
  "confidence": 1-10,
  "reason": "one concise sentence",
  "suggested_keywords": "query keywords joined by OR"
}
Favor accounts that post original, timely AI/model/agent/research content and emerging technology signals relevant to the supplied investment thesis.
Penalize accounts that are mostly lifestyle, politics, reposts, hype, or general tech noise.
"""


def review_candidate(
    candidate: dict[str, Any],
    tweets: list[dict[str, Any]],
    api_key: str,
    model: str,
    relevance_query: str,
) -> dict[str, Any]:
    if not api_key:
        raise ValueError("OPENAI_API_KEY is not configured")

    sample_tweets = [tweet.get("text", "")[:500] for tweet in tweets[:12]]
    user_prompt = json.dumps(
        {
            "candidate": {
                "username": candidate.get("username"),
                "display_name": candidate.get("display_name"),
                "description": candidate.get("description"),
                "scores": {
                    "final": candidate.get("final_score"),
                    "relevance": candidate.get("relevance_score"),
                    "network": candidate.get("network_score"),
                    "penalty": candidate.get("penalty_score"),
                },
            },
            "investment_thesis_query": relevance_query,
            "sample_tweets": sample_tweets,
        },
        indent=2,
    )

    response = httpx.post(
        "https://api.openai.com/v1/responses",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "instructions": SYSTEM_PROMPT,
            "input": user_prompt,
            "max_output_tokens": 700,
        },
        timeout=90.0,
    )
    response.raise_for_status()
    payload = response.json()
    text = ""
    for item in payload.get("output", []):
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                text += content.get("text", "")
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        return {
            "decision": "maybe",
            "confidence": 1,
            "reason": f"OpenAI review returned unparseable output: {text[:200]}",
            "suggested_keywords": candidate.get("recommended_keywords", ""),
        }
