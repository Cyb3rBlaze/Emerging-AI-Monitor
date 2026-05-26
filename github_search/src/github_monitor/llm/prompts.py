from __future__ import annotations

import json

from github_monitor.models import EnrichedRepo

SYSTEM_PROMPT = """You are evaluating GitHub repositories for possible incorporation into a company's AI/tech stack.

Avoid hype. Identify repos that are actually useful.

Favor real code, examples, docs, active maintainers, clear APIs, recent releases, practical usefulness, and stack relevance.

Penalize README-only repos, vague claims, no examples, no tests, no license, abandoned repos, thin wrappers, and generic boilerplate.

Return JSON only."""


def build_review_prompt(repo: EnrichedRepo, company_stack_profile: str) -> str:
    candidate = repo.candidate
    artifacts = repo.artifacts
    package_summaries = {name: content[:1500] for name, content in artifacts.package_files.items()}
    payload = {
        "company_stack_profile": company_stack_profile,
        "repo_metadata": {
            "full_name": candidate.full_name,
            "html_url": candidate.html_url,
            "description": candidate.description,
            "created_at": candidate.created_at,
            "updated_at": candidate.updated_at,
            "pushed_at": candidate.pushed_at,
            "stars": candidate.stars,
            "forks": candidate.forks,
            "open_issues": candidate.open_issues,
            "primary_language": candidate.primary_language,
            "topics": candidate.topics,
            "license": candidate.license,
            "query_lanes": candidate.query_lanes,
        },
        "tier1_score": {
            "initial_score": candidate.initial_score,
            "star_score": candidate.star_score,
            "fork_score": candidate.fork_score,
            "recent_activity_bonus": candidate.recent_activity_bonus,
            "topic_match_bonus": candidate.topic_match_bonus,
            "penalty_score": candidate.penalty_score,
        },
        "tier2_substance": {
            "substance_score": repo.substance_score,
            "substance_reasons": repo.substance_reasons,
            "rejection_reasons": repo.rejection_reasons,
            "is_rejected": repo.is_rejected,
            "signals": {
                "has_examples": artifacts.has_examples,
                "has_docs": artifacts.has_docs,
                "has_tests": artifacts.has_tests,
                "has_ci": artifacts.has_ci,
                "has_dockerfile": artifacts.has_dockerfile,
                "has_license_file": artifacts.has_license_file,
                "recent_release": artifacts.recent_release,
                "contributor_count": artifacts.contributor_count,
                "recent_commit_count": artifacts.recent_commit_count,
            },
        },
        "readme_excerpt": (artifacts.readme or "")[:12000],
        "directory_tree": artifacts.tree_paths[:250],
        "package_files": package_summaries,
    }
    return (
        "Evaluate this repository. Answer these questions implicitly in the JSON fields: "
        "what it does, whether it is substantive, possible internal use, category, maturity, risks, "
        "and whether to adopt, experiment, watch, or ignore.\n\n"
        + json.dumps(payload, sort_keys=True)
    )


REVIEW_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "repo",
        "category",
        "summary",
        "why_high_signal",
        "possible_company_use",
        "substance_score",
        "momentum_score",
        "relevance_score",
        "novelty_score",
        "risk_score",
        "final_score",
        "recommendation",
        "integration_effort",
        "red_flags",
        "files_that_matter",
        "one_sentence_takeaway",
    ],
    "properties": {
        "repo": {"type": "string"},
        "category": {
            "type": "string",
            "enum": ["agent-runtime", "rag", "inference", "evals", "robotics", "devtools", "security", "data", "other"],
        },
        "summary": {"type": "string"},
        "why_high_signal": {"type": "string"},
        "possible_company_use": {"type": "string"},
        "substance_score": {"type": "number"},
        "momentum_score": {"type": "number"},
        "relevance_score": {"type": "number"},
        "novelty_score": {"type": "number"},
        "risk_score": {"type": "number"},
        "final_score": {"type": "number"},
        "recommendation": {"type": "string", "enum": ["adopt", "experiment", "watch", "ignore"]},
        "integration_effort": {"type": "string", "enum": ["low", "medium", "high"]},
        "red_flags": {"type": "array", "items": {"type": "string"}},
        "files_that_matter": {"type": "array", "items": {"type": "string"}},
        "one_sentence_takeaway": {"type": "string"},
    },
}
