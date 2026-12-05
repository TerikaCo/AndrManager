from __future__ import annotations

import re


def parse_thermal_dump(text: str) -> list[dict[str, str | float]]:
    readings: list[dict[str, str | float]] = []
    current_name: str | None = None
    for line in text.splitlines():
        stripped = line.strip()
        if "ThermalStatus" in stripped:
            continue
        tab_fields = stripped.split("\t")
        if len(tab_fields) == 2:
            name = tab_fields[0].strip()
            try:
                temperature = float(tab_fields[1].strip())
                if name and name.lower() not in ("name", "sensor"):
                    readings.append({"name": name, "temperature_c": temperature})
                    continue
            except ValueError:
                pass
        name_match = re.match(r"(?:- )?([A-Za-z0-9_.-]+):", stripped)
        if name_match:
            current_name = name_match.group(1)
        temp_match = re.search(r"(-?\d+(?:\.\d+)?)", stripped)
        if current_name and temp_match and ("temp" in stripped.lower() or "celsius" in stripped.lower()):
            readings.append({"name": current_name, "temperature_c": float(temp_match.group(1))})
    return readings
