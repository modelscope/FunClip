#!/usr/bin/env python3
# -*- encoding: utf-8 -*-
# Copyright FunASR (https://github.com/alibaba-damo-academy/FunClip). All Rights Reserved.
#  MIT License  (https://opensource.org/licenses/MIT)

import ast
import locale
import os
import re
from pathlib import Path
import numpy as np  

PUNC_LIST = ['，', '。', '！', '？', '、', ',', '.', '?', '!']
ASCII_LOWER_TABLE = str.maketrans(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"
)

def pre_proc(text):
    res = ''
    for i in range(len(text)):
        if text[i] in PUNC_LIST:
            # Keep decimal points so selecting 1.25 does not also clip 125.
            if text[i] == "." and 0 < i < len(text) - 1 and text[i - 1].isdecimal() and text[i + 1].isdecimal():
                res += text[i]
            continue
        if '\u4e00' <= text[i] <= '\u9fff':
            if len(res) and res[-1] != " ":
                res += ' ' + text[i]+' '
            else:
                res += text[i]+' '
        else:
            res += text[i]
    if res.endswith(' '):
        res = res[:-1]
    return res


def _timed_fields(text):
    # Some character-level transcripts time punctuation without adding spaces.
    punct = re.escape("".join(PUNC_LIST))
    return re.findall(rf"[\u4e00-\u9fff{punct}]|[^\s\u4e00-\u9fff{punct}]+", text)


def align_digit_timestamps(text, words, timestamps):
    """Match written numbers to separately timed digits without guessing boundaries."""
    if (not isinstance(words, list) or not isinstance(timestamps, list)
            or len(words) != len(timestamps) or not re.search(r"[0-9]{2}", text)):
        return timestamps

    fields = _timed_fields(text)
    if len(fields) >= len(words):
        return timestamps
    # Punctuation inside a number (1.25) has no independent search boundary.
    if [t for f in fields for t in _matching_tokens(f)] != _matching_tokens(text):
        return timestamps
    previous = 0
    for pair in timestamps:
        if (not isinstance(pair, (list, tuple)) or len(pair) != 2
                or any(type(t) is not int for t in pair)
                or not previous <= pair[0] < pair[1]):
            return timestamps
        previous = pair[1]

    merged = []
    index = 0
    for field in fields:
        if index >= len(words) or not isinstance(words[index], str):
            return timestamps
        if words[index] == field:
            merged.append(timestamps[index])
            index += 1
            continue
        # Only collapse a complete run, e.g. ["5", "0"] for "50".
        end = index + len(field)
        if not re.fullmatch(r"[0-9]+", field) or words[index:end] != list(field):
            return timestamps
        merged.append([timestamps[index][0], timestamps[end - 1][1]])
        index = end
    return merged if index == len(words) else timestamps


def timestamp_fields(text, count):
    """Recover original timed fields, including any punctuation slots."""
    fields = text.split()
    if len(fields) == count:
        return fields
    parts = _timed_fields(text)
    if len(parts) == count:
        return parts
    return []


def _matching_tokens(text):
    return pre_proc(text).translate(ASCII_LOWER_TABLE).split()


def _timestamp_layouts(raw_text, tokens, count):
    """Map each searchable token back to its original timestamp index."""
    if len(tokens) == count:
        yield range(count)

    # A whole word (北京) may have one timestamp, and a comma may have
    # its own timestamp even though it contributes no searchable tokens.
    fields = timestamp_fields(raw_text, count)
    indexed = [(token, i) for i, field in enumerate(fields) for token in _matching_tokens(field)]
    if [token for token, _ in indexed] == tokens:
        yield [i for _, i in indexed]


def _whole_span(layout, start, end):
    first, last = layout[start], layout[end - 1]
    if start and layout[start - 1] == first:
        return None
    if end < len(layout) and layout[end] == last:
        return None
    return first, last


class TranscriptMatcher:
    """Share normalized tokens and timestamp layouts across one clip selection."""

    def __init__(self, raw_text, timestamp):
        self.timestamp = timestamp
        self.tokens = _matching_tokens(raw_text) if timestamp else []
        self.layouts = list(_timestamp_layouts(raw_text, self.tokens, len(timestamp))) if timestamp else []

    def find(self, dest_text):
        query = _matching_tokens(dest_text)
        if not query or not self.layouts:
            return []

        matches = []
        start = 0
        limit = len(self.tokens) - len(query) + 1
        while start < limit:
            try:
                start = self.tokens.index(query[0], start, limit)
            except ValueError:
                break
            end = start + len(query)
            if self.tokens[start:end] == query:
                # If more than one layout fits, both boundaries must agree.
                spans = {_whole_span(layout, start, end) for layout in self.layouts}
                if len(spans) == 1 and None not in spans:
                    first, last = spans.pop()
                    matches.append([self.timestamp[first][0] * 16, self.timestamp[last][1] * 16])
                    start = end  # Never append overlapping source audio twice.
                    continue
            start += 1
        return matches


