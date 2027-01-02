#!/usr/bin/env python3
# -*- encoding: utf-8 -*-
# Copyright FunASR (https://github.com/alibaba-damo-academy/FunClip). All Rights Reserved.
#  MIT License  (https://opensource.org/licenses/MIT)

import re
import os
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path
import librosa
import logging
import argparse
import subprocess
import numpy as np
import soundfile as sf
from moviepy.editor import *
import moviepy.editor as mpy
from moviepy.config import get_setting
from moviepy.video.tools.subtitles import SubtitlesClip
from moviepy.editor import VideoFileClip, concatenate_videoclips
from moviepy.video.compositing.CompositeVideoClip import CompositeVideoClip
try:
    from .subtitle_renderer import make_text_clip
except ImportError:
    from subtitle_renderer import make_text_clip
from utils.subtitle_utils import (
    SubtitleIndex, generate_srt, generate_srt_clip, select_srt_cues, str2list, time_convert,
)
from utils.errors import NoAudioTrackError
from utils.argparse_tools import ArgumentParser, get_commandline_args
from utils.trans_utils import align_digit_timestamps
from utils.trans_utils import PUNC_LIST, TranscriptMatcher, pre_proc, write_state, load_state, proc_spk, convert_pcm_to_float


MAX_SUBTITLE_DURATION_MS = 8000
MAX_SUBTITLE_TOKENS = 30
SENSEVOICE_TAG_RE = re.compile(r"<\|[^|>]+\|>")
MOSS_SEGMENT_MARKER_RE = re.compile(r"\[\d+(?:\.\d+)?\]\[S\d+\]")
MOSS_FINAL_TIMESTAMP_RE = re.compile(r"\[\d+(?:\.\d+)?\]\s*$")


def _is_valid_timestamp(timestamp):
    return (
        isinstance(timestamp, list)
        and len(timestamp) > 0
        and timestamp[0] is not None
        and timestamp[-1] is not None
    )


def _clean_recognition_text(text):
    if text is None:
        return ""
    text = SENSEVOICE_TAG_RE.sub("", str(text))
    text = re.sub(r"\s+", " ", text).strip()
    return text.strip("“”")


def _split_long_sentence(sent):
    timestamp = sent.get("timestamp")
    if not _is_valid_timestamp(timestamp):
        return []

    cleaned_text = _clean_recognition_text(sent.get("text"))
    normalized = dict(sent)
    normalized["text"] = cleaned_text
    normalized["timestamp"] = timestamp

    tokens = str2list(cleaned_text, len(timestamp))
    if len(timestamp) <= 1 or len(tokens) != len(timestamp):
        return [normalized]

    chunks = []
    start = 0
    for idx in range(len(tokens)):
        duration = timestamp[idx][1] - timestamp[start][0]
        token_count = idx - start + 1
        should_split = (
            idx > start
            and (
                duration >= MAX_SUBTITLE_DURATION_MS
                or token_count >= MAX_SUBTITLE_TOKENS
            )
        )
        if should_split:
            chunk = dict(normalized)
            chunk["text"] = tokens[start : idx + 1]
            chunk["timestamp"] = timestamp[start : idx + 1]
            chunks.append(chunk)
            start = idx + 1

    if not chunks:
        return [normalized]

    if start < len(tokens):
        chunk = dict(normalized)
        chunk["text"] = tokens[start:]
        chunk["timestamp"] = timestamp[start:]
        chunks.append(chunk)

    return chunks


