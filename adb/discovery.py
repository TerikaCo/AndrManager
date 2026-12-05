from __future__ import annotations

import re
import socket
from concurrent.futures import ThreadPoolExecutor, as_completed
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


def parse_mdns_services(output: str) -> list[str]:
    addresses: list[str] = []
    for line in output.splitlines():
        match = re.search(r"((?:\d{1,3}\.){3}\d{1,3}):(\d{2,5})", line)
        if match:
            addresses.append(f"{match.group(1)}:{match.group(2)}")
    return list(dict.fromkeys(addresses))


def probe_tcp_port(host: str, port: int, timeout: float = 0.08) -> bool:
    if not host or port < 1 or port > 65535:
        return False
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except (OSError, TimeoutError):
        return False


def discover_tcp_ports(host: str, ports: Iterable[int] | None = None) -> list[int]:
    candidates = list(ports) if ports is not None else [5555, *range(30000, 50001)]
    found: list[int] = []
    with ThreadPoolExecutor(max_workers=128, thread_name_prefix="adb-discovery") as pool:
        futures = {pool.submit(probe_tcp_port, host, port): port for port in candidates}
        for future in as_completed(futures):
            port = futures[future]
            if future.result():
                found.append(port)
    return sorted(found)
