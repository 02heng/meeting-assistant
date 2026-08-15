from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

import numpy as np

TARGET_RATE = 16000


@dataclass(frozen=True)
class AudioDevice:
    index: int
    name: str
    sample_rate: int
    channels: int
    is_loopback: bool


def resample_mono(audio: np.ndarray, src_rate: int, dst_rate: int) -> np.ndarray:
    if src_rate == dst_rate or audio.size == 0:
        return audio.astype(np.float32, copy=False)
    duration = audio.size / float(src_rate)
    dst_count = max(1, int(round(duration * dst_rate)))
    src_x = np.linspace(0.0, duration, audio.size, endpoint=False)
    dst_x = np.linspace(0.0, duration, dst_count, endpoint=False)
    return np.interp(dst_x, src_x, audio).astype(np.float32)


def int16_to_float_mono(raw: bytes, channels: int) -> np.ndarray:
    samples = np.frombuffer(raw, dtype=np.int16)
    if samples.size == 0:
        return np.zeros(0, dtype=np.float32)
    if channels > 1:
        usable = samples.size - (samples.size % channels)
        samples = samples[:usable].reshape(-1, channels).mean(axis=1)
    return (samples.astype(np.float32) / 32768.0).clip(-1.0, 1.0)


def list_loopback_devices(pa: Any | None = None) -> list[AudioDevice]:
    owns = pa is None
    if owns:
        import pyaudiowpatch as pyaudio

        pa = pyaudio.PyAudio()
    try:
        devices: list[AudioDevice] = []
        generator = getattr(pa, "get_loopback_device_info_generator", None)
        infos: list[dict[str, Any]]
        if callable(generator):
            infos = list(generator())
        else:
            infos = [pa.get_device_info_by_index(i) for i in range(pa.get_device_count())]
            infos = [info for info in infos if info.get("isLoopbackDevice")]
        for info in infos:
            devices.append(
                AudioDevice(
                    index=int(info["index"]),
                    name=str(info.get("name") or f"device-{info['index']}"),
                    sample_rate=int(info.get("defaultSampleRate") or 48000),
                    channels=int(info.get("maxInputChannels") or info.get("maxOutputChannels") or 1),
                    is_loopback=bool(info.get("isLoopbackDevice", True)),
                )
            )
        return devices
    finally:
        if owns:
            pa.terminate()


class LoopbackCapture:
    def __init__(
        self,
        pa_factory: Callable[[], Any] | None = None,
        device_index: int | None = None,
        sample_rate: int = TARGET_RATE,
        chunk_ms: int = 32,
    ) -> None:
        self._pa_factory = pa_factory
        self._requested_device = device_index
        self.sample_rate = sample_rate
        self.chunk_ms = chunk_ms
        self._pa: Any | None = None
        self._stream: Any | None = None
        self._native_rate = sample_rate
        self._channels = 1
        self._running = False
        self._open()

    def _open(self) -> None:
        if self._pa_factory is None:
            import pyaudiowpatch as pyaudio

            self._pa = pyaudio.PyAudio()
            pa_int16 = pyaudio.paInt16
        else:
            self._pa = self._pa_factory()
            pa_int16 = getattr(self._pa, "paInt16", 8)

        device = self._resolve_device()
        self._native_rate = device.sample_rate or 48000
        self._channels = max(1, min(device.channels or 1, 2))
        frames_per_buffer = max(1, int(self._native_rate * self.chunk_ms / 1000))
        self._stream = self._pa.open(
            format=pa_int16,
            channels=self._channels,
            rate=self._native_rate,
            input=True,
            input_device_index=device.index,
            frames_per_buffer=frames_per_buffer,
        )
        start = getattr(self._stream, "start_stream", None)
        if callable(start):
            start()
        self._running = True
        self._frames_per_buffer = frames_per_buffer

    def _resolve_device(self) -> AudioDevice:
        assert self._pa is not None
        if self._requested_device is not None:
            info = self._pa.get_device_info_by_index(self._requested_device)
            return AudioDevice(
                index=int(info["index"]),
                name=str(info.get("name") or ""),
                sample_rate=int(info.get("defaultSampleRate") or 48000),
                channels=int(info.get("maxInputChannels") or info.get("maxOutputChannels") or 1),
                is_loopback=bool(info.get("isLoopbackDevice", True)),
            )
        getter = getattr(self._pa, "get_default_wasapi_loopback", None)
        if callable(getter):
            info = getter()
            return AudioDevice(
                index=int(info["index"]),
                name=str(info.get("name") or "WASAPI loopback"),
                sample_rate=int(info.get("defaultSampleRate") or 48000),
                channels=int(info.get("maxInputChannels") or info.get("maxOutputChannels") or 1),
                is_loopback=True,
            )
        devices = list_loopback_devices(self._pa)
        if not devices:
            raise RuntimeError("未找到 WASAPI 环回设备，请检查系统播放设备")
        return devices[0]

    def frames(self) -> Iterator[np.ndarray]:
        if self._stream is None:
            raise RuntimeError("音频流未打开")
        while self._running:
            raw = self._stream.read(self._frames_per_buffer, exception_on_overflow=False)
            mono = int16_to_float_mono(raw, self._channels)
            yield resample_mono(mono, self._native_rate, self.sample_rate)

    def close(self) -> None:
        self._running = False
        if self._stream is not None:
            stop = getattr(self._stream, "stop_stream", None)
            if callable(stop):
                stop()
            close = getattr(self._stream, "close", None)
            if callable(close):
                close()
            self._stream = None
        if self._pa is not None:
            terminate = getattr(self._pa, "terminate", None)
            if callable(terminate):
                terminate()
            self._pa = None
