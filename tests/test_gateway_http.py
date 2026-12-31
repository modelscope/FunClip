"""Verify real SDK requests without sending credentials or subtitles off the test runner."""
import json

import httpx
import pytest
from openai import OpenAI

from funclip.llm import openai_api


@pytest.mark.parametrize("prefix, env, url", [
    ("api-route", "API_ROUTE", "https://global.api-route.com/v1"),
    ("opper", "OPPER", "https://api.opper.ai/v3/compat"),
    ("runcrate", "RUNCRATE", "https://api.runcrate.ai/v1"),
    ("nodecode", "NODECODE", "https://api.nodecode.ai/v1"),
    ("atlara", "ATLARA", "https://api.atlara.ai/v1"),
    ("ainestra", "AINESTRA", "https://api.ainestracloud.com/v1"),
    ("martllm", "MARTLLM", "https://api.martllm.com/v1"),
    ("quicksilverpro", "QUICKSILVERPRO", "https://api.quicksilverpro.io/v1"),
    ("trustedrouter", "TRUSTEDROUTER", "https://api.trustedrouter.com/v1"),
    ("gmi", "GMI", "https://api.gmi-serving.com/v1"),
    ("haryai", "HARYAI", "https://api.haryai.com/v1"),
    ("infer", "INFER", "https://infer.flow7.org/v1"),
    ("voight", "VOIGHT", "https://gateway.voight.xyz/v1"),
    ("atmorouter", "ATMOROUTER", "https://atmorouter.dev/v1"),
    ("gutsverse", "GUTSVERSE", "https://api.gutsverse.com/v1"),
    ("llmhub", "LLMHUB", "https://api.llmhub.com.cn/v1"),
    ("aiapi-network", "AIAPI_NETWORK", "https://api.aiapi.network/v1"),
])
def test_gateway_destination_and_key(monkeypatch, prefix, env, url):
    sent = []

    def capture(request):
        sent.append(request)
        return httpx.Response(200, json={
            "id": "local", "object": "chat.completion", "model": "vendor/AsR", "created": 0,
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": "clip"}}],
        })

    with httpx.Client(transport=httpx.MockTransport(capture)) as client:
        monkeypatch.setattr(openai_api, "OpenAI", lambda **kw: OpenAI(http_client=client, **kw))
        monkeypatch.setenv("OPENAI_API_KEY", "unrelated")
        monkeypatch.setenv(env + "_API_KEY", " ")
        model = prefix + "/vendor/AsR"
        with pytest.raises(ValueError, match=env + "_API_KEY"):
            openai_api.openai_call(" ", model, "subtitles")
        with pytest.raises(ValueError, match="Model name is empty"):
            openai_api.openai_call("test", prefix + "/   ", "subtitles")
        assert not sent

        monkeypatch.setenv(env + "_API_KEY", " provider ")
        monkeypatch.setenv(env + "_API_BASE", " ")
        assert openai_api.openai_call("", model, "subtitles", "system") == "clip"
        monkeypatch.setenv(env + "_API_BASE", " https://custom.example/v1 ")
        assert openai_api.openai_call("explicit", model, "subtitles", "system") == "clip"

    assert len(sent) == 2
    for request, base, key in zip(sent, [url, "https://custom.example/v1"], ["provider", "explicit"]):
        assert str(request.url) == base + "/chat/completions"
        assert request.headers["authorization"] == "Bearer " + key
        assert "HTTP-Referer" not in request.headers
        assert "X-Title" not in request.headers
        assert json.loads(request.content) == {
            "model": "vendor/AsR",
            "messages": [{"role": "system", "content": "system"}, {"role": "user", "content": "subtitles"}],
        }
