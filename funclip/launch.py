#!/usr/bin/env python3
# -*- encoding: utf-8 -*-
# Copyright FunASR (https://github.com/alibaba-damo-academy/FunClip). All Rights Reserved.
#  MIT License  (https://opensource.org/licenses/MIT)

from http import server
import os
import logging
import argparse
import tempfile
from contextlib import contextmanager
from datetime import datetime
import gradio as gr
import numpy as np
from funasr import AutoModel
from videoclipper import VideoClipper
from model_selection import create_asr_model as _create_asr_model
from llm.errors import UserFacingError
from utils.errors import NoAudioTrackError
from utils.trans_utils import extract_timestamps
from introduction import top_md_1, top_md_3, top_md_4
from launch_config import build_launch_kwargs


@contextmanager
def optional_provider(package):
    try:
        yield
    except UserFacingError as exc:
        raise gr.Error(str(exc)) from exc
    except ModuleNotFoundError as exc:
        if exc.name != package:
            raise
        if package == "litellm":
            raise gr.Error(
                "This model needs the optional 'litellm' package. Check the FunClip "
                "environment or select a model without the 'litellm/' prefix."
            ) from exc
        raise gr.Error(
            f"This provider needs {package}. Run python -m pip install -r requirements.txt "
            "in the FunClip environment and restart. Local clipping works without it."
        ) from exc
    except Exception as exc:
        # SDK messages can quote keys, hosts and request details. Keep them in the server log.
        status = getattr(exc, "status_code", None)
        reason = f"HTTP {status}" if isinstance(status, int) else type(exc).__name__
        raise gr.Error(f"The LLM request failed ({reason}). Check the API key and model name. "
                       "The server log has the details.") from exc


def call_qwen_model(*args, **kwargs):
    with optional_provider("dashscope"):
        from llm.qwen_api import call_qwen_model as call

        return call(*args, **kwargs)


def litellm_call(*args, **kwargs):
    with optional_provider("litellm"):
        from llm.litellm_api import litellm_call as call

        return call(*args, **kwargs)


def openai_call(*args, **kwargs):
    with optional_provider("openai"):
        from llm.openai_api import openai_call as call

        return call(*args, **kwargs)


def g4f_openai_call(*args, **kwargs):
    with optional_provider("g4f"):
        from llm.g4f_openai_api import g4f_openai_call as call

        return call(*args, **kwargs)


def call_twelvelabs_pegasus(*args, **kwargs):
    with optional_provider("twelvelabs"):
        from llm.twelvelabs_api import call_twelvelabs_pegasus as call

        return call(*args, **kwargs)


