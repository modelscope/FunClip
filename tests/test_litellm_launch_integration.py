"""Check the optional provider's startup errors without a key or a live request."""

import sys
from unittest.mock import patch

import pytest

from funclip.llm.litellm_api import litellm_call


def test_missing_litellm_explains_the_optional_provider(monkeypatch):
    monkeypatch.setitem(sys.modules, "litellm", None)
    with pytest.raises(ModuleNotFoundError) as caught:
        litellm_call("", "litellm/openai/gpt-4o")
    assert caught.value.name == "litellm"
    assert "optional 'litellm' package" in str(caught.value)
    assert "litellm/" in str(caught.value)
    assert "pip install" not in str(caught.value)


@pytest.mark.parametrize("error", [
    ModuleNotFoundError("No module named 'fastuuid'", name="fastuuid"),
    ImportError("cannot import name 'completion' from 'litellm'", name="litellm"),
])
def test_installed_litellm_preserves_the_original_import_error(error):
    with pytest.raises(ImportError) as caught:
        with patch("builtins.__import__", side_effect=error):
            litellm_call("", "litellm/openai/gpt-4o")
    assert caught.value is error
