"""Tests for AtmoRouter routing through the OpenAI-compatible client."""

import os
import unittest
from unittest.mock import MagicMock, patch

from funclip.llm.openai_api import openai_call


class TestAtmoRouterRouting(unittest.TestCase):
    def _call(self, apikey, model, env):
        client = MagicMock()
        client.chat.completions.create.return_value.choices[0].message.content = "clip plan"
        with (
            patch.dict(os.environ, env, clear=True),
            patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls,
        ):
            self.assertEqual(openai_call(apikey, model, "subtitle text"), "clip plan")
        return openai_cls, client.chat.completions.create.call_args[1]["model"]

    def test_prefix_routes_to_atmorouter_and_keeps_model_id(self):
        openai_cls, model = self._call("atmorouter-key", "atmorouter/zai/glm-5.4", {})
        openai_cls.assert_called_once_with(api_key="atmorouter-key", base_url="https://atmorouter.dev/v1")
        self.assertEqual(model, "zai/glm-5.4")

    def test_key_and_base_url_come_from_env(self):
        openai_cls, model = self._call(
            "",
            "atmorouter/ds/deepseek-flash",
            {"ATMOROUTER_API_KEY": "env-key", "ATMOROUTER_API_BASE": "https://gateway.example.com/v1"},
        )
        openai_cls.assert_called_once_with(api_key="env-key", base_url="https://gateway.example.com/v1")
        self.assertEqual(model, "ds/deepseek-flash")

    def test_missing_key_does_not_fall_back_to_openai_key(self):
        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": "openai-only-key"}, clear=True),
            patch("funclip.llm.openai_api.OpenAI") as openai_cls,
            self.assertRaisesRegex(ValueError, "ATMOROUTER_API_KEY"),
        ):
            openai_call("", "atmorouter/zai/glm-5.4", "text")
        openai_cls.assert_not_called()


if __name__ == "__main__":
    unittest.main()
