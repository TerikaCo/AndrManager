from __future__ import annotations

import os
import shutil

import pytest

from adb.manager import ADBManager


@pytest.mark.skipif(
    not os.environ.get("ANDROID_DEX_INTEGRATION_SERIAL"),
    reason="Set ANDROID_DEX_INTEGRATION_SERIAL to run device integration tests",
)
def test_real_connected_device_shell_and_properties() -> None:
    serial = os.environ["ANDROID_DEX_INTEGRATION_SERIAL"]
    manager = ADBManager(shutil.which("adb"))

    assert manager.adb_path
    result = manager.shell(serial, ["getprop", "ro.build.version.release"])
    devices = manager.devices()

    assert result.ok
    assert result.stdout.strip()
    assert any(device.serial == serial and device.state == "device" for device in devices)
