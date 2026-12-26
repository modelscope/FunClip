"""Tests for MartLLM routing through the OpenAI-compatible client."""

import os
import unittest
from unittest.mock import MagicMock, patch

from funclip.llm.openai_api import (
    MARTLLM_API_BASE,
    openai_call,
)


def _mock_completion(content="ok"):
    completion = MagicMock()
    completion.choices = [MagicMock()]
    completion.choices[0].message.content = content
    return completion


class TestMartLLMRouting(unittest.TestCase):
    def test_martllm_prefix_uses_martllm_base_url(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion("clip plan")

        with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
            result = openai_call(
                "atl-key",
                "martllm/DeepSeek-V4.1-Flash",
                "subtitle text",
                "find highlights",
            )

        self.assertEqual(result, "clip plan")
        openai_cls.assert_called_once_with(
            api_key="atl-key",
            base_url=MARTLLM_API_BASE,
        )
        # Only the martllm/ prefix is stripped; the case-sensitive ID is kept.
        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(call_kwargs["model"], "DeepSeek-V4.1-Flash")

    def test_martllm_api_key_falls_back_to_env(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch.dict(os.environ, {"MARTLLM_API_KEY": "env-atl-key"}, clear=False):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                openai_call("", "martllm/DeepSeek-V4.1-Flash", "text")

        openai_cls.assert_called_once_with(
            api_key="env-atl-key",
            base_url=MARTLLM_API_BASE,
        )
        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(call_kwargs["model"], "DeepSeek-V4.1-Flash")

    def test_martllm_api_base_env_overrides(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch.dict(
            os.environ,
            {"MARTLLM_API_BASE": "https://gateway.example.com/v1"},
            clear=False,
        ):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                openai_call("atl-key", "martllm/claude-haiku-5.5", "text")

        openai_cls.assert_called_once_with(
            api_key="atl-key",
            base_url="https://gateway.example.com/v1",
        )

    def test_martllm_slash_model_id_is_sent_unchanged(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch("funclip.llm.openai_api.OpenAI", return_value=client):
            openai_call("atl-key", "martllm/qwen/qwen3.8-27b", "text")

        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(call_kwargs["model"], "qwen/qwen3.8-27b")

    def test_empty_martllm_model_raises(self):
        with self.assertRaises(ValueError):
            openai_call("key", "martllm/", "text")

    def test_missing_martllm_key_does_not_fall_back_to_openai_key(self):
        with patch.dict(
            os.environ,
            {"OPENAI_API_KEY": "openai-only-key"},
            clear=True,
        ):
            with patch("funclip.llm.openai_api.OpenAI") as openai_cls:
                with self.assertRaisesRegex(ValueError, "MARTLLM_API_KEY"):
                    openai_call("", "martllm/DeepSeek-V4.1-Flash", "text")

        openai_cls.assert_not_called()


if __name__ == "__main__":
    unittest.main()
