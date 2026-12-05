from __future__ import annotations

from dataclasses import dataclass

from adb.manager import ADBManager


@dataclass(frozen=True)
class RemoteEntry:
    name: str
    is_directory: bool
    permissions: str
    size: str
    modified: str


def list_directory(manager: ADBManager, serial: str, path: str) -> tuple[list[RemoteEntry], str | None]:
    result = manager.shell(serial, ["ls", "-la", "--", path])
    if not result.ok:
        return [], result.stderr or "Directory listing failed"
    entries: list[RemoteEntry] = []
    for line in result.stdout.splitlines()[1:]:
        fields = line.split(maxsplit=7)
        if len(fields) < 8:
            continue
        name = fields[7].strip()
        if name in (".", ".."):
            continue
        entries.append(RemoteEntry(
            name=name,
            is_directory=fields[0].startswith("d"),
            permissions=fields[0],
            size=fields[4],
            modified=" ".join(fields[5:7]),
        ))
    return entries, None
