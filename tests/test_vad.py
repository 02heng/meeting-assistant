from __future__ import annotations

import numpy as np

from meeting_assistant.audio.vad import EnergyVad


def _tone(seconds: float, sample_rate: int = 16000, amplitude: float = 0.2) -> np.ndarray:
    samples = int(seconds * sample_rate)
    t = np.arange(samples, dtype=np.float32) / sample_rate
    return (np.sin(2 * np.pi * 440 * t) * amplitude).astype(np.float32)


def _silence(seconds: float, sample_rate: int = 16000) -> np.ndarray:
    return np.zeros(int(seconds * sample_rate), dtype=np.float32)


def test_silence_does_not_emit_utterance() -> None:
    vad = EnergyVad(sample_rate=16000, silence_ms=200, min_speech_ms=80)
    assert vad.feed(_silence(0.5)) == []


def test_speech_followed_by_silence_emits_one_utterance() -> None:
    vad = EnergyVad(sample_rate=16000, silence_ms=200, min_speech_ms=80)
    assert vad.feed(_tone(0.2)) == []
    utterances = vad.feed(_silence(0.3))
    assert len(utterances) == 1
    assert utterances[0].size >= int(0.2 * 16000)


def test_two_speeches_emit_two_utterances() -> None:
    vad = EnergyVad(sample_rate=16000, silence_ms=150, min_speech_ms=50)
    chunks = [
        _tone(0.12),
        _silence(0.2),
        _tone(0.12),
        _silence(0.2),
    ]
    emitted: list[np.ndarray] = []
    for chunk in chunks:
        emitted.extend(vad.feed(chunk))
    assert len(emitted) == 2


def test_short_click_is_ignored() -> None:
    vad = EnergyVad(sample_rate=16000, silence_ms=150, min_speech_ms=120)
    vad.feed(_tone(0.03))
    assert vad.feed(_silence(0.3)) == []
