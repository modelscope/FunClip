#!/usr/bin/env python3
# -*- encoding: utf-8 -*-
# Copyright FunASR (https://github.com/alibaba-damo-academy/FunClip). All Rights Reserved.
#  MIT License  (https://opensource.org/licenses/MIT)


class NoAudioTrackError(ValueError):
    """The selected video has no audio track, so there is nothing to recognize."""
