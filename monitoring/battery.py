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
        "voltage": "voltage_mv",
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
        if target == "level" or target == "voltage_mv":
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
            result[target] = _battery_label(target, value)
    return result


def _battery_label(field: str, value: str) -> str:
    if field == "status":
        return {
            "1": "Unknown",
            "2": "Charging",
            "3": "Discharging",
            "4": "Not charging",
            "5": "Full",
        }.get(value, value)
    if field == "health":
        return {
            "1": "Unknown",
            "2": "Good",
            "3": "Overheat",
            "4": "Dead",
            "5": "Over voltage",
            "6": "Unspecified failure",
            "7": "Cold",
        }.get(value, value)
    if field == "source":
        return {
            "0": "Battery",
            "1": "AC",
            "2": "USB",
            "4": "Wireless",
        }.get(value, value)
    return value
