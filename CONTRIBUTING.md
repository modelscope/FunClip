# Contributing to FunClip

Thanks for helping improve FunClip. The project is maintained as part of the FunASR ecosystem, so useful reports and focused pull requests are very welcome.

## Before opening an issue

For bugs, include enough detail for maintainers to reproduce the problem without a follow-up round:

- FunClip version or commit
- FunASR version
- Operating system and Python version
- Installation method
- Audio or video input type, duration, language, and a public or minimal sample when possible
- ASR model, hotwords, and LLM provider/model when relevant
- Expected behavior and actual behavior
- Logs or traceback
- Screenshots or clips for UI, subtitle, timestamp, or clipping-result issues

For broad ASR, deployment, or model-selection questions, the FunASR docs and discussions may be the better first stop:

- https://modelscope.github.io/FunASR/
- https://github.com/modelscope/FunASR/discussions

## Resolving issues

A merged pull request, a green `main` branch, or an available release does not by itself prove that a reported problem is resolved. Keep user-reported issues open until either:

- the reporter confirms the fix on the affected workflow; or
- a maintainer reproduces the original failure, verifies the fix in a publicly available version, records the evidence in the issue, and allows a reasonable feedback window.

When a fix needs a release, link the released version and ask the reporter to retest before closing. Use a waiting-for-feedback label when available instead of treating silence as confirmation.

## Local setup

```bash
git clone https://github.com/modelscope/FunClip.git
cd FunClip
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

Install a matching PyTorch/torchaudio pair for your platform before the remaining requirements; see [installation and troubleshooting](docs/installation.md#english). Keep this environment separate from native Transformers 5.x examples. FunClip's current model and subtitle compatibility paths require `funasr>=1.4.9`.

## Validation

Run the focused checks that match your change. For documentation, issue templates, package metadata, and provider-routing changes, start with:

```bash
python -m pytest -q tests/test_github_templates.py tests/test_funasr_requirement.py tests/test_installation_docs.py tests/test_openai_api.py
python3 -m py_compile funclip/launch.py funclip/videoclipper.py funclip/utils/subtitle_utils.py
git diff --check
```

For LiteLLM changes, run the import checks in the normal FunClip environment.
They work without the optional package or API credentials.

```bash
python -m pytest -q tests/test_litellm_launch_integration.py
```

Some LiteLLM releases require a newer Pydantic than Gradio 4 supports.
Run the mocked client tests in a separate environment with `pytest` and `litellm`
installed. These checks cover the adapter only.

```bash
python -m pytest -q tests/test_litellm_api.py
```

If you change clipping behavior, ASR model selection, subtitle generation, or the Gradio UI, also run or manually verify the affected workflow with a short audio/video sample and include the command, model, input media shape, and result in the pull request.

## Pull request checklist

- Keep the change focused on one bug, feature, or docs cleanup.
- Explain the User impact in the PR body.
- Include the Validation commands you ran and any optional dependencies you skipped.
- Add Screenshots or clips for UI or clipping-result changes.
- Update README or issue templates when behavior visible to users changes.