def _normalize_recognition_result(result):
    text = _clean_recognition_text(
        result.get("text") or result.get("text_tn") or result.get("raw_text") or ""
    )
    raw_value = result.get("raw_text") or result.get("text_tn") or text
    raw_text = _clean_recognition_text(raw_value)
    if isinstance(raw_value, str) and MOSS_SEGMENT_MARKER_RE.search(raw_value):
        if not MOSS_FINAL_TIMESTAMP_RE.search(raw_value):
            raise RuntimeError(
                "truncated MOSS transcript: increase --moss-max-tokens and retry"
            )
        raw_text = text
    timestamp = result.get("timestamp") or result.get("timestamps") or []
    # Without VAD, Fun-ASR-Nano returns token dictionaries in seconds.
    # Keep the millisecond pairs supplied by FunASR's VAD path as they are.
    if timestamp and isinstance(timestamp[0], dict):
        try:
            timestamp = [
                [round(token["start_time"] * 1000), round(token["end_time"] * 1000)]
                for token in timestamp
            ]
        except (KeyError, TypeError, ValueError, OverflowError):
            # Dropping individual tokens would shift the timing of every later word.
            timestamp = []

    # SenseVoice may return one timestamp per digit in a written number.
    # Use the same word boundaries for text selection and subtitle slicing.
    words = result.get("words")
    original = timestamp
    timestamp = align_digit_timestamps(raw_text, words, original)
    sentence_info = []
    offset = 0
    for sent in result.get("sentence_info") or []:
        times = sent.get("timestamp")
        if _is_valid_timestamp(times):
            end = offset + len(times)
            if timestamp is not original and original[offset:end] == times:
                aligned = align_digit_timestamps(
                    _clean_recognition_text(sent.get("text")), words[offset:end], times
                )
                sent = dict(sent, timestamp=aligned)
            sentence_info.append(dict(sent, text=_clean_recognition_text(sent.get("text"))))
            offset = end

    if not sentence_info and text and _is_valid_timestamp(timestamp):
        sentence_info = [{"text": text, "timestamp": timestamp}]

    return text, raw_text, timestamp, sentence_info


def _selection_ranges(dest_text, dest_spk, state):
    """Return 16 kHz sample ranges, or None and an actionable selection error."""
    if dest_spk and dest_spk.strip():
        labelled = [s for s in state.get("sd_sentences") or [] if s.get("spk") is not None]
        if not labelled:
            return None, ("No speaker labels in this recognition result. Select transcript "
                          "text alone or use recognition with speaker labels.")
        spans, missing = [], []
        for speaker in filter(None, map(str.strip, dest_spk.split("#"))):
            found = proc_spk(speaker, labelled)
            spans.extend(found)
            if not found:
                missing.append(speaker)
        if not spans:
            return None, "No matching speaker. Choose a speaker ID from this recording."
        return spans, f" (not found and left out of the clip: {', '.join(missing)})" if missing else ""

    spans, warnings, missing = [], [], []
    matcher = None
    for index, fragment in enumerate((dest_text or "").split("#"), start=1):
        text, bracket, _ = fragment.partition("[")
        text = text.strip()
        if not any(not c.isspace() and c not in PUNC_LIST for c in text):
            continue
        if matcher is None:
            matcher = TranscriptMatcher(state["recog_res_raw"], state["timestamp"])
        match = re.search(r"\[(\d+),\s*(\d+)\]", fragment) if bracket else None
        begin, end = map(int, match.groups()) if match else (0, 0)
        if bracket and not match:
            warnings.append("(Bracket detected in dest_text but offset time matching failed)")
        found = matcher.find(pre_proc(text))
        spans.extend([a + begin * 16, b + end * 16] for a, b in found)
        if not found:
            missing.append(f"No.{index}")
        if match and len(found) > 1:
            warnings.append(
                f"(offsets detected but No.{index} sub-sentence matched to {len(found)} "
                "periods in audio, offsets are applied to all periods)"
            )
    if matcher is None:
        return None, "No text or speaker selected. Select transcript text or a speaker ID."
    if spans and missing:
        warnings.append(f"(not found and left out of the clip: {', '.join(missing)})")
    return spans, (" " + " ".join(warnings)) if warnings else ""


