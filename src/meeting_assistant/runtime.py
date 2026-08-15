from __future__ import annotations

import os
from pathlib import Path

from meeting_assistant.config import AppConfig, DATA_ROOT, default_models_dir


def configure_download_dirs() -> None:
    """Force model and cache downloads onto the D: drive."""
    models = default_models_dir()
    hf = DATA_ROOT / "hf"
    cache = DATA_ROOT / "cache"
    for path in (DATA_ROOT, models, hf, cache, hf / "hub"):
        path.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("HF_HOME", str(hf))
    os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(hf / "hub"))
    os.environ.setdefault("TRANSFORMERS_CACHE", str(hf / "hub"))
    os.environ.setdefault("XDG_CACHE_HOME", str(cache))
    os.environ.setdefault("TORCH_HOME", str(DATA_ROOT / "torch"))
    Path(DATA_ROOT / "torch").mkdir(parents=True, exist_ok=True)


def apply_http_proxy(config: AppConfig) -> None:
    proxy = config.http_proxy.strip()
    if not proxy:
        return
    os.environ["HTTP_PROXY"] = proxy
    os.environ["HTTPS_PROXY"] = proxy
    os.environ["http_proxy"] = proxy
    os.environ["https_proxy"] = proxy
