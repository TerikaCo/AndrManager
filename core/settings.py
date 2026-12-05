from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any


DEFAULT_CONFIG: dict[str, Any] = {
    "application": {"name": "ANDROID-DEX", "fps_limit": 60, "fullscreen": False, "vsync": True},
    "theme": {
        "name": "edex-cyan",
        "background": "#05090B",
        "panel": "#091216",
        "primary": "#00E5FF",
        "secondary": "#00BFA5",
    },
    "monitoring": {
        "cpu_interval": 1.0,
        "ram_interval": 2.0,
        "network_interval": 1.0,
        "battery_interval": 5.0,
        "thermal_interval": 3.0,
        "process_interval": 3.0,
    },
    "mirror": {"enabled": True, "target_fps": 30, "max_width": 1080, "bitrate": 4000000},
    "connection": {"auto_reconnect": True, "default_transport": "wireless"},
    "layout": {"minimum_width": 800, "minimum_height": 600},
    "shortcuts": {
        "f1": "overview", "f2": "device", "f3": "processes",
        "f4": "terminal", "f5": "mirror", "f6": "filesystem",
        "f7": "network", "f8": "battery", "f9": "packages", "f10": "settings",
    },
}


class Settings:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.data = copy.deepcopy(DEFAULT_CONFIG)

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return copy.deepcopy(self.data)
        try:
            with self.path.open("r", encoding="utf-8") as handle:
                loaded = json.load(handle)
            if not isinstance(loaded, dict):
                raise ValueError("top-level configuration must be a JSON object")
            self._merge_defaults(self.data, loaded)
            self._validate()
        except (json.JSONDecodeError, OSError, ValueError) as exc:
            self.data = copy.deepcopy(DEFAULT_CONFIG)
            self.load_error = str(exc)
            return copy.deepcopy(self.data)
        self.load_error = None
        return copy.deepcopy(self.data)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(self.data, handle, indent=2)
            handle.write("\n")

    def _merge_defaults(self, defaults: dict[str, Any], incoming: dict[str, Any]) -> None:
        for key, value in incoming.items():
            if key in defaults and isinstance(defaults[key], dict) and isinstance(value, dict):
                self._merge_defaults(defaults[key], value)
            else:
                defaults[key] = value

    def _validate(self) -> None:
        app = self.data["application"]
        fps = app["fps_limit"]
        if not isinstance(fps, (int, float)) or isinstance(fps, bool) or fps <= 0:
            raise ValueError("application.fps_limit must be a positive number")
        if not isinstance(app["fullscreen"], bool) or not isinstance(app["vsync"], bool):
            raise ValueError("application.fullscreen and application.vsync must be booleans")

        for section in ("monitoring",):
            for key, value in self.data[section].items():
                if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
                    raise ValueError(f"{section}.{key} must be a positive number")
