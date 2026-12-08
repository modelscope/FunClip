"""Regression tests for the OpenAI model presets offered in the launcher."""

import ast
import unittest
from pathlib import Path


LAUNCH_PATH = Path(__file__).resolve().parents[1] / "funclip" / "launch.py"

# OpenAI shut these down on 2026-10-23:
# https://developers.openai.com/api/docs/deprecations
RETIRED_OPENAI_MODELS = ("gpt-3.5-turbo", "gpt-3.5-turbo-0125", "gpt-4-turbo")
REPLACEMENT_OPENAI_MODELS = ("gpt-5.6-terra", "gpt-5.6-sol")


class TestOpenAIModelPresets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree = ast.parse(LAUNCH_PATH.read_text(encoding="utf-8"))
        dropdown = next(
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and ast.unparse(node.func) == "gr.Dropdown"
            and any(kw.arg == "label" and getattr(kw.value, "value", None) == "LLM Model Name"
                    for kw in node.keywords)
        )
        choices = next(kw.value for kw in dropdown.keywords if kw.arg == "choices")
        cls.choices = [elt.value for elt in choices.elts]

    def test_dropdown_does_not_offer_retired_openai_models(self):
        for model in RETIRED_OPENAI_MODELS:
            with self.subTest(model=model):
                self.assertNotIn(model, self.choices)

    def test_dropdown_offers_openai_replacement_models(self):
        for model in REPLACEMENT_OPENAI_MODELS:
            with self.subTest(model=model):
                self.assertIn(model, self.choices)


if __name__ == "__main__":
    unittest.main()
