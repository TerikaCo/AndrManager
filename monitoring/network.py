from __future__ import annotations


def parse_proc_net_dev(text: str) -> dict[str, dict[str, int]]:
    interfaces: dict[str, dict[str, int]] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        name, counters = line.split(":", 1)
        name = name.strip()
        values = counters.split()
        if len(values) < 16:
            continue
        interfaces[name] = {
            "rx_bytes": int(values[0]),
            "rx_packets": int(values[1]),
            "tx_bytes": int(values[8]),
            "tx_packets": int(values[9]),
        }
    return interfaces


def calculate_speeds(previous: dict[str, dict[str, int]],
                     current: dict[str, dict[str, int]],
                     elapsed_seconds: float) -> dict[str, dict[str, float]]:
    if elapsed_seconds <= 0:
        return {}
    result: dict[str, dict[str, float]] = {}
    for name, now in current.items():
        before = previous.get(name)
        if not before:
            continue
        result[name] = {
            "download_bps": max(0, now["rx_bytes"] - before["rx_bytes"]) / elapsed_seconds,
            "upload_bps": max(0, now["tx_bytes"] - before["tx_bytes"]) / elapsed_seconds,
        }
    return result
