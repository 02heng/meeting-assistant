from __future__ import annotations

import argparse
import sys
from collections.abc import Callable

from meeting_assistant.asr.whisper_engine import FasterWhisperBackend, WhisperEngine
from meeting_assistant.audio.capture import LoopbackCapture
from meeting_assistant.audio.vad import EnergyVad
from meeting_assistant.config import default_models_dir, load_config


def run_transcribe(
    print_fn: Callable[[str], None] = print,
    capture_factory: Callable[[], LoopbackCapture] | None = None,
    engine: WhisperEngine | None = None,
) -> None:
    config = load_config()
    capture = capture_factory() if capture_factory else LoopbackCapture()
    vad = EnergyVad(sample_rate=capture.sample_rate)
    if engine is None:
        backend = FasterWhisperBackend(
            model_size=config.whisper_model,
            models_dir=config.models_dir or str(default_models_dir()),
        )
        engine = WhisperEngine(backend)
    print_fn("开始采集系统扬声器音频，对方说话后会打印转写。Ctrl+C 结束。")
    try:
        for frame in capture.frames():
            for utterance in vad.feed(frame):
                text = engine.transcribe(utterance)
                if text:
                    print_fn(text)
    except KeyboardInterrupt:
        print_fn("已停止。")
    finally:
        capture.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="会议实时翻译与问答助手")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("transcribe", help="仅采集系统音频并打印转写")
    sub.add_parser("gui", help="打开悬浮窗")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "transcribe":
        run_transcribe()
        return 0
    if args.command == "gui" or args.command is None:
        from meeting_assistant.ui.app import run_app

        return run_app()
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
