from __future__ import annotations

import subprocess


def capture_device_screen(adb_path: str, serial: str, timeout: float = 4.0) -> bytes:
    """Capture one real Android framebuffer as a PNG for the Pygame preview."""
    try:
        completed = subprocess.run(
            [adb_path, "-s", serial, "exec-out", "screencap", "-p"],
            capture_output=True,
            timeout=timeout,
            check=False,
            shell=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Device screenshot capture timed out") from exc
    if completed.returncode != 0:
        message = completed.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(message or "Android screenshot command failed")
    if not completed.stdout.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("Device did not return a valid PNG screenshot")
    return completed.stdout
