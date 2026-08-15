from __future__ import annotations

from pathlib import Path
from typing import Protocol

import numpy as np


class Transcriber(Protocol):
    def transcribe(self, audio: np.ndarray, language: str | None = None) -> str: ...


class WhisperEngine:
    def __init__(self, transcriber: Transcriber) -> None:
        self._transcriber = transcriber

    def transcribe(self, audio: np.ndarray, language: str | None = None) -> str:
        if audio.size == 0:
            return ""
        return self._transcriber.transcribe(audio, language=language).strip()


class FasterWhisperBackend:
    def __init__(
        self,
        model_size: str = "small",
        models_dir: str | Path = "D:/meeting-assistant/models",
        device: str | None = None,
    ) -> None:
        from faster_whisper import WhisperModel

        Path(models_dir).mkdir(parents=True, exist_ok=True)
        resolved_device = device or _detect_device()
        compute_type = "float16" if resolved_device == "cuda" else "int8"
        self._model = WhisperModel(
            model_size,
            device=resolved_device,
            compute_type=compute_type,
            download_root=str(models_dir),
        )

    def transcribe(self, audio: np.ndarray, language: str | None = None) -> str:
        segments, _info = self._model.transcribe(
            audio.astype(np.float32),
            language=language,
            vad_filter=False,
            beam_size=1,
        )
        return "".join(segment.text for segment in segments).strip()


def _detect_device() -> str:
    try:
        import torch

        if torch.cuda.is_available():
            return "cuda"
    except Exception:
        pass
    return "cpu"
