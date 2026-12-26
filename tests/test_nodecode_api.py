"""Tests for Nodecode routing through the OpenAI-compatible client."""

import os
import unittest
from unittest.mock import MagicMock, patch

from funclip.llm.openai_api import (
    NODECODE_API_BASE,
    openai_call,
)


def _mock_completion(content="ok"):
    completion = MagicMock()
    completion.choices = [MagicMock()]
    completion.choices[0].message.content = content
    return completion


class TestNodecodeRouting(unittest.TestCase):
    def test_nodecode_prefix_routes_to_nodecode_and_strips_prefix(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion("clip plan")

        with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
            result = openai_call(
                "sk-nc-test-key",
                "nodecode/nodecode-cyber-v1",
                "subtitle text",
                "find highlights",
            )

        self.assertEqual(result, "clip plan")
        openai_cls.assert_called_once_with(
            api_key="sk-nc-test-key",
            base_url=NODECODE_API_BASE,
        )
        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(call_kwargs["model"], "nodecode-cyber-v1")
        self.assertEqual(
            call_kwargs["messages"],
            [
                {"role": "system", "content": "find highlights"},
                {"role": "user", "content": "subtitle text"},
            ],
        )

    def test_nodecode_custom_model_id_strips_prefix_and_whitespace(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch("funclip.llm.openai_api.OpenAI", return_value=client):
            openai_call(
                "sk-nc-test-key",
                "nodecode/ custom-cyber-model ",
                "subtitle text",
            )

        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(call_kwargs["model"], "custom-cyber-model")

    def test_nodecode_api_key_falls_back_to_env_and_trims_whitespace(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch.dict(os.environ, {"NODECODE_API_KEY": "  sk-nc-env-key  "}, clear=False):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                openai_call("", "nodecode/nodecode-cyber-v1", "text")

        openai_cls.assert_called_once_with(
            api_key="sk-nc-env-key",
            base_url=NODECODE_API_BASE,
        )

    def test_nodecode_explicit_key_overrides_env(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch.dict(os.environ, {"NODECODE_API_KEY": "sk-nc-env-key"}, clear=False):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                openai_call("sk-nc-explicit", "nodecode/nodecode-cyber-v1", "text")

        openai_cls.assert_called_once_with(
            api_key="sk-nc-explicit",
            base_url=NODECODE_API_BASE,
        )

    def test_nodecode_missing_key_raises(self):
        env_clean = {k: v for k, v in os.environ.items() if k != "NODECODE_API_KEY"}
        with patch.dict(os.environ, env_clean, clear=True):
            with self.assertRaises(ValueError) as ctx:
                openai_call("", "nodecode/nodecode-cyber-v1", "text")
        self.assertIn("NODECODE_API_KEY", str(ctx.exception))

    def test_nodecode_whitespace_env_key_raises(self):
        with patch.dict(os.environ, {"NODECODE_API_KEY": "   "}, clear=False):
            with self.assertRaises(ValueError) as ctx:
                openai_call("", "nodecode/nodecode-cyber-v1", "text")
        self.assertIn("NODECODE_API_KEY", str(ctx.exception))

    def test_nodecode_base_url_override_and_blank_fallback(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch.dict(
            os.environ,
            {"NODECODE_API_BASE": "  https://custom.nodecode.example/v1  "},
            clear=False,
        ):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                openai_call("sk-nc-key", "nodecode/nodecode-cyber-v1", "text")

        openai_cls.assert_called_once_with(
            api_key="sk-nc-key",
            base_url="https://custom.nodecode.example/v1",
        )

        with patch.dict(os.environ, {"NODECODE_API_BASE": "   "}, clear=False):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                openai_call("sk-nc-key", "nodecode/nodecode-cyber-v1", "text")

        openai_cls.assert_called_once_with(
            api_key="sk-nc-key",
            base_url=NODECODE_API_BASE,
        )

    def test_nodecode_empty_or_whitespace_model_raises(self):
        for bad_model in ("nodecode/", "nodecode/   "):
            with self.subTest(model=bad_model):
                with self.assertRaises(ValueError):
                    openai_call("sk-nc-key", bad_model, "text")

    def test_nodecode_omits_empty_system_prompt(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch("funclip.llm.openai_api.OpenAI", return_value=client):
            openai_call("sk-nc-key", "nodecode/nodecode-cyber-v1", "subtitle text", "   ")

        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(
            call_kwargs["messages"],
            [{"role": "user", "content": "subtitle text"}],
        )

    def test_nodecode_env_does_not_affect_non_nodecode_models(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch.dict(
            os.environ,
            {
                "NODECODE_API_KEY": "sk-nc-env-key",
                "NODECODE_API_BASE": "https://custom.nodecode.example/v1",
            },
            clear=False,
        ):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                openai_call("openai-key", "gpt-4-turbo", "text")

        openai_cls.assert_called_once_with(
            api_key="openai-key",
            base_url=None,
        )
        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(call_kwargs["model"], "gpt-4-turbo")


if __name__ == "__main__":
    unittest.main()
