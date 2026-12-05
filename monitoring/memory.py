from __future__ import annotations


def parse_meminfo(text: str) -> dict[str, int]:
    values: dict[str, int] = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].isdigit():
            values[parts[0].rstrip(":")] = int(parts[1])
    return values


def memory_usage(text: str) -> dict[str, float | int | None]:
    values = parse_meminfo(text)
    total = values.get("MemTotal")
    available = values.get("MemAvailable")
    free = values.get("MemFree")
    buffers = values.get("Buffers")
    cached = values.get("Cached")
    used = None
    used_percent = None
    if total is not None and available is not None:
        used = max(0, total - available)
        used_percent = used / total * 100.0
    return {
        "total_kb": total,
        "available_kb": available,
        "free_kb": free,
        "used_kb": used,
        "used_percent": used_percent,
        "cached_kb": cached,
        "buffers_kb": buffers,
        "swap_total_kb": values.get("SwapTotal"),
        "swap_free_kb": values.get("SwapFree"),
        "swap_used_kb": (
            values["SwapTotal"] - values["SwapFree"]
            if "SwapTotal" in values and "SwapFree" in values
            else None
        ),
    }
