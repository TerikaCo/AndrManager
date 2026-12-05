from __future__ import annotations

import json
from pathlib import Path

from core.settings import Settings


def test_missing_config_uses_defaults(tmp_path: Path) -> None:
    settings = Settings(tmp_path / "missing.json")
    data = settings.load()

    assert data["application"]["name"] == "ANDROID-DEX"
    assert data["application"]["fps_limit"] == 60


def test_invalid_json_falls_back_to_defaults(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text("{invalid", encoding="utf-8")
    settings = Settings(path)

    data = settings.load()

    assert data["application"]["fullscreen"] is False
    assert settings.load_error


def test_partial_config_is_merged(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"application": {"fps_limit": 30}}), encoding="utf-8")
    settings = Settings(path)

    data = settings.load()

    assert data["application"]["fps_limit"] == 30
    assert data["application"]["vsync"] is True
    assert data["monitoring"]["cpu_interval"] == 1.0


def test_custom_shortcuts_are_preserved(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"shortcuts": {"f1": "terminal", "f9": "device"}}), encoding="utf-8")
    settings = Settings(path)

    data = settings.load()

    assert data["shortcuts"]["f1"] == "terminal"
    assert data["shortcuts"]["f9"] == "device"
    assert data["shortcuts"]["f2"] == "device"
