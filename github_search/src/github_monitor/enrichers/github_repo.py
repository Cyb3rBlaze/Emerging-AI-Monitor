from __future__ import annotations

from datetime import datetime, timedelta, timezone

from github_monitor.github_client import GitHubClient
from github_monitor.models import RepoArtifacts, RepoCandidate
from github_monitor.progress import ProgressCallback, null_progress

PACKAGE_FILES = [
    "pyproject.toml",
    "requirements.txt",
    "package.json",
    "Cargo.toml",
    "go.mod",
]


def enrich_repo(
    client: GitHubClient,
    candidate: RepoCandidate,
    *,
    progress: ProgressCallback = null_progress,
) -> RepoArtifacts:
    progress(f"Fetching README for {candidate.full_name}")
    readme = _safe_value(
        client.get_readme,
        candidate.full_name,
        progress=progress,
        default=None,
        label=f"README for {candidate.full_name}",
    )

    progress(f"Fetching file tree for {candidate.full_name}")
    tree_paths = _safe_value(
        client.get_tree_paths,
        candidate.full_name,
        candidate.default_branch,
        progress=progress,
        default=[],
        label=f"file tree for {candidate.full_name}",
    )
    lower_paths = [path.lower() for path in tree_paths]

    package_files: dict[str, str] = {}
    for package_file in PACKAGE_FILES:
        if package_file.lower() in lower_paths:
            progress(f"Fetching package file {package_file} for {candidate.full_name}")
            text = _safe_value(
                client.get_file_text,
                candidate.full_name,
                package_file,
                candidate.default_branch,
                progress=progress,
                default=None,
                label=f"package file {package_file} for {candidate.full_name}",
            )
            if text:
                package_files[package_file] = text[:20000]

    progress(f"Fetching activity signals for {candidate.full_name}")
    releases = _safe_list(client.get_releases, candidate.full_name, progress=progress)
    contributors = _safe_list(client.get_contributors, candidate.full_name, progress=progress)
    commits = _safe_list(client.get_recent_commits, candidate.full_name, progress=progress)

    return RepoArtifacts(
        readme=readme[:50000] if readme else None,
        tree_paths=tree_paths,
        package_files=package_files,
        has_examples=_has_path_prefix(lower_paths, "examples/") or _has_path_prefix(lower_paths, "example/"),
        has_docs=_has_path_prefix(lower_paths, "docs/") or _has_path_prefix(lower_paths, "doc/"),
        has_tests=_has_path_prefix(lower_paths, "tests/") or _has_path_prefix(lower_paths, "test/"),
        has_ci=any(path.startswith(".github/workflows/") for path in lower_paths),
        has_dockerfile="dockerfile" in lower_paths or "docker-compose.yml" in lower_paths,
        has_license_file=any(_is_license_path(path) for path in lower_paths),
        recent_release=_has_recent_release(releases),
        contributor_count=len(contributors),
        recent_commit_count=len(commits),
    )


def _has_path_prefix(paths: list[str], prefix: str) -> bool:
    return any(path.startswith(prefix) for path in paths)


def _is_license_path(path: str) -> bool:
    filename = path.rsplit("/", 1)[-1]
    return filename in {"license", "license.md", "license.txt", "copying"} or filename.startswith("license-")


def _has_recent_release(releases: list[dict[str, object]]) -> bool:
    cutoff = datetime.now(timezone.utc) - timedelta(days=90)
    for release in releases:
        published = release.get("published_at")
        if isinstance(published, str) and datetime.fromisoformat(published.replace("Z", "+00:00")) >= cutoff:
            return True
    return False


def _safe_list(method: object, *args: object, progress: ProgressCallback = null_progress) -> list[dict[str, object]]:
    try:
        result = method(*args, progress=progress)  # type: ignore[operator]
    except TypeError:
        result = method(*args)  # type: ignore[operator]
    except RuntimeError as exc:
        progress(f"Skipping optional activity fetch after retries: {exc}")
        return []
    return result if isinstance(result, list) else []


def _safe_value(
    method: object,
    *args: object,
    progress: ProgressCallback,
    default: object,
    label: str,
) -> object:
    try:
        return method(*args, progress=progress)  # type: ignore[operator]
    except TypeError:
        return method(*args)  # type: ignore[operator]
    except RuntimeError as exc:
        progress(f"Skipping {label} after retries: {exc}")
        return default
