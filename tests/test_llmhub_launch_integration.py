"""Check the opt-in LLM Hub preset without loading the ASR model or Gradio."""

import ast
from pathlib import Path
from unittest.mock import Mock


def test_llmhub_picker_routes_subtitles_to_chat_completions():
    source = Path(__file__).resolve().parents[1] / "funclip" / "launch.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    dropdown = next(
        node.value for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "llm_model" for t in node.targets)
    )
    options = {kw.arg: ast.literal_eval(kw.value) for kw in dropdown.keywords}
    assert "llmhub/qwen4-max" in options["choices"]
    assert options["value"] == "deepseek-chat"
    assert options["allow_custom_value"]

    inference = next(
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "llm_inference"
    )
    chat = Mock(return_value="clip plan")
    namespace = {"openai_call": chat}
    exec(compile(ast.Module(body=[inference], type_ignores=[]), str(source), "exec"), namespace)
    for model in ("llmhub/qwen4-max", "llmhub/vendor/other"):
        result = namespace["llm_inference"]("system", "select", "subtitles", model, "test-key")
        assert result == "clip plan"
        chat.assert_called_once_with("test-key", model, "select\nsubtitles", "system")
        chat.reset_mock()
