"""Tests for QuickSilver Pro routing through the OpenAI-compatible client."""

import os
import unittest
from unittest.mock import MagicMock, patch

from funclip.llm.openai_api import openai_call


class TestQuickSilverProRouting(unittest.TestCase):
    def _call(self, apikey, model, env):
        client = MagicMock()
        client.chat.completions.create.return_value.choices[0].message.content = "clip plan"
        with (
            patch.dict(os.environ, env, clear=True),
            patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls,
        ):
            self.assertEqual(openai_call(apikey, model, "subtitle text"), "clip plan")
        return openai_cls, client.chat.completions.create.call_args[1]["model"]

    def test_prefix_routes_to_quicksilverpro_and_keeps_model_id(self):
        openai_cls, model = self._call("quicksilverpro-key", "quicksilverpro/deepseek-v4.1-flash-1214", {})
        openai_cls.assert_called_once_with(api_key="quicksilverpro-key", base_url="https://api.quicksilverpro.io/v1")
        self.assertEqual(model, "deepseek-v4.1-flash-1214")

    def test_key_and_base_url_come_from_env(self):
        openai_cls, model = self._call(
            "",
            "quicksilverpro/glm-5.3-flash",
            {"QUICKSILVERPRO_API_KEY": "env-key", "QUICKSILVERPRO_API_BASE": "https://gateway.example.com/v1"},
        )
        openai_cls.assert_called_once_with(api_key="env-key", base_url="https://gateway.example.com/v1")
        self.assertEqual(model, "glm-5.3-flash")

    def test_missing_key_does_not_fall_back_to_openai_key(self):
        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": "openai-only-key"}, clear=True),
            patch("funclip.llm.openai_api.OpenAI") as openai_cls,
            self.assertRaisesRegex(ValueError, "QUICKSILVERPRO_API_KEY"),
        ):
            openai_call("", "quicksilverpro/deepseek-v4.1-flash-1214", "text")
        openai_cls.assert_not_called()


if __name__ == "__main__":
    unittest.main()
