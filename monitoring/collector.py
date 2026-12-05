from __future__ import annotations

import time
from concurrent.futures import Future
from typing import Callable

from adb.manager import ADBManager
from monitoring.battery import parse_battery
from monitoring.cpu import calculate_cpu_usage, parse_cpu_stat
from monitoring.memory import memory_usage
from monitoring.network import calculate_speeds, parse_proc_net_dev


class Collector:
    def __init__(self, adb: ADBManager, serial: str) -> None:
        self.adb = adb
        self.serial = serial
        self.previous_cpu: tuple[float, float] | None = None
        self.previous_network: dict[str, dict[str, int]] | None = None
        self.previous_network_time: float | None = None

    def cpu(self) -> float | None:
        result = self.adb.shell(self.serial, ["cat", "/proc/stat"])
        current = parse_cpu_stat(result.stdout) if result.ok else None
        usage = calculate_cpu_usage(self.previous_cpu, current)
        self.previous_cpu = current
        return usage

    def memory(self) -> dict[str, float | int | None] | None:
        result = self.adb.shell(self.serial, ["cat", "/proc/meminfo"])
        return memory_usage(result.stdout) if result.ok else None

    def battery(self) -> dict[str, str | int | float | None] | None:
        result = self.adb.shell(self.serial, ["dumpsys", "battery"])
        return parse_battery(result.stdout) if result.ok else None

    def network(self) -> dict[str, dict[str, float]]:
        result = self.adb.shell(self.serial, ["cat", "/proc/net/dev"])
        if not result.ok:
            return {}
        current = parse_proc_net_dev(result.stdout)
        now = time.monotonic()
        speeds: dict[str, dict[str, float]] = {}
        if self.previous_network and self.previous_network_time:
            speeds = calculate_speeds(
                self.previous_network,
                current,
                now - self.previous_network_time,
            )
        self.previous_network = current
        self.previous_network_time = now
        return speeds
