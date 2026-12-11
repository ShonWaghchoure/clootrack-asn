"""Anthropic Messages API via HTTP (no hard dependency beyond httpx)."""

from __future__ import annotations

import json
import logging
import time

import httpx

from .base import ProviderError, ProviderRateLimitError, ProviderTimeoutError
from .prompts import SYSTEM_PROMPT, build_user_prompt
from .schemas import BatchClassificationOut, parse_batch_payload

logger = logging.getLogger(__name__)


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, *, api_key: str, model: str, timeout: float = 60.0, max_retries: int = 2):
        self.api_key = api_key
        self.model = model if model.startswith("claude") else "claude-3-5-haiku-latest"
        self.timeout = timeout
        self.max_retries = max_retries

    def classify_batch(self, reviews: list[dict[str, str]]) -> BatchClassificationOut:
        body = {
            "model": self.model,
            "max_tokens": 4096,
            "system": SYSTEM_PROMPT,
            "messages": [
                {
                    "role": "user",
                    "content": build_user_prompt(reviews)
                    + "\n\nReturn ONLY a JSON object, no markdown.",
                }
            ],
        }
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        last_error: Exception | None = None

        for attempt in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(
                        "https://api.anthropic.com/v1/messages",
                        headers=headers,
                        json=body,
                    )
                if resp.status_code == 429:
                    raise ProviderRateLimitError(resp.text)
                if resp.status_code >= 400:
                    raise ProviderError(f"Anthropic HTTP {resp.status_code}: {resp.text[:300]}")
                data = resp.json()
                text = "".join(
                    part.get("text", "")
                    for part in data.get("content", [])
                    if part.get("type") == "text"
                ).strip()
                if text.startswith("```"):
                    text = text.strip("`")
                    if text.startswith("json"):
                        text = text[4:].strip()
                return parse_batch_payload(json.loads(text))
            except httpx.TimeoutException as exc:
                last_error = ProviderTimeoutError(str(exc))
            except (ProviderError, json.JSONDecodeError, ValueError) as exc:
                last_error = ProviderError(str(exc))

            time.sleep(0.5 * (2**attempt))
            logger.warning("anthropic attempt %s failed: %s", attempt + 1, last_error)

        assert last_error is not None
        raise last_error
