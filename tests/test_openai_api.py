"""Tests for OpenAI-compatible LLM routing."""

import os
import unittest
from unittest.mock import MagicMock, patch

from funclip.llm.openai_api import ATLASCLOUD_API_BASE, openai_call


def _mock_completion(content="ok"):
    completion = MagicMock()
    completion.choices = [MagicMock()]
    completion.choices[0].message.content = content
    return completion


class TestOpenAICompatibleRouting(unittest.TestCase):

    def test_blank_provider_key_uses_only_the_selected_providers_environment(self):
        for model, variable in (
            ("deepseek-chat", "DEEPSEEK_API_KEY"),
            ("atlascloud/sample", "ATLASCLOUD_API_KEY"),
            ("minimax/sample", "MINIMAX_API_KEY"),
            ("orcarouter/sample", "ORCAROUTER_API_KEY"),
            ("cheaperinference/sample", "CHEAPER_INFERENCE_API_KEY"),
            ("openrouter/sample", "OPENROUTER_API_KEY"),
        ):
            with self.subTest(model=model), patch("funclip.llm.openai_api.OpenAI") as client:
                client.return_value.chat.completions.create.return_value = _mock_completion()
                with patch.dict(os.environ, {"OPENAI_API_KEY": "unrelated"}, clear=True):
                    with self.assertRaisesRegex(ValueError, variable):
                        openai_call("   ", model, "sample")
                    client.assert_not_called()

                    os.environ[variable] = " provider-key "
                    openai_call("   ", model, "sample")
                    self.assertEqual(client.call_args.kwargs["api_key"], "provider-key")

                    openai_call(" explicit-key ", model, "sample")
                    self.assertEqual(client.call_args.kwargs["api_key"], "explicit-key")

    def test_atlascloud_prefix_uses_atlas_base_url(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion("clip plan")

        with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
            result = openai_call(
                "atlas-key",
                "atlascloud/qwen/qwen3.5-flash",
                "subtitle text",
                "find highlights",
            )

        self.assertEqual(result, "clip plan")
        openai_cls.assert_called_once_with(
            api_key="atlas-key",
            base_url=ATLASCLOUD_API_BASE,
        )
        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(call_kwargs["model"], "qwen/qwen3.5-flash")

    def test_atlascloud_api_key_falls_back_to_env(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch.dict(os.environ, {"ATLASCLOUD_API_KEY": "env-atlas-key"}, clear=False):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                openai_call("", "atlascloud/deepseek-ai/deepseek-v4-pro", "text")

        openai_cls.assert_called_once_with(
            api_key="env-atlas-key",
            base_url=ATLASCLOUD_API_BASE,
        )
        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(call_kwargs["model"], "deepseek-ai/deepseek-v4-pro")

    def test_empty_atlascloud_model_raises(self):
        with self.assertRaises(ValueError):
            openai_call("key", "atlascloud/", "text")

    def test_openai_models_use_default_openai_base_url(self):
        for model in ("gpt-5.6-terra", "gpt-5.6-sol"):
            with self.subTest(model=model):
                client = MagicMock()
                client.chat.completions.create.return_value = _mock_completion()

                with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                    openai_call("openai-key", model, "text")

                openai_cls.assert_called_once_with(api_key="openai-key", base_url=None)
                call_kwargs = client.chat.completions.create.call_args[1]
                self.assertEqual(call_kwargs["model"], model)

    def test_moonshot_requires_its_own_key_before_client_creation(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "unrelated-key"}, clear=True):
            with patch("funclip.llm.openai_api.OpenAI") as client:
                for missing in (None, "", "   "):
                    with self.subTest(key=missing), self.assertRaisesRegex(ValueError, "Moonshot"):
                        openai_call(missing, "moonshot-v1-8k", "text")
                client.assert_not_called()

    def test_blank_openai_key_asks_for_a_key_before_client_creation(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "host-key"}, clear=True):
            with patch("funclip.llm.openai_api.OpenAI") as client:
                for blank in ("", "   "):
                    with self.subTest(key=blank), self.assertRaisesRegex(ValueError, "Enter an OpenAI API key"):
                        openai_call(blank, "gpt-5.6-terra", "text")
                client.assert_not_called()

    def test_old_openai_model_names_stay_on_the_default_route(self):
        with patch("funclip.llm.openai_api.OpenAI") as client:
            openai_call("openai-key", "gpt-3.5-turbo", "text")
            client.assert_called_once_with(api_key="openai-key", base_url=None)

    def test_moonshot_models_use_moonshot_base_url(self):
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion()

        with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
            openai_call("moonshot-key", "moonshot-v1-8k", "text")

        openai_cls.assert_called_once_with(
            api_key="moonshot-key",
            base_url="https://api.moonshot.cn/v1",
        )


if __name__ == "__main__":
    unittest.main()
