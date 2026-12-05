from __future__ import annotations

import shutil
import time
from typing import Callable

from adb.commands import CommandResult, run_adb
from adb.connection import Device
from adb.discovery import parse_devices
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

    def shell(self, serial: str, command: list[str], timeout: float = 15.0) -> CommandResult:
        return run_adb(self.require_adb(), ["-s", serial, "shell", *command], timeout)

    def pull(self, serial: str, remote: str, local: str, timeout: float = 60.0) -> CommandResult:
        return run_adb(self.require_adb(), ["-s", serial, "pull", remote, local], timeout)

    def push(self, serial: str, local: str, remote: str, timeout: float = 60.0) -> CommandResult:
        return run_adb(self.require_adb(), ["-s", serial, "push", local, remote], timeout)
