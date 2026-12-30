#!/usr/bin/env python3
# -*- encoding: utf-8 -*-
# Copyright FunASR (https://github.com/alibaba-damo-academy/FunClip). All Rights Reserved.
#  MIT License  (https://opensource.org/licenses/MIT)
import re
from bisect import bisect_left, bisect_right
from decimal import Decimal
from itertools import accumulate

from .trans_utils import PUNC_LIST, timestamp_fields


def select_srt_cues(data, selection):
    """Return whole (start_ms, end_ms, text) cues in the requested ID order."""
    def timestamp(value):
        h, m, s, ms = map(int, re.split("[:,]", value))
        return ((h * 60 + m) * 60 + s) * 1000 + ms

    if not re.fullmatch(r"[0-9]+(?:[ \t]*,[ \t]*[0-9]+)*", selection.strip()):
        raise ValueError("--keep_cues expects comma-separated SRT numbers such as 1,3")
    stamp = r"([0-9]{2,6}:[0-5][0-9]:[0-5][0-9],[0-9]{3})"
    timing = re.compile(stamp + r"[ \t]+-->[ \t]+" + stamp)
    cues = {}
    normalized = data.replace("\r\n", "\n").replace("\r", "\n").strip()
    for block in re.split(r"\n(?:[ \t]*\n)+", normalized):
        lines = block.strip().split("\n")
        if len(lines) < 3 or not re.fullmatch(r"[0-9]+", lines[0].strip()):
            raise ValueError("Expected numbered SRT cues separated by blank lines")
        number = int(lines[0])
        if number < 1 or number in cues:
            raise ValueError(f"Invalid or duplicate SRT cue number {number}")
        match = timing.fullmatch(lines[1].strip())
        if not match or any(timing.fullmatch(line.strip()) for line in lines[2:]):
            raise ValueError(f"Invalid SRT timing or missing blank line at cue {number}")
        start, end = map(timestamp, match.groups())
        if end <= start:
            raise ValueError(f"SRT cue {number} must end after it starts")
        cues[number] = (start, end, "\n".join(lines[2:]))
    result = []
    for number in map(int, selection.split(",")):
        if number not in cues:
            raise ValueError(f"SRT cue {number} was not found")
        result.append(cues[number])
    return result


def _milliseconds(seconds):
    # Multiplying a float first can turn 1.001 s into 1000.9999999999999 ms.
    return Decimal(str(seconds)) * 1000

def time_convert(ms):
    ms = int(ms)
    tail = ms % 1000
    s = ms // 1000
    mi = s // 60
    s = s % 60
    h = mi // 60
    mi = mi % 60
    h = "00" if h == 0 else str(h)
    mi = "00" if mi == 0 else str(mi)
    s = "00" if s == 0 else str(s)
    tail = str(tail).zfill(3)
    if len(h) == 1: h = '0' + h
    if len(mi) == 1: mi = '0' + mi
    if len(s) == 1: s = '0' + s
    return "{}:{}:{},{}".format(h, mi, s, tail)

def str2list(text, timestamp_count=None):
    # Unicode \w also matches Han characters. Keep each one aligned with
    # its own timestamp even when it directly follows a word or a number.
    spaced = re.sub(r'([\u4e00-\u9fff])', r' \1 ', text)
    tokens = re.findall(r'[\w-]+', spaced)
    if timestamp_count is not None:
        # Preserve timed words like "don't", "50%" and "$12" when the
        # tokenizer changes their content. Keep ordinary punctuation handling.
        fields = text.split()
        punctuation = "".join(PUNC_LIST)
        if len(fields) == timestamp_count:
            if [word.strip(punctuation) for word in fields] != tokens:
                return fields
        else:
            # Han characters are timed one by one without spaces: 我觉得 i'm 很好。
            words = [word.strip(punctuation) for word in spaced.split()]
            words = [word for word in words if word]
            if len(words) == timestamp_count:
                if len(tokens) != timestamp_count:
                    return words
                # The token count can still match when 50% becomes 50.
                # Restore only symbols attached to the same timed number.
                for i, (word, token) in enumerate(zip(words, tokens)):
                    if not token.isdecimal():
                        continue
                    if word in (token + "%", token + "％") or (
                        word[0] in "$¥￥€£" and word[1:] == token
                    ):
                        tokens[i] = word
    return tokens

