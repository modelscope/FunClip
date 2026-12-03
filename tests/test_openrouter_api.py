"""Tests for OpenRouter routing through the OpenAI-compatible client."""

import os
import unittest
from unittest.mock import MagicMock, patch

from funclip.llm.openai_api import (
    OPENROUTER_API_BASE,
    OPENROUTER_DEFAULT_HEADERS,
    openai_call,
)


def _mock_completion(content="ok"):
    completion = MagicMock()
    completion.choices = [MagicMock()]
    completion.choices[0].message.content = content
    return completion


class TestOpenRouterRouting(unittest.TestCase):
    def test_openrouter_prefix_routes_to_openrouter_with_headers(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion("clip plan")

        with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
            result = openai_call(
                "or-key",
                "openrouter/openai/gpt-4o-mini",
                "subtitle text",
                "find highlights",
            )

        self.assertEqual(result, "clip plan")
        openai_cls.assert_called_once_with(
            api_key="or-key",
            base_url=OPENROUTER_API_BASE,
            default_headers=OPENROUTER_DEFAULT_HEADERS,
        )
        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(call_kwargs["model"], "openai/gpt-4o-mini")
        self.assertEqual(
            call_kwargs["messages"],
            [
                {"role": "system", "content": "find highlights"},
                {"role": "user", "content": "subtitle text"},
            ],
        )

    def test_openrouter_headers_use_documented_names(self):
        self.assertEqual(
            OPENROUTER_DEFAULT_HEADERS,
            {
                "HTTP-Referer": "https://github.com/modelscope/FunClip",
                "X-OpenRouter-Title": "FunClip",
            },
        )

    def test_openrouter_nested_model_slug_preserves_provider_segment(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch("funclip.llm.openai_api.OpenAI", return_value=client):
            openai_call(
                "or-key",
                "openrouter/meta-llama/llama-3.3-70b-instruct:free",
                "text",
            )

        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(
            call_kwargs["model"],
            "meta-llama/llama-3.3-70b-instruct:free",
        )

    def test_openrouter_api_key_falls_back_to_env(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "env-or-key"}, clear=False):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                openai_call("", "openrouter/anthropic/claude-sonnet-5", "text")

        openai_cls.assert_called_once_with(
            api_key="env-or-key",
            base_url=OPENROUTER_API_BASE,
            default_headers=OPENROUTER_DEFAULT_HEADERS,
        )
        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(call_kwargs["model"], "anthropic/claude-sonnet-5")

    def test_openrouter_explicit_api_key_takes_precedence_over_env(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "env-or-key"}, clear=False):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                openai_call("explicit-or-key", "openrouter/deepseek/deepseek-chat", "text")

        openai_cls.assert_called_once_with(
            api_key="explicit-or-key",
            base_url=OPENROUTER_API_BASE,
            default_headers=OPENROUTER_DEFAULT_HEADERS,
        )

    def test_openrouter_api_base_env_overrides(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch.dict(
            os.environ,
            {"OPENROUTER_API_BASE": "https://gateway.example.com/api/v1"},
            clear=False,
        ):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                openai_call("or-key", "openrouter/openai/gpt-4o-mini", "text")

        openai_cls.assert_called_once_with(
            api_key="or-key",
            base_url="https://gateway.example.com/api/v1",
            default_headers=OPENROUTER_DEFAULT_HEADERS,
        )

    def test_openrouter_blank_api_base_env_uses_default(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch.dict(
            os.environ,
            {"OPENROUTER_API_BASE": "   "},
            clear=False,
        ):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                openai_call("or-key", "openrouter/openai/gpt-4o-mini", "text")

        openai_cls.assert_called_once_with(
            api_key="or-key",
            base_url=OPENROUTER_API_BASE,
            default_headers=OPENROUTER_DEFAULT_HEADERS,
        )

    def test_empty_openrouter_model_raises(self):
        with self.assertRaises(ValueError):
            openai_call("or-key", "openrouter/", "text")

    def test_whitespace_openrouter_model_raises(self):
        with self.assertRaises(ValueError):
            openai_call("or-key", "openrouter/   ", "text")

    def test_missing_openrouter_key_does_not_fall_back_to_openai_key(self):
        with patch.dict(
            os.environ,
            {"OPENAI_API_KEY": "openai-only-key"},
            clear=True,
        ):
            with patch("funclip.llm.openai_api.OpenAI") as openai_cls:
                with self.assertRaisesRegex(ValueError, "OPENROUTER_API_KEY"):
                    openai_call("", "openrouter/openai/gpt-4o-mini", "text")

        openai_cls.assert_not_called()

    def test_non_openrouter_model_omits_openrouter_headers(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion("direct")

        with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
            result = openai_call("openai-key", "gpt-4-turbo", "text")

        self.assertEqual(result, "direct")
        openai_cls.assert_called_once_with(
            api_key="openai-key",
            base_url=None,
        )
        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(call_kwargs["model"], "gpt-4-turbo")


if __name__ == "__main__":
    unittest.main()