def create_asr_model(model_name, lang, auto_model_cls=AutoModel, **kwargs):
    return _create_asr_model(
        model_name, lang, auto_model_cls=auto_model_cls, **kwargs
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='argparse testing')
    parser.add_argument('--lang', '-l', type=str, default = "zh", help="language mode; selects the Paraformer checkpoint but does not override --model")
    parser.add_argument('--model', '-m', type=str, default="paraformer", choices=["paraformer", "fun-asr-nano", "sensevoice", "moss"], help="ASR model: paraformer, fun-asr-nano, sensevoice, or moss (takes precedence over --lang)")
    parser.add_argument('--moss-backend', choices=["vllm"], default="vllm", help="MOSS runtime backed by an existing vLLM transcription service")
    parser.add_argument('--moss-base-url', default="http://127.0.0.1:8898/v1", help="OpenAI-compatible base URL for the MOSS vLLM service")
    parser.add_argument('--moss-api-key-env', default="MOSS_API_KEY", help="environment variable containing the optional MOSS service API key")
    parser.add_argument('--moss-max-tokens', type=int, default=8192, help="MOSS generation limit for long recordings")
    parser.add_argument('--share', '-s', action='store_true', help="if to establish gradio share link")
    parser.add_argument('--port', '-p', type=int, default=7860, help='port number')
    parser.add_argument('--listen', action='store_true', help="if to listen to all hosts")
    parser.add_argument('--no-examples', action='store_true', help="skip the remote demo media gallery; upload your own file")
    args = parser.parse_args()
    
    moss_api_key = os.environ.get(args.moss_api_key_env) if args.moss_api_key_env else None
    funasr_model = create_asr_model(
        args.model,
        args.lang,
        moss_backend=args.moss_backend,
        moss_base_url=args.moss_base_url,
        moss_api_key=moss_api_key,
        moss_max_tokens=args.moss_max_tokens,
    )
    audio_clipper = VideoClipper(funasr_model)
    audio_clipper.lang = args.lang
    
    def save_text_to_file(content, extension, output_dir=None):
        if not content:
            return None
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"result_{timestamp}.{extension}"
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
            file_path = os.path.join(output_dir, filename)
        else:
            # Create a temporary file
            temp_dir = tempfile.gettempdir()
            file_path = os.path.join(temp_dir, filename)
            
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return file_path

    def audio_recog(audio_input, sd_switch, hotwords, output_dir):
        return audio_clipper.recog(audio_input, sd_switch, None, hotwords, output_dir=output_dir)

    def video_recog(video_input, sd_switch, hotwords, output_dir):
        try:
            return audio_clipper.video_recog(video_input, sd_switch, hotwords, output_dir=output_dir)
        except NoAudioTrackError as error:
            raise gr.Error(str(error)) from error

    def video_clip(dest_text, video_spk_input, start_ost, end_ost, state, output_dir):
        return audio_clipper.video_clip(
            dest_text, start_ost, end_ost, state, dest_spk=video_spk_input, output_dir=output_dir
            )

    def require_media(video_input, audio_input):
        if video_input is None and audio_input is None:
            raise gr.Error("Upload a video or an audio file first.")

    def require_recognition(video_state, audio_state):
        if video_state is None and audio_state is None:
            raise gr.Error("Run ASR on a video or an audio file first, then clip.")

    def require_time_ranges(LLM_res):
        ranges = extract_timestamps(LLM_res or "")
        if not ranges:
            raise gr.Error("The LLM result has no time range to clip. Run LLM Inference first, "
                           "or enter one such as [00:00:01,000-00:00:05,500].")
        return ranges

    def mix_recog(video_input, audio_input, hotwords, output_dir):
        require_media(video_input, audio_input)
        output_dir = output_dir.strip()
        if not len(output_dir):
            output_dir = None
        else:
            output_dir = os.path.abspath(output_dir)
        audio_state, video_state = None, None
        if video_input is not None:
            res_text, res_srt, video_state = video_recog(
                video_input, 'No', hotwords, output_dir=output_dir)
            text_file = save_text_to_file(res_text, 'txt', output_dir)
            srt_file = save_text_to_file(res_srt, 'srt', output_dir)
            return res_text, res_srt, video_state, None, text_file, srt_file
        if audio_input is not None:
            res_text, res_srt, audio_state = audio_recog(
                audio_input, 'No', hotwords, output_dir=output_dir)
            text_file = save_text_to_file(res_text, 'txt', output_dir)
            srt_file = save_text_to_file(res_srt, 'srt', output_dir)
            return res_text, res_srt, None, audio_state, text_file, srt_file
    
    def mix_recog_speaker(video_input, audio_input, hotwords, output_dir):
        require_media(video_input, audio_input)
        output_dir = output_dir.strip()
        if not len(output_dir):
            output_dir = None
        else:
            output_dir = os.path.abspath(output_dir)
        audio_state, video_state = None, None
        if video_input is not None:
            res_text, res_srt, video_state = video_recog(
                video_input, 'Yes', hotwords, output_dir=output_dir)
            text_file = save_text_to_file(res_text, 'txt', output_dir)
            srt_file = save_text_to_file(res_srt, 'srt', output_dir)
            return res_text, res_srt, video_state, None, text_file, srt_file
        if audio_input is not None:
            res_text, res_srt, audio_state = audio_recog(
                audio_input, 'Yes', hotwords, output_dir=output_dir)
            text_file = save_text_to_file(res_text, 'txt', output_dir)
            srt_file = save_text_to_file(res_srt, 'srt', output_dir)
            return res_text, res_srt, None, audio_state, text_file, srt_file
    
    def clip_audio(dest_text, speaker, start_ost, end_ost, state, output_dir, ranges_ms=None):
        samples = None
        if ranges_ms is not None:
            rate = state['audio_input'][0]
            samples = [[start * rate // 1000, end * rate // 1000]
                       for start, end in ranges_ms if start < end]
        audio, message, subtitles = audio_clipper.clip(
            dest_text, start_ost, end_ost, state, dest_spk=speaker, output_dir=output_dir,
            timestamp_list=samples, require_match=True)
        if audio is not None:
            # Gradio stretches float audio to full volume but keeps 16-bit samples as they are.
            rate, data = audio
            audio = rate, np.clip(np.round(data * 32768), -32768, 32767).astype(np.int16)
        return None, audio, message, subtitles

    def mix_clip(dest_text, video_spk_input, start_ost, end_ost, video_state, audio_state, output_dir):
        require_recognition(video_state, audio_state)
        output_dir = output_dir.strip()
        if not len(output_dir):
            output_dir = None
        else:
            output_dir = os.path.abspath(output_dir)
        if video_state is not None:
            clip_video_file, message, clip_srt = audio_clipper.video_clip(
                dest_text, start_ost, end_ost, video_state, dest_spk=video_spk_input, output_dir=output_dir)
            return clip_video_file, None, message, clip_srt
        if audio_state is not None:
            return clip_audio(dest_text, video_spk_input, start_ost, end_ost, audio_state, output_dir)
    
    def video_clip_addsub(dest_text, video_spk_input, start_ost, end_ost, video_state, audio_state, output_dir, font_size, font_color):
        require_recognition(video_state, audio_state)
        output_dir = output_dir.strip()
        if not len(output_dir):
            output_dir = None
        else:
            output_dir = os.path.abspath(output_dir)
        if video_state is not None:
            clip_video_file, message, clip_srt = audio_clipper.video_clip(
                dest_text, start_ost, end_ost, video_state,
                font_size=font_size, font_color=font_color,
                add_sub=True, dest_spk=video_spk_input, output_dir=output_dir)
            return clip_video_file, None, message, clip_srt
        if audio_state is not None:
            return clip_audio(dest_text, video_spk_input, start_ost, end_ost, audio_state, output_dir)
        
    def llm_inference(system_content, user_content, srt_text, model, apikey, video_input=None):
        SUPPORT_LLM_PREFIX = [
            'litellm', 'qwen', 'gpt', 'g4f', 'moonshot', 'deepseek', 'atlascloud',
            'minimax', 'orcarouter', 'cheaperinference', 'openrouter', 'pegasus',
            'api-route', 'opper', 'runcrate', 'nodecode', 'atlara', 'ainestra', 'martllm',
            'quicksilverpro',
            'trustedrouter', 'gmi', 'haryai', 'infer', 'voight', 'atmorouter',
            'gutsverse', 'llmhub', 'aiapi-network', 'bf16', 'arka', 'infron',
        ]
        if model.startswith('pegasus'):
            # TwelveLabs Pegasus reasons over the actual video (visuals + audio)
            # rather than the ASR transcript, so it needs the video source.
            if video_input is None:
                logging.error("Pegasus requires a video input; please upload a video first.")
                return "Please upload a video before running Pegasus inference."
            return call_twelvelabs_pegasus(apikey, video_input, model=model, prompt=system_content)
        if not (srt_text or "").strip():
            raise gr.Error("There are no subtitles to send. Run ASR on a video or an audio file with speech first.")
        if model.startswith('litellm/'):
            return litellm_call(apikey, model, user_content+'\n'+srt_text, system_content)
        if model.startswith('qwen'):
            return call_qwen_model(apikey, model, user_content+'\n'+srt_text, system_content)
        if model.startswith(('gpt', 'moonshot', 'deepseek')) or model.startswith((
            'atlascloud/', 'minimax/', 'orcarouter/', 'cheaperinference/', 'openrouter/',
            'api-route/', 'opper/', 'runcrate/', 'nodecode/', 'atlara/', 'ainestra/', 'martllm/',
            'quicksilverpro/',
            'trustedrouter/', 'gmi/', 'haryai/', 'infer/', 'voight/', 'atmorouter/',
            'gutsverse/', 'llmhub/', 'aiapi-network/', 'bf16/', 'arka/', 'infron/',
        )):
            return openai_call(apikey, model, user_content+'\n'+srt_text, system_content)
        elif model.startswith('g4f'):
            model = "-".join(model.split('-')[1:])
            return g4f_openai_call(model, user_content+'\n'+srt_text, system_content)
        else:
            raise gr.Error("Unknown LLM model name {}. Choose one from the list or use a supported provider: {}."
                           .format(model, ", ".join(SUPPORT_LLM_PREFIX)))
    
    def AI_clip(LLM_res, dest_text, video_spk_input, start_ost, end_ost, video_state, audio_state, output_dir):
        require_recognition(video_state, audio_state)
        timestamp_list = require_time_ranges(LLM_res)
        output_dir = output_dir.strip()
        if not len(output_dir):
            output_dir = None
        else:
            output_dir = os.path.abspath(output_dir)
        if video_state is not None:
            clip_video_file, message, clip_srt = audio_clipper.video_clip(
                dest_text, start_ost, end_ost, video_state, 
                dest_spk=video_spk_input, output_dir=output_dir, timestamp_list=timestamp_list, add_sub=False)
            return clip_video_file, None, message, clip_srt
        if audio_state is not None:
            return clip_audio(dest_text, video_spk_input, start_ost, end_ost, audio_state, output_dir, timestamp_list)
    
    def AI_clip_subti(LLM_res, dest_text, video_spk_input, start_ost, end_ost, video_state,
                      audio_state, output_dir, font_size=32, font_color="white"):
        require_recognition(video_state, audio_state)
        timestamp_list = require_time_ranges(LLM_res)
        output_dir = output_dir.strip()
        if not len(output_dir):
            output_dir = None
        else:
            output_dir = os.path.abspath(output_dir)
        if video_state is not None:
            clip_video_file, message, clip_srt = audio_clipper.video_clip(
                dest_text, start_ost, end_ost, video_state, 
                dest_spk=video_spk_input, output_dir=output_dir, timestamp_list=timestamp_list,
                add_sub=True, font_size=font_size, font_color=font_color)
            return clip_video_file, None, message, clip_srt
        if audio_state is not None:
            return clip_audio(dest_text, video_spk_input, start_ost, end_ost, audio_state, output_dir, timestamp_list)
    
    # gradio interface
    theme_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "utils", "theme.json")
    theme = gr.Theme.load(theme_path)
    with gr.Blocks(theme=theme) as funclip_service:
        gr.Markdown(top_md_1)
        # gr.Markdown(top_md_2)
        gr.Markdown(top_md_3)
        gr.Markdown(top_md_4)
        video_state, audio_state = gr.State(), gr.State()
        with gr.Row():
            with gr.Column():
                with gr.Row():
                    video_input = gr.Video(label="视频输入 | Video Input")
                    audio_input = gr.Audio(label="音频输入 | Audio Input")
                with gr.Column():
                    if not args.no_examples:
                        gr.Examples(['https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ClipVideo/%E4%B8%BA%E4%BB%80%E4%B9%88%E8%A6%81%E5%A4%9A%E8%AF%BB%E4%B9%A6%EF%BC%9F%E8%BF%99%E6%98%AF%E6%88%91%E5%90%AC%E8%BF%87%E6%9C%80%E5%A5%BD%E7%9A%84%E7%AD%94%E6%A1%88-%E7%89%87%E6%AE%B5.mp4',
                                     'https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ClipVideo/2022%E4%BA%91%E6%A0%96%E5%A4%A7%E4%BC%9A_%E7%89%87%E6%AE%B52.mp4',
                                     'https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ClipVideo/%E4%BD%BF%E7%94%A8chatgpt_%E7%89%87%E6%AE%B5.mp4'],
                                    [video_input],
                                    label='示例视频 | Demo Video')
                        gr.Examples(['https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ClipVideo/%E8%AE%BF%E8%B0%88.mp4'],
                                    [video_input],
                                    label='多说话人示例视频 | Multi-speaker Demo Video')
                        gr.Examples(['https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ClipVideo/%E9%B2%81%E8%82%83%E9%87%87%E8%AE%BF%E7%89%87%E6%AE%B51.wav'],
                                    [audio_input],
                                    label="示例音频 | Demo Audio")
                    with gr.Column():
                        # with gr.Row():
                            # video_sd_switch = gr.Radio(["No", "Yes"], label="👥区分说话人 Get Speakers", value='No')
                        hotwords_input = gr.Textbox(label="🚒 热词 | Hotwords(可以为空，多个热词使用空格分隔，仅支持中文热词)")
                        output_dir = gr.Textbox(label="📁 文件输出路径 | File Output Dir (可以为空，Linux, mac系统可以稳定使用)", value=" ")
                        with gr.Row():
                            recog_button = gr.Button("👂 识别 | ASR", variant="primary")
                            recog_button2 = gr.Button("👂👫 识别+区分说话人 | ASR+SD")
                video_text_output = gr.Textbox(label="✏️ 识别结果 | Recognition Result")
                video_srt_output = gr.Textbox(label="📖 SRT字幕内容 | RST Subtitles")
                with gr.Row():
                    video_text_file = gr.File(label="⬇️ 下载识别结果 | Download Recognition Result", interactive=False)
                    video_srt_file = gr.File(label="⬇️ 下载SRT字幕 | Download SRT Subtitles", interactive=False)
            with gr.Column():
                with gr.Tab("🧠 LLM智能裁剪 | LLM Clipping"):
                    with gr.Column():
                        prompt_head = gr.Textbox(label="Prompt System (按需更改，最好不要变动主体和要求)", value=("你是一个视频srt字幕分析剪辑器，输入视频的srt字幕，"
                                "分析其中的精彩且尽可能连续的片段并裁剪出来，输出四条以内的片段，将片段中在时间上连续的多个句子及它们的时间戳合并为一条，"
                                "注意确保文字与时间戳的正确匹配。输出需严格按照如下格式：1. [开始时间-结束时间] 文本，注意其中的连接符是“-”"))
                        prompt_head2 = gr.Textbox(label="Prompt User（不需要修改，会自动拼接左下角的srt字幕）", value=("这是待裁剪的视频srt字幕："))
                        with gr.Column():
                            with gr.Row():
                                llm_model = gr.Dropdown(
                                    choices=[
                                        "deepseek-chat",
                                        "qwen-plus",
                                             "gpt-5.6-terra",
                                             "gpt-5.6-sol",
                                             "g4f-gpt-3.5-turbo",
                                             "litellm/openai/gpt-4o",
                                             "litellm/anthropic/claude-sonnet-4-6",
                                             "atlascloud/qwen/qwen3.5-flash",
                                             "atlascloud/deepseek-ai/deepseek-v4-pro",
                                             "minimax/MiniMax-M3.1-Flash",
                                             "minimax/MiniMax-M4",
                                             "minimax/MiniMax-M3",
                                             "orcarouter/auto",
                                             "orcarouter/fusion",
                                             "orcarouter/fusion-flash",
                                             "orcarouter/fusion-mini",
                                             "cheaperinference/gpt-5.4-mini",
                                             "cheaperinference/gpt-5.4",
                                             "cheaperinference/claude-sonnet-5",
                                             "cheaperinference/deepseek-v4-flash",
                                             "openrouter/openai/gpt-4o-mini",
                                             "openrouter/anthropic/claude-sonnet-5",
                                             "openrouter/google/gemini-3.5-flash",
                                             "openrouter/deepseek/deepseek-chat",
                                             "api-route/gpt-6.1-sol",
                                             "opper/claude-sonnet-4-6",
                                             "opper/gpt-5.5",
                                             "opper/gpt-5.4-mini",
                                             "opper/deepseek-v4-pro",
                                             "runcrate/deepseek-ai/DeepSeek-V4.1-Flash",
                                             "runcrate/openai/gpt-oss-120b",
                                             "nodecode/nodecode-cyber-v1",
                                             "atlara/DeepSeek-V4.1-Flash",
                                             "atlara/GLM-5.3",
                                             "atlara/qwen/qwen3.8-27b",
                                             "atlara/claude-haiku-5.5",
                                             "ainestra/deepseek-v4-pro",
                                             "ainestra/gpt-5.6-sol",
                                             "ainestra/kimi-k3",
                                             "martllm/deepseek/deepseek-v4.1-flash",
                                             "martllm/openai/gpt-6.1-sol",
                                             "martllm/google/gemini-3.1-pro-preview",
                                             "martllm/moonshotai/kimi-k3",
                                             "quicksilverpro/deepseek-v4.1-flash-1214",
                                             "trustedrouter/anthropic/claude-sonnet-5.5",
                                             "gmi/deepseek-ai/DeepSeek-V4-Flash",
                                             "haryai/deepseek-flash",
                                             "infer/claude-sonnet-5-6:low-cost",
                                             "voight/qwen/qwen3.8-27b",
                                             "atmorouter/zai/glm-5.4",
                                             "gutsverse/deepseek-v4.1-flash",
                                             "llmhub/qwen4-max",
                                             "aiapi-network/deepseek-v4.1-flash-1214",
                                             "bf16/deepseek/deepseek-v4.1-flash-uncensored",
                                             "arka/arka-1.3-max",
                                             "infron/openai/gpt-4o-mini",
                                             "pegasus1.5"],
                                    value="deepseek-chat",
                                    label="LLM Model Name",
                                    info="托管服务会收到字幕和提示词。切换模型会清空密钥。"
                                         " Hosted text models receive prompts and subtitles. Changing models clears the key.",
                                    allow_custom_value=True)
                                apikey_input = gr.Textbox(label="APIKEY", type="password")
                                # Clear locally before a different model can use the previous key.
                                llm_model.change(
                                    fn=None, inputs=None, outputs=apikey_input, js="() => ''", queue=False
                                )
                            llm_button =  gr.Button("LLM推理 | LLM Inference（首先进行识别，非g4f需配置对应apikey）", variant="primary")
                        llm_result = gr.Textbox(label="LLM Clipper Result")
                        with gr.Row():
                            llm_clip_button = gr.Button("🧠 LLM智能裁剪 | AI Clip", variant="primary")
                            llm_clip_subti_button = gr.Button("🧠 LLM智能裁剪+字幕 | AI Clip+Subtitles")
                with gr.Tab("✂️ 根据文本/说话人裁剪 | Text/Speaker Clipping"):
                    video_text_input = gr.Textbox(label="✏️ 待裁剪文本 | Text to Clip (多段文本使用'#'连接)")
                    video_spk_input = gr.Textbox(label="✏️ 待裁剪说话人 | Speaker to Clip (多个说话人使用'#'连接)")
                    with gr.Row():
                        clip_button = gr.Button("✂️ 裁剪 | Clip", variant="primary")
                        clip_subti_button = gr.Button("✂️ 裁剪+字幕 | Clip+Subtitles")
                    with gr.Row():
                        video_start_ost = gr.Slider(minimum=-500, maximum=1000, value=0, step=50, label="⏪ 开始位置偏移 | Start Offset (ms)")
                        video_end_ost = gr.Slider(minimum=-500, maximum=1000, value=100, step=50, label="⏩ 结束位置偏移 | End Offset (ms)")
                with gr.Row():
                    font_size = gr.Slider(minimum=10, maximum=100, value=32, step=2, label="🔠 字幕字体大小 | Subtitle Font Size")
                    font_color = gr.Radio(["black", "white", "green", "red"], label="🌈 字幕颜色 | Subtitle Color", value='white')
                    # font = gr.Radio(["黑体", "Alibaba Sans"], label="字体 Font")
                video_output = gr.Video(label="裁剪结果 | Video Clipped")
                audio_output = gr.Audio(label="裁剪结果 | Audio Clipped")
                clip_message = gr.Textbox(label="⚠️ 裁剪信息 | Clipping Log")
                srt_clipped = gr.Textbox(label="📖 裁剪部分SRT字幕内容 | Clipped RST Subtitles")            
                
        recog_button.click(mix_recog, 
                            inputs=[video_input, 
                                    audio_input, 
                                    hotwords_input, 
                                    output_dir,
                                    ], 
                            outputs=[video_text_output, video_srt_output, video_state, audio_state, video_text_file, video_srt_file])
        recog_button2.click(mix_recog_speaker, 
                            inputs=[video_input, 
                                    audio_input, 
                                    hotwords_input, 
                                    output_dir,
                                    ], 
                            outputs=[video_text_output, video_srt_output, video_state, audio_state, video_text_file, video_srt_file])
        clip_button.click(mix_clip, 
                           inputs=[video_text_input, 
                                   video_spk_input, 
                                   video_start_ost, 
                                   video_end_ost, 
                                   video_state, 
                                   audio_state, 
                                   output_dir
                                   ],
                           outputs=[video_output, audio_output, clip_message, srt_clipped])
        clip_subti_button.click(video_clip_addsub, 
                           inputs=[video_text_input, 
                                   video_spk_input, 
                                   video_start_ost, 
                                   video_end_ost, 
                                   video_state, 
                                   audio_state,
                                   output_dir, 
                                   font_size, 
                                   font_color,
                                   ], 
                           outputs=[video_output, audio_output, clip_message, srt_clipped])
        llm_button.click(llm_inference,
                         inputs=[prompt_head, prompt_head2, video_srt_output, llm_model, apikey_input, video_input],
                         outputs=[llm_result])
        llm_clip_button.click(AI_clip, 
                           inputs=[llm_result,
                                   video_text_input, 
                                   video_spk_input, 
                                   video_start_ost, 
                                   video_end_ost, 
                                   video_state, 
                                   audio_state, 
                                   output_dir,
                                   ],
                           outputs=[video_output, audio_output, clip_message, srt_clipped])
        llm_clip_subti_button.click(AI_clip_subti, 
                           inputs=[llm_result,
                                   video_text_input, 
                                   video_spk_input, 
                                   video_start_ost, 
                                   video_end_ost, 
                                   video_state, 
                                   audio_state, 
                                   output_dir,
                                   font_size,
                                   font_color,
                                   ],
                           outputs=[video_output, audio_output, clip_message, srt_clipped])
    
    funclip_service.launch(
        **build_launch_kwargs(share=args.share, port=args.port, listen=args.listen)
    )
