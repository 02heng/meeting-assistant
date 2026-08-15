from __future__ import annotations

import json
from pathlib import Path

from meeting_assistant.config import (
    AppConfig,
    default_config_path,
    default_models_dir,
    import_cursor_settings,
    load_config,
    save_config,
    validate_for_run,
)


def test_default_models_dir_is_on_d_drive() -> None:
    models_dir = default_models_dir()
    assert models_dir.drive.upper() == "D:"
    assert models_dir.name == "models"


def test_default_config_path_is_on_d_drive() -> None:
    path = default_config_path()
    assert path.drive.upper() == "D:"
    assert path.name == "config.json"


def test_load_missing_file_returns_defaults(tmp_path: Path) -> None:
    missing = tmp_path / "missing.json"
    config = load_config(missing)
    assert config.deepseek_api_key == ""
    assert config.tavily_api_key == ""
    assert config.deepseek_base_url == "https://api.deepseek.com"
    assert config.deepseek_model == "deepseek-chat"
    assert config.whisper_model == "small"
    assert config.target_language == "zh"


def test_save_and_load_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    original = AppConfig(
        deepseek_api_key="sk-test",
        tavily_api_key="tvly-test",
        whisper_model="base",
        overlay_opacity=0.7,
    )
    save_config(original, path)
    loaded = load_config(path)
    assert loaded.deepseek_api_key == "sk-test"
    assert loaded.tavily_api_key == "tvly-test"
    assert loaded.whisper_model == "base"
    assert loaded.overlay_opacity == 0.7


def test_validate_for_run_requires_deepseek_key() -> None:
    config = AppConfig(deepseek_api_key="", tavily_api_key="tvly-test")
    errors = validate_for_run(config)
    assert any("DeepSeek" in item for item in errors)


def test_validate_for_run_requires_tavily_key() -> None:
    config = AppConfig(deepseek_api_key="sk-test", tavily_api_key="")
    errors = validate_for_run(config)
    assert any("Tavily" in item for item in errors)


def test_validate_for_run_passes_when_keys_present() -> None:
    config = AppConfig(deepseek_api_key="sk-test", tavily_api_key="tvly-test")
    assert validate_for_run(config) == []


def test_import_cursor_settings_reads_known_keys(tmp_path: Path) -> None:
    settings = tmp_path / "settings.json"
    settings.write_text(
        json.dumps(
            {
                "deepseekAPI": "sk-from-cursor",
                "tavilyAPI": "tvly-from-cursor",
                "http.proxy": "http://127.0.0.1:7897",
            }
        ),
        encoding="utf-8",
    )
    imported = import_cursor_settings(settings)
    assert imported["deepseek_api_key"] == "sk-from-cursor"
    assert imported["tavily_api_key"] == "tvly-from-cursor"
    assert imported["http_proxy"] == "http://127.0.0.1:7897"


def test_load_config_fills_empty_keys_from_cursor_settings(tmp_path: Path) -> None:
    settings = tmp_path / "settings.json"
    settings.write_text(
        json.dumps({"deepseekAPI": "sk-imported", "tavilyAPI": "tvly-imported"}),
        encoding="utf-8",
    )
    missing = tmp_path / "missing.json"
    config = load_config(missing, cursor_settings_path=settings)
    assert config.deepseek_api_key == "sk-imported"
    assert config.tavily_api_key == "tvly-imported"


def test_load_config_does_not_override_existing_keys(tmp_path: Path) -> None:
    settings = tmp_path / "settings.json"
    settings.write_text(
        json.dumps({"deepseekAPI": "sk-imported", "tavilyAPI": "tvly-imported"}),
        encoding="utf-8",
    )
    path = tmp_path / "config.json"
    save_config(AppConfig(deepseek_api_key="sk-local", tavily_api_key="tvly-local"), path)
    config = load_config(path, cursor_settings_path=settings)
    assert config.deepseek_api_key == "sk-local"
    assert config.tavily_api_key == "tvly-local"
