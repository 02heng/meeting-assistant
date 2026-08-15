from __future__ import annotations

from PyQt6.QtCore import QThread, pyqtSignal

from meeting_assistant.asr.whisper_engine import FasterWhisperBackend, WhisperEngine
from meeting_assistant.audio.capture import LoopbackCapture
from meeting_assistant.audio.vad import EnergyVad
from meeting_assistant.config import AppConfig
from meeting_assistant.factory import build_pipeline, resolve_models_dir
from meeting_assistant.pipeline import PipelineEvent


class CaptureWorker(QThread):
    transcript_ready = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, config: AppConfig) -> None:
        super().__init__()
        self._config = config
        self._stop = False

    def stop(self) -> None:
        self._stop = True

    def run(self) -> None:
        capture: LoopbackCapture | None = None
        try:
            capture = LoopbackCapture()
            vad = EnergyVad(sample_rate=capture.sample_rate)
            engine = WhisperEngine(
                FasterWhisperBackend(
                    model_size=self._config.whisper_model,
                    models_dir=resolve_models_dir(self._config),
                )
            )
            for frame in capture.frames():
                if self._stop:
                    break
                for utterance in vad.feed(frame):
                    if self._stop:
                        break
                    text = engine.transcribe(utterance)
                    if text:
                        self.transcript_ready.emit(text)
        except Exception as exc:  # noqa: BLE001 - surface to UI
            self.failed.emit(str(exc))
        finally:
            if capture is not None:
                capture.close()


class AnalyzeWorker(QThread):
    item_ready = pyqtSignal(object)
    searching = pyqtSignal(str)
    solved = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, config: AppConfig, text: str, force_search: bool) -> None:
        super().__init__()
        self._config = config
        self._text = text
        self._force_search = force_search

    def run(self) -> None:
        try:
            pipeline = build_pipeline(self._config, on_event=self._forward)
            pipeline.handle_transcript(self._text, force_search=self._force_search)
        except Exception as exc:  # noqa: BLE001 - surface to UI
            self.failed.emit(str(exc))

    def _forward(self, event: PipelineEvent) -> None:
        if event.kind == "translated" and event.item is not None:
            self.item_ready.emit(event.item)
        elif event.kind == "searching":
            self.searching.emit(event.message)
        elif event.kind == "solved" and event.item is not None:
            self.solved.emit(event.item)
