import json
from unittest.mock import MagicMock, patch

import httpx
from django.test import TestCase

from reviews.llm.base import ProviderError
from reviews.llm.gemini_provider import GeminiProvider


class GeminiProviderTests(TestCase):
    @patch("reviews.llm.gemini_provider.httpx.Client")
    def test_uses_current_model_default_and_secret_header(self, client_factory):
        response = MagicMock()
        response.status_code = 200
        response.json.return_value = {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps(
                                    {
                                        "results": [
                                            {
                                                "review_id": "G-1",
                                                "labels": [
                                                    {
                                                        "theme": "Service",
                                                        "sub_theme": "Response Time",
                                                        "sentiment": "negative",
                                                    }
                                                ],
                                            }
                                        ]
                                    }
                                )
                            }
                        ]
                    }
                }
            ]
        }
        client = MagicMock()
        client.post.return_value = response
        client_factory.return_value.__enter__.return_value = client

        provider = GeminiProvider(
            api_key="test-key",
            model="gpt-4o-mini",
            max_retries=0,
        )
        result = provider.classify_batch(
            [{"review_id": "G-1", "review_text": "The service never replied", "rating": "1"}]
        )

        request_url, request_kwargs = client.post.call_args
        self.assertIn("gemini-4-hydrogen:generateContent", request_url[0])
        self.assertEqual(request_kwargs["headers"], {"x-goog-api-key": "test-key"})
        self.assertNotIn("params", request_kwargs)
        self.assertEqual(result.results[0].labels[0].theme, "Service")

    @patch("reviews.llm.gemini_provider.time.sleep")
    @patch("reviews.llm.gemini_provider.httpx.Client")
    def test_network_errors_are_reported_as_provider_errors(
        self, client_factory, sleep
    ):
        client = MagicMock()
        client.post.side_effect = httpx.ConnectError("DNS unavailable")
        client_factory.return_value.__enter__.return_value = client
        provider = GeminiProvider(
            api_key="test-key",
            model="gemini-4-hydrogen",
            max_retries=0,
        )

        with self.assertRaisesRegex(ProviderError, "Gemini network request failed"):
            provider.classify_batch(
                [{"review_id": "G-2", "review_text": "The app did not load", "rating": "1"}]
            )

        client.post.assert_called_once()
        sleep.assert_called_once()
