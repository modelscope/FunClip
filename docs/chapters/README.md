# Cut from card 01 to card 03

[Original video · 8.84 s](./chapters.mp4) · [Finished clip · 3.28 s](./first-last.mp4) · [Original SRT](./chapters.srt) · [Clip SRT](./first-last.srt)

Play the two MP4 files to compare the cuts. If your browser cannot play the video, download it and open it with its matching SRT file. The captions below show how the second selected line moves up to follow the first.

播放原片和成片，对照字幕时间。若浏览器无法预览，可下载 MP4 和同名 SRT，在本地播放器打开。成片从 01 直接切到 03，第三句接在第一句后面。

| Card / 画面 | Transcript / 台词 | Source / 原片 (s) | Clip / 成片 (s) |
| --- | --- | --- | --- |
| 01 | 这并不是告别 | 0.520–1.780 | 0.000–1.260 |
| 02 | 这是一个篇章的结束 | 3.300–4.980 | Removed / 已剪掉 |
| 03 | 也是新篇章的开始 | 6.280–8.285 | 1.260–3.265 |

<a id="cut-by-srt"></a>
## Cut by SRT number / 按字幕编号剪辑

Open the [9-second SenseVoice preview](https://funaudiollm-sensevoice-web.static.hf.space/?demo=video). Choose **Download video** and **Save SRT** in the same preview. You can edit the captions before saving. No model or API key is needed.

打开 [SenseVoice 的 9 秒样片](https://funaudiollm-sensevoice-web.static.hf.space/?demo=video&lang=zh)，在同一次预览中点击**下载样片**和**下载 SRT**。保存前可以修改字幕，无需下载模型或配置 API 密钥。

After [installing FunClip](../installation.md), put both files in the repository root and run this command there. For WebM, change `chapters.mp4` to `chapters.webm`.

[安装 FunClip](../installation.md) 后，把两个文件放到仓库根目录，在该目录运行下面的命令。若下载的是 WebM，把 `chapters.mp4` 换成 `chapters.webm`。

```shell
python funclip/videoclipper.py --stage 2 --file chapters.mp4 --srt_file chapters.srt --keep_cues 1,3 --output_file selected.mp4
```

Open `selected.mp4` with `selected.srt`. Card 01 cuts directly to 03. Choose a new output name if either file exists. The preview uses different cue boundaries from the table above. To match the table, prefix both input paths with `docs/chapters/` to use the bundled files.

打开 `selected.mp4` 和 `selected.srt`，画面从 01 直接切到 03。若任一文件已存在，请换一个输出文件名。预存字幕的起止时间与仓库自带的 SRT 不同。要复现上表的切点，给两个输入文件名都加上 `docs/chapters/` 前缀。

Separate numbered cues with one or more blank lines. Each number keeps a whole cue. FunClip retimes and renumbers the captions, preserving text and line breaks. Try `--keep_cues 3,1` to reverse the order.

相邻的编号字幕之间可以留一行或多行空行。每个编号保留一整条字幕。FunClip 会重新计算时间和编号，保留文字和换行。用 `--keep_cues 3,1` 可以反过来拼接两句。

### Audio only / 纯音频剪辑

For a recording with an existing SRT, use a WAV output path. To try the
same cuts on the audio from the bundled video, run these commands from the repository root.

已有录音和字幕时，可直接指定 WAV 输出路径。在仓库根目录运行以下命令，可以用示例视频的音轨复现上表的剪辑结果。

```sh
ffmpeg -n -i docs/chapters/chapters.mp4 -vn -ac 1 -ar 16000 chapters.wav
python funclip/videoclipper.py --stage 2 --file chapters.wav --srt_file docs/chapters/chapters.srt --keep_cues 1,3 --output_file audio-cut.wav
```

This creates a 3.265-second mono WAV at 16 kHz and a matching `audio-cut.srt`.
If a caption extends past the recording, its new end time follows the actual cut.

输出为 3.265 秒的 16 kHz 单声道 WAV 和配套的 `audio-cut.srt`。如果原字幕结束时间超过音频长度，新字幕将按实际剪出的时长对齐。

## Generate subtitles in your browser / 在浏览器中生成字幕

Download the original `chapters.mp4` above and drop it into [SenseVoice Web](https://funaudiollm-sensevoice-web.static.hf.space/). Select **Transcribe** → **Save SRT**. Save in a separate folder to avoid replacing `chapters.srt`. The video stays on your device. First use downloads about 256 MB.

下载上方的原片 `chapters.mp4`，拖入 [SenseVoice 网页版](https://funaudiollm-sensevoice-web.static.hf.space/?lang=zh)，转写后点击**下载 SRT**。请另存到其他文件夹，以免覆盖 `chapters.srt`。视频留在本机，首次使用需下载约 256 MB。

If your browser cannot decode AAC, run this next to the MP4 and drag in the WAV instead. Subtitle timing may vary.

若浏览器不支持 AAC，在原片目录运行下列命令，改用生成的 WAV。字幕时间可能与示例略有不同。

```shell
ffmpeg -n -i chapters.mp4 -vn -ac 1 -ar 16000 funclip-sample.wav
```

### Cut an interview by channel / 按声道选择访谈片段

If each microphone was recorded on its own side of a stereo video, open the [left and right caption preview](https://funaudiollm-sensevoice-web.static.hf.space/?demo=stereo). Drop in your own `interview.mp4`, choose **Channels → Both separately**, transcribe and save `interview-both.srt`. Your video stays on your device. The first transcription downloads about 256 MB. The preview uses one voice alternating between channels.

如果两支麦克风分别录在视频的左右声道，打开[双声道字幕预览](https://funaudiollm-sensevoice-web.static.hf.space/?demo=stereo&lang=zh)，拖入自己的 `interview.mp4`。选择**转写声道 → 左右分别转写**，转写后下载 `interview-both.srt`。视频留在本机，首次转写约需下载 256 MB。预览中是同一个人在左右声道交替说话。

Look for `[L]` or `[R]` in the SRT and copy the cue numbers you want. For example, if cues 1 and 3 are the replies on the left, run this from the repository root with both files there.

在 SRT 中找到带 `[L]` 或 `[R]` 标记的字幕，记下想保留的编号。假设第 1、3 条是左侧的回答，把视频和字幕放到仓库根目录，在该目录运行下面的命令。

```shell
python funclip/videoclipper.py --stage 2 --file interview.mp4 --srt_file interview-both.srt --keep_cues 1,3 --output_file left.mp4
```

Open `left.mp4` with `left.srt`. FunClip keeps the video and audio in each selected time range. If the speakers overlap, you'll still hear both voices.

用播放器打开 `left.mp4` 和 `left.srt`。FunClip 保留所选时段的画面和声音。两人同时说话时，成片里仍能听到双方。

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