def _open_video(filename):
    """Open a video in the orientation it is displayed in."""
    video = mpy.VideoFileClip(filename)
    # Phones store portrait video as landscape frames plus a rotation flag.
    # FFmpeg applies the flag, but MoviePy 1.x still scales every frame to the
    # stored landscape size. The PPM header holds the size after rotation.
    try:
        probe = subprocess.run(
            [get_setting("FFMPEG_BINARY"), "-loglevel", "error", "-i", filename,
             "-frames:v", "1", "-f", "image2pipe", "-c:v", "ppm", "-"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        return video  # Still usable; only the correction is unavailable.
    width, height = video.size
    if width != height and probe.stdout[:32].split()[1:3] == [b"%d" % height, b"%d" % width]:
        video.close()
        video = mpy.VideoFileClip(filename, target_resolution=(width, height))
    return video


class VideoClipper():
    def __init__(self, funasr_model):
        logging.warning("Initializing VideoClipper.")
        self.funasr_model = funasr_model
        self.GLOBAL_COUNT = 0

    def recog(self, audio_input, sd_switch='no', state=None, hotwords="", output_dir=None):
        if state is None:
            state = {}
        sr, data = audio_input

        # Convert to float64 consistently (includes data type checking)
        data = convert_pcm_to_float(data)

        # Gradio stereo audio is shaped (samples, channels). Select the
        # supported first channel before resampling so librosa operates on the
        # sample axis rather than the channel axis.
        if len(data.shape) == 2:  # multi-channel wav input
            logging.warning("Input wav shape: {}, only first channel reserved.".format(data.shape))
            data = data[:,0]

        if sr != 16000: # resample with librosa
            data = librosa.resample(data, orig_sr=sr, target_sr=16000)
            sr = 16000
        state['audio_input'] = (sr, data)
        with_speakers = str(sd_switch).lower() == 'yes'
        if with_speakers:
            rec_result = self.funasr_model.generate(data, 
                                                    return_spk_res=True,
                                                    return_raw_text=True, 
                                                    is_final=True,
                                                    output_dir=output_dir, 
                                                    hotword=hotwords, 
                                                    pred_timestamp=self.lang=='en',
                                                    en_post_proc=self.lang=='en',
                                                    cache={})
        else:
            rec_result = self.funasr_model.generate(data, 
                                                    return_spk_res=False, 
                                                    sentence_timestamp=True, 
                                                    return_raw_text=True, 
                                                    is_final=True, 
                                                    hotword=hotwords,
                                                    output_dir=output_dir,
                                                    pred_timestamp=self.lang=='en',
                                                    en_post_proc=self.lang=='en',
                                                    cache={})

        res_text, raw_text, timestamp, sentences = _normalize_recognition_result(rec_result[0])
        # Speaker cuts apply offsets once per utterance. A caption break must
        # never insert another cut or remove a pause inside the utterance.
        if with_speakers:
            state['sd_sentences'] = sentences
        else:
            state.pop('sd_sentences', None)
        sentence_info = [cue for sent in sentences for cue in _split_long_sentence(sent)]
        res_srt = generate_srt(sentence_info)
        state['recog_res_raw'] = raw_text
        state['timestamp'] = timestamp
        state['sentences'] = sentence_info
        return res_text, res_srt, state

    def clip(self, dest_text, start_ost, end_ost, state, dest_spk=None, output_dir=None, timestamp_list=None,
             *, require_match=False):
        # get from state
        audio_input = state['audio_input']
        # Snap cue boundaries to the same 16 kHz grid as the selected audio.
        # Otherwise a word ending just beyond a rounded cut can disappear.
        sentences = [
            dict(sent, timestamp=[[round(t * 16) / 16 for t in pair] for pair in sent['timestamp']])
            if sent.get('timestamp') else sent
            for sent in state['sentences']
        ]
        sr, data = audio_input
        data = data.astype(np.float64)

        log_append = ""
        srt_cues = state.get('srt_cues')
        if srt_cues is not None:
            if any(start * 16 >= len(data) for start, _, _ in srt_cues):
                return None, "A selected SRT cue starts outside the audio.", ""
            all_ts = [(start * 16, end * 16) for start, end, _ in srt_cues]
        elif timestamp_list is None:
            all_ts, log_append = _selection_ranges(dest_text, dest_spk, state)
            if all_ts is None:
                return None, log_append, ""
        else:
            all_ts = timestamp_list
        if srt_cues is None and isinstance(all_ts, (list, tuple)) and len(all_ts) > 1:
            sentences = SubtitleIndex(sentences)
        audio_parts, srt_parts, ranges = [], [], []
        # Count the samples actually appended after clamping, including empty
        # slices, so later subtitle offsets do not drift with float addition.
        acc_samples = 0
        next_cue = 1
        for index, (first, last) in enumerate(all_ts):
            # Fractional millisecond timestamps can fall between two samples.
            start = round(min(max(0, first + start_ost * 16), len(data)))
            end = round(min(max(0, last + end_ost * 16), len(data)))
            part = data[start:end]
            audio_parts.append(part)
            ranges.append("from {} to {}".format(start / 16000, end / 16000))
            if srt_cues is None:
                srt_clip, _, next_cue = generate_srt_clip(
                    sentences, start / 16000, end / 16000,
                    begin_index=next_cue - 1, time_acc_ost=acc_samples / 16000,
                )
            else:
                # Keep the entire caption even when the cut ends at EOF.
                if len(part) < 16:
                    return None, "Less than 1 ms of audio remains for a selected SRT cue.", ""
                srt_clip = "{}\n{} --> {}\n{}\n".format(
                    index + 1, time_convert(acc_samples // 16),
                    time_convert((acc_samples + len(part)) // 16), srt_cues[index][2])
            srt_parts.append(srt_clip)
            acc_samples += len(part)

        if audio_parts:
            res_audio = audio_parts[0] if len(audio_parts) == 1 else np.concatenate(audio_parts, axis=-1)
            message = "{} periods found in the speech: ".format(len(ranges)) + ", ".join(ranges) + log_append
        else:
            message = "No period found in the speech, return raw speech. You may check the recognition result and try other destination text." + log_append
            res_audio = data
        if require_match and (not audio_parts or not res_audio.size):
            return None, "No audio selected. Check the transcript and start/end offsets." + log_append, ""
        return (sr, res_audio), message, "\n".join(filter(None, srt_parts))

    def video_recog(self, video_filename, sd_switch='no', hotwords="", output_dir=None):
        base_name = os.path.splitext(video_filename)[0]
        if output_dir is not None:
            os.makedirs(output_dir, exist_ok=True)
            base_name = os.path.basename(base_name)

        with ExitStack() as cleanup:
            video = _open_video(video_filename)
            cleanup.callback(video.close)
            if video.audio is None:
                # The web page also runs this. SystemExit would stop its server.
                raise NoAudioTrackError(
                    "This video has no audio track, so there is no speech to recognize.")

            with tempfile.TemporaryDirectory(prefix="funclip-audio-") as tmp:
                audio_file = os.path.join(tmp, "audio.wav")
                video.audio.write_audiofile(audio_file)
                wav = librosa.load(audio_file, sr=16000)[0]
            state = {
                'video_filename': video_filename,
                'clip_video_file': base_name + '_clip.mp4',
                'video': video,
            }
            result = self.recog((16000, wav), sd_switch, state, hotwords, output_dir)
            cleanup.pop_all()  # The returned state keeps the reader for video_clip.
            return result

    def video_clip(self, 
                   dest_text, 
                   start_ost, 
                   end_ost, 
                   state, 
                   font_size=32, 
                   font_color='white', 
                   add_sub=False, 
                   dest_spk=None, 
                   output_dir=None,
                   timestamp_list=None):
        # get from state
        sentences = state['sentences']
        video = state['video']
        clip_video_file = state['clip_video_file']
        video_filename = state['video_filename']
        
        log_append = ""
        srt_cues = state.get('srt_cues')
        if srt_cues is not None:
            if any(start >= video.duration * 1000 for start, _, _ in srt_cues):
                return None, "A selected SRT cue starts outside the video.", ""
            all_ts = [(start * 16, end * 16) for start, end, _ in srt_cues]
        elif timestamp_list is None:
            all_ts, log_append = _selection_ranges(dest_text, dest_spk, state)
            if all_ts is None:
                return None, log_append, ""
        else:  # AI clip pass timestamp as input directly
            all_ts = [[i[0]*16.0, i[1]*16.0] for i in timestamp_list]
        
        parts, srt_parts, ranges = [], [], []
        elapsed_ms = 0
        duration_ms = video.duration * 1000
        if self.lang == 'en' and isinstance(sentences, str):
            sentences = sentences.split()
        if srt_cues is None and len(all_ts) > 1:
            sentences = SubtitleIndex(sentences)
        for index, (first, last) in enumerate(all_ts):
            match_start, match_end = first / 16, last / 16
            start = max(0, match_start + start_ost)
            end = min(duration_ms, match_end + end_ost)
            if end <= start:
                continue
            part = video.subclip(start / 1000, end / 1000)
            if srt_cues is None:
                _, selected, _ = generate_srt_clip(sentences, match_start / 1000, match_end / 1000)
            else:
                # SRT times apply to whole captions. Keep punctuation and line breaks.
                selected = [((0, (match_end - match_start) / 1000), srt_cues[index][2])]
            local_subs = []
            for (a, b), text in selected:
                # Map the selected caption to the retained source interval first.
                a = max(0, round(a * 1000) + match_start - start)
                b = min(end - start, round(b * 1000) + match_start - start)
                if b <= a:
                    continue
                local_subs.append(((a / 1000, b / 1000), text))
                srt_parts.append("{}\n{} --> {}\n{}\n".format(
                    len(srt_parts) + 1, time_convert(elapsed_ms + a),
                    time_convert(elapsed_ms + b), text))
            if add_sub and local_subs:
                # Subtitles wider than the frame would be cut off on both sides.
                generator = lambda txt: make_text_clip(
                    txt, font_size=font_size, color=font_color, max_width=int(video.w * 0.9))
                subtitles = SubtitlesClip(local_subs, generator)
                part = CompositeVideoClip([part, subtitles.set_pos(('center', 'bottom'))])
            parts.append(part)
            ranges.append("from {} to {}".format(start / 1000, end / 1000))
            elapsed_ms += end - start
        if parts:
            message = "{} periods found in the audio: ".format(len(parts)) + ", ".join(ranges) + log_append
            logging.warning("Concating...")
            video_clip = concatenate_videoclips(parts) if len(parts) > 1 else parts[0]
            clip_base = clip_video_file[:-4]
            if output_dir is not None:
                os.makedirs(output_dir, exist_ok=True)
                clip_base = os.path.join(output_dir, os.path.basename(clip_base))
            # The count restarts with the page. Keep clips saved by an earlier run.
            while os.path.exists("{}_no{}.mp4".format(clip_base, self.GLOBAL_COUNT)):
                self.GLOBAL_COUNT += 1
            clip_video_file = "{}_no{}.mp4".format(clip_base, self.GLOBAL_COUNT)
            temp_audio_file = "{}_tempaudio_no{}.mp4".format(clip_base, self.GLOBAL_COUNT)
            video_clip.write_videofile(clip_video_file, audio_codec="aac", temp_audiofile=temp_audio_file)
            self.GLOBAL_COUNT += 1
        else:
            clip_video_file = None
            message = "No period found in the video; no output was generated. You may check the recognition result and try other destination text." + log_append
            logging.warning(message)
            srt_clip = ''
        return clip_video_file, message, "\n".join(filter(None, srt_parts))


def get_parser():
    parser = ArgumentParser(
        description="ClipVideo Argument",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--stage",
        type=int,
        choices=(1, 2),
        help="Stage, 1 for recognizing and 2 for clipping",
        required=True
    )
    parser.add_argument(
        "--file",
        type=str,
        default=None,
        help="Input file path",
        required=True
    )
    parser.add_argument(
        "--sd_switch",
        type=str,
        choices=("no", "yes"),
        default="no",
        help="Use yes in stage 1 to request speaker labels for --dest_spk",
    )
    parser.add_argument(
        "--preset_spk_num",
        type=int,
        help="Known speaker count for stage 1 with --sd_switch yes. Omit to estimate automatically.",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default='./output',
        help="Recognition directory created in stage 1 and read in stage 2",
    )
    parser.add_argument(
        "--srt_file", help="UTF-8 SRT for stage 2 audio or video clipping without stage 1")
    parser.add_argument(
        "--keep_cues", help="SRT cue numbers to keep in order, e.g. 1,3")
    parser.add_argument(
        "--dest_text",
        type=str,
        default=None,
        help="Destination text string for clipping",
    )
    parser.add_argument(
        "--dest_spk",
        type=str,
        default=None,
        help="Destination spk id for clipping",
    )
    parser.add_argument(
        "--start_ost",
        type=int,
        default=0,
        help="Offset time in ms at beginning for clipping"
    )
    parser.add_argument(
        "--end_ost",
        type=int,
        default=0,
        help="Offset time in ms at ending for clipping"
    )
    parser.add_argument(
        "--output_file",
        type=str,
        default=None,
        help="Output file path"
    )
    parser.add_argument(
        "--lang",
        type=str,
        default='zh',
        help="Language code (stage 1 recognition: zh or en; default: zh)"
    )
    return parser


def _publish_clip_pair(media, subtitle, staged_media, staged_subtitle, *, exclusive):
    with ExitStack() as rollback:
        if exclusive:
            for path in (media, subtitle):
                try:
                    path.touch(exist_ok=False)
                except FileExistsError:
                    raise SystemExit(f"Output already exists: {path}") from None
                rollback.callback(path.unlink)
        os.replace(staged_media, media)
        os.replace(staged_subtitle, subtitle)
        rollback.pop_all()


def _export_cli_audio(clipper, state, output, dest_text, dest_spk, start_ost, end_ost):
    if output.suffix.lower() != ".wav":
        raise SystemExit("Audio --output_file must end with .wav")
    subtitle = output.with_suffix(".srt")
    selected, message, srt = clipper.clip(
        dest_text, start_ost, end_ost, state, dest_spk=dest_spk, require_match=True)
    if selected is None:
        raise SystemExit(message)
    rate, samples = selected
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "clip.wav"
        sf.write(staged, samples, rate)
        staged_srt = staged.with_suffix(".srt")
        staged_srt.write_text(srt, encoding="utf-8")
        _publish_clip_pair(output, subtitle, staged, staged_srt, exclusive=True)
    logging.warning("Clipping Log: %s", message)
    logging.warning("Saved clipped audio to %s and subtitles to %s", output, subtitle)


def _export_cli_video(clipper, file, state, output_file, dest_text, dest_spk, start_ost, end_ost):
    source = Path(file)
    if output_file is None:
        video = source.with_name(source.stem + "_clip_no0.mp4")
        subtitle = source.with_name(source.stem + "_clip.srt")
    else:
        video = Path(output_file)
        if video.suffix.lower() != ".mp4":
            raise SystemExit("Video --output_file must end with .mp4")
        subtitle = video.with_suffix(".srt")
        for path in (video, subtitle):
            if os.path.lexists(path):
                raise SystemExit(f"Output already exists: {path}")

    # The shared UI clipper numbers each render. Keep those names private to
    # the CLI call and publish only the selected video and its subtitle.
    with tempfile.TemporaryDirectory(dir=video.parent) as tmp:
        with _open_video(file) as media:
            state.update(video=media, video_filename=file, clip_video_file=os.path.join(tmp, "clip.mp4"))
            rendered, message, srt = clipper.video_clip(dest_text, start_ost, end_ost, state, dest_spk=dest_spk)
        if rendered is None:
            raise SystemExit(message)
        logging.warning("Clipping Log: %s", message)
        staged_srt = Path(tmp) / "clip.srt"
        staged_srt.write_text(srt, encoding="utf-8")
        _publish_clip_pair(video, subtitle, rendered, staged_srt, exclusive=output_file is not None)
    logging.warning("Saved clipped video to %s and subtitles to %s", video, subtitle)


def runner(stage, file, sd_switch, output_dir, dest_text, dest_spk, start_ost, end_ost, output_file, config=None, lang='zh',
           preset_spk_num=None, srt_file=None, keep_cues=None):
    audio_suffixs = ['.wav','.mp3','.aac','.m4a','.flac']
    video_suffixs = ['.mp4','.avi','.mkv','.flv','.mov','.webm','.ts','.mpeg']
    _,ext = os.path.splitext(file)
    if ext.lower() in audio_suffixs:
        mode = 'audio'
    elif ext.lower() in video_suffixs:
        mode = 'video'
    else:
        logging.error(
            "Unsupported file format: %s\n\nplease choose one of the following: %s",
            file,
            ", ".join(audio_suffixs + video_suffixs),
        )
        sys.exit(1) # exit if the file is not supported
    cues = None
    if srt_file is not None or keep_cues is not None:
        if stage != 2 or not srt_file or not keep_cues or not output_file:
            raise SystemExit("Use --stage 2 with --srt_file, --keep_cues and --output_file")
        if dest_text is not None or dest_spk is not None or start_ost or end_ost:
            raise SystemExit("--keep_cues selects whole captions. Omit text, speaker and offset options.")
        try:
            data = Path(srt_file).read_text(encoding="utf-8-sig")
            cues = select_srt_cues(data, str(keep_cues))
        except (OSError, ValueError) as error:
            raise SystemExit(f"Cannot read SRT: {error}") from error

    if stage == 1:
        os.makedirs(output_dir, exist_ok=True)
        from funasr import AutoModel
        # Loading cached models should not depend on a PyPI version lookup.
        model_options = {"disable_update": True}
        if preset_spk_num is not None:
            model_options["preset_spk_num"] = preset_spk_num
        logging.warning("Initializing modelscope asr pipeline.")
        if lang == 'zh':
            funasr_model = AutoModel(model="iic/speech_seaco_paraformer_large_asr_nat-zh-cn-16k-common-vocab8404-pytorch",
                    vad_model="damo/speech_fsmn_vad_zh-cn-16k-common-pytorch",
                    punc_model="damo/punc_ct-transformer_zh-cn-common-vocab272727-pytorch",
                    spk_model="damo/speech_campplus_sv_zh-cn_16k-common",
                    **model_options,
                    )
            audio_clipper = VideoClipper(funasr_model)
            audio_clipper.lang = 'zh'
        elif lang == 'en':
            funasr_model = AutoModel(model="iic/speech_paraformer_asr-en-16k-vocab4199-pytorch",
                                vad_model="damo/speech_fsmn_vad_zh-cn-16k-common-pytorch",
                                punc_model="damo/punc_ct-transformer_zh-cn-common-vocab272727-pytorch",
                                spk_model="damo/speech_campplus_sv_zh-cn_16k-common",
                                **model_options,
                                )
            audio_clipper = VideoClipper(funasr_model)
            audio_clipper.lang = 'en'
        if mode == 'audio':
            logging.warning("Recognizing audio file: {}".format(file))
            wav, sr = librosa.load(file, sr=16000)
            res_text, res_srt, state = audio_clipper.recog((sr, wav), sd_switch)
        if mode == 'video':
            logging.warning("Recognizing video file: {}".format(file))
            try:
                res_text, res_srt, state = audio_clipper.video_recog(file, sd_switch)
            except NoAudioTrackError as error:
                raise SystemExit(str(error)) from error
        total_srt_file = output_dir + '/total.srt'
        with open(total_srt_file, 'w', encoding='utf-8') as fout:
            fout.write(res_srt)
            logging.warning("Write total subtitle to {}".format(total_srt_file))
        write_state(output_dir, state)
        logging.warning("Recognition successed. You can copy the text segment from below and use stage 2.")
        print(res_text)
    if stage == 2:
        audio_clipper = VideoClipper(None)
        audio_clipper.lang = lang
        try:
            state = load_state(output_dir) if cues is None else {'sentences': [], 'srt_cues': cues}
        except (OSError, ValueError, SyntaxError) as error:
            raise SystemExit(
                f"Cannot read recognition state in {output_dir}: {error}. "
                "Run --stage 1 first or point --output_dir to its results."
            ) from error
        if mode == 'audio':
            wav, sr = librosa.load(file, sr=16000)
            state['audio_input'] = (sr, wav)
            output = Path(output_file) if output_file is not None else Path(output_dir) / "result.wav"
            _export_cli_audio(audio_clipper, state, output, dest_text, dest_spk, start_ost, end_ost)
        if mode == 'video':
            _export_cli_video(audio_clipper, file, state, output_file, dest_text, dest_spk, start_ost, end_ost)


def main(cmd=None):
    print(get_commandline_args(), file=sys.stderr)
    parser = get_parser()
    args = parser.parse_args(cmd)
    # YAML defaults can bypass argparse's integer conversion.
    for name in ("start_ost", "end_ost"):
        if type(getattr(args, name)) is not int:
            parser.error(f"--{name} requires an integer offset in milliseconds")
    if args.stage == 1 and args.lang not in ("zh", "en"):
        parser.error(f"--lang {args.lang!r} is not supported for stage 1; choose zh or en")
    # argparse does not check choices for defaults loaded from YAML.
    if args.stage == 1:
        args.sd_switch = str(args.sd_switch).lower()
        if args.sd_switch not in ("yes", "no"):
            parser.error("--sd_switch in --config must be yes or no")
    if args.preset_spk_num is not None:
        if type(args.preset_spk_num) is not int or args.preset_spk_num < 1:
            parser.error("--preset_spk_num requires a positive integer")
        if args.stage != 1 or args.sd_switch != "yes":
            parser.error("--preset_spk_num requires --stage 1 --sd_switch yes")
    kwargs = vars(args)
    runner(**kwargs)


if __name__ == '__main__':
    main()
