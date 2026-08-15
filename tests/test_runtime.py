from __future__ import annotations

import os
from pathlib import Path

from meeting_assistant.config import AppConfig, DATA_ROOT, default_models_dir
from meeting_assistant.runtime import apply_http_proxy, configure_download_dirs


def test_configure_download_dirs_points_to_d_drive() -> None:
    configure_download_dirs()
    assert default_models_dir().drive.upper() == "D:"
    assert Path(os.environ["HF_HOME"]).drive.upper() == "D:"
    assert Path(os.environ["XDG_CACHE_HOME"]).drive.upper() == "D:"
    assert DATA_ROOT.exists()
    assert default_models_dir().exists()


def test_apply_http_proxy_sets_env(monkeypatch) -> None:
    monkeypatch.delenv("HTTP_PROXY", raising=False)
    monkeypatch.delenv("HTTPS_PROXY", raising=False)
    apply_http_proxy(AppConfig(http_proxy="http://127.0.0.1:7897"))
    assert os.environ["HTTP_PROXY"] == "http://127.0.0.1:7897"
    assert os.environ["HTTPS_PROXY"] == "http://127.0.0.1:7897"
