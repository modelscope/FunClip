"""Keep the Infron dropdown choice and the launcher's gateway dispatch in sync."""

import ast
from pathlib import Path

from funclip.llm.openai_api import _resolve_model_config


def test_infron_dropdown_preserves_the_provider_segment(monkeypatch):
    launch = Path(__file__).resolve().parents[1] / "funclip" / "launch.py"
    tree = ast.parse(launch.read_text(encoding="utf-8"))
    preset = "infron/openai/gpt-4o-mini"
    assert any(
        isinstance(node, ast.keyword) and node.arg == "choices"
        and any(isinstance(v, ast.Constant) and v.value == preset for v in ast.walk(node.value))
        for node in ast.walk(tree)
    )
    inference = next(
        fn for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef) and fn.name == "llm_inference"
    )
    assert any(
        isinstance(branch, ast.If)
        and any(isinstance(v, ast.Constant) and v.value == "infron/" for v in ast.walk(branch.test))
        and any(isinstance(v, ast.Name) and v.id == "openai_call" for v in ast.walk(branch))
        for branch in ast.walk(inference)
    )
    monkeypatch.delenv("INFRON_API_BASE", raising=False)
    assert _resolve_model_config(preset) == (
        "openai/gpt-4o-mini", "https://llm.onerouter.pro/v1", "INFRON_API_KEY", None
    )
