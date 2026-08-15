from __future__ import annotations

import numpy as np


class EnergyVad:
    def __init__(
        self,
        sample_rate: int = 16000,
        silence_ms: int = 400,
        min_speech_ms: int = 280,
        energy_threshold: float = 0.012,
    ) -> None:
        self.sample_rate = sample_rate
        self.silence_samples = max(1, int(sample_rate * silence_ms / 1000))
        self.min_speech_samples = max(1, int(sample_rate * min_speech_ms / 1000))
        self.energy_threshold = energy_threshold
        self._buffer = np.zeros(0, dtype=np.float32)
        self._silence_run = 0
        self._speech_samples = 0
        self._in_speech = False

    def feed(self, pcm: np.ndarray) -> list[np.ndarray]:
        if pcm.size == 0:
            return []
        chunk = np.asarray(pcm, dtype=np.float32).reshape(-1)
        utterances: list[np.ndarray] = []
        frame_size = max(1, self.sample_rate // 50)
        for start in range(0, chunk.size, frame_size):
            frame = chunk[start : start + frame_size]
            energy = float(np.sqrt(np.mean(np.square(frame)))) if frame.size else 0.0
            if energy >= self.energy_threshold:
                self._in_speech = True
                self._silence_run = 0
                self._speech_samples += frame.size
                self._buffer = np.concatenate((self._buffer, frame))
                continue
            if not self._in_speech:
                continue
            self._silence_run += frame.size
            if self._silence_run >= self.silence_samples:
                uttered = self._flush()
                if uttered is not None:
                    utterances.append(uttered)
        return utterances

    def flush(self) -> np.ndarray | None:
        return self._flush()

    def _flush(self) -> np.ndarray | None:
        speech = self._buffer
        speech_samples = self._speech_samples
        self._buffer = np.zeros(0, dtype=np.float32)
        self._silence_run = 0
        self._speech_samples = 0
        self._in_speech = False
        if speech_samples < self.min_speech_samples:
            return None
        return speech
