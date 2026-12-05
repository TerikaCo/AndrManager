from __future__ import annotations

from collections import deque
from typing import Iterable


class History:
    def __init__(self, limit: int = 900) -> None:
        self.values: deque[float] = deque(maxlen=max(1, limit))

    def append(self, value: float) -> None:
        self.values.append(value)

    def snapshot(self) -> list[float]:
        return list(self.values)
