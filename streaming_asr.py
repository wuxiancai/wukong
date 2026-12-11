"""可替换流式 ASR 接口和开发期 Whisper 分块后端。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Protocol

import numpy as np


@dataclass(frozen=True)
class StreamingTranscript:
    text: str
    final: bool = False


class StreamingASRBackend(Protocol):
    def start(self) -> None: ...

    def feed(self, samples: np.ndarray) -> StreamingTranscript | None: ...

    def finish(self) -> StreamingTranscript: ...


WhisperSampleTranscriber = Callable[[np.ndarray], str]


class WhisperChunkedBackend:
    """开发期后端：滑动音频窗口重复调用现有 Whisper。"""

    def __init__(
        self,
        transcribe_samples: WhisperSampleTranscriber,
        *,
        sample_rate: int = 16_000,
        chunk_seconds: float = 2.0,
        overlap_seconds: float = 0.4,
    ) -> None:
        if chunk_seconds <= 0 or overlap_seconds < 0:
            raise ValueError("流式窗口参数无效")
        if overlap_seconds >= chunk_seconds:
            raise ValueError("重叠窗口必须短于分块窗口")
        self._transcribe_samples = transcribe_samples
        self._sample_rate = sample_rate
        self._chunk_samples = int(sample_rate * chunk_seconds)
        self._overlap_samples = int(sample_rate * overlap_seconds)
        self._buffer = np.empty(0, dtype=np.float32)
        self._last_text = ""
        self._started = False

    def start(self) -> None:
        self._buffer = np.empty(0, dtype=np.float32)
        self._last_text = ""
        self._started = True

    def _window(self) -> np.ndarray:
        return self._buffer[-self._chunk_samples :]

    def _update_text(self, text: str) -> StreamingTranscript:
        normalized = text.strip()
        if normalized:
            self._last_text = normalized
        return StreamingTranscript(self._last_text)

    def feed(self, samples: np.ndarray) -> StreamingTranscript | None:
        if not self._started:
            raise RuntimeError("流式 ASR 尚未启动")
        incoming = np.asarray(samples, dtype=np.float32).reshape(-1)
        if not incoming.size:
            return None
        self._buffer = np.concatenate((self._buffer, incoming))
        if self._buffer.size < self._chunk_samples:
            return None
        transcript = self._transcribe_samples(self._window().copy())
        keep = max(self._overlap_samples, 0)
        self._buffer = self._buffer[-keep:] if keep else self._buffer[-0:]
        return self._update_text(transcript)

    def finish(self) -> StreamingTranscript:
        if not self._started:
            raise RuntimeError("流式 ASR 尚未启动")
        if self._buffer.size:
            transcript = self._transcribe_samples(self._buffer.copy())
            self._update_text(transcript)
            self._buffer = np.empty(0, dtype=np.float32)
        self._started = False
        return StreamingTranscript(self._last_text, final=True)
