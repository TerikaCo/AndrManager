from __future__ import annotations

import subprocess

import pytest

from mirroring.screenshot import capture_device_screen


def test_screenshot_uses_argument_list_and_returns_png(monkeypatch) -> None:
    png = b"\x89PNG\r\n\x1a\nimage"
    captured = {}

    def fake_run(arguments, **kwargs):
        captured["arguments"] = arguments
        captured["kwargs"] = kwargs
        return subprocess.CompletedProcess(arguments, 0, stdout=png, stderr=b"")

    monkeypatch.setattr(subprocess, "run", fake_run)

    assert capture_device_screen("/usr/bin/adb", "device-1") == png
    assert captured["arguments"] == [
        "/usr/bin/adb", "-s", "device-1", "exec-out", "screencap", "-p",
    ]
    assert captured["kwargs"]["shell"] is False


def test_screenshot_rejects_invalid_png(monkeypatch) -> None:
    def fake_run(arguments, **kwargs):
        return subprocess.CompletedProcess(arguments, 0, stdout=b"not a png", stderr=b"")

    monkeypatch.setattr(subprocess, "run", fake_run)

    with pytest.raises(RuntimeError, match="valid PNG"):
        capture_device_screen("/usr/bin/adb", "device-1")


def test_screenshot_timeout_is_reported_as_capture_error(monkeypatch) -> None:
    def fake_run(arguments, **kwargs):
        raise subprocess.TimeoutExpired(arguments, kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", fake_run)

    with pytest.raises(RuntimeError, match="timed out"):
        capture_device_screen("/usr/bin/adb", "device-1")
