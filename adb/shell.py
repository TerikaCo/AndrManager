from __future__ import annotations

import subprocess
import threading
from collections import deque
from queue import Queue


class InteractiveShell:
    def __init__(self, adb_path: str, serial: str) -> None:
        self.adb_path = adb_path
        self.serial = serial
        self.history: deque[str] = deque(maxlen=500)
        self.output: Queue[str] = Queue()
        self._process: subprocess.Popen[str] | None = None
        self._reader: threading.Thread | None = None
        self.running = False

    def start(self) -> bool:
        if self.running:
            return True
        try:
            self._process = subprocess.Popen(
                [self.adb_path, "-s", self.serial, "shell"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                shell=False,
            )
            self.running = True
            self._reader = threading.Thread(target=self._read_output, daemon=True)
            self._reader.start()
            return True
        except (OSError, subprocess.SubprocessError):
            self.running = False
            return False

    def execute(self, command: str) -> bool:
        if not command or not self.running or not self._process or not self._process.stdin:
            return False
        self.history.append(command)
        try:
            self._process.stdin.write(command + "\n")
            self._process.stdin.flush()
            return True
        except (BrokenPipeError, OSError):
            self.running = False
            return False

    def interrupt(self) -> None:
        if self._process and self._process.poll() is None:
            self._process.terminate()
            self.running = False

    def stop(self) -> None:
        self.interrupt()
        if self._process:
            try:
                self._process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self._process.kill()
        self.running = False

    def _read_output(self) -> None:
        if not self._process or not self._process.stdout:
            return
        try:
            for line in iter(self._process.stdout.readline, ""):
                if not line:
                    break
                self.output.put(line.rstrip("\n"))
        finally:
            self.running = False
