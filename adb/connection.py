from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Device:
    serial: str
    state: str
    model: str | None = None
    connection_type: str = "unknown"
