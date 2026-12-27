"""Tests for TrustedRouter routing through the OpenAI-compatible client."""

import os
import unittest
from unittest.mock import MagicMock, patch

from funclip.llm.openai_api import (
    TRUSTEDROUTER_API_BASE,
    TRUSTEDROUTER_DEFAULT_HEADERS,
    openai_call,
)


class TestTrustedRouterRouting(unittest.TestCase):
    def _call(self, apikey, model, env):
        client = MagicMock()
        client.chat.completions.create.return_value.choices[0].message.content = "clip plan"
        with patch.dict(os.environ, env, clear=True):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                self.assertEqual(openai_call(apikey, model, "subtitle text"), "clip plan")
        return openai_cls, client.chat.completions.create.call_args[1]["model"]

    def test_prefix_routes_to_trustedrouter_with_app_headers(self):
        openai_cls, model = self._call("tr-key", "trustedrouter/anthropic/claude-sonnet-5.5", {})
        openai_cls.assert_called_once_with(
            api_key="tr-key",
            base_url=TRUSTEDROUTER_API_BASE,
            default_headers=TRUSTEDROUTER_DEFAULT_HEADERS,
        )
        self.assertEqual(model, "anthropic/claude-sonnet-5.5")
        self.assertEqual(
            TRUSTEDROUTER_DEFAULT_HEADERS,
            {
                "HTTP-Referer": "https://github.com/modelscope/FunClip",
                "X-Title": "FunClip",
            },
        )

    def test_only_the_first_prefix_is_removed(self):
        _, model = self._call("tr-key", "trustedrouter/trustedrouter/auto", {})
        self.assertEqual(model, "trustedrouter/auto")

    def test_key_and_base_url_come_from_env(self):
        openai_cls, _ = self._call(
            "",
            "trustedrouter/moonshotai/kimi-k3",
            {
                "TRUSTEDROUTER_API_KEY": "env-key",
                "TRUSTEDROUTER_API_BASE": "https://gateway.example.com/v1",
            },
        )
        self.assertEqual(openai_cls.call_args[1]["api_key"], "env-key")
        self.assertEqual(openai_cls.call_args[1]["base_url"], "https://gateway.example.com/v1")

    def test_other_gateways_do_not_get_the_headers(self):
        openai_cls, _ = self._call("key", "martllm/openai/gpt-6.1-sol", {})
        self.assertNotIn("default_headers", openai_cls.call_args[1])

    def test_missing_key_does_not_fall_back_to_openai_key(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "openai-only-key"}, clear=True):
            with patch("funclip.llm.openai_api.OpenAI") as openai_cls:
                with self.assertRaisesRegex(ValueError, "TRUSTEDROUTER_API_KEY"):
                    openai_call("", "trustedrouter/openai/gpt-6.1-sol", "text")
        openai_cls.assert_not_called()


if __name__ == "__main__":
    unittest.main()
