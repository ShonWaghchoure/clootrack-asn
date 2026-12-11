"""Provider protocol and factory."""

from __future__ import annotations

import logging
from typing import Protocol, runtime_checkable

from django.conf import settings

from .schemas import BatchClassificationOut

logger = logging.getLogger(__name__)


class ProviderError(Exception):
    """Base error for classification providers."""


class ProviderTimeoutError(ProviderError):
    pass


class ProviderRateLimitError(ProviderError):
    pass


@runtime_checkable
class ClassificationProvider(Protocol):
    name: str

    def classify_batch(self, reviews: list[dict[str, str]]) -> BatchClassificationOut:
        """Classify a batch of {review_id, review_text} dicts."""


def _first_configured_key() -> tuple[str, str] | None:
    """Return (provider_name, api_key) for the first non-empty standard key."""
    mapping = [
        ("openai", "OPENAI_API_KEY"),
        ("anthropic", "ANTHROPIC_API_KEY"),
        ("gemini", "GEMINI_API_KEY"),
        ("groq", "GROQ_API_KEY"),
    ]
    import os

    for provider, env_name in mapping:
        key = (os.environ.get(env_name) or "").strip()
        if key:
            return provider, key
    return None


def get_classification_provider() -> ClassificationProvider:
    """Build a provider from env. Falls back to deterministic local classifier."""
    from .fallback import FallbackProvider
    from .openai_compatible import OpenAICompatibleProvider

    override = (getattr(settings, "LLM_PROVIDER", "") or "").strip().lower()
    configured = _first_configured_key()

    if not configured and not override:
        logger.warning("No LLM API key configured; using deterministic FallbackProvider")
        return FallbackProvider()

    provider_name = override or (configured[0] if configured else "")
    api_key = configured[1] if configured else ""

    # If override is set, prefer that provider's key.
    import os

    key_by_provider = {
        "openai": os.environ.get("OPENAI_API_KEY", "").strip(),
        "anthropic": os.environ.get("ANTHROPIC_API_KEY", "").strip(),
        "gemini": os.environ.get("GEMINI_API_KEY", "").strip(),
        "groq": os.environ.get("GROQ_API_KEY", "").strip(),
    }
    if override:
        api_key = key_by_provider.get(override, "")
        provider_name = override

    if not api_key:
        logger.warning(
            "LLM provider %s selected but no API key; using FallbackProvider",
            provider_name or "unknown",
        )
        return FallbackProvider()

    model = getattr(settings, "LLM_MODEL", "gpt-4o-mini")
    base_url = getattr(settings, "LLM_BASE_URL", "") or None
    timeout = float(getattr(settings, "LLM_TIMEOUT_SECONDS", 60))
    max_retries = int(getattr(settings, "LLM_MAX_RETRIES", 2))

    if provider_name in ("openai", "groq"):
        if provider_name == "groq" and not base_url:
            base_url = "https://api.groq.com/openai/v1"
        return OpenAICompatibleProvider(
            api_key=api_key,
            model=model,
            base_url=base_url,
            provider_name=provider_name,
            timeout=timeout,
            max_retries=max_retries,
        )

    if provider_name == "anthropic":
        from .anthropic_provider import AnthropicProvider

        return AnthropicProvider(
            api_key=api_key,
            model=model,
            timeout=timeout,
            max_retries=max_retries,
        )

    if provider_name == "gemini":
        from .gemini_provider import GeminiProvider

        return GeminiProvider(
            api_key=api_key,
            model=model,
            timeout=timeout,
            max_retries=max_retries,
        )

    logger.warning("Unknown LLM_PROVIDER=%s; using FallbackProvider", provider_name)
    return FallbackProvider()
