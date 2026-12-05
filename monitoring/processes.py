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
    pid_index = next((i for i, field in enumerate(header) if field == "pid"), None)
    name_index = next((i for i, field in enumerate(header) if field in ("name", "cmd")), None)
    user_index = next((i for i, field in enumerate(header) if field in ("user", "uid")), None)
    state_index = next((i for i, field in enumerate(header) if field in ("stat", "s")), None)
    data_lines = lines[1:] if pid_index is not None else lines
    for line in data_lines:
        fields = line.split()
        if len(fields) < 2:
            continue
        try:
            if pid_index is not None:
                pid = int(fields[pid_index])
                name = fields[name_index] if name_index is not None and name_index < len(fields) else fields[-1]
                user = fields[user_index] if user_index is not None and user_index < len(fields) else fields[0]
                uid = fields[user_index] if user_index is not None and user_index < len(fields) else None
                state = fields[state_index] if state_index is not None and state_index < len(fields) else None
            else:
                pid = int(fields[1])
                name = fields[-1]
                user = fields[0]
                uid = fields[0]
                state = fields[7] if len(fields) > 7 else None
            processes.append(ProcessInfo(pid, user, name, uid, state))
        except (ValueError, StopIteration):
            continue
    return processes
