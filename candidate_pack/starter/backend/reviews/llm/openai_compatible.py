"""OpenAI-compatible chat completions (OpenAI, Groq, custom base URL)."""

from __future__ import annotations

import json
import logging
import time

from .base import ProviderError, ProviderRateLimitError, ProviderTimeoutError
from .prompts import SYSTEM_PROMPT, build_user_prompt
from .schemas import BatchClassificationOut, parse_batch_payload

logger = logging.getLogger(__name__)


class OpenAICompatibleProvider:
    name = "openai"

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str | None = None,
        provider_name: str = "openai",
        timeout: float = 60.0,
        max_retries: int = 2,
    ):
        self.name = provider_name
        self.api_key = api_key
        self.model = model
        self.base_url = base_url
        self.timeout = timeout
        self.max_retries = max_retries

    def classify_batch(self, reviews: list[dict[str, str]]) -> BatchClassificationOut:
        from openai import APITimeoutError, OpenAI, RateLimitError

        client_kwargs: dict = {"api_key": self.api_key, "timeout": self.timeout}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url
        client = OpenAI(**client_kwargs)

        user_prompt = build_user_prompt(reviews)
        last_error: Exception | None = None

        for attempt in range(self.max_retries + 1):
            try:
                response = client.chat.completions.create(
                    model=self.model,
                    temperature=0,
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                )
                content = (response.choices[0].message.content or "").strip()
                if not content:
                    raise ProviderError("Empty model response")
                try:
                    payload = json.loads(content)
                except json.JSONDecodeError as exc:
                    raise ProviderError(f"Malformed JSON from provider: {exc}") from exc
                return parse_batch_payload(payload)
            except RateLimitError as exc:
                last_error = ProviderRateLimitError(str(exc))
            except APITimeoutError as exc:
                last_error = ProviderTimeoutError(str(exc))
            except ProviderError as exc:
                last_error = exc
            except Exception as exc:  # noqa: BLE001 — normalize vendor errors
                last_error = ProviderError(str(exc))

            sleep_for = 0.5 * (2**attempt)
            logger.warning(
                "%s classify attempt %s failed: %s; retrying in %.1fs",
                self.name,
                attempt + 1,
                last_error,
                sleep_for,
            )
            time.sleep(sleep_for)

        assert last_error is not None
        raise last_error
