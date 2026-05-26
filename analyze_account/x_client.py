from __future__ import annotations

import time
from typing import Any

import httpx


TWEET_FIELDS = "id,text,created_at,public_metrics,entities,referenced_tweets,conversation_id"
USER_FIELDS = "id,name,username,description,profile_image_url,public_metrics,created_at,verified"


class XApiError(RuntimeError):
    pass


class XClient:
    BASE_URL = "https://api.x.com"

    def __init__(self, bearer_token: str):
        if not bearer_token:
            raise ValueError("X_BEARER_TOKEN is not configured")
        self.client = httpx.Client(
            base_url=self.BASE_URL,
            headers={"Authorization": f"Bearer {bearer_token}"},
            timeout=60.0,
        )

    def close(self) -> None:
        self.client.close()

    def _request(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        last_response: httpx.Response | None = None
        for attempt in range(3):
            response = self.client.get(path, params=params)
            last_response = response
            if response.status_code == 429:
                reset_at = int(response.headers.get("x-rate-limit-reset", "0") or "0")
                wait = max(reset_at - int(time.time()), 10)
                time.sleep(min(wait, 60))
                continue
            if response.status_code in {401, 403}:
                raise XApiError(f"X API denied {path}: {response.status_code} {response.text[:300]}")
            if response.is_error:
                raise XApiError(f"X API failed {path}: {response.status_code} {response.text[:300]}")
            return response.json()

        assert last_response is not None
        raise XApiError(
            f"X API rate limit did not clear for {path}: "
            f"{last_response.status_code} {last_response.text[:300]}"
        )

    def lookup_user(self, username: str) -> dict[str, Any] | None:
        data = self._request(
            f"/2/users/by/username/{username}",
            params={"user.fields": USER_FIELDS},
        )
        return data.get("data")

    def get_user_tweets(self, user_id: str, max_results: int = 30) -> list[dict[str, Any]]:
        data = self._request(
            f"/2/users/{user_id}/tweets",
            params={
                "tweet.fields": TWEET_FIELDS,
                "max_results": max(5, min(max_results, 100)),
                "exclude": "retweets,replies",
            },
        )
        return data.get("data", [])

    def get_following(self, user_id: str, max_results: int = 100) -> list[dict[str, Any]]:
        collected: list[dict[str, Any]] = []
        pagination_token: str | None = None
        while len(collected) < max_results:
            params: dict[str, Any] = {
                "user.fields": USER_FIELDS,
                "max_results": max(1, min(1000, max_results - len(collected))),
            }
            if pagination_token:
                params["pagination_token"] = pagination_token
            data = self._request(f"/2/users/{user_id}/following", params=params)
            collected.extend(data.get("data", []))
            pagination_token = data.get("meta", {}).get("next_token")
            if not pagination_token:
                break
        return collected[:max_results]

