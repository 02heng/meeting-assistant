from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path

DATA_ROOT = Path("D:/meeting-assistant")
CURSOR_SETTINGS_PATH = Path(os.environ.get("APPDATA", "")) / "Cursor" / "User" / "settings.json"


@dataclass
class AppConfig:
    deepseek_api_key: str = ""
    tavily_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"
    whisper_model: str = "small"
    target_language: str = "zh"
    overlay_opacity: float = 0.85
    models_dir: str = ""
    http_proxy: str = ""


def default_models_dir() -> Path:
    return DATA_ROOT / "models"


def default_config_path() -> Path:
    return DATA_ROOT / "config.json"


def default_cursor_settings_path() -> Path:
    return CURSOR_SETTINGS_PATH


def import_cursor_settings(path: Path | None = None) -> dict[str, str]:
    settings_path = path or default_cursor_settings_path()
    if not settings_path.exists():
        return {}
    try:
        raw = json.loads(settings_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(raw, dict):
        return {}
    return {
        "deepseek_api_key": str(raw.get("deepseekAPI") or "").strip(),
        "tavily_api_key": str(raw.get("tavilyAPI") or "").strip(),
        "http_proxy": str(raw.get("http.proxy") or "").strip(),
    }


def _fill_from_cursor(config: AppConfig, cursor_settings_path: Path | None) -> AppConfig:
    imported = import_cursor_settings(cursor_settings_path)
    if not imported:
        return config
    if not config.deepseek_api_key.strip():
        config.deepseek_api_key = imported.get("deepseek_api_key", "")
    if not config.tavily_api_key.strip():
        config.tavily_api_key = imported.get("tavily_api_key", "")
    if not config.http_proxy.strip():
        config.http_proxy = imported.get("http_proxy", "")
    return config


def _ensure_data_root() -> None:
    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    default_models_dir().mkdir(parents=True, exist_ok=True)


def load_config(
    path: Path | None = None,
    cursor_settings_path: Path | None = None,
) -> AppConfig:
    config_path = path or default_config_path()
    if not config_path.exists():
        config = AppConfig()
        config.models_dir = str(default_models_dir())
    else:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
        allowed = {item.name for item in fields(AppConfig)}
        filtered = {key: value for key, value in raw.items() if key in allowed}
        config = AppConfig(**filtered)
        if not config.models_dir:
            config.models_dir = str(default_models_dir())
    if path is None or cursor_settings_path is not None:
        _fill_from_cursor(config, cursor_settings_path)
    return config


def save_config(config: AppConfig, path: Path | None = None) -> None:
    config_path = path or default_config_path()
    if path is None:
        _ensure_data_root()
    else:
        config_path.parent.mkdir(parents=True, exist_ok=True)
    payload = asdict(config)
    if not payload.get("models_dir"):
        payload["models_dir"] = str(default_models_dir())
    config_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def validate_for_run(config: AppConfig) -> list[str]:
    errors: list[str] = []
    if not config.deepseek_api_key.strip():
        errors.append("缺少 DeepSeek API Key")
    if not config.tavily_api_key.strip():
        errors.append("缺少 Tavily API Key")
    return errors
