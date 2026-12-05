from __future__ import annotations

import re


def parse_cpu_stat(text: str) -> tuple[float, float] | None:
    for line in text.splitlines():
        if line.startswith("cpu "):
            values = [int(value) for value in line.split()[1:] if value.isdigit()]
            if len(values) < 4:
                return None
            idle = values[3] + (values[4] if len(values) > 4 else 0)
            total = sum(values)
            return float(total), float(idle)
    return None


def calculate_cpu_usage(previous: tuple[float, float] | None,
                        current: tuple[float, float] | None) -> float | None:
    if previous is None or current is None:
        return None
    total_delta = current[0] - previous[0]
    idle_delta = current[1] - previous[1]
    if total_delta <= 0:
        return None
    return max(0.0, min(100.0, (total_delta - idle_delta) / total_delta * 100.0))
