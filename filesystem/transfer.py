from __future__ import annotations

from adb.commands import CommandResult
from adb.manager import ADBManager


def pull_file(manager: ADBManager, serial: str, remote: str, local: str) -> CommandResult:
    return manager.pull(serial, remote, local)


def push_file(manager: ADBManager, serial: str, local: str, remote: str) -> CommandResult:
    return manager.push(serial, local, remote)
