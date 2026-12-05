from __future__ import annotations

import subprocess
from pathlib import Path


class CommandResult:
    def __init__(self, returncode: int, stdout: str, stderr: str) -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr

    @property
    def ok(self) -> bool:
        return self.returncode == 0


def run_adb(adb: str, arguments: list[str], timeout: float = 15.0) -> CommandResult:
    try:
        completed = subprocess.run(
            [adb, *arguments],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            shell=False,
        )
        return CommandResult(completed.returncode, completed.stdout, completed.stderr)
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode() if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return CommandResult(124, stdout, stderr or "ADB command timed out")
    except FileNotFoundError:
        return CommandResult(127, "", "ADB executable not found")
