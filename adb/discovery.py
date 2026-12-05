from __future__ import annotations

import re
from typing import Iterable

from adb.connection import Device


def parse_devices(output: str) -> list[Device]:
    devices: list[Device] = []
    for line in output.splitlines():
        line = line.strip()
        if not line or line.startswith("List of devices"):
            continue
        fields = line.split()
        if len(fields) < 2:
            continue
        serial, state = fields[0], fields[1]
        model = None
        for field in fields[2:]:
            if field.startswith("model:"):
                model = field.split(":", 1)[1].replace("_", " ")
        connection_type = "wireless" if ":" in serial else "usb"
        devices.append(Device(serial, state, model, connection_type))
    return devices
