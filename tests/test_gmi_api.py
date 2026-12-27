"""Tests for GMI Cloud routing through the OpenAI-compatible client."""

import os
import unittest
from unittest.mock import MagicMock, patch

from funclip.llm.openai_api import openai_call


class TestGMICloudRouting(unittest.TestCase):
    def _call(self, apikey, model, env):
        client = MagicMock()
        client.chat.completions.create.return_value.choices[0].message.content = "clip plan"
        with patch.dict(os.environ, env, clear=True):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                self.assertEqual(openai_call(apikey, model, "subtitle text"), "clip plan")
        return openai_cls, client.chat.completions.create.call_args[1]["model"]

    def test_prefix_routes_to_gmi_cloud_and_keeps_vendor_model_id(self):
        openai_cls, model = self._call("gmi-key", "gmi/deepseek-ai/DeepSeek-V4-Flash", {})
        openai_cls.assert_called_once_with(api_key="gmi-key", base_url="https://api.gmi-serving.com/v1")
        self.assertEqual(model, "deepseek-ai/DeepSeek-V4-Flash")

    def test_key_and_base_url_come_from_env(self):
        openai_cls, model = self._call(
            "",
            "gmi/zai-org/GLM-5.3",
            {"GMI_API_KEY": "env-key", "GMI_API_BASE": "https://gateway.example.com/v1"},
        )
        openai_cls.assert_called_once_with(api_key="env-key", base_url="https://gateway.example.com/v1")
        self.assertEqual(model, "zai-org/GLM-5.3")

    def test_missing_key_does_not_fall_back_to_openai_key(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "openai-only-key"}, clear=True):
            with patch("funclip.llm.openai_api.OpenAI") as openai_cls:
                with self.assertRaisesRegex(ValueError, "GMI_API_KEY"):
                    openai_call("", "gmi/deepseek-ai/DeepSeek-V4-Flash", "text")
        openai_cls.assert_not_called()


if __name__ == "__main__":
    unittest.main()
