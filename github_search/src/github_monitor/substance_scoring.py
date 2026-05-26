from __future__ import annotations

from github_monitor.models import EnrichedRepo, RepoArtifacts, RepoCandidate

SUBSTANCE_THRESHOLD = 4.0
SOURCE_EXTENSIONS = (".py", ".ts", ".tsx", ".js", ".jsx", ".rs", ".go", ".java", ".cpp", ".c", ".h")
CONTENT_EXTENSIONS = (".md", ".mdx", ".yaml", ".yml", ".json", ".toml", ".txt")
HYPE_PHRASES = (
    "revolutionary",
    "game changer",
    "world's first",
    "magical",
    "one-click",
)


def score_substance(candidate: RepoCandidate, artifacts: RepoArtifacts, threshold: float = SUBSTANCE_THRESHOLD) -> EnrichedRepo:
    score = 0.0
    reasons: list[str] = []
    rejection_reasons: list[str] = []

    readme = artifacts.readme or ""
    readme_lower = readme.lower()
    source_file_count = _source_file_count(artifacts.tree_paths)
    meaningful_file_count = _meaningful_file_count(artifacts.tree_paths)
    strategic_signal = _has_strategic_signal(candidate, artifacts, meaningful_file_count)

    if len(readme) >= 1200:
        score += 2
        reasons.append("+2 detailed README")
    elif len(readme) >= 400:
        score += 1
        reasons.append("+1 useful README")
    if artifacts.has_examples:
        score += 2
        reasons.append("+2 examples")
    if artifacts.has_docs:
        score += 2
        reasons.append("+2 docs")
    if artifacts.has_tests:
        score += 2
        reasons.append("+2 tests")
    if artifacts.package_files:
        score += 1
        reasons.append("+1 package manifest")
    if artifacts.has_ci:
        score += 1
        reasons.append("+1 CI workflow")
    if artifacts.has_dockerfile:
        score += 1
        reasons.append("+1 Dockerfile")
    if candidate.license or artifacts.has_license_file:
        score += 1
        reasons.append("+1 license")
    if artifacts.recent_release:
        score += 1
        reasons.append("+1 recent release")
    if source_file_count >= 3:
        score += 2
        reasons.append("+2 multiple meaningful source files")
    elif meaningful_file_count >= 5:
        score += 2
        reasons.append("+2 multiple meaningful content/config files")
    if artifacts.contributor_count >= 2:
        score += 2
        reasons.append("+2 multiple contributors")
    if candidate.stars >= 1000 and candidate.forks >= 100:
        score += 2
        reasons.append("+2 strong adoption signal")
    elif candidate.stars >= 100:
        score += 1
        reasons.append("+1 early adoption signal")
    if _matches_strategic_topics(candidate):
        score += 1
        reasons.append("+1 strategic AI/product topic")

    if _is_readme_only(artifacts.tree_paths):
        score -= 4
        reasons.append("-4 README-only")
        rejection_reasons.append("README-only")
    if artifacts.recent_commit_count <= 1 and meaningful_file_count < 5:
        score -= 2
        reasons.append("-2 little evidence of activity beyond initial content")
    if _looks_generated(artifacts.tree_paths, readme_lower):
        score -= 3
        reasons.append("-3 generated boilerplate")
    if not _has_usage_example(readme_lower) and not artifacts.has_examples and not strategic_signal:
        score -= 1
        reasons.append("-1 no usage example")
    if not _has_install_instructions(readme_lower):
        reasons.append("risk: no install instructions")
    if any(phrase in readme_lower for phrase in HYPE_PHRASES):
        score -= 2
        reasons.append("-2 vague hype language")
    if not candidate.license and not artifacts.has_license_file:
        reasons.append("risk: no license detected")

    if candidate.is_archived:
        rejection_reasons.append("archived")
    if candidate.is_fork:
        rejection_reasons.append("fork")
    if candidate.is_mirror:
        rejection_reasons.append("mirror")
    if score < threshold and not strategic_signal:
        rejection_reasons.append(f"substance_score < {threshold}")

    return EnrichedRepo(
        candidate=candidate,
        artifacts=artifacts,
        substance_score=round(score, 3),
        substance_reasons=reasons,
        rejection_reasons=rejection_reasons,
        is_rejected=bool(rejection_reasons),
    )


def _source_file_count(paths: list[str]) -> int:
    return sum(1 for path in paths if path.lower().endswith(SOURCE_EXTENSIONS))


def _meaningful_file_count(paths: list[str]) -> int:
    ignored = {"readme.md", "license", "license.md", "license.txt", "copying"}
    count = 0
    for path in paths:
        lower = path.lower()
        filename = lower.rsplit("/", 1)[-1]
        if filename in ignored or filename.startswith("."):
            continue
        if lower.endswith(SOURCE_EXTENSIONS) or lower.endswith(CONTENT_EXTENSIONS):
            count += 1
    return count


def _is_readme_only(paths: list[str]) -> bool:
    meaningful = [path.lower() for path in paths if not path.endswith("/")]
    return bool(meaningful) and all(path.startswith("readme") or path in {"license", "license.md"} for path in meaningful)


def _looks_generated(paths: list[str], readme_lower: str) -> bool:
    lower_paths = [path.lower() for path in paths]
    return (
        "create-next-app" in readme_lower
        or "vite + react" in readme_lower
        or ("package.json" in lower_paths and "src/app/page.tsx" in lower_paths and len(paths) < 8)
    )


def _has_usage_example(readme_lower: str) -> bool:
    return "```" in readme_lower or "usage" in readme_lower or "example" in readme_lower


def _has_install_instructions(readme_lower: str) -> bool:
    install_markers = (
        "pip install",
        "npm install",
        "pnpm install",
        "uv pip install",
        "poetry install",
        "cargo install",
        "go install",
        "git clone",
        "clone this repo",
        "download",
        "copy ",
        "add this",
        "how to use",
    )
    return any(marker in readme_lower for marker in install_markers)


def _has_strategic_signal(candidate: RepoCandidate, artifacts: RepoArtifacts, meaningful_file_count: int) -> bool:
    if candidate.stars >= 1000 and candidate.forks >= 100:
        return True
    if meaningful_file_count >= 10 and _matches_strategic_topics(candidate):
        return True
    if artifacts.has_docs or artifacts.has_examples:
        return True
    return False


def _matches_strategic_topics(candidate: RepoCandidate) -> bool:
    haystack = " ".join(
        [
            candidate.full_name.lower(),
            candidate.description.lower() if candidate.description else "",
            " ".join(topic.lower() for topic in candidate.topics),
        ]
    )
    terms = (
        "agent",
        "skill",
        "llm",
        "rag",
        "inference",
        "eval",
        "robot",
        "browser",
        "devtool",
        "automation",
        "mcp",
        "multimodal",
        "dataset",
        "prompt",
    )
    return any(term in haystack for term in terms)
