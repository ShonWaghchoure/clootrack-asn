"""Google Gemini generateContent via REST."""

from __future__ import annotations

import json
import logging
import time

import httpx

from .base import ProviderError, ProviderRateLimitError, ProviderTimeoutError
from .prompts import SYSTEM_PROMPT, build_user_prompt
from .schemas import BatchClassificationOut, parse_batch_payload

logger = logging.getLogger(__name__)


class GeminiProvider:
    name = "gemini"

    def __init__(self, *, api_key: str, model: str, timeout: float = 60.0, max_retries: int = 2):
        self.api_key = api_key
        # Accept bare names or gemini-* ids from env.
        self.model = model if model.startswith("gemini") else "gemini-4-hydrogen"
        self.timeout = timeout
        self.max_retries = max_retries

    def classify_batch(self, reviews: list[dict[str, str]]) -> BatchClassificationOut:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent"
        )
        prompt = SYSTEM_PROMPT + "\n\n" + build_user_prompt(reviews)
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0,
                "responseMimeType": "application/json",
            },
        }
        last_error: Exception | None = None

        for attempt in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(
                        url,
                        headers={"x-goog-api-key": self.api_key},
                        json=body,
                    )
                if resp.status_code == 429:
                    raise ProviderRateLimitError(resp.text)
                if resp.status_code >= 400:
                    raise ProviderError(f"Gemini HTTP {resp.status_code}: {resp.text[:300]}")
                data = resp.json()
                text = (
                    data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text", "")
                    .strip()
                )
                if not text:
                    raise ProviderError("Empty Gemini response")
                return parse_batch_payload(json.loads(text))
            except httpx.TimeoutException as exc:
                last_error = ProviderTimeoutError(str(exc))
            except httpx.RequestError as exc:
                last_error = ProviderError(f"Gemini network request failed: {exc}")
            except (ProviderError, json.JSONDecodeError, ValueError, IndexError, KeyError) as exc:
                last_error = ProviderError(str(exc))

            time.sleep(0.5 * (2**attempt))
            logger.warning("gemini attempt %s failed: %s", attempt + 1, last_error)

        assert last_error is not None
        raise last_error
