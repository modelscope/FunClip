"""Regression tests for the supported Gradio/Starlette launch contract."""

import ast
import builtins
from pathlib import Path
import runpy
import sys
from types import ModuleType
from unittest.mock import Mock
import wave

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
LAUNCH_PATH = ROOT / "funclip" / "launch.py"


def test_gradio4_excludes_breaking_starlette_releases():
    requirements = {
        line.strip()
        for line in (ROOT / "requirements-local.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }

    assert "gradio>=4.31.3,<5.0" in requirements
    assert "starlette<1.0" in requirements


def test_file_upload_and_download_schema_renders_index():
    import gradio
    from starlette.testclient import TestClient

    with gradio.Blocks() as demo:
        video = gradio.Video()
        transcript = gradio.File()
        gradio.Button("Recognize").click(lambda _: None, inputs=video, outputs=transcript)

    app = gradio.routes.App.create_app(demo)
    response = TestClient(app).get("/")

    assert response.status_code == 200
    assert "gradio_config" in response.text


def test_local_launch_keeps_gradio_frontend_probe_enabled():
    from funclip.launch_config import build_launch_kwargs

    assert build_launch_kwargs(share=False, port=7860, listen=False) == {
        "share": False,
        "server_port": 7860,
        "server_name": "127.0.0.1",
    }


def test_explicit_listen_skips_only_the_local_frontend_probe():
    from funclip.launch_config import build_launch_kwargs

    assert build_launch_kwargs(share=False, port=12235, listen=True) == {
        "share": False,
        "server_port": 12235,
        "server_name": "0.0.0.0",
        "inbrowser": False,
        "_frontend": False,
    }


def test_explicit_share_choice_is_preserved():
    from funclip.launch_config import build_launch_kwargs

    kwargs = build_launch_kwargs(share=True, port=7860, listen=True)

    assert kwargs["share"] is True


def test_launcher_does_not_patch_dependencies_or_retry_with_public_share():
    tree = ast.parse(LAUNCH_PATH.read_text(encoding="utf-8"))
    launch_calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "launch"
    ]
    patched_attributes = [
        target.attr
        for node in ast.walk(tree)
        if isinstance(node, (ast.Assign, ast.AnnAssign))
        for target in (node.targets if isinstance(node, ast.Assign) else [node.target])
        if isinstance(target, ast.Attribute)
        and target.attr in {"TemplateResponse", "cache", "cache_size"}
    ]

    assert len(launch_calls) == 1
    assert patched_attributes == []


@pytest.mark.parametrize("options, expected_sizes", [([], [3, 1, 1]), (["--no-examples"], [])])
def test_local_upload_and_optional_demo_gallery(monkeypatch, options, expected_sizes):
    _, config, gallery_sizes = _load_launcher(monkeypatch, options)
    assert gallery_sizes == expected_sizes
    labels = {c["id"]: c["props"].get("label") or c["props"].get("value") for c in config["components"]}
    assert any("Video Input" in str(label) for label in labels.values())
    assert any("Audio Input" in str(label) for label in labels.values())
    for button, output in ((" | ASR", "Recognition Result"), (" | Clip", "Video Clipped")):
        assert any(
            any(event == "click" and str(labels.get(i)).endswith(button) for i, event in dep["targets"])
            and any(output in str(labels[i]) for i in dep["outputs"])
            for dep in config["dependencies"]
        )


def test_launcher_loads_theme_outside_checkout(monkeypatch, tmp_path):
    _, config, _ = _load_launcher(monkeypatch, ["--no-examples"], cwd=tmp_path)
    assert config["components"]
    assert Path.cwd() == tmp_path.resolve()


def _load_launcher(monkeypatch, options, *, mock_providers=True, cwd=ROOT):
    monkeypatch.setenv("GRADIO_ANALYTICS_ENABLED", "False")
    import gradio as gr

    # Exercise the launcher and actual Gradio component graph without loading
    # optional recognition/provider packages, downloading media or listening.
    for module, name in (
        ("funasr", "AutoModel"), ("videoclipper", "VideoClipper"),
        ("model_selection", "create_asr_model"), ("llm.openai_api", "openai_call"),
        ("llm.qwen_api", "call_qwen_model"), ("llm.g4f_openai_api", "g4f_openai_call"),
        ("llm.litellm_api", "litellm_call"), ("llm.twelvelabs_api", "call_twelvelabs_pegasus"),
    ):
        if not mock_providers and module.startswith("llm."):
            monkeypatch.delitem(sys.modules, module, raising=False)
            continue
        stub = ModuleType(module)
        setattr(stub, name, Mock())
        monkeypatch.setitem(sys.modules, module, stub)
    gallery_sizes = []
    configs = []

    def examples(items, inputs, **kwargs):
        assert all(url.startswith("https://") for url in items)
        assert len(inputs) == 1 and isinstance(inputs[0], (gr.Audio, gr.Video))
        gallery_sizes.append(len(items))

    def launch(blocks, **kwargs):
        assert kwargs["server_name"] == "127.0.0.1" and not kwargs["share"]
        configs.append(blocks.get_config_file())

    monkeypatch.setattr(gr, "Examples", examples)
    monkeypatch.setattr(gr.Blocks, "launch", launch)
    monkeypatch.chdir(cwd)
    monkeypatch.syspath_prepend(str(LAUNCH_PATH.parent))
    monkeypatch.setattr(sys, "argv", [str(LAUNCH_PATH), *options])
    namespace = runpy.run_path(str(LAUNCH_PATH), run_name="__main__")
    config, = configs
    return namespace, config, gallery_sizes


@pytest.mark.parametrize("callback", ["mix_clip", "video_clip_addsub", "AI_clip", "AI_clip_subti"])
def test_audio_callbacks_clear_empty_results_and_use_sample_indices(monkeypatch, callback):
    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"])
    state = {"audio_input": (16000, object())}
    selected = (16000, np.array([0.25]))
    calls = []

    def clip(text, start, end, audio_state, dest_spk=None, output_dir=None,
             timestamp_list=None, *, require_match=False):
        assert require_match and audio_state is state
        assert (start, end, dest_spk, output_dir) == (0, 100, "", None)
        calls.append(timestamp_list)
        if timestamp_list == [[960000, 976000]] or (timestamp_list is None and not text):
            return None, "No audio selected", ""
        return selected, "Selected", "SRT"

    ns["audio_clipper"].clip.side_effect = clip
    for valid in (True, False):
        args = ["text" if valid else "", "", 0, 100, None, state, ""]
        if callback == "video_clip_addsub":
            args += [32, "white"]
        elif callback != "mix_clip":
            # A range after the end of the recording selects nothing.
            args.insert(0, "[00:00:01,000-00:00:02,000]" if valid else "[00:01:00,000-00:01:01,000]")
        video, audio, message, srt = ns[callback](*args)
        assert video is None
        assert (message, srt) == (("Selected", "SRT") if valid else ("No audio selected", ""))
        assert (audio is not None) == valid
    assert calls == ([[[16000, 32000]], [[960000, 976000]]] if callback.startswith("AI_") else [None, None])


@pytest.mark.parametrize("samples, expected", [
    ([-1638 / 32768, 0, 1 / 32768, 1638 / 32768], [-1638, 0, 1, 1638]),
    ([0, 0], [0, 0]),
    ([-1.5, 0.5, 1.5], [-32768, 16384, 32767]),  # Resampling can overshoot full scale.
])
def test_clipped_audio_keeps_the_volume_of_the_recording(monkeypatch, samples, expected):
    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"])
    ns["audio_clipper"].clip.return_value = ((16000, np.array(samples)), "Selected", "SRT")
    _, audio, _, _ = ns["mix_clip"]("text", "", 0, 0, None, {}, "")
    with wave.open(ns["audio_output"].postprocess(audio).path) as saved:
        assert saved.getframerate() == 16000
        written = np.frombuffer(saved.readframes(saved.getnframes()), dtype=np.int16)
    np.testing.assert_array_equal(written, expected)


def test_every_clip_button_accepts_and_returns_audio(monkeypatch):
    ns, config, _ = _load_launcher(monkeypatch, ["--no-examples"])
    for button in ("clip_button", "clip_subti_button", "llm_clip_button", "llm_clip_subti_button"):
        binding, = (
            dep for dep in config["dependencies"]
            if any(i == ns[button]._id and event == "click" for i, event in dep["targets"])
        )
        assert ns["audio_state"]._id in binding["inputs"], button
        assert binding["outputs"] == [
            ns[name]._id for name in ("video_output", "audio_output", "clip_message", "srt_clipped")
        ], button


@pytest.mark.parametrize("custom_dir", [False, True])
def test_recognition_downloads_survive_another_result_in_the_same_second(monkeypatch, tmp_path, custom_dir):
    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"])
    clock = Mock()
    clock.now.return_value.strftime.return_value = "20260101_123456"
    monkeypatch.setitem(ns["mix_recog"].__globals__, "datetime", clock)
    monkeypatch.setattr("tempfile.gettempdir", lambda: str(tmp_path))
    directory = tmp_path / "results" if custom_dir else tmp_path
    output_dir = str(directory) if custom_dir else ""

    ns["audio_clipper"].recog.return_value = ("第一段", "first subtitle", {})
    ns["audio_clipper"].video_recog.return_value = ("第二段", "second subtitle", {})
    first = ns["mix_recog"](None, (16000, np.zeros(16000)), "", output_dir)
    second = ns["mix_recog_speaker"]("video.mp4", None, "", output_dir)

    for text, srt, _, _, text_file, srt_file in (first, second):
        transcript, subtitles = Path(text_file), Path(srt_file)
        assert transcript.parent == directory
        assert transcript.with_suffix(".srt") == subtitles
        assert transcript.read_text(encoding="utf-8") == text
        assert subtitles.read_text(encoding="utf-8") == srt

    ns["audio_clipper"].recog.return_value = ("text only", "", {})
    text_file, srt_file = ns["mix_recog_speaker"](None, (16000, np.zeros(16000)), "", output_dir)[-2:]
    assert Path(text_file).read_text(encoding="utf-8") == "text only"
    assert srt_file is None


@pytest.mark.parametrize("callback", ["mix_recog", "mix_recog_speaker"])
def test_video_without_audio_is_reported_on_the_page(monkeypatch, callback):
    import gradio as gr

    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"])
    from utils.errors import NoAudioTrackError

    ns["audio_clipper"].video_recog.side_effect = NoAudioTrackError("no audio track")
    with pytest.raises(gr.Error, match="no audio track"):
        ns[callback]("silent.mp4", None, "", "")


def test_ai_clip_uses_subtitle_controls_and_keeps_old_defaults(monkeypatch):
    ns, config, _ = _load_launcher(monkeypatch, ["--no-examples"])
    binding, = (
        dep for dep in config["dependencies"]
        if any(i == ns["llm_clip_subti_button"]._id and event == "click"
               for i, event in dep["targets"])
    )
    assert binding["inputs"][-2:] == [ns["font_size"]._id, ns["font_color"]._id]

    render = ns["audio_clipper"].video_clip
    render.return_value = ("clip.mp4", "Selected", "SRT")
    state = object()
    args = ("[00:00:01,000-00:00:02,000]", "", "", 0, 100, state, None, "")
    for style, size, color in (((48, "green"), 48, "green"), ((), 32, "white")):
        assert ns["AI_clip_subti"](*args, *style) == ("clip.mp4", None, "Selected", "SRT")
        render.assert_called_once_with(
            "", 0, 100, state, dest_spk="", output_dir=None,
            timestamp_list=[[1000, 2000]], add_sub=True, font_size=size, font_color=color,
        )
        render.reset_mock()

def test_gateway_presets_and_key_reset(monkeypatch):
    ns, config, _ = _load_launcher(monkeypatch, ["--no-examples"])
    picker, key = ns["llm_model"], ns["apikey_input"]
    assert picker.value == "deepseek-chat"
    assert key.type == "password" and not key.value
    resets = [
        event for event in config["dependencies"]
        if (picker._id, "change") in map(tuple, event["targets"])
        and event["outputs"] == [key._id]
    ]
    reset, = resets
    assert not reset["inputs"] and not reset["backend_fn"]
    assert reset["js"] == "() => ''"
    call = sys.modules["llm.openai_api"].openai_call
    choices = {value for _, value in picker.choices}
    for model in (
        "api-route/gpt-6.1-sol", "opper/claude-sonnet-4-6",
        "runcrate/openai/gpt-oss-120b", "nodecode/nodecode-cyber-v1",
        "atlara/qwen/qwen3.8-27b", "ainestra/deepseek-v4-pro", "minimax/MiniMax-M4",
    ):
        assert model in choices
        call.reset_mock()
        ns["llm_inference"]("system", "prompt", "transcript", model, "test-key")
        call.assert_called_once_with("test-key", model, "prompt\ntranscript", "system")


def test_unknown_model_name_is_explained_on_the_page(monkeypatch):
    import gradio as gr

    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"])
    with pytest.raises(gr.Error, match="runcrate-other/model.*runcrate"):
        ns["llm_inference"]("system", "prompt", "transcript", "runcrate-other/model", "")
    sys.modules["llm.openai_api"].openai_call.assert_not_called()


@pytest.mark.parametrize("module, name, model", [
    ("llm.openai_api", "openai_call", "deepseek-chat"),
    ("llm.qwen_api", "call_qwen_model", "qwen-plus"),
    ("llm.g4f_openai_api", "g4f_openai_call", "g4f-gpt-3.5-turbo"),
    ("llm.twelvelabs_api", "call_twelvelabs_pegasus", "pegasus1.5"),
    ("llm.litellm_api", "litellm_call", "litellm/openai/gpt-4o"),
])
def test_provider_failure_is_explained_without_sdk_details(monkeypatch, module, name, model):
    import gradio as gr
    import httpx
    import openai

    private = "sk-private at gateway.internal"
    response = httpx.Response(401, request=httpx.Request("POST", "https://gateway.internal"))
    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"])
    for error, reason in (
        (openai.AuthenticationError(private, response=response, body=None), "HTTP 401"),
        # requests.InvalidHeader is a ValueError that quotes the authorization header.
        (ValueError(private), "ValueError"),
    ):
        getattr(sys.modules[module], name).side_effect = error
        with pytest.raises(gr.Error) as caught:
            ns["llm_inference"]("system", "prompt", "transcript", model, "", "example.mp4")
        assert f"LLM request failed ({reason})" in str(caught.value)
        assert "private" not in str(caught.value) and "internal" not in str(caught.value)
        assert caught.value.__cause__ is error  # The server log keeps the details.


@pytest.mark.parametrize("model, key, message", [
    ("deepseek-chat", "", "set DEEPSEEK_API_KEY"),
    ("gpt-5.6-terra", "", "Enter an OpenAI API key"),
    ("moonshot-v1-8k", "", "Enter a Moonshot API key"),
    ("openrouter/", "key", "Model name is empty"),
    ("litellm/openai/gpt-4o", "", "optional 'litellm' package"),
])
def test_provider_setup_problems_are_explained_on_the_page(monkeypatch, model, key, message):
    import gradio as gr

    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setitem(sys.modules, "litellm", None)
    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"], mock_providers=False)
    with pytest.raises(gr.Error, match=message):
        ns["llm_inference"]("system", "prompt", "transcript", model, key)


@pytest.mark.parametrize("subtitles", [None, "", " \n"])
def test_llm_inference_without_subtitles_sends_no_request(monkeypatch, subtitles):
    import gradio as gr

    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"])
    for model in ("deepseek-chat", "qwen-plus", "litellm/openai/gpt-4o"):
        with pytest.raises(gr.Error, match="no subtitles"):
            ns["llm_inference"]("system", "prompt", subtitles, model, "key")
    for module, name in (("openai_api", "openai_call"), ("qwen_api", "call_qwen_model"),
                         ("litellm_api", "litellm_call")):
        getattr(sys.modules[f"llm.{module}"], name).assert_not_called()
    # Pegasus watches the video itself.
    ns["llm_inference"]("system", "prompt", subtitles, "pegasus1.5", "key", "example.mp4")
    sys.modules["llm.twelvelabs_api"].call_twelvelabs_pegasus.assert_called_once()


def test_local_upload_without_provider_sdks(monkeypatch):
    import gradio as gr

    providers = {
        "openai": "deepseek-chat",
        "dashscope": "qwen-plus",
        "g4f": "g4f-gpt-3.5-turbo",
        "twelvelabs": "pegasus1.5",
    }
    original_import = builtins.__import__

    def without_providers(name, *args, **kwargs):
        package = name.partition(".")[0]
        if package in providers:
            raise ModuleNotFoundError(f"No module named '{package}'", name=package)
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", without_providers)
    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"], mock_providers=False)
    for package, model in providers.items():
        with pytest.raises(gr.Error) as exc:
            ns["llm_inference"]("", "prompt", "text", model, "", "example.mp4")
        assert package in str(exc.value)
        assert "requirements.txt" in str(exc.value)


def test_provider_dependency_errors_remain_visible(monkeypatch):
    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"])
    error = ModuleNotFoundError("missing transitive dependency", name="other")
    sys.modules["llm.twelvelabs_api"].call_twelvelabs_pegasus.side_effect = error
    with pytest.raises(ModuleNotFoundError) as caught:
        ns["llm_inference"]("", "prompt", "text", "pegasus1.5", "", "example.mp4")
    assert caught.value is error


def test_litellm_module_error_does_not_show_provider_details(monkeypatch):
    import gradio as gr

    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"])
    sys.modules["llm.litellm_api"].litellm_call.side_effect = ModuleNotFoundError(
        "private provider detail", name="litellm"
    )
    with pytest.raises(gr.Error, match="optional 'litellm' package") as caught:
        ns["llm_inference"]("", "prompt", "text", "litellm/openai/gpt-4o", "")
    assert "private" not in str(caught.value)


def test_rejected_qwen_request_is_explained_on_the_page(monkeypatch):
    import gradio as gr

    class Response(dict):
        __getattr__ = dict.__getitem__

    ok = Response(status_code=200, code="", message="",
                  output={"choices": [{"message": {"content": "1. [00:00:01,000-00:00:02,000]"}}]})
    rejected = Response(status_code=400, code="InvalidParameter", output=None,
                        message="Range of input length should be [1, 30000] (private detail)")
    denied = Response(status_code=403, code="private-code", output=None, message="private detail")
    dashscope = ModuleType("dashscope")
    dashscope.Generation = Mock()
    dashscope.Generation.call.side_effect = [ok, rejected, denied]
    monkeypatch.setitem(sys.modules, "dashscope", dashscope)
    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"], mock_providers=False)
    args = ("system", "prompt", "subtitles", "qwen-plus", "key")
    assert ns["llm_inference"](*args) == "1. [00:00:01,000-00:00:02,000]"
    # Gradio only shows the message of gr.Error. Other exceptions read "Error".
    with pytest.raises(gr.Error, match="InvalidParameter: Range of input length") as caught:
        ns["llm_inference"](*args)
    assert "Shorten" in str(caught.value)
    assert "private" not in str(caught.value)
    with pytest.raises(gr.Error, match="Qwen request failed") as caught:
        ns["llm_inference"](*args)
    assert "private" not in str(caught.value)


@pytest.mark.parametrize("handler", ["mix_recog", "mix_recog_speaker"])
def test_recognizing_without_media_is_explained_on_the_page(monkeypatch, handler):
    import gradio as gr

    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"])
    with pytest.raises(gr.Error, match="Upload a video or an audio file"):
        ns[handler](None, None, "", "")


@pytest.mark.parametrize("handler, args", [
    ("mix_clip", ("text", "", 0, 100, None, None, "")),
    ("video_clip_addsub", ("text", "", 0, 100, None, None, "", 32, "white")),
    ("AI_clip", ("", "", "", 0, 100, None, None, "")),
    ("AI_clip_subti", ("", "", "", 0, 100, None, None, "", 32, "white")),
])
def test_clipping_before_recognition_is_explained_on_the_page(monkeypatch, handler, args):
    import gradio as gr

    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"])
    with pytest.raises(gr.Error, match="Run ASR"):
        ns[handler](*args)


@pytest.mark.parametrize("callback", ["AI_clip", "AI_clip_subti"])
@pytest.mark.parametrize("states", [(object(), None), (None, object())])
@pytest.mark.parametrize("plan", [None, "", "I would keep the opening."])
def test_llm_result_without_time_ranges_is_explained_on_the_page(monkeypatch, callback, states, plan):
    import gradio as gr

    ns, _, _ = _load_launcher(monkeypatch, ["--no-examples"])
    with pytest.raises(gr.Error, match="no time range"):
        ns[callback](plan, "", "", 0, 100, *states, "")
