from __future__ import annotations


def parse_battery(text: str) -> dict[str, str | int | float | None]:
    result: dict[str, str | int | float | None] = {
        "level": None,
        "status": None,
        "temperature_c": None,
        "voltage_mv": None,
        "health": None,
        "technology": None,
        "source": None,
    }
    mapping = {
        "level": "level",
        "status": "status",
        "temperature": "temperature",
        "voltage": "voltage",
        "health": "health",
        "technology": "technology",
        "plugged": "source",
    }
    for line in text.splitlines():
        stripped = line.strip()
        if ":" not in stripped:
            continue
        key, value = (part.strip() for part in stripped.split(":", 1))
        normalized = key.lower().replace(" ", "_")
        target = mapping.get(normalized)
        if target is None:
            continue
        if target == "level" or target == "voltage":
            try:
                result[target] = int(value)
            except ValueError:
                result[target] = None
        elif target == "temperature":
            try:
                tenths = float(value)
                result["temperature_c"] = tenths / 10.0
            except ValueError:
                result["temperature_c"] = None
        else:
            result[target] = value
    return result
