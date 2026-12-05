from __future__ import annotations

from core.environment import EnvironmentReport, missing_dependencies


def test_missing_dependency_report_is_actionable() -> None:
    report = EnvironmentReport(
        termux=True,
        android=True,
        prefix="/data/data/com.termux/files/usr",
        home="/data/data/com.termux/files/home",
        architecture="aarch64",
        python_version="3.12",
        pygame_version="N/A",
        pygame_available=False,
        display_available=False,
        termux_x11_available=False,
        adb_path=None,
        ffmpeg_path=None,
        scrcpy_path=None,
        available_ram_kb=None,
        available_storage_bytes=None,
        android_sdk="N/A",
        android_release="N/A",
    )

    missing = missing_dependencies(report)

    assert "Pygame is not installed" in missing
    assert "ADB is not in PATH" in missing
    assert "Termux:X11 display (DISPLAY) is unavailable" in missing