def proc(raw_text, timestamp, dest_text, lang='zh'):
    return TranscriptMatcher(raw_text, timestamp).find(dest_text)


def proc_spk(dest_spk, sd_sentences):
    if dest_spk[:3].lower() != "spk":
        return []
    spkid = dest_spk[3:]
    ts = []
    for d in sd_sentences:
        if str(d['spk']) != spkid or not d.get('timestamp'):
            continue
        d_start = d['timestamp'][0][0]
        d_end = d['timestamp'][-1][1]
        if d_end > d_start:
            ts.append([d_start*16, d_end*16])
    return ts

def generate_vad_data(data, sd_sentences, sr=16000):
    assert len(data.shape) == 1
    vad_data = []
    for d in sd_sentences:
        d_start = round(d['ts_list'][0][0]/1000, 2)
        d_end = round(d['ts_list'][-1][1]/1000, 2)
        vad_data.append([d_start, d_end, data[int(d_start * sr):int(d_end * sr)]])
    return vad_data

def write_state(output_dir, state):
    for key in ['/recog_res_raw', '/timestamp', '/sentences']:
        with open(output_dir+key, 'w', encoding='utf-8') as fout:
            fout.write(str(state[key[1:]]))
    if 'sd_sentences' in state:
        with open(output_dir+'/sd_sentences', 'w', encoding='utf-8') as fout:
            fout.write(str(state['sd_sentences']))
    else:
        # Stage 2 must never select spans left by a previous recognition run.
        (Path(output_dir) / 'sd_sentences').unlink(missing_ok=True)

def _read_state_file(path):
    # 旧版本在 Windows 上用系统代码页写状态文件（中文系统是 GBK），新版本写 UTF-8；
    # 先按 UTF-8 解码，失败再按系统代码页读，旧输出目录才不会读不出来
    with open(path, 'rb') as fin:
        raw = fin.read()
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        return raw.decode(locale.getpreferredencoding(False))

def load_state(output_dir):
    state = {}
    state['recog_res_raw'] = _read_state_file(output_dir+'/recog_res_raw')
    state['timestamp'] = ast.literal_eval(_read_state_file(output_dir+'/timestamp'))
    state['sentences'] = ast.literal_eval(_read_state_file(output_dir+'/sentences'))
    if os.path.exists(output_dir+'/sd_sentences'):
        state['sd_sentences'] = ast.literal_eval(_read_state_file(output_dir+'/sd_sentences'))
    return state

def convert_pcm_to_float(data):
    if data.dtype == np.float64:
        return data
    elif data.dtype == np.float32:
        return data.astype(np.float64)
    elif data.dtype == np.int16:
        bit_depth = 16
    elif data.dtype == np.int32:
        bit_depth = 32
    elif data.dtype == np.int8:
        bit_depth = 8
    elif data.dtype == np.uint8:
        # 8-bit WAV PCM is unsigned with a 128 midpoint
        return (data.astype(np.float64) - 128.0) / 128.0
    else:
        raise ValueError("Unsupported audio data type")

    # Signed integer PCM is centered on zero
    max_int_value = float(2 ** (bit_depth - 1))
    return (data.astype(np.float64) / max_int_value)

def convert_time_to_millis(time_str):
    clock, _, millis = time_str.partition(",")
    hours, minutes, seconds = map(int, clock.split(":"))
    # A two-digit fraction is in hundredths: ,25 and ,250 are the same instant.
    return (hours * 3600 + minutes * 60 + seconds) * 1000 + int(millis.ljust(3, "0"))


# Some clip plans omit the comma and milliseconds at whole-second boundaries.
_CLIP_TIME = r"[0-9]{2}:[0-5][0-9]:[0-5][0-9](?:,[0-9]{2,3})?"
_CLIP_RANGE = re.compile(rf"\[({_CLIP_TIME})\s*-\s*({_CLIP_TIME})\]")


def extract_timestamps(input_text):
    """Read bracketed, positive-duration clip ranges in the requested order."""
    ranges = []
    for start, end in _CLIP_RANGE.findall(input_text):
        first, last = convert_time_to_millis(start), convert_time_to_millis(end)
        if last > first:
            ranges.append([first, last])
    return ranges


if __name__ == '__main__':
    text = ("1. [00:00:00,500-00:00:05,850] 在我们的设计普惠当中，有一个我经常津津乐道的项目叫寻找远方的美好。"
    "2. [00:00:07,120-00:00:12,940] 啊，在这样一个我们叫寻美在这样的一个项目当中，我们把它跟乡村振兴去结合起来，利用我们的设计的能力。"
    "3. [00:00:13,240-00:00:25,620] 问我们自身员工的设设计能力，我们设计生态伙伴的能力，帮助乡村振兴当中，要希望把他的产品推向市场，把他的农产品把他加工产品推向市场的这样的伙伴做一件事情，")

    print(extract_timestamps(text))
