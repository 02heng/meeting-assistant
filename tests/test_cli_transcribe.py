from __future__ import annotations

import numpy as np

from meeting_assistant.asr.whisper_engine import WhisperEngine
from meeting_assistant.cli import run_transcribe


class OneShotCapture:
    sample_rate = 16000

    def __init__(self) -> None:
        self.closed = False

    def frames(self):
        samples = int(0.35 * self.sample_rate)
        t = np.arange(samples, dtype=np.float32) / self.sample_rate
        yield (np.sin(2 * np.pi * 440 * t) * 0.3).astype(np.float32)
        yield np.zeros(int(0.4 * self.sample_rate), dtype=np.float32)
        self.closed = True
        return
        yield

    def close(self) -> None:
        self.closed = True


class FixedTranscriber:
    def transcribe(self, audio: np.ndarray, language: str | None = None) -> str:
        return "this is a test"


def test_run_transcribe_prints_recognized_text() -> None:
    lines: list[str] = []
    run_transcribe(
        print_fn=lines.append,
        capture_factory=OneShotCapture,
        engine=WhisperEngine(FixedTranscriber()),
    )
    assert any("this is a test" in line for line in lines)
