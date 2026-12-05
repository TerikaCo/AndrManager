from __future__ import annotations

from dataclasses import dataclass

from adb.manager import ADBManager


@dataclass(frozen=True)
class PackageInfo:
    name: str


def list_packages(manager: ADBManager, serial: str, filter_text: str = "") -> list[PackageInfo]:
    result = manager.shell(serial, ["pm", "list", "packages"])
    if not result.ok:
        return []
    needle = filter_text.lower()
    packages: list[PackageInfo] = []
    for line in result.stdout.splitlines():
        if not line.startswith("package:"):
            continue
        name = line.split(":", 1)[1].strip()
        if not needle or needle in name.lower():
            packages.append(PackageInfo(name))
    return packages


def package_force_stop(manager: ADBManager, serial: str, package: str) -> tuple[bool, str]:
    if not package or package.startswith("-") or any(char.isspace() for char in package):
        return False, "Invalid package name"
    result = manager.shell(serial, ["am", "force-stop", package])
    if result.ok:
        return True, result.stdout.strip() or "Force-stop command completed"
    return False, result.stderr or "Force-stop command was denied or failed"
