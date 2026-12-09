# 不下载模型，把三秒视频的中间一秒剪出来

FunClip 的第一阶段从语音得到文本和时间戳，第二阶段按选中的文字剪辑。想先知道第二阶段能不能在你的机器上导出视频，不必先准备一段人声。这里用项目自带的合成视频：第一秒红色、第二秒蓝色、第三秒又是红色。我们给这三段手工标记单词，让 FunClip 只取 `blue`。这些标签不是识别结果；这个练习也不是让模型根据颜色理解视频。

**准备。** 使用 Linux、Bash、Python 3.12 和已安装依赖及 FFmpeg 的 FunClip 环境。首次准备环境按[固定修订的安装指南](https://github.com/modelscope/FunClip/blob/2a83e2887a626a42e5f0d4b88e5ab8302da8d19b/docs/installation.md)操作，需要允许下载源码和依赖。以下命令从[该修订的源码根目录](https://github.com/modelscope/FunClip/tree/2a83e2887a626a42e5f0d4b88e5ab8302da8d19b)开始；较早的 v2.2.1 压缩包没有这个视频。已有完整环境后，以下步骤只用 CPU 和本地文件，不需要模型权重、上传权限、麦克风或云服务。

```bash
set -eu
test -r docs/uncaptioned-range.mp4
work=$(mktemp -d)
printf '本次输出目录：%s\n' "$work"
mkdir "$work/state"
printf '%s\n' 'red blue red' > "$work/state/recog_res_raw"
printf '%s\n' '[[0,1000],[1000,2000],[2000,3000]]' > "$work/state/timestamp"
printf '%s\n' '[{"text":"red","timestamp":[[0,1000]]},{"text":"red","timestamp":[[2000,3000]]}]' > "$work/state/sentences"
python funclip/videoclipper.py --stage 2 --lang en \
  --file docs/uncaptioned-range.mp4 --output_dir "$work/state" \
  --dest_text blue --output_file "$work/blue.mp4"
test -s "$work/blue.mp4"
test -f "$work/blue.srt"
test ! -s "$work/blue.srt"
```

**看结果。** 打开终端打印的目录，播放 `blue.mp4`：应该只有约一秒蓝色画面，并能听到单音。旁边的 `blue.srt` 存在但为空，这是预期结果。单词时间戳（单位毫秒）决定截取哪一段；句级字幕决定这一段显示什么字。这里故意只给两段红色画面配字幕，中间一段有时间戳、没有字幕，仍应完整导出。

**接入脚本时。** `--file` 是源视频路径；`--output_dir` 在第二阶段指已有状态目录，不是结果文件名；`--dest_text` 是要匹配的字符串；`--output_file` 是父目录已存在的新 MP4 路径。成功须同时得到 MP4 和同名 SRT，不能把空 SRT 当作失败。选词不存在时会以非零状态退出，先检查保存的文本；目标文件已存在时改用新的输出名，不要删除旧结果后盲重试。处理自己的录音时，用第一阶段实际生成的状态替代这里的手工标签。
