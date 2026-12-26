# Cut from card 01 to card 03

[Original video · 8.84 s](./chapters.mp4) · [Finished clip · 3.28 s](./first-last.mp4) · [Original SRT](./chapters.srt) · [Clip SRT](./first-last.srt)

Play the two MP4 files to compare the cuts. If your browser cannot play the video, download it and open it with its matching SRT file. The captions below show how the second selected line moves up to follow the first.

播放原片和成片，对照字幕时间。若浏览器无法预览，可下载 MP4 和同名 SRT，在本地播放器打开。成片从 01 直接切到 03，第三句接在第一句后面。

| Card / 画面 | Transcript / 台词 | Source / 原片 (s) | Clip / 成片 (s) |
| --- | --- | --- | --- |
| 01 | 这并不是告别 | 0.520–1.780 | 0.000–1.260 |
| 02 | 这是一个篇章的结束 | 3.300–4.980 | Removed / 已剪掉 |
| 03 | 也是新篇章的开始 | 6.280–8.285 | 1.260–3.265 |

## Generate subtitles in your browser / 在浏览器中生成字幕

Download the original `chapters.mp4` above and drop it into [SenseVoice Web](https://funaudiollm-sensevoice-web.static.hf.space/). Select **Transcribe** → **Save SRT**. Save in a separate folder to avoid replacing `chapters.srt`. The video stays on your device. First use downloads about 256 MB.

下载上方的原片 `chapters.mp4`，拖入 [SenseVoice 网页版](https://funaudiollm-sensevoice-web.static.hf.space/?lang=zh)，转写后点击**下载 SRT**。请另存到其他文件夹，以免覆盖 `chapters.srt`。视频留在本机，首次使用需下载约 256 MB。

If your browser cannot decode AAC, run this next to the MP4 and drag in the WAV instead. Subtitle timing may vary.

若浏览器不支持 AAC，在原片目录运行下列命令，改用生成的 WAV。字幕时间可能与示例略有不同。

```shell
ffmpeg -n -i chapters.mp4 -vn -ac 1 -ar 16000 funclip-sample.wav
```

<a id="cut-by-srt"></a>
## Cut by SRT number / 按字幕编号剪辑

Already have subtitles? After [installing FunClip](../installation.md), run this from the repository root. It uses the included video and SRT and skips recognition. No model download or API key is needed.

已有字幕时，[安装 FunClip](../installation.md) 后，在仓库根目录运行下列命令即可试剪自带样片。此命令跳过识别，无需下载模型或配置 API 密钥。

```shell
python funclip/videoclipper.py --stage 2 --file docs/chapters/chapters.mp4 --srt_file docs/chapters/chapters.srt --keep_cues 1,3 --output_file selected.mp4
```

- Open `selected.mp4` with `selected.srt`. Cards 01 and 03 play back to back. Choose a new output name if either file exists.
- To use your browser export, replace the path after `--srt_file` with the downloaded UTF-8 SRT. Check the numbers in that file first. Use `--keep_cues 3,1` to reverse the order.
- Each number keeps one complete caption interval. FunClip preserves the text and line breaks, then renumbers and retimes the subtitles. For word-level cuts, follow the recognition steps below.

打开 `selected.mp4` 和 `selected.srt`，可看到画面从 01 切到 03。若任一文件已存在，请换一个输出文件名。使用浏览器导出的字幕时，把 `--srt_file` 后的路径换成下载的 UTF-8 SRT，并先核对字幕编号。`--keep_cues 3,1` 可以反过来拼接两句。每个编号保留一整条字幕的时间范围，文字和换行保持不变，编号和时间重新计算。要按词剪辑，请使用下面的识别流程。

## Cut by transcript / 按识别文字剪辑

After [installation](../installation.md), run both commands from the repository root. The first command transcribes the supplied video with Paraformer and may download models. The second reuses that transcript. The `#` separates the two phrases to keep. No LLM key is needed.

[安装依赖](../installation.md)后，在仓库根目录依次运行下面两条命令。第一步用 Paraformer 转写自带样片，首次运行可能需要下载模型。第二步复用识别结果，用 `#` 分隔要保留的两句话。无需大模型密钥。

```shell
python funclip/videoclipper.py --stage 1 --file docs/chapters/chapters.mp4 --output_dir chapters-demo
python funclip/videoclipper.py --stage 2 --file docs/chapters/chapters.mp4 --output_dir chapters-demo --dest_text "这并不是告别#也是新篇章的开始" --output_file chapters-demo/first-last.mp4
```

Check `chapters-demo/total.srt` before clipping. If the words differ, copy both phrases from your transcript. Open `chapters-demo/first-last.mp4` and `chapters-demo/first-last.srt` to review the result. Timing can vary with the model.

剪辑前查看 `chapters-demo/total.srt`。若识别文字有差异，请从实际结果里复制首尾两句。成片和对应字幕在 `chapters-demo` 下的 `first-last.mp4` 和 `first-last.srt`，使用不同模型时切点可能略有差异。

## Sample credits / 样片来源

The Mandarin recording comes from [FLEURS](https://huggingface.co/datasets/google/fleurs) by Google and the FLEURS authors, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It is row 1 of `0000.parquet` in the `cmn_hans_cn` test split at revision `168de341b3db6859a9bac1c50a2ef5e3b47647e0`. [Original audio](https://github.com/QwenAudio/Qwen-Audio-Jev/blob/81a243e5750121b557b38aa12695d47154dfdae8/examples/audios/tasks/601158e75e991eeff3dface8.wav).

The [FunClip demo](https://huggingface.co/spaces/FunAudioLLM/FunClip/blob/435be1372a0daabdbf4224ad6e20a5144b30ec3d/README.md) trimmed the audio, adjusted pauses and added bilingual cards and a waveform. We transcribed the sample, kept the first and last spoken lines with FunClip and exported both subtitle files. The sample videos and subtitles in this directory are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
