from __future__ import annotations


def parse_df(text: str) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    lines = text.strip().splitlines()
    if not lines:
        return entries
    for line in lines[1:]:
        fields = line.split()
        if len(fields) >= 6:
            entries.append({
                "filesystem": fields[0],
                "size": fields[1],
                "used": fields[2],
                "available": fields[3],
                "use_percent": fields[4],
                "mounted_on": " ".join(fields[5:]),
            })
    return entries
