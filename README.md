[![SVG Banners](https://svg-banners.vercel.app/api?type=rainbow&text1=FunClip%20%20🥒&width=800&height=210)](https://github.com/Akshay090/svg-banners)

### <p align="center">「[简体中文](./README_zh.md) | English」</p>

**<p align="center"> ⚡ Open-source, accurate and easy-to-use video clipping tool </p>**
**<p align="center"> 🧠 Explore LLM based video clipping with FunClip </p>**

[**Try a 9-second Mandarin video**](https://huggingface.co/spaces/FunAudioLLM/FunClip) · No installation or personal upload needed.

[Original · 8.84 s](./docs/chapters/chapters.mp4) · [Finished clip · 3.28 s](./docs/chapters/first-last.mp4) · [Subtitles, local commands and credits](./docs/chapters/README.md)

Already have subtitles? [Cut a video by SRT number](./docs/chapters/README.md#cut-by-srt) with one local command. You can skip recognition and the model download.

Select **Load the 9-second sample**, then **Transcribe Speech**. Wait for the timestamped transcript to appear. Open **2. Clip**, check the first and last lines, then select **Generate Clip**. The video should cut from **01** to **03**. If the demo is busy, compare the two videos above without waiting for a transcription.

<p align="center"> <img src="docs/images/interface.jpg" width=444/></p>

<p align="center" class="trendshift">
<a href="https://trendshift.io/repositories/20318" target="_blank"><img src="https://trendshift.io/api/badge/repositories/20318" alt="modelscope%2FFunClip | Trendshift" style="width: 250px; height: 55px;" width="300" height="55"/></a>
</p>

<div align="center">  
<h4>
<a href="#What's New"> What's New </a>
｜<a href="#On Going"> On Going </a>
｜<a href="#Install"> Install </a>
｜<a href="#Usage"> Usage </a>
｜<a href="#Community"> Community </a>
</h4>
</div>

**FunClip** is a fully open-source, locally deployed automated video clipping tool. It leverages Alibaba TONGYI speech lab's open-source [FunASR](https://github.com/modelscope/FunASR) Paraformer series models to perform speech recognition on videos. Then, users can freely choose text segments or speakers from the recognition results and click the clip button to obtain the video clip corresponding to the selected segments (Quick Experience [Modelscope⭐](https://modelscope.cn/studios/iic/funasr_app_clipvideo/summary) [HuggingFace🤗](https://huggingface.co/spaces/FunAudioLLM/FunClip)).

## Highlights🎨

- 🔥Try AI clipping using LLM in FunClip now.
- FunClip integrates Alibaba's open-source industrial-grade model [Paraformer-Large](https://modelscope.cn/models/iic/speech_paraformer-large_asr_nat-zh-cn-16k-common-vocab8404-pytorch/summary), which is one of the best-performing open-source Chinese ASR models available, with over 13 million downloads on Modelscope. It can also accurately predict timestamps in an integrated manner.
- FunClip incorporates the hotword customization feature of [SeACo-Paraformer](https://modelscope.cn/models/iic/speech_seaco_paraformer_large_asr_nat-zh-cn-16k-common-vocab8404-pytorch/summary), allowing users to specify certain entity words, names, etc., as hotwords during the ASR process to enhance recognition results.
- FunClip integrates the [CAM++](https://modelscope.cn/models/iic/speech_campplus_sv_zh-cn_16k-common/summary) speaker recognition model, enabling users to use the auto-recognized speaker ID as the target for trimming, to clip segments from a specific speaker.
- The functionalities are realized through Gradio interaction, offering simple installation and ease of use. It can also be deployed on a server and accessed via a browser.
- FunClip supports multi-segment free clipping and automatically returns full video SRT subtitles and target segment SRT subtitles, offering a simple and convenient user experience.

<a name="What's New"></a>
## What's New🚀
- 2026/09/01 [FunClip v2.2.1](https://github.com/modelscope/FunClip/releases/tag/v2.2.1) preserves selected subtitle colors with a Pillow renderer and publishes the latest MOSS speaker-label boundaries in checksum-protected source archives.
- 2026/08/30 [FunClip v2.2.0](https://github.com/modelscope/FunClip/releases/tag/v2.2.0) adds the third-party [MOSS-Transcribe-Diarize](https://github.com/OpenMOSS/MOSS-Transcribe-Diarize) path for long-form ASR, timestamps, and anonymous speaker labels without external VAD or speaker models.
- 2026/08/03 [FunClip v2.1.1](https://github.com/modelscope/FunClip/releases/tag/v2.1.1) improves fresh Gradio installs, private-by-default container startup, case-insensitive matching, and MiniMax routing.

> See [GitHub Releases](https://github.com/modelscope/FunClip/releases) for the complete history and downloadable assets.

<a name="On Going"></a>
## On Going🌵

- [x] FunClip will support Whisper model for English users, coming soon (ASR using Whisper with timestamp requires massive GPU memory, we support timestamp prediction for vanilla Paraformer in FunASR to achieving this).
- [x] FunClip will further explore large language model based AI clipping. Feedback and prompt-setting tips are welcome.
- [ ] Reverse periods choosing while clipping.
- [ ] Removing silence periods.

<a name="Install"></a>
## Install🔨

### Python env install

Use a separate Python environment for FunClip. The commands below use Python 3.12; install a matching PyTorch/torchaudio pair for your platform before the remaining requirements. See the [installation and troubleshooting guide](docs/installation.md#english) for the Linux CPU recipe, Windows activation and certificate errors.

**Only transcribing, adding subtitles or clipping by text?** If your checkout has `requirements-local.txt`, use `python -m pip install -r requirements-local.txt` in place of the full install below. This skips the optional LLM clients. Model weights still need to be available. You can add the full requirements later in the same environment.

```shell
git clone https://github.com/modelscope/FunClip.git
cd FunClip
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python funclip/launch.py --help
```

Keep this environment on the repository's **Transformers 4.x** requirements. Nano's separate native **Transformers 5.x** quickstart is not an upgrade command for an existing FunClip installation.

Download `FunClip-*.tar.gz` or `FunClip-*.zip` and the matching `SHA256SUMS` from the [latest published release](https://github.com/modelscope/FunClip/releases/latest). Model weights are not included.

**Reusing a saved transcript?** Use [v2.3.1 or later](docs/releases/v2.3.1.md) and keep the original stage 1 folder. Only open saved results from sources you trust. If you already have an SRT, [clip by caption number](docs/releases/v2.3.0.md) with v2.3.0 or later.

For Gradio 4, keep `starlette<1.0` as specified in the requirements. Existing installations should run `python -m pip install -U -r requirements.txt` inside their FunClip environment before restarting.

FunClip's current model and subtitle compatibility paths require `funasr>=1.4.9`. This includes the MOSS vLLM adapter, long-audio generation controls, normalized `sentence_info` speaker segments, and the earlier SenseVoice and realtime fixes. If you installed FunClip before this requirement was updated, run `python -m pip install -U "funasr>=1.4.9"` before starting the Gradio service. [Release notes](https://github.com/modelscope/FunASR/releases/tag/v1.4.9) · [PyPI](https://pypi.org/project/funasr/1.4.9/)

### Burn Chinese subtitles into a video

The current source tree includes Noto Sans CJK SC Medium and its [font license](font/OFL.txt). The built-in Pillow renderer needs no separate font download, ImageMagick installation, or security policy changes. This applies to subtitle rendering only; model weights and video encoding dependencies are separate.

ImageMagick is only needed for the legacy demo or a custom MoviePy 1.x `TextClip` workflow.

<a name="Usage"></a>
## Use FunClip

### A. Use FunClip as local Gradio Service
#### Make your first clip from a spoken line

From the root of this source checkout, activate the FunClip environment from **Install**. Have a short video you are allowed to process and the corresponding Paraformer models ready. For Mandarin speech run:
```shell
python funclip/launch.py --no-examples
```

For English speech add `-l en` and use the English model. Open `http://127.0.0.1:7860` on the same machine. The server stays local by default; no public share link or LLM key is needed. `--no-examples` skips downloading the hosted demo media, not model weights. A first model download needs permission and network access. Older source archives without this option need a newer checkout; check with `python funclip/launch.py --help`.

1. Choose your video in **Video Input**. A preview means the file is loaded, not transcribed. Click **ASR** and wait for text in **Recognition Result**.
2. In **Text/Speaker Clipping**, copy one continuous phrase from that result into **Text to Clip**. Click **Clip**. Choose **Clip+Subtitles** instead to burn captions into the video.
3. Play **Video Clipped** and check the clipped SRT against the phrase you chose. Its times refer to the clip. If the clipping log reports no match, copy the words from this transcript, not from memory.

For a speaker selection, use the recognition button with speaker labels and enter the returned speaker ID rather than a phrase. To use the hosted demo gallery instead of your own file, omit `--no-examples` and allow network access to the example media.

<img src="docs/images/guide.jpg"/>

#### Model selection quick start

| Scenario | Command |
| --- | --- |
| Default Chinese video clipping with Paraformer | `python funclip/launch.py` |
| High-accuracy transcription with the flagship Fun-ASR-Nano checkpoint (use Paraformer for precise text-based clipping) | `python funclip/launch.py -m fun-asr-nano` |
| Multilingual ASR with emotion and audio event tags | `python funclip/launch.py -m sensevoice` |
| MOSS through a local vLLM transcription service | `python funclip/launch.py --model moss --moss-backend vllm` |
| English video clipping with the Paraformer English model | `python funclip/launch.py -l en` |

When using `VideoClipper.recog` with Fun-ASR-Nano directly, you can pass through
the model's token timestamps in seconds. FunClip converts them to milliseconds
for subtitles and clipping. If FunASR already supplies `timestamp` pairs in
milliseconds, those take precedence.

#### MOSS-Transcribe-Diarize backend

[MOSS-Transcribe-Diarize](https://github.com/OpenMOSS/MOSS-Transcribe-Diarize) is a third-party OpenMOSS model, not a FunASR or FunClip model. FunClip pins the published Hugging Face object `OpenMOSS-Team/MOSS-Transcribe-Diarize` at revision `e8681d68e7042738ffca8ac8212bc8fcb1131ab8`. Start and verify the vLLM service using the [bilingual production guide](https://www.funasr.com/en/deploy/moss-transcribe-diarize.html), then run:

```shell
# vLLM is the default MOSS backend and defaults to http://127.0.0.1:8898/v1
python funclip/launch.py --model moss --moss-backend vllm

# Optional bearer credentials are read from the environment, not the command line
MOSS_API_KEY=replace-me python funclip/launch.py --model moss
```

MOSS performs segmentation and speaker diarization end to end. Its `spkS01`, `spkS02`, ... values are anonymous speaker labels within the current recording; the model does not identify a known person, verify an enrolled voiceprint, or guarantee label continuity across separate recordings. Do not attach an external `vad_model` or `spk_model`, because chunking would break consistent speaker assignment within the recording. Its timestamps are segment-level: SRT, speaker clipping, and LLM timestamp clipping are supported, while precise arbitrary text clipping still requires Paraformer's token timestamps. FunClip currently exposes the vLLM path because it is compatible with the standard Transformers 4.x environment and has an end-to-end tested OpenAI transcription contract.

If you only need offline speech transcription on CPU or edge devices and do not need FunClip's video clipping UI, use the FunASR llama.cpp / GGUF runtime instead: [funasr.com/llama-cpp](https://www.funasr.com/llama-cpp.html) · [Fun-ASR-Nano-GGUF](https://huggingface.co/FunAudioLLM/Fun-ASR-Nano-GGUF) · [SenseVoiceSmall-GGUF](https://huggingface.co/FunAudioLLM/SenseVoiceSmall-GGUF).

Follow the guide below to explore LLM based clipping:

<img src="docs/images/LLM_guide.png" width=360/>

For direct GPT access, choose `gpt-5.6-terra` or `gpt-5.6-sol` under **LLM Model Name** and enter the corresponding API key. For a custom `moonshot-*` model, enter your Moonshot key. This route uses `https://api.moonshot.cn/v1` and requires an explicit key. Replace the key whenever you switch providers. LLM clipping sends the prompt and subtitle text to the selected service. For local editing, select the transcript manually and skip LLM inference.

#### Using OrcaRouter as your LLM gateway (optional)

Besides the transcript-based LLMs above, FunClip can route LLM-assisted clipping through [OrcaRouter](https://www.orcarouter.ai), an OpenAI-compatible smart-routing gateway. Select any `orcarouter/` model in the **LLM Model Name** dropdown (`orcarouter/auto` routes each request to the best model for the task), paste an OrcaRouter API key in the **APIKEY** box, and click 'LLM Inference' — FunClip sends the transcript and prompts to `https://api.orcarouter.ai/v1/chat/completions`, and the returned segments work with the existing 'AI Clip' button unchanged.

OrcaRouter exposes one endpoint for all frontier and open-weight models, so you can switch routing targets without changing FunClip. It also offers gateway-level, zero-trust controls for AI agents on the same endpoint. Enforcement follows the Guardrail or Firewall policy attached to the relevant scope for prompts, responses, and tool calls that traverse the gateway; select the documented `tight` posture to enable default-deny behavior. Enforcement is opt-in — this integration supplies only the base URL, API key, and model, and does not attach a policy by itself. Apply a policy via the [security quickstart](https://docs.orcarouter.ai/security/concepts/quickstart); see [Guardrails](https://docs.orcarouter.ai/features/guardrails#scoping-and-the-workspace-default) and [Firewall](https://docs.orcarouter.ai/features/firewall#scoping-and-resolution) for how coverage is scoped.

Set `ORCAROUTER_API_KEY` (and optionally `ORCAROUTER_API_BASE`, which defaults to `https://api.orcarouter.ai/v1`) instead of pasting the key into the UI if you prefer environment-based configuration. A key is available at https://www.orcarouter.ai.

#### Using Cheaper Inference as your LLM gateway (optional)

FunClip can also send LLM-assisted clipping through [Cheaper Inference](https://cheaperinference.com), an OpenAI-compatible LLM gateway. One API key gives access to models from several labs. Select any `cheaperinference/` model in the **LLM Model Name** dropdown, paste a Cheaper Inference API key in the **APIKEY** box, and click 'LLM Inference'. FunClip removes the `cheaperinference/` prefix and sends the transcript and prompts to `https://api.cheaperinference.com/v1/chat/completions`. The returned segments work with the existing 'AI Clip' button.

Set `CHEAPER_INFERENCE_API_KEY` (and optionally `CHEAPER_INFERENCE_API_BASE`, which defaults to `https://api.cheaperinference.com/v1`) instead of pasting the key into the UI if you prefer environment-based configuration. A key is available at https://cheaperinference.com/signup.

#### Using OpenRouter as your LLM gateway (optional)

FunClip can also route LLM-assisted clipping through [OpenRouter](https://openrouter.ai), an OpenAI-compatible gateway providing unified access to models across providers. Select any `openrouter/` model in the **LLM Model Name** dropdown (or enter any custom `openrouter/<provider>/<model>` ID such as `openrouter/openai/gpt-4o-mini`), paste your OpenRouter API key in the **APIKEY** box, and click 'LLM Inference'. FunClip strips the `openrouter/` prefix and sends the transcript and prompts to `https://openrouter.ai/api/v1/chat/completions` with `HTTP-Referer` and `X-OpenRouter-Title` attribution headers (`HTTP-Referer: https://github.com/modelscope/FunClip` and `X-OpenRouter-Title: FunClip`) that identify the app to OpenRouter. The returned segments work with the existing 'AI Clip' button unchanged.

Set `OPENROUTER_API_KEY` (and optionally `OPENROUTER_API_BASE`, which defaults to `https://openrouter.ai/api/v1`) instead of pasting the key into the UI if you prefer environment-based configuration. A key is available at https://openrouter.ai/keys.

#### Other hosted text models

Manual clipping works without a key. **LLM Inference** sends your prompts and transcript to the selected provider. Use non-sensitive subtitles for a first test. Check the provider’s terms, routing and fees before sending private material. Atlara may route requests to other users’ machines. Check its [routing and privacy settings](https://atlara.ai/privacy). For Nodecode, review the [provider’s retention policy](https://nodecode.ai/zero-data-retention).

Select an example or type `prefix/model-id`. FunClip removes only the first prefix, so `runcrate/openai/gpt-oss-120b` sends `openai/gpt-oss-120b`. Enter the matching key in **APIKEY** or leave it blank to use the listed environment variable. Changing the model clears the key field. For the default DeepSeek model, you can also set `DEEPSEEK_API_KEY`. **AI Clip** needs a reply in the requested timestamp format.

[View the model picker](docs/images/llm-presets.png) · [Runcrate usage limits and billing](https://www.runcrate.ai/inference/free)

| Prefix | Default destination | Key | Optional base URL override |
| --- | --- | --- | --- |
| `api-route/` | `https://global.api-route.com/v1/chat/completions` | `API_ROUTE_API_KEY` | `API_ROUTE_API_BASE` |
| `opper/` | `https://api.opper.ai/v3/compat/chat/completions` | `OPPER_API_KEY` | `OPPER_API_BASE` |
| `runcrate/` | `https://api.runcrate.ai/v1/chat/completions` | `RUNCRATE_API_KEY` | `RUNCRATE_API_BASE` |
| `nodecode/` | `https://api.nodecode.ai/v1/chat/completions` | `NODECODE_API_KEY` | `NODECODE_API_BASE` |
| `atlara/` | `https://api.atlara.ai/v1/chat/completions` | `ATLARA_API_KEY` | `ATLARA_API_BASE` |
| `ainestra/` | `https://api.ainestracloud.com/v1/chat/completions` | `AINESTRA_API_KEY` | `AINESTRA_API_BASE` |
| `martllm/` | `https://api.martllm.com/v1/chat/completions` | `MARTLLM_API_KEY` | `MARTLLM_API_BASE` |
| `quicksilverpro/` | `https://api.quicksilverpro.io/v1/chat/completions` | `QUICKSILVERPRO_API_KEY` | `QUICKSILVERPRO_API_BASE` |
| `trustedrouter/` | `https://api.trustedrouter.com/v1/chat/completions` | `TRUSTEDROUTER_API_KEY` | `TRUSTEDROUTER_API_BASE` |
| `gmi/` | `https://api.gmi-serving.com/v1/chat/completions` | `GMI_API_KEY` | `GMI_API_BASE` |
| `haryai/` | `https://api.haryai.com/v1/chat/completions` | `HARYAI_API_KEY` | `HARYAI_API_BASE` |
| `infer/` | `https://infer.flow7.org/v1/chat/completions` | `INFER_API_KEY` | `INFER_API_BASE` |
| `voight/` | `https://gateway.voight.xyz/v1/chat/completions` | `VOIGHT_API_KEY` | `VOIGHT_API_BASE` |
| `atmorouter/` | `https://atmorouter.dev/v1/chat/completions` | `ATMOROUTER_API_KEY` | `ATMOROUTER_API_BASE` |
| `gutsverse/` | `https://api.gutsverse.com/v1/chat/completions` | `GUTSVERSE_API_KEY` | `GUTSVERSE_API_BASE` |
| `llmhub/` | `https://api.llmhub.com.cn/v1/chat/completions` | `LLMHUB_API_KEY` | `LLMHUB_API_BASE` |
| `aiapi-network/` | `https://api.aiapi.network/v1/chat/completions` | `AIAPI_NETWORK_API_KEY` | `AIAPI_NETWORK_API_BASE` |
| `bf16/` | `https://api.bf16.ai/v1/chat/completions` | `BF16_API_KEY` | `BF16_API_BASE` |
| `arka/` | `https://api.builditomi.com/v1/chat/completions` | `ARKA_API_KEY` | `ARKA_API_BASE` |
| `infron/` | `https://llm.onerouter.pro/v1/chat/completions` | `INFRON_API_KEY` | `INFRON_API_BASE` |

For MartLLM, get a key at https://martllm.com/dashboard/keys and use `martllm/<vendor>/<model>` such as `martllm/deepseek/deepseek-v4.1-flash`. The live catalog is at https://martllm.com/models.

[QuickSilver Pro](https://quicksilverpro.io/docs/) is a hosted, paid, OpenAI-compatible API for models from several makers. Create an API key at https://quicksilverpro.io/dashboard/, then select `quicksilverpro/deepseek-v4.1-flash-1214` or enter `quicksilverpro/<model>` using a text model ID from the [QuickSilver Pro model list](https://quicksilverpro.io/pricing/), such as `quicksilverpro/glm-5.3-flash`. FunClip removes only `quicksilverpro/`. **LLM Inference** sends the system prompt, user prompt and subtitles to QuickSilver Pro or the endpoint set by `QUICKSILVERPRO_API_BASE`. QuickSilver Pro forwards them to the provider that runs the selected model; see its [privacy policy](https://quicksilverpro.io/privacy/). This request does not include audio or video files.

For TrustedRouter, select `trustedrouter/anthropic/claude-sonnet-5.5` or enter `trustedrouter/<vendor>/<model>` for another chat model available to your account. For the model ID `trustedrouter/auto`, enter `trustedrouter/trustedrouter/auto`. **LLM Inference** sends the system prompt, user prompt and subtitles to TrustedRouter or the endpoint set by `TRUSTEDROUTER_API_BASE`. This request does not include audio or video files.

For [GMI Cloud](https://docs.gmicloud.ai/quickstart), create an API key and select `gmi/deepseek-ai/DeepSeek-V4-Flash`, or enter `gmi/<model-id>` with another chat model ID from the [GMI Cloud model list](https://docs.gmicloud.ai/model-quickstarts/text/overview), such as `gmi/zai-org/GLM-5.3`. **LLM Inference** sends the system prompt, user prompt and subtitles to GMI Cloud or the endpoint set by `GMI_API_BASE`. This request does not include audio or video files.

For [HaryAI](https://haryai.com/en/docs/api), create an API key and select `haryai/deepseek-flash`, or enter `haryai/<model-id>` with another chat model ID from the [HaryAI model list](https://haryai.com/en/docs/api), such as `haryai/claude-sonnet-5-6`. HaryAI is a third-party gateway. **LLM Inference** sends the system prompt, user prompt and subtitles to HaryAI or the endpoint set by `HARYAI_API_BASE`. This request does not include audio or video files.

For [Infer](https://infer.flow7.org/docs), create an API key at https://infer.flow7.org/app#/keys and select `infer/claude-sonnet-5-6:low-cost`, or enter `infer/<model>:<route>` with another chat model ID from the [Infer model list](https://infer.flow7.org/models), such as `infer/gpt-6.3-astra:low-cost`. The part after `:` picks the route (`low-cost`, `balanced`, `stable` or `official`). FunClip removes `infer/`, and Infer accepts the ID without it. Infer is a third-party gateway. **LLM Inference** sends the system prompt, user prompt and subtitles to Infer or the endpoint set by `INFER_API_BASE`. This request does not include audio or video files.

For [Voight](https://docs.voight.xyz/gateway/quickstart), create an API key at https://dashboard.voight.xyz/keys and select `voight/qwen/qwen3.8-27b`, or enter `voight/<vendor>/<model>` with another chat model ID from the [Voight model list](https://voight.xyz/models), such as `voight/z-ai/glm-5.3-flash`. FunClip removes only `voight/`, so the vendor prefix is kept. Voight is a third-party gateway. **LLM Inference** sends the system prompt, user prompt and subtitles to Voight or the endpoint set by `VOIGHT_API_BASE`. This request does not include audio or video files.

AtmoRouter is a prepaid, OpenAI-compatible gateway. Follow the [AtmoRouter docs](https://atmorouter.dev/docs) to get an API key. Select `atmorouter/zai/glm-5.4` or enter `atmorouter/<route>/<model>` using a chat model ID from the [AtmoRouter model list](https://atmorouter.dev/v1/models), such as `atmorouter/ds/deepseek-flash`. FunClip removes only `atmorouter/`, so `zai/glm-5.4` reaches the gateway. **LLM Inference** sends the system prompt, user prompt and subtitles to AtmoRouter or the endpoint set by `ATMOROUTER_API_BASE`.

[Guts Verse](https://gutsverse.com/docs) is a hosted, OpenAI-compatible API gateway to many models. Create an API key at https://gutsverse.com/console, then select `gutsverse/deepseek-v4.1-flash` or enter `gutsverse/<model>` using a chat model ID from the [Guts Verse model list](https://api.gutsverse.com/v1/models), such as `gutsverse/glm-5.4`. FunClip removes only `gutsverse/`. **LLM Inference** sends the system prompt, user prompt and subtitles to Guts Verse or the endpoint set by `GUTSVERSE_API_BASE`. Guts Verse forwards them to the provider that serves the selected model. This request does not include audio or video files.

[LLM Hub](https://docs.llmhub.com.cn/395160172e0) is a third-party gateway. Create an [API key](https://www.llmhub.com.cn/keys) and select `llmhub/qwen4-max` if your key allows it, or enter `llmhub/<model>` for another [Chat Completions model](https://www.llmhub.com.cn/pricing). FunClip strips only `llmhub/`. **LLM Inference** sends the prompts and subtitles to LLM Hub or the endpoint you set in `LLMHUB_API_BASE`. The gateway forwards the text to the selected model's provider. This request does not include the audio or video file.

[AI API (aiapi.network)](https://docs.aiapi.network) is a hosted, OpenAI-compatible API that serves models from several labs, paid from prepaid credit. Create an API key at https://aiapi.network/keys, then select `aiapi-network/deepseek-v4.1-flash-1214` or enter `aiapi-network/<model>` using a text model ID from the [AI API model list](https://aiapi.network/models), such as `aiapi-network/glm-5.3-flash`. FunClip removes only `aiapi-network/`. **LLM Inference** sends the system prompt, user prompt and subtitles to AI API or the endpoint set by `AIAPI_NETWORK_API_BASE`. AI API sends them to an independent provider that runs the selected model; see its [data handling page](https://docs.aiapi.network/data). This request does not include audio or video files.

[BF16.ai](https://bf16.ai) is a hosted, OpenAI-compatible API for open-weight models. Follow the [BF16.ai API key guide](https://bf16.ai/docs/api-keys) (see [BF16.ai docs](https://bf16.ai/docs)) to create an API key, then select `bf16/deepseek/deepseek-v4.1-flash-uncensored` or enter `bf16/<vendor>/<model>` using a chat model ID from the [BF16.ai model list](https://api.bf16.ai/v1/models), such as `bf16/zai-org/glm-5.3-flash-uncensored`. For smart-router model IDs such as `bf16/auto`, enter `bf16/bf16/auto`. FunClip removes only the first `bf16/`. **LLM Inference** sends the system prompt, user prompt and subtitles to BF16.ai or the endpoint set by `BF16_API_BASE`. This request does not include audio or video files.

[Arka API](https://arka.builditomi.com/docs) is BuildItOmi's hosted, OpenAI-compatible API for its own model, Arka 1.3 Max. Create an API key at https://arka.builditomi.com/keys, then select `arka/arka-1.3-max`. Each account starts with a one-time grant of free tokens, and usage after that is paid from a prepaid balance; see [pricing](https://arka.builditomi.com/billing). FunClip removes only `arka/`. **LLM Inference** sends the system prompt, user prompt and subtitles to BuildItOmi or the endpoint set by `ARKA_API_BASE`; see its [privacy policy](https://builditomi.com/legal/privacy). This request does not include audio or video files.

For [Infron](https://infron.ai/docs/frameworks-and-integrations/openai-sdk), choose `infron/openai/gpt-4o-mini` or enter `infron/<provider>/<model>` using a chat model from the [model catalog](https://infron.ai/models). FunClip removes only `infron/`, so the API receives the full ID, such as `openai/gpt-4o-mini`. Requests send prompts and subtitles to Infron and may incur charges.

For Ainestra, select a model in an [OpenAI protocol group](https://docs.ainestracloud.com/en/getting-started/protocols/#protocol-to-group-alignment). The presets use single-group keys. For a [multi-group key](https://docs.ainestracloud.com/en/multi-group/overview/), type `ainestra/<route_slug>/<model>` in **LLM Model Name**, using the route from your account. FunClip removes only `ainestra/`. Groups that require `/v1/messages` are incompatible with this client.

For MiniMax, the picker starts with `minimax/MiniMax-M3.1-Flash` and `minimax/MiniMax-M4`. You can type a saved model ID with the `minimax/` prefix. Use `MINIMAX_API_KEY` and set `MINIMAX_API_BASE` to `https://api.minimaxi.com/v1` for a mainland China account. The default base is `https://api.minimax.io/v1`. Model access depends on your account.

#### Content-aware clipping with TwelveLabs Pegasus (optional)

Besides the transcript-based LLMs above, FunClip can optionally use [TwelveLabs](https://twelvelabs.io) Pegasus, a video understanding model that reasons over the actual video (visuals + audio) rather than only the ASR transcript. This helps pick highlight segments even when the transcript alone is ambiguous (e.g. action, scene changes, on-screen events). To use it, select the `pegasus1.5` model name, paste your TwelveLabs API key, upload a video, and click 'LLM Inference' — Pegasus returns segments in the same `N. [start-end] text` format, so the existing 'AI Clip' button works unchanged. It needs `pip install twelvelabs`, and a free API key is available at https://twelvelabs.io.

### B. Experience FunClip in Modelscope

[FunClip@Modelscope Space⭐](https://modelscope.cn/studios/iic/funasr_app_clipvideo/summary)

[FunClip@HuggingFace Space🤗](https://huggingface.co/spaces/FunAudioLLM/FunClip)

### C. Use FunClip in command line

FunClip supports you to recognize and clip with commands:
```shell
# download the example video used in the commands below
mkdir -p examples
wget "https://huggingface.co/spaces/R1ckShi/FunClip/resolve/main/examples/2022%E4%BA%91%E6%A0%96%E5%A4%A7%E4%BC%9A_%E7%89%87%E6%AE%B5.mp4" -O "examples/2022云栖大会_片段.mp4"

# step1: Recognize
python funclip/videoclipper.py --stage 1 \
                       --file examples/2022云栖大会_片段.mp4 \
                       --output_dir ./output
# now you can find recognition results and entire SRT file in ./output/
# step2: Clip
python funclip/videoclipper.py --stage 2 \
                       --file examples/2022云栖大会_片段.mp4 \
                       --output_dir ./output \
                       --dest_text '我们把它跟乡村振兴去结合起来，利用我们的设计的能力' \
                       --start_ost 0 \
                       --end_ost 100 \
                       --output_file './output/res.mp4'
```

**Version:** The exact output paths and exit behavior below require [commit 7c63759 or later](https://github.com/modelscope/FunClip/tree/7c63759dee98c74635dcc8e388299f88bb183239). The v2.2.1 release archives predate this fix.

For this **stage-2 video** command, exit code 0 means both `./output/res.mp4` and `./output/res.srt` were written. Choose a fresh output name: an existing MP4 or SRT is not overwritten when you specify `--output_file`. If no text matches, the command exits nonzero without creating either file. Copy the words from the saved transcript before retrying.

For mixed-language subtitles such as `AI模型`, if the saved timing has separate entries for `AI`, `模` and `型`, clipping the last two entries keeps `模型` in the SRT even without a space after `AI`.

When selecting transcript text, a period between digits is part of the number. For example, `--dest_text "1.25"` skips occurrences of `125`.

Portrait video from a phone is often stored as landscape frames with a rotation flag. The exported clip is written upright at the size a player shows, for example 1080x1920, and carries no rotation flag.

FunClip skips captions whose end time is at or before their start time in the exported SRT. This leaves the selected media and the timing of later captions unchanged.

A match and a subtitle are separate: a word can have a timestamp even when there is no sentence caption for that part. Download the [three-second video](docs/uncaptioned-range.mp4) and its [SRT subtitles](docs/uncaptioned-range.srt) into the same folder and open the video with subtitles enabled. The picture goes red, blue, red, with a higher tone in the middle. Only the two red seconds are captioned; the blue second is kept, not cut out.

**Clipping an audio file instead (current source):** Run stage 1 on your recording first. Then reuse that same file and state directory. For example, if the recording is `talk.wav` and the saved transcript contains “later”:

```sh
python funclip/videoclipper.py --stage 2 --lang en --file talk.wav --output_dir ./output --dest_text later --output_file ./output/quote.wav
```

This step reads the saved timing; it does not run recognition again. Success writes both `quote.wav` and `quote.srt`. Without `--output_file`, the names are `result.wav` and `result.srt` in the state directory. Neither name may already exist. A missing match or offsets that leave no audio cause a nonzero exit, not an export of the original recording. Check your selection or choose a fresh output name before retrying.

For Chinese text from [SenseVoice](https://github.com/QwenAudio/SenseVoice), copy the phrase directly, for example `--dest_text "今天我们"`. You can use continuous Chinese even if the saved transcript has spaces between characters. If several characters share one timestamp, select the whole timed word. FunClip skips matches with ambiguous boundaries.

For audio, `--start_ost 250` trims 250 ms from the start of each match. If the cut falls inside a word, its subtitle starts at the beginning of that retained region, not in the preceding clip.

**Clip by speaker (current source).** Request speaker labels in stage 1, then look in `talk-state/total.srt` for an ID such as `spk0`. The ID appears in the caption text and applies only to this recording. Use the same input and state directory in both commands.

```sh
python funclip/videoclipper.py --stage 1 --file talk.wav --output_dir ./talk-state --sd_switch yes
python funclip/videoclipper.py --stage 2 --file talk.wav --output_dir ./talk-state --dest_spk spk0 --output_file ./talk-state/speaker.wav
```

You can also set speaker detection with `--config options.yml`. Save the file as UTF-8 with a YAML mapping such as `sd_switch: yes`. An explicit `--sd_switch` on the command line takes precedence.
If the selected value is invalid, stage 1 stops before loading a model or replacing saved speaker labels.

If a short interview has two speakers but both turns show `spk0`, add `--preset_spk_num 2` to the stage 1 command with `--sd_switch yes`. Omit the count for automatic detection. Check the IDs in `total.srt` before clipping. A count helps clustering, but one sentence spanning both voices can still have a single label.

If stage 1 ran without speaker labels, rerun it with `--sd_switch yes`. Running stage 1 again with the default `no` clears the previous speaker selection data. Use a separate directory for each recording.

To adapt the text example above, replace `--dest_text later` with `--dest_spk spk0` **only if your recognition result lists that ID**. A speaker selection takes priority over text for both audio and video. Keep the `spk` prefix on each ID. For example, `spp0` does not select `spk0`. Without speaker labels, FunClip stops instead of exporting a text match. Use text alone, or recognize the recording with speaker labels first. Leaving the selection blank does not mean “export everything.”

<a name="Community"></a>
## Community Communication🍟

FunClip was first open-sourced by the FunASR team, and useful PRs are welcome.

For questions, ideas, and community projects, use [GitHub Discussions](https://github.com/modelscope/FunClip/discussions). You do not need to join a chat group to participate.

The archived images `docs/images/dingding.png` and `docs/images/wechat.png` are expired invitations, not current joining links. The DingTalk image states an expiry of April 22, 2025; the WeChat image states a seven-day validity ending July 15. No replacement group invitation has been verified here.

## Ecosystem

FunClip is part of the **FunAudioLLM** family:

| Project | Description | Stars |
|---------|-------------|-------|
| [FunASR](https://github.com/modelscope/FunASR) | Industrial speech recognition toolkit — VAD, ASR, punctuation, diarization | [![](https://img.shields.io/github/stars/modelscope/FunASR?style=social)](https://github.com/modelscope/FunASR) |
| [Fun-ASR-Nano](https://github.com/QwenAudio/Fun-ASR) | End-to-end LLM-based ASR — flagship and separate 31-language MLT checkpoints, streaming, hotwords ([HF model](https://huggingface.co/FunAudioLLM/Fun-ASR-Nano-2512)) | [![](https://img.shields.io/github/stars/QwenAudio/Fun-ASR?style=social)](https://github.com/QwenAudio/Fun-ASR) |
| [SenseVoice](https://github.com/QwenAudio/SenseVoice) | Multilingual speech understanding — ASR + emotion + audio events ([HF model](https://huggingface.co/FunAudioLLM/SenseVoiceSmall)) | [![](https://img.shields.io/github/stars/QwenAudio/SenseVoice?style=social)](https://github.com/QwenAudio/SenseVoice) |
| [CosyVoice](https://github.com/QwenAudio/CosyVoice) | Natural speech generation — multi-language, zero-shot cloning | [![](https://img.shields.io/github/stars/QwenAudio/CosyVoice?style=social)](https://github.com/QwenAudio/CosyVoice) |

📚FunASR Paper: <a href="https://arxiv.org/abs/2305.11013"><img src="https://img.shields.io/badge/Arxiv-2305.11013-orange"></a> 
📚SeACo-Paraformer Paper: <a href="https://arxiv.org/abs/2308.03266"><img src="https://img.shields.io/badge/Arxiv-2308.03266-orange"></a>

## License

- FunClip source code is licensed under the [MIT License](./LICENSE).
- Model weights are downloaded separately and are governed by the terms on their model pages. The default [Paraformer-Large](https://modelscope.cn/models/iic/speech_paraformer-large_asr_nat-zh-cn-16k-common-vocab8404-pytorch/summary), [SeACo-Paraformer](https://modelscope.cn/models/iic/speech_seaco_paraformer_large_asr_nat-zh-cn-16k-common-vocab8404-pytorch/summary), and [CAM++](https://modelscope.cn/models/iic/speech_campplus_sv_zh-cn_16k-common/summary) pages currently list Apache License 2.0; check the applicable model page before redistribution.

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=modelscope/FunClip&type=Date)](https://star-history.com/#modelscope/FunClip&Date)
