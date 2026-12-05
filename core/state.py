from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class ConnectionState(str, Enum):
    DISCONNECTED = "DISCONNECTED"
    DISCOVERING = "DISCOVERING"
    PAIRING = "PAIRING"
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    UNAUTHORIZED = "UNAUTHORIZED"
    OFFLINE = "OFFLINE"
    ERROR = "ERROR"


@dataclass
class AppState:
    connection: ConnectionState = ConnectionState.DISCONNECTED
    selected_device: str | None = None
    diagnostic_error: str | None = None
    extra: dict[str, Any] = None

    def __post_init__(self) -> None:
        if self.extra is None:
            self.extra = {}
