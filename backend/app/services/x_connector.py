import asyncio
import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

TWEET_FIELDS = "id,text,created_at,public_metrics,entities,referenced_tweets,conversation_id"
USER_FIELDS = "id,name,username,description,profile_image_url,public_metrics,created_at"
EXPANSIONS = "author_id,referenced_tweets.id"


class XClient:
    BASE_URL = "https://api.x.com"

    def __init__(self, bearer_token: str | None = None):
        self.bearer_token = bearer_token or settings.x_bearer_token
        self._client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers={"Authorization": f"Bearer {self.bearer_token}"},
            timeout=60.0,
        )

    async def close(self):
        await self._client.aclose()

    async def _request(self, method: str, path: str, **kwargs) -> dict[str, Any]:
        for attempt in range(3):
            try:
                resp = await self._client.request(method, path, **kwargs)
            except (httpx.ConnectTimeout, httpx.ReadTimeout, httpx.ConnectError) as e:
                logger.warning(f"Connection error: {e} (attempt {attempt + 1}/3)")
                if attempt < 2:
                    await asyncio.sleep(5)
                    continue
                raise
            if resp.status_code == 429:
                reset = int(resp.headers.get("x-rate-limit-reset", 0))
                wait = max(reset - int(asyncio.get_event_loop().time()), 5)
                logger.warning(f"Rate limited, waiting {wait}s (attempt {attempt + 1})")
                await asyncio.sleep(min(wait, 60))
                continue
            if resp.is_error:
                logger.warning(
                    "X API request failed: %s %s -> %s; body=%s",
                    method,
                    path,
                    resp.status_code,
                    resp.text[:500],
                )
            resp.raise_for_status()
            return resp.json()
        raise httpx.HTTPStatusError(
            "Rate limit exceeded after retries", request=resp.request, response=resp
        )

    async def get_tweet(self, tweet_id: str) -> dict[str, Any]:
        data = await self._request(
            "GET",
            f"/2/tweets/{tweet_id}",
            params={
                "tweet.fields": TWEET_FIELDS,
                "user.fields": USER_FIELDS,
                "expansions": EXPANSIONS,
            },
        )
        return data.get("data", {})

    async def lookup_user(self, username: str) -> dict[str, Any]:
        data = await self._request(
            "GET",
            f"/2/users/by/username/{username}",
            params={"user.fields": USER_FIELDS},
        )
        return data.get("data", {})

    async def get_user_tweets(
        self,
        user_id: str,
        since_id: str | None = None,
        max_results: int = 100,
    ) -> list[dict[str, Any]]:
        all_tweets = []
        params: dict[str, Any] = {
            "tweet.fields": TWEET_FIELDS,
            "user.fields": USER_FIELDS,
            "expansions": EXPANSIONS,
            "max_results": min(max_results, 100),
        }
        if since_id:
            params["since_id"] = since_id

        pagination_token = None
        while True:
            if pagination_token:
                params["pagination_token"] = pagination_token
            data = await self._request("GET", f"/2/users/{user_id}/tweets", params=params)
            tweets = data.get("data", [])
            includes = data.get("includes", {})
            # attach includes to each tweet for full context
            for tweet in tweets:
                tweet["_includes"] = includes
            all_tweets.extend(tweets)

            pagination_token = data.get("meta", {}).get("next_token")
            if not pagination_token or len(all_tweets) >= max_results:
                break
        return all_tweets

    async def search_recent(
        self,
        query: str,
        since_id: str | None = None,
        max_results: int = 100,
    ) -> list[dict[str, Any]]:
        all_tweets = []
        params: dict[str, Any] = {
            "query": query,
            "tweet.fields": TWEET_FIELDS,
            "user.fields": USER_FIELDS,
            "expansions": EXPANSIONS,
            "max_results": min(max_results, 100),
        }
        if since_id:
            params["since_id"] = since_id

        pagination_token = None
        while True:
            if pagination_token:
                params["next_token"] = pagination_token
            data = await self._request("GET", "/2/tweets/search/recent", params=params)
            tweets = data.get("data", [])
            includes = data.get("includes", {})
            for tweet in tweets:
                tweet["_includes"] = includes
            all_tweets.extend(tweets)

            pagination_token = data.get("meta", {}).get("next_token")
            if not pagination_token or len(all_tweets) >= max_results:
                break
        return all_tweets
