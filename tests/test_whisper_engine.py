from __future__ import annotations

import numpy as np

from meeting_assistant.asr.whisper_engine import WhisperEngine


class FakeTranscriber:
    def __init__(self) -> None:
        self.calls: list[np.ndarray] = []

    def transcribe(self, audio: np.ndarray, language: str | None = None) -> str:
        self.calls.append(audio)
        return "hello from the other side"


def test_engine_returns_transcriber_text() -> None:
    backend = FakeTranscriber()
    engine = WhisperEngine(backend)
    audio = np.ones(1600, dtype=np.float32)
    assert engine.transcribe(audio) == "hello from the other side"
    assert backend.calls[0] is audio


def test_engine_strips_whitespace() -> None:
    class Spaced:
        def transcribe(self, audio: np.ndarray, language: str | None = None) -> str:
            return "  hi there  \n"

    assert WhisperEngine(Spaced()).transcribe(np.zeros(8, dtype=np.float32)) == "hi there"


def test_engine_rejects_empty_audio() -> None:
    engine = WhisperEngine(FakeTranscriber())
    assert engine.transcribe(np.array([], dtype=np.float32)) == ""
