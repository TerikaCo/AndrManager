from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class ADBError(Exception):
    code: str
    description: str
    module: str
    recovery: str | None = None

    def __post_init__(self) -> None:
        Exception.__init__(
            self,
            f"{self.code}: {self.description}",
        )

    @property
    def timestamp(self) -> str:
        return datetime.now(timezone.utc).isoformat()
