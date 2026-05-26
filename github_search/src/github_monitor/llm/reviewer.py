from __future__ import annotations

from github_monitor.llm.prompts import REVIEW_SCHEMA, SYSTEM_PROMPT, build_review_prompt
from github_monitor.models import EnrichedRepo, LLMReview
from github_monitor.openai_client import OpenAIClient
from github_monitor.progress import ProgressCallback, null_progress


def review_repo(
    client: OpenAIClient,
    repo: EnrichedRepo,
    company_stack_profile: str,
    *,
    progress: ProgressCallback = null_progress,
) -> LLMReview:
    prompt = build_review_prompt(repo, company_stack_profile)
    last_error: Exception | None = None
    for attempt in range(1, 3):
        try:
            progress(f"OpenAI review attempt {attempt}/2 for {repo.candidate.full_name}")
            data = client.create_json_response(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=prompt,
                schema_name="github_repo_review",
                schema=REVIEW_SCHEMA,
            )
            return _review_from_dict(data, client.model)
        except (RuntimeError, ValueError, KeyError, TypeError) as exc:
            last_error = exc
            progress(f"Review attempt {attempt}/2 failed for {repo.candidate.full_name}: {exc}")
    raise RuntimeError(f"LLM review failed for {repo.candidate.full_name}: {last_error}")


def _review_from_dict(data: dict[str, object], model: str) -> LLMReview:
    return LLMReview(
        repo=str(data["repo"]),
        category=str(data["category"]),
        summary=str(data["summary"]),
        why_high_signal=str(data["why_high_signal"]),
        possible_company_use=str(data["possible_company_use"]),
        substance_score=float(data["substance_score"]),
        momentum_score=float(data["momentum_score"]),
        relevance_score=float(data["relevance_score"]),
        novelty_score=float(data["novelty_score"]),
        risk_score=float(data["risk_score"]),
        final_score=float(data["final_score"]),
        recommendation=str(data["recommendation"]),
        integration_effort=str(data["integration_effort"]),
        red_flags=list(data["red_flags"]),  # type: ignore[arg-type]
        files_that_matter=list(data["files_that_matter"]),  # type: ignore[arg-type]
        one_sentence_takeaway=str(data["one_sentence_takeaway"]),
        model=model,
    )
