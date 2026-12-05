from __future__ import annotations

import shutil
import time
from typing import Callable

from adb.commands import CommandResult, run_adb
from adb.connection import Device
from adb.discovery import parse_devices
from adb.discovery import discover_tcp_ports, parse_mdns_services
from adb.exceptions import ADBError


class ADBManager:
    def __init__(self, adb_path: str | None = None) -> None:
        self.adb_path = adb_path or shutil.which("adb")

    def require_adb(self) -> str:
        if not self.adb_path:
            raise ADBError("ADB_NOT_FOUND", "ADB executable is not available", "adb.manager",
                            "Install android-tools and add adb to PATH")
        return self.adb_path

    def start_server(self, timeout: float = 15.0) -> CommandResult:
        return run_adb(self.require_adb(), ["start-server"], timeout)

    def devices(self) -> list[Device]:
        result = run_adb(self.require_adb(), ["devices", "-l"])
        if result.returncode not in (0,):
            raise ADBError("ADB_SERVER_ERROR", result.stderr or "adb devices failed", "adb.manager")
        return parse_devices(result.stdout)

    def pair(self, address: str, code: str, timeout: float = 30.0) -> CommandResult:
        if ":" not in address or not code.strip():
            return CommandResult(1, "", "Pairing address and code are required")
        return run_adb(self.require_adb(), ["pair", address, code.strip()], timeout)

    def connect(self, address: str, timeout: float = 15.0) -> CommandResult:
        if ":" not in address:
            return CommandResult(1, "", "Connection address must include host:port")
        return run_adb(self.require_adb(), ["connect", address], timeout)

    def disconnect(self, address: str | None = None) -> CommandResult:
        args = ["disconnect"] if address is None else ["disconnect", address]
        return run_adb(self.require_adb(), args)

    def discover_wireless_addresses(self) -> list[str]:
        addresses: list[str] = []
        mdns = run_adb(self.require_adb(), ["mdns", "services"], timeout=5)
        if mdns.ok:
            addresses.extend(parse_mdns_services(mdns.stdout))

        hosts: set[str] = set()
        for address in addresses:
            hosts.add(address.rsplit(":", 1)[0])

        try:
            import subprocess
            neighbors = subprocess.run(
                ["ip", "-4", "neigh"],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
                shell=False,
            )
            if neighbors.returncode == 0:
                for line in neighbors.stdout.splitlines():
                    fields = line.split()
                    if fields:
                        host = fields[0]
                        if host.count(".") == 3:
                            hosts.add(host)
        except (OSError, subprocess.SubprocessError):
            pass

        for host in sorted(hosts):
            if host in {"127.0.0.1"}:
                continue
            for port in discover_tcp_ports(host):
                addresses.append(f"{host}:{port}")
        return list(dict.fromkeys(addresses))

    def auto_connect_wireless(self) -> tuple[list[str], list[str]]:
        successes: list[str] = []
        failures: list[str] = []
        for address in self.discover_wireless_addresses():
            result = self.connect(address)
            if result.ok and "connected" in result.stdout.lower():
                successes.append(address)
            else:
                failures.append(address)
        return successes, failures

    def shell(self, serial: str, command: list[str], timeout: float = 15.0) -> CommandResult:
        return run_adb(self.require_adb(), ["-s", serial, "shell", *command], timeout)

    def pull(self, serial: str, remote: str, local: str, timeout: float = 60.0) -> CommandResult:
        return run_adb(self.require_adb(), ["-s", serial, "pull", remote, local], timeout)

    def push(self, serial: str, local: str, remote: str, timeout: float = 60.0) -> CommandResult:
        return run_adb(self.require_adb(), ["-s", serial, "push", local, remote], timeout)
