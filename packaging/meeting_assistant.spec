# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH).resolve().parent
SRC = ROOT / "src"

datas = []
binaries = []
hiddenimports = [
    "meeting_assistant",
    "meeting_assistant.ui.app",
    "meeting_assistant.ui.overlay",
    "meeting_assistant.ui.settings",
    "meeting_assistant.ui.workers",
    "PyQt6",
    "faster_whisper",
    "ctranslate2",
    "pyaudiowpatch",
    "openai",
    "tavily",
    "httpx",
    "numpy",
]

for package in ("faster_whisper", "ctranslate2", "PyQt6", "av", "tokenizers"):
    try:
        collected_datas, collected_binaries, collected_hidden = collect_all(package)
    except Exception:
        continue
    datas += collected_datas
    binaries += collected_binaries
    hiddenimports += collected_hidden

# Never ship project source files as data.
datas = [item for item in datas if not str(item[0]).endswith(".py")]

a = Analysis(
    [str(SRC / "meeting_assistant" / "__main__.py")],
    pathex=[str(SRC)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "pytest"],
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MeetingAssistant",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    name="MeetingAssistant",
)
