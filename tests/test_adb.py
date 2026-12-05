from __future__ import annotations

from adb.discovery import parse_devices
from adb.manager import ADBManager
from adb.packages import package_force_stop


def test_parse_devices_supports_usb_and_wireless() -> None:
    text = """List of devices attached
emulator-5554	device product:sdk model:Pixel_9 transport_id:1
192.168.1.20:5555	unauthorized transport_id:2
"""

    devices = parse_devices(text)

    assert devices[0].serial == "emulator-5554"
    assert devices[0].model == "Pixel 9"
    assert devices[0].connection_type == "usb"
    assert devices[1].state == "unauthorized"
    assert devices[1].connection_type == "wireless"


def test_force_stop_rejects_invalid_package_name() -> None:
    manager = ADBManager("/bin/false")

    success, message = package_force_stop(manager, "serial", "bad name")

    assert success is False
    assert "Invalid package name" in message
