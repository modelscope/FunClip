"""Tests for BF16.ai routing through the OpenAI-compatible client."""

import os
import unittest
from unittest.mock import MagicMock, patch

from funclip.llm.openai_api import BF16_API_BASE, openai_call


class TestBF16Routing(unittest.TestCase):
    def _call(self, apikey, model, env):
        client = MagicMock()
        client.chat.completions.create.return_value.choices[0].message.content = "clip plan"
        with (
            patch.dict(os.environ, env, clear=True),
            patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls,
        ):
            self.assertEqual(openai_call(apikey, model, "subtitle text"), "clip plan")
        return openai_cls, client.chat.completions.create.call_args[1]["model"]

    def test_prefix_routes_to_bf16_and_keeps_vendor_model_id(self):
        openai_cls, model = self._call(
            "bf16-key",
            "bf16/deepseek/deepseek-v4.1-flash-uncensored",
            {},
        )
        openai_cls.assert_called_once_with(
            api_key="bf16-key",
            base_url=BF16_API_BASE,
        )
        self.assertEqual(model, "deepseek/deepseek-v4.1-flash-uncensored")

    def test_only_first_prefix_is_removed_for_smart_router_ids(self):
        openai_cls, model = self._call("bf16-key", "bf16/bf16/auto", {})
        openai_cls.assert_called_once_with(
            api_key="bf16-key",
            base_url="https://api.bf16.ai/v1",
        )
        self.assertEqual(model, "bf16/auto")

    def test_key_and_base_url_come_from_env(self):
        openai_cls, model = self._call(
            "",
            "bf16/zai-org/glm-5.3-flash-uncensored",
            {
                "BF16_API_KEY": "env-key",
                "BF16_API_BASE": "https://gateway.example.com/v1",
            },
        )
        openai_cls.assert_called_once_with(
            api_key="env-key",
            base_url="https://gateway.example.com/v1",
        )
        self.assertEqual(model, "zai-org/glm-5.3-flash-uncensored")

    def test_empty_model_after_prefix_raises(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("funclip.llm.openai_api.OpenAI") as openai_cls,
            self.assertRaisesRegex(ValueError, "bf16/"),
        ):
            openai_call("bf16-key", "bf16/   ", "subtitle text")
        openai_cls.assert_not_called()

    def test_missing_key_does_not_fall_back_to_openai_key(self):
        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": "openai-only-key"}, clear=True),
            patch("funclip.llm.openai_api.OpenAI") as openai_cls,
            self.assertRaisesRegex(ValueError, "set BF16_API_KEY"),
        ):
            openai_call("", "bf16/deepseek/deepseek-v4.1-flash-uncensored", "text")
        openai_cls.assert_not_called()


if __name__ == "__main__":
    unittest.main()