class Text2SRT():
    def __init__(self, text, timestamp, offset=0):
        self.token_list = text
        self.timestamp = timestamp
        # A cut can start inside the first retained word. Clamp before adding
        # the output offset so this cue cannot reach into the previous clip.
        start = max(0, timestamp[0][0] - offset)
        end = timestamp[-1][1] - offset
        self.start_sec, self.end_sec = start, end
        self.start_time = time_convert(start)
        self.end_time = time_convert(end)
    def text(self):
        if isinstance(self.token_list, str):
            return self.token_list.rstrip("、。，")
        else:
            res = ""
            for word in self.token_list:
                if '\u4e00' <= word <= '\u9fff':
                    res += word
                else:
                    res += " " + word
            return res.lstrip().rstrip("、。，")
    def srt(self, acc_ost=0.0, *, prefix=''):
        # A timed segment can contain only punctuation, even with a speaker.
        text = self.text()
        if not any(not char.isspace() and char not in PUNC_LIST for char in text):
            return ""
        offset_ms = _milliseconds(acc_ost)
        start_ms = int(Decimal(str(self.start_sec)) + offset_ms)
        end_ms = int(Decimal(str(self.end_sec)) + offset_ms)
        if end_ms <= start_ms:
            return ""
        return "{} --> {}\n{}\n".format(
            time_convert(start_ms), time_convert(end_ms), prefix + text)
    def time(self, acc_ost=0.0):
        return (self.start_sec/1000+acc_ost, self.end_sec/1000+acc_ost)


def generate_srt(sentence_list):
    cues = []
    for sent in sentence_list:
        if not sent.get('timestamp'):
            continue
        # Players expect a numeric index and may discard labels on that line.
        speaker = sent.get('spk')
        prefix = "spk{}: ".format(speaker) if speaker is not None else ""
        t2s = Text2SRT(sent['text'], sent['timestamp'])
        cue = t2s.srt(prefix=prefix)
        if cue:
            cues.append("{}\n{}\n".format(len(cues) + 1, cue))
    return "".join(cues)


class SubtitleIndex:
    """Bound the sentence scan for each cut without reordering speaker turns."""

    def __init__(self, sentences):
        self.sentences = [s for s in sentences if s.get("timestamp")]
        # A long turn can overlap shorter ones, and saved turns may arrive
        # out of order. Only skip a prefix if every sentence in it has ended,
        # or a suffix if every sentence in it starts after the cut.
        ends = (s["timestamp"][-1][1] for s in self.sentences)
        starts = (s["timestamp"][0][0] for s in reversed(self.sentences))
        self.latest_end = list(accumulate(ends, max))
        self.earliest_start = list(accumulate(starts, min))
        self.earliest_start.reverse()

    def candidates(self, start, end):
        first = bisect_right(self.latest_end, start)
        stop = bisect_left(self.earliest_start, end)
        return self.sentences[first:stop]


def generate_srt_clip(sentence_list, start, end, begin_index=0, time_acc_ost=0.0):
    # Keep sub-millisecond cuts for token selection. SRT formatting truncates later.
    start, end = float(_milliseconds(start)), float(_milliseconds(end))
    cues = []
    subs = []

    def add_cue(tokens, times):
        if not times:
            return
        t2s = Text2SRT(tokens, times, offset=start)
        cue = t2s.srt(time_acc_ost)
        if cue:
            cues.append("{}\n{}".format(begin_index + len(cues) + 1, cue))
            subs.append((t2s.time(time_acc_ost), t2s.text()))

    if isinstance(sentence_list, SubtitleIndex):
        sentence_list = sentence_list.candidates(start, end)
    for sent in sentence_list:
        times = sent.get('timestamp')
        if not times or times[-1][1] <= start or times[0][0] >= end:
            continue
        if isinstance(sent['text'], str):
            count = len(sent['timestamp'])
            tokens = str2list(sent['text'], count)
            if len(tokens) != count:
                # Keep the same timestamp slots as the audio selection.
                tokens = timestamp_fields(sent['text'], count) or tokens
            sent = dict(sent, text=tokens)
        # parts in between
        if (sent['timestamp'][-1][1] <= end and sent['timestamp'][0][0] > start) or (sent['timestamp'][-1][1] == end and sent['timestamp'][0][0] == start):
            # print("CASE1"); import pdb; pdb.set_trace()
            add_cue(sent['text'], sent['timestamp'])
            continue
        if sent['timestamp'][0][0] <= start:
            # print("CASE2"); import pdb; pdb.set_trace()
            if not sent['timestamp'][-1][1] > end:
                for j, ts in enumerate(sent['timestamp']):
                    if ts[1] > start:
                        break
                _text = sent['text'][j:]
                _ts = sent['timestamp'][j:]
            else:
                for j, ts in enumerate(sent['timestamp']):
                    if ts[1] > start:
                        _start = j
                        break
                for j, ts in enumerate(sent['timestamp']):
                    if ts[1] > end:
                        _end = j
                        break
                # _text = " ".join(sent['text'][_start:_end])
                _text = sent['text'][_start:_end]
                _ts = sent['timestamp'][_start:_end]
            add_cue(_text, _ts)
            continue
        if sent['timestamp'][-1][1] > end:
            # print("CASE3"); import pdb; pdb.set_trace()
            for j, ts in enumerate(sent['timestamp']):
                if ts[1] > end:
                    break
            _text = sent['text'][:j]
            _ts = sent['timestamp'][:j]
            add_cue(_text, _ts)
            continue
    return "\n".join(cues), subs, begin_index + len(cues) + 1
