from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

from github_monitor.models import QueryLane


def load_query_lanes(path: Path) -> list[QueryLane]:
    """Load the simple query_lanes.yaml shape used by this project."""
    lanes: list[QueryLane] = []
    current_name: str | None = None
    current_terms: list[str] = []
    current_min_stars: int | None = None
    in_terms = False

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped == "lanes:":
            continue

        if line.startswith("  ") and not line.startswith("    ") and stripped.endswith(":"):
            if current_name is not None:
                lanes.append(_build_lane(current_name, current_terms, current_min_stars))
            current_name = stripped[:-1]
            current_terms = []
            current_min_stars = None
            in_terms = False
            continue

        if current_name is None:
            continue

        if stripped == "terms:":
            in_terms = True
            continue

        if stripped.startswith("min_stars:"):
            current_min_stars = int(stripped.split(":", 1)[1].strip())
            in_terms = False
            continue

        if in_terms and stripped.startswith("- "):
            current_terms.append(_unquote_yaml_scalar(stripped[2:].strip()))

    if current_name is not None:
        lanes.append(_build_lane(current_name, current_terms, current_min_stars))

    return lanes


def _build_lane(name: str, terms: list[str], min_stars: int | None) -> QueryLane:
    if not terms:
        raise ValueError(f"Query lane {name!r} has no terms")
    if min_stars is None:
        raise ValueError(f"Query lane {name!r} is missing min_stars")
    return QueryLane(name=name, terms=terms, min_stars=min_stars)


def _unquote_yaml_scalar(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def load_excluded_repos(path: Path) -> set[str]:
    if not path.exists():
        return set()
    excluded: set[str] = set()
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        repo = normalize_repo_name(raw_line.strip())
        if not repo:
            continue
        excluded.add(repo)
    return excluded


def normalize_repo_name(value: str) -> str | None:
    value = value.strip()
    if not value or value.startswith("#"):
        return None
    if "#" in value:
        value = value.split("#", 1)[0].strip()
    value = value.removesuffix(".git").strip("/")
    if value.startswith("http://") or value.startswith("https://"):
        parsed = urlparse(value)
        if parsed.netloc.lower() not in {"github.com", "www.github.com"}:
            return None
        value = parsed.path.strip("/")
    elif value.startswith("github.com/"):
        value = value.removeprefix("github.com/").strip("/")

    parts = [part for part in value.split("/") if part]
    if len(parts) < 2:
        return None
    return f"{parts[0]}/{parts[1]}".lower()
