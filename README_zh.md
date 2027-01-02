[![SVG Banners](https://svg-banners.vercel.app/api?type=rainbow&text1=FunClip%20%20🥒&width=800&height=210)](https://github.com/Akshay090/svg-banners)

### <p align="center">「简体中文 | [English](./README.md)」</p>

**<p align="center"> ⚡ 开源、精准、方便的视频切片工具 </p>**
**<p align="center"> 🧠 通过FunClip探索基于大语言模型的视频剪辑 </p>**

[**在线剪一段 9 秒的普通话视频**](https://huggingface.co/spaces/FunAudioLLM/FunClip)，无需安装或上传自己的素材。

[原片 · 8.84 秒](./docs/chapters/chapters.mp4) · [成片 · 3.28 秒](./docs/chapters/first-last.mp4) · [字幕、本地试剪与样片来源](./docs/chapters/README.md)

已有字幕？[按 SRT 编号剪视频](./docs/chapters/README.md#cut-by-srt)，一条本地命令就能完成，无需重新识别或下载模型。

点击 **Load the 9-second sample**，再点击 **Transcribe Speech**。等带时间戳的文字出现后，在 **2. Clip** 中勾选第一句“这并不是告别”和最后一句“也是新篇章的开始”，点击 **Generate Clip**。画面应从 **01** 直接切到 **03**。排队时，可以直接打开上面的原片和成片对照。

<p align="center"> <img src="docs/images/interface.jpg" width=444/></p>

<p align="center" class="trendshift">
<a href="https://trendshift.io/repositories/10126" target="_blank"><img src="https://trendshift.io/api/badge/repositories/10126" alt="modelscope%2FFunClip | Trendshift" style="width: 250px; height: 55px;" width="250" height="55"/></a>
</p>

<div align="center">  
<h4><a href="#近期更新"> 近期更新 </a>
｜<a href="#施工中"> 施工中 </a>
｜<a href="#安装环境"> 安装环境 </a>
｜<a href="#使用方法"> 使用方法 </a>
｜<a href="#社区交流"> 社区交流 </a>
</h4>
</div>

**FunClip**是一款完全开源、本地部署的自动化视频剪辑工具，通过调用阿里巴巴通义实验室开源的[FunASR](https://github.com/modelscope/FunASR) Paraformer系列模型进行视频的语音识别，随后用户可以自由选择识别结果中的文本片段或说话人，点击裁剪按钮即可获取对应片段的视频（快速体验 [Modelscope⭐](https://modelscope.cn/studios/iic/funasr_app_clipvideo/summary)  [HuggingFace🤗](https://huggingface.co/spaces/FunAudioLLM/FunClip)）。

## 热点&特性🎨

- 🔥FunClip集成了多种大语言模型调用方式并提供了prompt配置接口，尝试通过大语言模型进行视频裁剪~
- FunClip集成了阿里巴巴开源的工业级模型[Paraformer-Large](https://modelscope.cn/models/iic/speech_paraformer-large_asr_nat-zh-cn-16k-common-vocab8404-pytorch/summary)，是当前识别效果最优的开源中文ASR模型之一，Modelscope下载量1300w+次，并且能够一体化的准确预测时间戳。
- FunClip集成了[SeACo-Paraformer](https://modelscope.cn/models/iic/speech_seaco_paraformer_large_asr_nat-zh-cn-16k-common-vocab8404-pytorch/summary)的热词定制化功能，在ASR过程中可以指定一些实体词、人名等作为热词，提升识别效果。
- FunClip集成了[CAM++](https://modelscope.cn/models/iic/speech_campplus_sv_zh-cn_16k-common/summary)说话人识别模型，用户可以将自动识别出的说话人ID作为裁剪目标，将某一说话人的段落裁剪出来。
- 通过Gradio交互实现上述功能，安装简单使用方便，并且可以在服务端搭建服务通过浏览器使用。
- FunClip支持多段自由剪辑，并且会自动返回全视频SRT字幕、目标段落SRT字幕，使用简单方便。

欢迎体验使用，欢迎提出关于字幕生成或语音识别的需求与宝贵建议~

<a name="近期更新"></a>
## 近期更新🚀

- 2026/09/01 [FunClip v2.2.1](https://github.com/modelscope/FunClip/releases/tag/v2.2.1) 支持选择字幕颜色，并明确 MOSS 匿名说话人标签的能力边界。
- 2026/08/30 [FunClip v2.2.0](https://github.com/modelscope/FunClip/releases/tag/v2.2.0) 集成第三方 [OpenMOSS/MOSS-Transcribe-Diarize](https://github.com/OpenMOSS/MOSS-Transcribe-Diarize)，提供长音频 ASR、匿名说话人标签和分段时间戳，无需外部 VAD 或说话人模型。
- 2026/08/03 [FunClip v2.1.1](https://github.com/modelscope/FunClip/releases/tag/v2.1.1) 修复 Gradio 4 / Starlette 兼容问题，并改进容器公网分享与文本匹配行为。

[查看全部版本](https://github.com/modelscope/FunClip/releases)

<a name="施工中"></a>
## 施工中🌵

- [x] FunClip将会集成Whisper模型，以提供英文视频剪辑能力(Whisper模型的时间戳预测功能需要显存较大，我们在FunASR中添加了Paraformer英文模型的时间戳预测支持以允许FunClip支持英文识别裁剪)。
- [x] 集成大语言模型的能力，提供智能视频剪辑相关功能。大家可以基于FunClip探索使用大语言模型的视频剪辑~
- [ ] 给定文本段落，反向选取其他段落。
- [ ] 删除视频中无人说话的片段。

<a name="安装环境"></a>
## 安装🔨

### Python环境安装

为 FunClip 创建独立的 Python 环境。以下使用 Python 3.12；安装其余依赖前，请先安装适合当前平台且版本匹配的 PyTorch/torchaudio。[安装与排错指南](docs/installation.md#中文)提供 Linux CPU 示例、Windows 激活方式和证书错误的处理顺序。

**只做转写、字幕或按文本剪辑？** 如果源码中有 `requirements-local.txt`，把下方的依赖安装命令换成 `python -m pip install -r requirements-local.txt`，即可跳过可选的大模型客户端。仍需准备识别模型权重。以后要用智能剪辑，在原环境中补装完整依赖即可。

```shell
git clone https://github.com/modelscope/FunClip.git
cd FunClip
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python funclip/launch.py --help
```

此环境继续使用仓库要求的 **Transformers 4.x**。Nano 原生 **Transformers 5.x** 快速开始是另一条独立路径，不应直接用于升级已有 FunClip 环境。

在[最新正式发布页](https://github.com/modelscope/FunClip/releases/latest)下载带版本号的 `FunClip-*.tar.gz` 或 `FunClip-*.zip` 和同一版本的 `SHA256SUMS`。源码包不含模型权重。

**已有识别结果？** 请使用 [v2.3.1 或更高版本](docs/releases/v2.3.1.md)，保留第一阶段的原始识别目录，只打开来源可信的存档。已有 SRT 时，v2.3.0 起可[直接按字幕编号剪片](docs/releases/v2.3.0.md)。

Gradio 4 需要依赖清单中的 `starlette<1.0`。已有安装请在 FunClip 环境中执行 `python -m pip install -U -r requirements.txt` 后重启。容器用户可用 `--listen` 监听全部网卡；只有同时显式传入 `--share` 才会创建 Gradio 公网分享链接。

FunClip 当前模型与字幕兼容路径需要 `funasr>=1.4.9`，其中包括 MOSS 的 vLLM 适配器、长音频生成上限、归一化的 `sentence_info` 说话人分段，以及此前的 SenseVoice 和实时修复。如果你之前已经安装过 FunClip，请先执行 `python -m pip install -U "funasr>=1.4.9"`，再启动 Gradio 服务。[发布说明](https://github.com/modelscope/FunASR/releases/tag/v1.4.9) · [PyPI](https://pypi.org/project/funasr/1.4.9/)

### 在视频中烧录中文字幕

当前源码自带 Noto Sans CJK SC Medium 字体和[字体许可证](font/OFL.txt)。内置字幕渲染器使用 Pillow，不需要另行下载字体、安装 ImageMagick 或修改其安全策略。此说明仅针对字幕渲染；模型权重和视频编码依赖仍需按上文准备。

只有自行使用 MoviePy 1.x 的 `TextClip`（例如旧版 ImageMagick 示例）才需要单独配置 ImageMagick。

<a name="使用方法"></a>
## 使用FunClip

### A.在本地启动Gradio服务

#### 按一句台词剪出第一个片段

在当前源码的仓库根目录，激活上文安装好的 FunClip 环境。准备一段有权处理的短视频，以及对应的 Paraformer 模型。普通话视频用：
```shell
python funclip/launch.py --no-examples
```

英文语音请加 `-l en` 并准备英文模型。在同一台机器上打开 `http://127.0.0.1:7860`。默认只监听本机，不用开公网分享，也不需要 LLM 密钥。`--no-examples` 只跳过联网获取演示素材，不会替你准备模型权重。首次下载模型需要联网并获得许可。可用 `python funclip/launch.py --help` 查看当前源码是否支持此选项；不支持的旧归档需换用新版源码。

1. 在 **视频输入** 中选择视频。出现预览只表示文件已载入，不表示识别完成。点击 **识别（ASR）**，等 **识别结果** 中出现文字。
2. 切到 **根据文本/说话人裁剪**，从识别结果复制一句连续原文到 **待裁剪文本**，点击 **裁剪**。需要把字幕烧录到画面上时，改点 **裁剪+字幕**。
3. 播放 **裁剪结果**，核对片段和裁剪部分的 SRT 字幕是否对应所选台词。字幕时间相对于新片段。若裁剪信息提示没有匹配，先从本次识别结果重新复制原文。

按说话人剪辑时，先用“识别+区分说话人”，再填写识别结果里的说话人 ID，而不是台词。若想用在线演示素材代替自己的文件，可去掉 `--no-examples`，并允许获取示例媒体。

<img src="docs/images/guide.jpg"/>

#### 模型选择快速开始

| 场景 | 启动命令 |
| --- | --- |
| 默认中文视频裁剪，使用 Paraformer | `python funclip/launch.py` |
| 使用旗舰版 Fun-ASR-Nano 进行高精度转写（精确按文本裁剪请使用 Paraformer） | `python funclip/launch.py -m fun-asr-nano` |
| 使用 SenseVoice 进行多语种识别、情绪识别和音频事件检测 | `python funclip/launch.py -m sensevoice` |
| 通过本地 vLLM 转写服务使用 MOSS | `python funclip/launch.py --model moss --moss-backend vllm` |
| 使用 Paraformer 英文模型裁剪英文视频 | `python funclip/launch.py -l en` |

通过 `VideoClipper.recog` 直接使用 Fun-ASR-Nano 时，模型返回的词元时间戳可以保留秒单位。
FunClip 会将其转换为毫秒，用于生成字幕和裁剪音频。如果 FunASR 已提供毫秒单位的
`timestamp` 时间对，则优先使用这些时间对。

#### MOSS-Transcribe-Diarize 后端

[MOSS-Transcribe-Diarize](https://github.com/OpenMOSS/MOSS-Transcribe-Diarize) 是 OpenMOSS 维护的第三方模型，不属于 FunASR 或 FunClip。FunClip 固定使用 Hugging Face 模型 `OpenMOSS-Team/MOSS-Transcribe-Diarize` 的 revision `e8681d68e7042738ffca8ac8212bc8fcb1131ab8`。先按[双语生产部署指南](https://www.funasr.com/en/deploy/moss-transcribe-diarize.html)启动并验证 vLLM 服务，再运行：

```shell
# vLLM 是默认后端，默认地址为 http://127.0.0.1:8898/v1
python funclip/launch.py --model moss --moss-backend vllm

# 可选凭据只从环境变量读取，不放入命令行参数
MOSS_API_KEY=replace-me python funclip/launch.py --model moss
```

MOSS 端到端完成分段与说话人分离。`spkS01`、`spkS02` 等值只是当前录音内的匿名说话人标签，不能识别已知人物、验证已注册声纹，也不保证跨录音保持同一标签。不要再配置外部 `vad_model` 或 `spk_model`，否则切块会破坏单次录音内的标签一致性。它提供段级时间戳，适合生成 SRT、按说话人剪辑以及 LLM 按时间剪辑；任意文本的精确剪辑仍应使用带 token 时间戳的 Paraformer。FunClip 当前只开放 vLLM 路径，因为它兼容标准 Transformers 4.x 环境，并且已经通过 OpenAI 转写接口的端到端测试。

如果你只需要在 CPU 或边缘设备上离线转写语音，而不需要 FunClip 的视频剪辑界面，请优先使用 FunASR llama.cpp / GGUF 运行时：[funasr.com/llama-cpp](https://www.funasr.com/llama-cpp.html) · [Fun-ASR-Nano-GGUF](https://huggingface.co/FunAudioLLM/Fun-ASR-Nano-GGUF) · [SenseVoiceSmall-GGUF](https://huggingface.co/FunAudioLLM/SenseVoiceSmall-GGUF)。

使用大语言模型裁剪请参考如下教程

<img src="docs/images/LLM_guide.png" width=360/>

在 **LLM Model Name** 里选择 `gpt-5.6-terra` 或 `gpt-5.6-sol`，填入对应的 API 密钥。手动填写 `moonshot-*` 模型名时，请提供 Moonshot 密钥。该请求发往 `https://api.moonshot.cn/v1`，密钥不能为空。切换服务商时请一并更换密钥。大模型剪辑会把提示词和字幕正文发给所选服务商。如需在本地剪辑，可直接选择转写文本，跳过大模型推理。

#### 使用 OrcaRouter 作为 LLM 网关（可选）

除基于字幕的 LLM 外，FunClip 也可以将 LLM 智能裁剪路由到 [OrcaRouter](https://www.orcarouter.ai)——一个 OpenAI 兼容的智能路由网关。在 **LLM Model Name** 下拉框选择任意 `orcarouter/` 模型（`orcarouter/auto` 会自动为任务选择最佳模型），在 **APIKEY** 输入框粘贴 OrcaRouter API key，点击“LLM推理”——FunClip 会把字幕与 prompt 发送到 `https://api.orcarouter.ai/v1/chat/completions`，返回的分段与现有“AI Clip”按钮完全兼容。

OrcaRouter 用单一端点接入所有前沿与开源模型，无需修改 FunClip 即可切换路由目标。它还可以在同一端点上为 AI agent 提供网关级零信任控制。对经网关转发的 prompt、response 与工具调用，实际执行方式由相关作用域附加的 Guardrail 或 Firewall 策略决定；选择文档中的 `tight` posture 才会启用默认拒绝（default-deny）。该防护为可选开启：本集成只提供 base URL、API key 与模型，本身不会附加策略。请按 [security quickstart](https://docs.orcarouter.ai/security/concepts/quickstart) 应用策略；覆盖范围详见 [Guardrails](https://docs.orcarouter.ai/features/guardrails#scoping-and-the-workspace-default) 与 [Firewall](https://docs.orcarouter.ai/features/firewall#scoping-and-resolution)。

也可以不填 UI，而是设置 `ORCAROUTER_API_KEY` 环境变量（可选 `ORCAROUTER_API_BASE`，默认为 `https://api.orcarouter.ai/v1`）。Key 可在 https://www.orcarouter.ai 获取。

#### 使用 Cheaper Inference 作为 LLM 网关（可选）

FunClip 也可以将 LLM 智能裁剪发送到 [Cheaper Inference](https://cheaperinference.com)——一个 OpenAI 兼容的 LLM 网关。一个 API key 即可使用多家厂商的模型。在 **LLM Model Name** 下拉框选择任意 `cheaperinference/` 模型，在 **APIKEY** 输入框粘贴 Cheaper Inference API key，点击“LLM推理”。FunClip 会去掉 `cheaperinference/` 前缀，把字幕与 prompt 发送到 `https://api.cheaperinference.com/v1/chat/completions`，返回的分段与现有“AI Clip”按钮兼容。

也可以不填 UI，而是设置 `CHEAPER_INFERENCE_API_KEY` 环境变量（可选 `CHEAPER_INFERENCE_API_BASE`，默认为 `https://api.cheaperinference.com/v1`）。Key 可在 https://cheaperinference.com/signup 获取。

#### 使用 OpenRouter 作为 LLM 网关（可选）

FunClip 也可以将 LLM 智能裁剪路由到 [OpenRouter](https://openrouter.ai)——一个 OpenAI 兼容的模型路由网关，通过单一接口访问多家厂商的模型。在 **LLM Model Name** 下拉框选择任意 `openrouter/` 模型（或直接输入自定义的 `openrouter/<provider>/<model>` 模型 ID，例如 `openrouter/openai/gpt-4o-mini`），在 **APIKEY** 输入框粘贴 OpenRouter API key，点击“LLM推理”。FunClip 会去掉 `openrouter/` 前缀，携带 `HTTP-Referer` 和 `X-OpenRouter-Title` 来源标识请求头（`HTTP-Referer: https://github.com/modelscope/FunClip`、`X-OpenRouter-Title: FunClip`，用于向 OpenRouter 标识本应用），把字幕与 prompt 发送到 `https://openrouter.ai/api/v1/chat/completions`，返回的分段与现有“AI Clip”按钮完全兼容。

也可以不填 UI，而是设置 `OPENROUTER_API_KEY` 环境变量（可选 `OPENROUTER_API_BASE`，默认为 `https://openrouter.ai/api/v1`）。Key 可在 https://openrouter.ai/keys 获取。

#### 其他托管文本模型

手动剪辑无需密钥。点击**LLM 推理**会把提示词和字幕发给所选服务。建议先用非敏感字幕测试，使用私人素材前查看服务条款、路由设置和费用。Atlara 可能把请求发到其他用户的计算机，请检查[路由和隐私设置](https://atlara.ai/privacy)。使用 Nodecode 前可查阅[服务商的数据保留政策](https://nodecode.ai/zero-data-retention)。

可选择预设，也可输入 `前缀/模型 ID`。FunClip 只去掉第一层前缀，例如 `runcrate/openai/gpt-oss-120b` 会发送 `openai/gpt-oss-120b`。在 **APIKEY** 填入对应密钥，留空时读取表中环境变量。切换模型会自动清空密钥输入框。默认的 DeepSeek 模型也可使用 `DEEPSEEK_API_KEY`。返回内容需符合提示词要求的时间戳格式，才能用 **AI Clip** 剪辑。

[查看模型选择界面](docs/images/llm-presets.png) · [Runcrate 用量限制与计费](https://www.runcrate.ai/inference/free)

| 前缀 | 默认请求地址 | 密钥 | 自定义基础地址（可选） |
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

使用 MartLLM 时，请在 https://martllm.com/dashboard/keys 获取密钥，并使用 `martllm/<vendor>/<model>`，例如 `martllm/deepseek/deepseek-v4.1-flash`。模型目录见 https://martllm.com/models。

[QuickSilver Pro](https://quicksilverpro.io/docs/) 是兼容 OpenAI 的付费托管 API，提供多家厂商的模型。请先在 https://quicksilverpro.io/dashboard/ 创建 API 密钥，然后选择 `quicksilverpro/deepseek-v4.1-flash-1214`，或按 `quicksilverpro/<model>` 格式输入 [QuickSilver Pro 模型列表](https://quicksilverpro.io/pricing/)中的文本模型 ID，例如 `quicksilverpro/glm-5.3-flash`。FunClip 只移除 `quicksilverpro/`。点击 **LLM 推理** 后，FunClip 会将系统提示词、用户提示词和字幕发给 QuickSilver Pro 或 `QUICKSILVERPRO_API_BASE` 指定的服务。QuickSilver Pro 会将这些内容转发给运行所选模型的服务商，详见[隐私政策](https://quicksilverpro.io/privacy/)。该请求不包含音视频文件。

使用 TrustedRouter 时，可选择 `trustedrouter/anthropic/claude-sonnet-5.5`，也可按 `trustedrouter/<vendor>/<model>` 格式输入账号可用的其他聊天模型。模型 ID 为 `trustedrouter/auto` 时，请输入 `trustedrouter/trustedrouter/auto`。点击 **LLM 推理** 后，FunClip 会将系统提示词、用户提示词和字幕发给 TrustedRouter 或 `TRUSTEDROUTER_API_BASE` 指定的服务。该请求不包含音视频文件。

使用 [GMI Cloud](https://docs.gmicloud.ai/quickstart) 时，请先创建 API 密钥，然后选择 `gmi/deepseek-ai/DeepSeek-V4-Flash`，或按 `gmi/<model-id>` 格式输入 [GMI Cloud 模型列表](https://docs.gmicloud.ai/model-quickstarts/text/overview)中的其他聊天模型 ID，例如 `gmi/zai-org/GLM-5.3`。点击 **LLM 推理** 后，FunClip 会将系统提示词、用户提示词和字幕发给 GMI Cloud 或 `GMI_API_BASE` 指定的服务。该请求不包含音视频文件。

使用 [HaryAI](https://haryai.com/zh/docs/api) 时，请先创建 API 密钥，然后选择 `haryai/deepseek-flash`，或按 `haryai/<model-id>` 格式输入 [HaryAI 模型列表](https://haryai.com/zh/docs/api)中的其他聊天模型 ID，例如 `haryai/claude-sonnet-5-6`。HaryAI 是第三方网关。点击 **LLM 推理** 后，FunClip 会将系统提示词、用户提示词和字幕发给 HaryAI 或 `HARYAI_API_BASE` 指定的服务。该请求不包含音视频文件。

使用 [Infer](https://infer.flow7.org/docs) 时，请先在 https://infer.flow7.org/app#/keys 创建 API 密钥，然后选择 `infer/claude-sonnet-5-6:low-cost`，或按 `infer/<model>:<route>` 格式输入 [Infer 模型列表](https://infer.flow7.org/models)中的其他聊天模型 ID，例如 `infer/gpt-6.3-astra:low-cost`。`:` 后面的部分用于选择线路（`low-cost`、`balanced`、`stable` 或 `official`）。FunClip 会移除 `infer/`，Infer 也接受不带该前缀的 ID。Infer 是第三方网关。点击 **LLM 推理** 后，FunClip 会将系统提示词、用户提示词和字幕发给 Infer 或 `INFER_API_BASE` 指定的服务。该请求不包含音视频文件。

使用 [Voight](https://docs.voight.xyz/gateway/quickstart) 时，请先在 https://dashboard.voight.xyz/keys 创建 API 密钥，然后选择 `voight/qwen/qwen3.8-27b`，或按 `voight/<vendor>/<model>` 格式输入 [Voight 模型列表](https://voight.xyz/models)中的其他聊天模型 ID，例如 `voight/z-ai/glm-5.3-flash`。FunClip 只移除 `voight/`，厂商前缀会保留。Voight 是第三方网关。点击 **LLM 推理** 后，FunClip 会将系统提示词、用户提示词和字幕发给 Voight 或 `VOIGHT_API_BASE` 指定的服务。该请求不包含音视频文件。

AtmoRouter 是兼容 OpenAI 的预付费网关。请参照 [AtmoRouter 文档](https://atmorouter.dev/docs)获取 API 密钥，然后选择 `atmorouter/zai/glm-5.4`，或按 `atmorouter/<route>/<model>` 格式输入 [AtmoRouter 模型列表](https://atmorouter.dev/v1/models)中的聊天模型 ID，例如 `atmorouter/ds/deepseek-flash`。FunClip 只移除 `atmorouter/`，因此网关收到的模型 ID 为 `zai/glm-5.4`。点击 **LLM 推理** 后，FunClip 会将系统提示词、用户提示词和字幕发给 AtmoRouter 或 `ATMOROUTER_API_BASE` 指定的服务。

[Guts Verse](https://gutsverse.com/docs) 是兼容 OpenAI 的托管 API 网关，可调用多种模型。请先在 https://gutsverse.com/console 创建 API 密钥，然后选择 `gutsverse/deepseek-v4.1-flash`，或按 `gutsverse/<model>` 格式输入 [Guts Verse 模型列表](https://api.gutsverse.com/v1/models)中的聊天模型 ID，例如 `gutsverse/glm-5.4`。FunClip 只移除 `gutsverse/`。点击 **LLM 推理** 后，FunClip 会将系统提示词、用户提示词和字幕发给 Guts Verse 或 `GUTSVERSE_API_BASE` 指定的服务。Guts Verse 会将这些内容转发给提供所选模型的服务商。该请求不包含音视频文件。

[LLM Hub](https://docs.llmhub.com.cn/395160172e0) 是第三方网关。请先[创建 API 密钥](https://www.llmhub.com.cn/keys)，再按密钥权限选择 `llmhub/qwen4-max`，或通过 `llmhub/<模型 ID>` 指定其他[兼容对话模型](https://www.llmhub.com.cn/pricing)。FunClip 只移除开头的 `llmhub/`。点击 **LLM 推理** 后，提示词和字幕会发给 LLM Hub 或 `LLMHUB_API_BASE` 指定的服务，并由网关转发给所选模型的服务商。该请求不包含音视频文件。

[AI API (aiapi.network)](https://docs.aiapi.network) 是兼容 OpenAI 的托管 API，提供多家厂商的模型，从预付余额中扣费。请先在 https://aiapi.network/keys 创建 API 密钥，然后选择 `aiapi-network/deepseek-v4.1-flash-1214`，或按 `aiapi-network/<model>` 格式输入 [AI API 模型列表](https://aiapi.network/models)中的文本模型 ID，例如 `aiapi-network/glm-5.3-flash`。FunClip 只移除 `aiapi-network/`。点击 **LLM 推理** 后，FunClip 会将系统提示词、用户提示词和字幕发给 AI API 或 `AIAPI_NETWORK_API_BASE` 指定的服务。AI API 会将这些内容发给运行所选模型的独立服务商，详见[数据处理说明](https://docs.aiapi.network/data)。该请求不包含音视频文件。

[BF16.ai](https://bf16.ai) 是兼容 OpenAI 的托管 API，提供开源权重模型服务。请参照 [BF16.ai API 密钥指南](https://bf16.ai/docs/api-keys)（详见 [BF16.ai 文档](https://bf16.ai/docs)）创建 API 密钥，然后选择 `bf16/deepseek/deepseek-v4.1-flash-uncensored`，或按 `bf16/<vendor>/<model>` 格式输入 [BF16.ai 模型列表](https://api.bf16.ai/v1/models)中的聊天模型 ID，例如 `bf16/zai-org/glm-5.3-flash-uncensored`。若使用 `bf16/auto` 等智能路由模型 ID，请输入 `bf16/bf16/auto`。FunClip 只移除开头的 `bf16/`。点击 **LLM 推理** 后，FunClip 会将系统提示词、用户提示词和字幕发给 BF16.ai 或 `BF16_API_BASE` 指定的服务。该请求不包含音视频文件。

[Arka API](https://arka.builditomi.com/docs) 是 BuildItOmi 兼容 OpenAI 的托管 API，提供其自有模型 Arka 1.3 Max。请先在 https://arka.builditomi.com/keys 创建 API 密钥，然后选择 `arka/arka-1.3-max`。每个账号可获得一次性免费 Token，用完后从预付余额中扣费，详见[定价](https://arka.builditomi.com/billing)。FunClip 只移除 `arka/`。点击 **LLM 推理** 后，FunClip 会将系统提示词、用户提示词和字幕发给 BuildItOmi 或 `ARKA_API_BASE` 指定的服务，详见其[隐私政策](https://builditomi.com/legal/privacy)。该请求不包含音视频文件。

使用 [Infron](https://infron.ai/docs/frameworks-and-integrations/openai-sdk) 时，选择 `infron/openai/gpt-4o-mini`，或从[模型目录](https://infron.ai/models)选择聊天模型，按 `infron/<提供商>/<模型>` 填写。FunClip 只移除开头的 `infron/`，保留 `openai/gpt-4o-mini` 这样的完整模型 ID。请求会把提示词和字幕发送给 Infron，并可能产生费用。

使用 Ainestra 时，请选择 [OpenAI 协议分组](https://docs.ainestracloud.com/en/getting-started/protocols/#protocol-to-group-alignment)中的模型。下拉预设适用于单组密钥。使用[多组密钥](https://docs.ainestracloud.com/en/multi-group/overview/)时，在 **LLM Model Name** 中输入 `ainestra/<route_slug>/<model>`，将路由名和模型名换成账号中的实际值。FunClip 只移除 `ainestra/` 前缀。当前客户端无法调用要求 `/v1/messages` 的分组。

MiniMax 可选择 `minimax/MiniMax-M3.1-Flash`、`minimax/MiniMax-M4`，也可用 `minimax/` 前缀输入已保存的模型 ID。密钥可通过 `MINIMAX_API_KEY` 设置。中国大陆账号可将 `MINIMAX_API_BASE` 设为 `https://api.minimaxi.com/v1`，默认使用 `https://api.minimax.io/v1`。可用模型以账号权限为准。

### B.通过命令行调用使用FunClip的相关功能
```shell
# 下载下面命令用到的示例视频
mkdir -p examples
wget "https://huggingface.co/spaces/R1ckShi/FunClip/resolve/main/examples/2022%E4%BA%91%E6%A0%96%E5%A4%A7%E4%BC%9A_%E7%89%87%E6%AE%B5.mp4" -O "examples/2022云栖大会_片段.mp4"

# 步骤一：识别
python funclip/videoclipper.py --stage 1 \
                       --file examples/2022云栖大会_片段.mp4 \
                       --output_dir ./output
# ./output中生成了识别结果与srt字幕等
# 步骤二：裁剪
python funclip/videoclipper.py --stage 2 \
                       --file examples/2022云栖大会_片段.mp4 \
                       --output_dir ./output \
                       --dest_text '我们把它跟乡村振兴去结合起来，利用我们的设计的能力' \
                       --start_ost 0 \
                       --end_ost 100 \
                       --output_file './output/res.mp4'
```

**适用版本：** 下文的输出路径和退出状态从[提交 7c63759](https://github.com/modelscope/FunClip/tree/7c63759dee98c74635dcc8e388299f88bb183239) 起生效。v2.2.1 发布包不含此修复。

这条**第二阶段视频剪辑**命令退出码为 0 时，应同时得到 `./output/res.mp4` 和 `./output/res.srt`。使用 `--output_file` 时请选择新文件名：已有的视频或同名字幕均不会被覆盖。未匹配到文字时，命令以非零状态退出，不生成这两个文件；请先从已保存的转写结果核对选词，再重试。

剪辑中英混排的字幕时，如果 `AI模型` 对应 `AI`、`模`、`型` 三个时间段，选中后两段即可保留“模型”两个字，无需在英文和中文之间补空格。

按文字剪辑时，两个数字之间的小数点会保留。例如，`--dest_text "1.25"` 会跳过转写中的 `125`。

手机拍摄的竖屏视频，常以横向画面加旋转标记的方式保存。导出的片段会按播放器显示的方向和尺寸写入（例如 1080x1920），不再带旋转标记，画面不会被压扁。

导出 SRT 时，如果某条字幕的结束时间早于或等于开始时间，FunClip 会跳过这条字幕。所选音视频和后续字幕的时间保持不变。

能选中一段视频，不等于这段一定有字幕：选词靠词的时间戳，字幕来自句子标注。把[三秒样片](docs/uncaptioned-range.mp4)和[配套字幕](docs/uncaptioned-range.srt)下载到同一目录，在播放器中开启字幕。画面依次是红、蓝、红，中间一秒音调更高。只有红色的两段显示字幕；蓝色段虽然没有字幕，画面和声音仍会保留。

想自己剪一次？按[不下载模型，把三秒视频的中间一秒剪出来](docs/first-offline-clip_zh.md)用本地样片导出蓝色的一秒，检查 MP4 和配套 SRT。无需先做语音识别。

**如果要剪音频（当前源码）：** 先对自己的录音完成第一阶段识别。第二阶段使用同一份录音和识别结果目录。例如，文件名是 `talk.wav`，保存的转写中有“你好”，可以这样剪：

```sh
python funclip/videoclipper.py --stage 2 --lang zh --file talk.wav --output_dir ./output --dest_text '你好' --output_file ./output/quote.wav
```

这一步读取已保存的时间戳，不会重新识别。成功后会同时得到 `quote.wav` 和 `quote.srt`；不指定输出路径时，则写入识别目录下的 `result.wav` 和 `result.srt`。两个文件名都必须是新的。未匹配到文字或偏移后没有剩余音频时，命令以非零状态退出，不会把原录音当作剪辑结果。请核对所选文字、偏移或输出文件名后再试。

使用 [SenseVoice](https://github.com/QwenAudio/SenseVoice) 转写中文后，可以直接复制连续的文字，例如 `--dest_text "今天我们"`。即使保存的转写里每个字之间都有空格，剪辑时也可以连写。如果几个字共用一个时间戳，请选取完整的词。FunClip 会跳过无法确定起止位置的匹配。

剪音频时，`--start_ost 250` 会从每个匹配片段的开头裁掉 250 毫秒。如果切点落在一个词中间，这个词的字幕从保留片段的起点开始，不会提前出现在上一段。

**按说话人剪辑（当前源码）**。第一阶段开启说话人区分，然后打开 `talk-state/total.srt`，查看字幕正文中的编号，例如 `spk0`。编号只在本次录音中有效。两个阶段要使用同一份文件和同一个识别目录。

```sh
python funclip/videoclipper.py --stage 1 --file talk.wav --output_dir ./talk-state --sd_switch yes
python funclip/videoclipper.py --stage 2 --file talk.wav --output_dir ./talk-state --dest_spk spk0 --output_file ./talk-state/speaker.wav
```

也可以用 `--config options.yml` 开启说话人识别。请将文件保存为 UTF-8 编码，按 YAML 键值对格式写入 `sd_switch: yes`。如果同时在命令行指定了 `--sd_switch`，则以命令行参数为准。
如果最终采用的值无效，第一阶段会在加载模型或覆盖已保存的说话人标签之前停止。

如果短访谈中两个人都被标成了 `spk0`，可以在第一阶段的 `--sd_switch yes` 后加上 `--preset_spk_num 2`。不填人数时自动判断。剪辑前先核对 `total.srt` 中的编号。指定人数会帮助聚类，但如果两人的发言被合成了一句话，这句话仍可能只有一个标签。

如果首次识别没有说话人标签，请加上 `--sd_switch yes` 重新运行第一阶段。使用默认值 `no` 再次识别时，旧的说话人时间段会被清除。建议每份录音使用独立的识别目录。

如果沿用前面的文字剪辑示例，把 `--dest_text '你好'` 换成 `--dest_spk spk0`，其中 `spk0` 要换成这段录音识别结果里实际出现的编号。对音频和视频，同时填说话人和文字时，以说话人为准。每个编号都要保留 `spk` 前缀，例如 `spp0` 不会选中 `spk0`。如果识别结果没有说话人标注，FunClip 会停止，不会改按文字导出。此时可以只填文字，或先重新识别并生成说话人标注。留空不会导出整段录音。

### C.通过创空间与Space体验FunClip

[FunClip@Modelscope创空间⭐](https://modelscope.cn/studios/iic/funasr_app_clipvideo/summary)

[FunClip@HuggingFace Space🤗](https://huggingface.co/spaces/FunAudioLLM/FunClip)

## 许可证

- FunClip 源码采用 [MIT License](./LICENSE)。
- 模型权重单独下载，并遵循各模型页面标注的条款。默认使用的 [Paraformer-Large](https://modelscope.cn/models/iic/speech_paraformer-large_asr_nat-zh-cn-16k-common-vocab8404-pytorch/summary)、[SeACo-Paraformer](https://modelscope.cn/models/iic/speech_seaco_paraformer_large_asr_nat-zh-cn-16k-common-vocab8404-pytorch/summary) 与 [CAM++](https://modelscope.cn/models/iic/speech_campplus_sv_zh-cn_16k-common/summary) 页面目前均标注 Apache License 2.0；重新分发前请核对适用的模型页面。


<a name="社区交流"></a>
## 社区交流🍟

FunClip开源项目由FunASR社区维护，欢迎加入社区，交流与讨论，以及合作开发等。

请通过 [GitHub Discussions](https://github.com/modelscope/FunClip/discussions) 提问、交流想法或分享社区项目，无需先加入群聊。

归档图片 `docs/images/dingding.png` 和 `docs/images/wechat.png` 中的群邀请已过期，不是当前有效的入群入口。钉钉图片标注的有效期截止于 2025 年 4 月 22 日；微信图片标注为 7 天有效（7 月 15 日前）。目前尚无经过核验的新群邀请。

## 通过FunASR了解语音识别相关技术

[FunASR](https://github.com/modelscope/FunASR)是阿里巴巴通义实验室开源的端到端语音识别工具包，目前已经成为主流ASR工具包之一。其主要包括Python pipeline，SDK部署与海量开源工业ASR模型等。

📚FunASR论文: <a href="https://arxiv.org/abs/2305.11013"><img src="https://img.shields.io/badge/Arxiv-2305.11013-orange"></a> 

📚SeACo-Paraformer论文：<a href="https://arxiv.org/abs/2308.03266"><img src="https://img.shields.io/badge/Arxiv-2308.03266-orange"></a> 

⭐支持FunASR: <a href='https://github.com/modelscope/FunASR/stargazers'><img src='https://img.shields.io/github/stars/modelscope/FunASR.svg?style=social'></a>
