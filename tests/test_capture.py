from __future__ import annotations

import numpy as np

from meeting_assistant.audio.capture import (
    LoopbackCapture,
    list_loopback_devices,
    resample_mono,
)


class FakePa:
    paInt16 = 8
    paContinue = 0

    def __init__(self) -> None:
        self.terminated = False

    def get_host_api_count(self) -> int:
        return 1

    def get_host_api_info_by_index(self, index: int) -> dict[str, object]:
        return {"name": "Windows WASAPI", "index": 0}

    def get_device_count(self) -> int:
        return 2

    def get_device_info_by_index(self, index: int) -> dict[str, object]:
        if index == 0:
            return {
                "index": 0,
                "name": "Speakers (Realtek)",
                "maxInputChannels": 1,
                "maxOutputChannels": 2,
                "isLoopbackDevice": True,
                "defaultSampleRate": 16000.0,
                "hostApi": 0,
            }
        return {
            "index": 1,
            "name": "Microphone",
            "maxOutputChannels": 0,
            "isLoopbackDevice": False,
            "defaultSampleRate": 44100.0,
            "hostApi": 0,
        }

    def get_default_wasapi_loopback(self) -> dict[str, object]:
        return self.get_device_info_by_index(0)

    def open(self, **kwargs: object) -> "FakeStream":
        return FakeStream()

    def terminate(self) -> None:
        self.terminated = True


class FakeStream:
    def __init__(self) -> None:
        self.started = False
        self.stopped = False
        self.closed = False

    def start_stream(self) -> None:
        self.started = True

    def stop_stream(self) -> None:
        self.stopped = True

    def close(self) -> None:
        self.closed = True

    def read(self, frames: int, exception_on_overflow: bool = False) -> bytes:
        return (np.zeros(frames, dtype=np.int16)).tobytes()


def test_list_loopback_devices_filters_non_loopback() -> None:
    devices = list_loopback_devices(FakePa())
    assert len(devices) == 1
    assert devices[0].name == "Speakers (Realtek)"
    assert devices[0].is_loopback is True


def test_resample_mono_changes_length() -> None:
    source = np.ones(48000, dtype=np.float32)
    resampled = resample_mono(source, 48000, 16000)
    assert resampled.size == 16000


def test_capture_reads_float_mono_frames() -> None:
    capture = LoopbackCapture(pa_factory=FakePa, sample_rate=16000, chunk_ms=20)
    frame = next(capture.frames())
    assert frame.dtype == np.float32
    assert frame.ndim == 1
    assert frame.size == 320
    capture.close()
