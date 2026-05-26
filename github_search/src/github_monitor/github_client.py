from __future__ import annotations

import json
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from typing import Any

from github_monitor.progress import ProgressCallback, null_progress


class GitHubClient:
    def __init__(
        self,
        token: str | None = None,
        user_agent: str = "github-emerging-tech-monitor",
        timeout_seconds: float = 15,
        max_retries: int = 3,
    ) -> None:
        self.token = token
        self.user_agent = user_agent
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    def search_repositories(
        self,
        query: str,
        *,
        sort: str = "stars",
        order: str = "desc",
        per_page: int = 50,
        max_pages: int = 2,
        progress: ProgressCallback = null_progress,
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for page in range(1, max_pages + 1):
            progress(f"GitHub search page {page}/{max_pages}: {query}")
            response = self._get_json(
                "https://api.github.com/search/repositories",
                {
                    "q": query,
                    "sort": sort,
                    "order": order,
                    "per_page": str(per_page),
                    "page": str(page),
                },
                progress=progress,
                label=f"search page {page}",
            )
            page_items = response.get("items", [])
            progress(f"GitHub returned {len(page_items)} repos on page {page}")
            if not page_items:
                break
            items.extend(page_items)
            if len(page_items) < per_page:
                break
        return items

    def get_readme(self, full_name: str, *, progress: ProgressCallback = null_progress) -> str | None:
        try:
            response = self._get_json(
                f"https://api.github.com/repos/{full_name}/readme",
                {},
                progress=progress,
                label=f"{full_name} README metadata",
            )
        except RuntimeError as exc:
            if "GitHub API error 404" in str(exc):
                return None
            raise
        download_url = response.get("download_url")
        if not download_url:
            return None
        return self._get_text(download_url, progress=progress, label=f"{full_name} README body")

    def get_tree_paths(self, full_name: str, branch: str, *, progress: ProgressCallback = null_progress) -> list[str]:
        response = self._get_json(
            f"https://api.github.com/repos/{full_name}/git/trees/{branch}",
            {"recursive": "1"},
            progress=progress,
            label=f"{full_name} file tree",
        )
        return [item["path"] for item in response.get("tree", []) if item.get("type") == "blob" and item.get("path")]

    def get_file_text(
        self,
        full_name: str,
        path: str,
        branch: str,
        *,
        progress: ProgressCallback = null_progress,
    ) -> str | None:
        url = f"https://raw.githubusercontent.com/{full_name}/{branch}/{path}"
        try:
            return self._get_text(url, progress=progress, label=f"{full_name}/{path}")
        except RuntimeError:
            return None

    def get_releases(
        self,
        full_name: str,
        per_page: int = 10,
        *,
        progress: ProgressCallback = null_progress,
    ) -> list[dict[str, Any]]:
        return self._get_json(
            f"https://api.github.com/repos/{full_name}/releases",
            {"per_page": str(per_page)},
            progress=progress,
            label=f"{full_name} releases",
        )

    def get_contributors(
        self,
        full_name: str,
        per_page: int = 10,
        *,
        progress: ProgressCallback = null_progress,
    ) -> list[dict[str, Any]]:
        return self._get_json(
            f"https://api.github.com/repos/{full_name}/contributors",
            {"per_page": str(per_page), "anon": "true"},
            progress=progress,
            label=f"{full_name} contributors",
        )

    def get_recent_commits(
        self,
        full_name: str,
        since_days: int = 30,
        per_page: int = 30,
        *,
        progress: ProgressCallback = null_progress,
    ) -> list[dict[str, Any]]:
        since = (date.today() - timedelta(days=since_days)).isoformat()
        return self._get_json(
            f"https://api.github.com/repos/{full_name}/commits",
            {"since": f"{since}T00:00:00Z", "per_page": str(per_page)},
            progress=progress,
            label=f"{full_name} recent commits",
        )

    def _get_json(
        self,
        url: str,
        params: dict[str, str],
        *,
        progress: ProgressCallback = null_progress,
        label: str = "GitHub request",
    ) -> dict[str, Any]:
        encoded = urllib.parse.urlencode(params)
        request_url = f"{url}?{encoded}" if encoded else url
        request = urllib.request.Request(request_url, headers=self._headers())

        for attempt in range(1, self.max_retries + 1):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                if exc.code in {403, 429} and attempt < self.max_retries:
                    reset = exc.headers.get("x-ratelimit-reset")
                    delay = _rate_limit_delay(reset) if reset else 2**attempt
                    progress(f"{label} hit HTTP {exc.code}; retrying in {delay:.1f}s ({attempt}/{self.max_retries})")
                    time.sleep(delay)
                    continue
                body = exc.read().decode("utf-8", errors="replace")
                raise RuntimeError(f"GitHub API error {exc.code}: {body}") from exc
            except (urllib.error.URLError, TimeoutError, socket.timeout) as exc:
                if attempt < self.max_retries:
                    delay = 2 ** (attempt - 1)
                    progress(f"{label} timed out or failed; retrying in {delay:.1f}s ({attempt}/{self.max_retries}): {exc}")
                    time.sleep(delay)
                    continue
                raise RuntimeError(f"GitHub API request failed: {exc}") from exc

        raise RuntimeError("GitHub API request failed after retries")

    def _get_text(
        self,
        url: str,
        *,
        progress: ProgressCallback = null_progress,
        label: str = "GitHub text request",
    ) -> str:
        request = urllib.request.Request(url, headers=self._headers())
        for attempt in range(1, self.max_retries + 1):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                    return response.read().decode("utf-8", errors="replace")
            except urllib.error.HTTPError as exc:
                if exc.code in {403, 429} and attempt < self.max_retries:
                    reset = exc.headers.get("x-ratelimit-reset")
                    delay = _rate_limit_delay(reset) if reset else 2**attempt
                    progress(f"{label} hit HTTP {exc.code}; retrying in {delay:.1f}s ({attempt}/{self.max_retries})")
                    time.sleep(delay)
                    continue
                body = exc.read().decode("utf-8", errors="replace")
                raise RuntimeError(f"GitHub API error {exc.code}: {body}") from exc
            except (urllib.error.URLError, TimeoutError, socket.timeout) as exc:
                if attempt < self.max_retries:
                    delay = 2 ** (attempt - 1)
                    progress(f"{label} timed out or failed; retrying in {delay:.1f}s ({attempt}/{self.max_retries}): {exc}")
                    time.sleep(delay)
                    continue
                raise RuntimeError(f"GitHub API request failed: {exc}") from exc
        raise RuntimeError("GitHub text request failed after retries")

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": self.user_agent,
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers


def _rate_limit_delay(reset: str) -> float:
    try:
        return max(float(reset) - time.time(), 1.0)
    except ValueError:
        return 1.0
