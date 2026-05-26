from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any


class OpenAIClient:
    def __init__(self, api_key: str, model: str = "gpt-5-mini") -> None:
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required for Tier 3 review")
        self.api_key = api_key
        self.model = model

    def create_json_response(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        schema: dict[str, Any],
        max_output_tokens: int = 2000,
    ) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "input": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_output_tokens": max_output_tokens,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": schema_name,
                    "schema": schema,
                    "strict": True,
                }
            },
        }
        response = self._post_json("https://api.openai.com/v1/responses", payload)
        text = _extract_output_text(response)
        return json.loads(text)

    def _post_json(self, url: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )

        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                if exc.code in {408, 409, 429, 500, 502, 503, 504} and attempt < 2:
                    time.sleep(2**attempt)
                    continue
                body_text = exc.read().decode("utf-8", errors="replace")
                raise RuntimeError(f"OpenAI API error {exc.code}: {body_text}") from exc
            except urllib.error.URLError as exc:
                if attempt < 2:
                    time.sleep(2**attempt)
                    continue
                raise RuntimeError(f"OpenAI API request failed: {exc}") from exc

        raise RuntimeError("OpenAI API request failed after retries")


def _extract_output_text(response: dict[str, Any]) -> str:
    if isinstance(response.get("output_text"), str):
        return response["output_text"]
    for output in response.get("output", []):
        for content in output.get("content", []):
            text = content.get("text")
            if isinstance(text, str):
                return text
    raise RuntimeError("OpenAI response did not include output text")
