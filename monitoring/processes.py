from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessInfo:
    pid: int
    user: str
    name: str
    uid: str | None = None
    state: str | None = None


def parse_ps(text: str) -> list[ProcessInfo]:
    processes: list[ProcessInfo] = []
    lines = text.strip().splitlines()
    if not lines:
        return processes
    header = lines[0].lower().split()
    for line in lines[1:] if len(lines) > 1 else []:
        fields = line.split()
        if len(fields) < 2:
            continue
        try:
            pid_index = next(i for i, field in enumerate(header) if field == "pid")
            name_index = len(fields) - 1
            pid = int(fields[pid_index])
            name = fields[name_index]
            user = fields[0]
            uid = fields[1] if len(fields) > 1 else None
            state = fields[7] if len(fields) > 7 else None
            processes.append(ProcessInfo(pid, user, name, uid, state))
        except (ValueError, StopIteration):
            continue
    return processes
