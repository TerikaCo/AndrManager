from __future__ import annotations

import os
import platform
import shutil
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class EnvironmentReport:
    termux: bool
    android: bool
    prefix: str
    home: str
    architecture: str
    python_version: str
    pygame_version: str
    pygame_available: bool
    display_available: bool
    termux_x11_available: bool
    adb_path: str | None
    ffmpeg_path: str | None
    scrcpy_path: str | None
    available_ram_kb: int | None
    available_storage_bytes: int | None
    android_sdk: str
    android_release: str


def _read_meminfo_available() -> int | None:
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1])
    except (OSError, ValueError, IndexError):
        pass
    return None


def detect_environment() -> EnvironmentReport:
    prefix = os.environ.get("PREFIX", "")
    termux = bool(prefix) or os.environ.get("TERMUX_VERSION") is not None
    android = termux or Path("/system/build.prop").exists()
    display_available = any(
        bool(os.environ.get(name))
        for name in ("DISPLAY", "WAYLAND_DISPLAY", "ANDROID_DISPLAY")
    )

    pygame_version = "N/A"
    pygame_available = False
    try:
        import pygame

        pygame_available = True
        pygame_version = getattr(getattr(pygame, "version", None), "ver", "unknown")
    except (ImportError, ModuleNotFoundError):
        pass

    home = str(Path.home())
    try:
        storage_bytes = shutil.disk_usage(home).free
    except OSError:
        storage_bytes = None

    return EnvironmentReport(
        termux=termux,
        android=android,
        prefix=prefix,
        home=home,
        architecture=platform.machine(),
        python_version=platform.python_version(),
        pygame_version=pygame_version,
        pygame_available=pygame_available,
        display_available=display_available,
        termux_x11_available=bool(os.environ.get("DISPLAY")),
        adb_path=shutil.which("adb"),
        ffmpeg_path=shutil.which("ffmpeg"),
        scrcpy_path=shutil.which("scrcpy"),
        available_ram_kb=_read_meminfo_available(),
        available_storage_bytes=storage_bytes,
        android_sdk=os.environ.get("ANDROID_SDK", "N/A"),
        android_release=os.environ.get("ANDROID_RELEASE", "N/A"),
    )


def missing_dependencies(report: EnvironmentReport) -> list[str]:
    missing = []
    if not report.pygame_available:
        missing.append("Pygame is not installed")
    if not report.adb_path:
        missing.append("ADB is not in PATH")
    if not report.display_available:
        missing.append("No graphical display environment was detected")
    if report.termux and not report.termux_x11_available:
        missing.append("Termux:X11 display (DISPLAY) is unavailable")
    return missing
