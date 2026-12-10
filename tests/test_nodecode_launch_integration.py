"""Regression tests for Nodecode choices and prompt routing in the launcher."""

import ast
import logging
import os
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from funclip.llm.openai_api import NODECODE_API_BASE, openai_call


LAUNCH_PATH = Path(__file__).resolve().parents[1] / "funclip" / "launch.py"


def _load_llm_inference(tree, openai_fn=openai_call):
    func_node = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "llm_inference"
    )
    mod = ast.Module(body=[func_node], type_ignores=[])
    ast.fix_missing_locations(mod)
    ns = {
        "openai_call": openai_fn,
        "logging": logging,
    }
    exec(compile(mod, str(LAUNCH_PATH), "exec"), ns)
    return ns["llm_inference"]


def _mock_completion(content="1. [00:00:00,000-00:00:04,500] Intro"):
    completion = MagicMock()
    completion.choices = [MagicMock()]
    completion.choices[0].message.content = content
    return completion


class TestNodecodeLaunchIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse(LAUNCH_PATH.read_text(encoding="utf-8"))

    def test_openai_compatible_route_handles_nodecode_prefix(self):
        llm_inference = next(
            node
            for node in ast.walk(self.tree)
            if isinstance(node, ast.FunctionDef) and node.name == "llm_inference"
        )
        call_node = next(
            node
            for node in ast.walk(llm_inference)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "openai_call"
        )
        dispatch_condition = next(
            node
            for node in ast.walk(llm_inference)
            if isinstance(node, ast.If) and isinstance(node.test, ast.BoolOp)
        )
        self.assertIn("nodecode/", ast.unparse(dispatch_condition.test))
        self.assertEqual(ast.unparse(call_node.args[2]), "user_content + '\\n' + srt_text")
        self.assertEqual(ast.unparse(call_node.args[3]), "system_content")

    def test_support_prefix_list_includes_nodecode(self):
        llm_inference = next(
            node
            for node in ast.walk(self.tree)
            if isinstance(node, ast.FunctionDef) and node.name == "llm_inference"
        )
        assigned = [
            node
            for node in ast.walk(llm_inference)
            if isinstance(node, ast.Assign) and node.targets[0].id == "SUPPORT_LLM_PREFIX"
        ]
        self.assertEqual(len(assigned), 1)
        prefix_list = assigned[0].value
        self.assertIsInstance(prefix_list, ast.List)
        prefixes = {
            node.value
            for node in ast.walk(prefix_list)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        }
        self.assertIn("nodecode", prefixes)

    def test_dropdown_lists_nodecode_cyber_v1(self):
        string_literals = {
            node.value
            for node in ast.walk(self.tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        }
        self.assertIn("nodecode/nodecode-cyber-v1", string_literals)

    def test_llm_inference_dispatches_nodecode_with_prompts_and_env_fallback(self):
        llm_inference = _load_llm_inference(self.tree)
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion(
            "1. [00:00:00,000-00:00:04,500] Intro"
        )
        srt_sample = "1\n00:00:00,000 --> 00:00:04,500\nIntro"

        with patch.dict(os.environ, {"NODECODE_API_KEY": "sk-nc-env-key"}, clear=False):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                result = llm_inference(
                    "system instructions",
                    "Subtitle input:",
                    srt_sample,
                    "nodecode/nodecode-cyber-v1",
                    "",
                )

        self.assertEqual(result, "1. [00:00:00,000-00:00:04,500] Intro")
        openai_cls.assert_called_once_with(
            api_key="sk-nc-env-key",
            base_url=NODECODE_API_BASE,
        )
        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(call_kwargs["model"], "nodecode-cyber-v1")
        self.assertEqual(
            call_kwargs["messages"],
            [
                {"role": "system", "content": "system instructions"},
                {
                    "role": "user",
                    "content": "Subtitle input:\n" + srt_sample,
                },
            ],
        )

    def test_llm_inference_dispatches_custom_nodecode_model_with_explicit_key(self):
        llm_inference = _load_llm_inference(self.tree)
        client = MagicMock()
        client.chat.completions.create.return_value = _mock_completion("custom ok")

        with patch.dict(os.environ, {"NODECODE_API_KEY": "sk-nc-env-key"}, clear=False):
            with patch("funclip.llm.openai_api.OpenAI", return_value=client) as openai_cls:
                result = llm_inference(
                    "",
                    "Subtitle input:",
                    "1\n00:00:00,000 --> 00:00:02,000\nHi",
                    "nodecode/custom-model",
                    "sk-nc-explicit",
                )

        self.assertEqual(result, "custom ok")
        openai_cls.assert_called_once_with(
            api_key="sk-nc-explicit",
            base_url=NODECODE_API_BASE,
        )
        call_kwargs = client.chat.completions.create.call_args[1]
        self.assertEqual(call_kwargs["model"], "custom-model")
        self.assertEqual(
            call_kwargs["messages"],
            [
                {
                    "role": "user",
                    "content": "Subtitle input:\n1\n00:00:00,000 --> 00:00:02,000\nHi",
                }
            ],
        )


if __name__ == "__main__":
    unittest.main()
