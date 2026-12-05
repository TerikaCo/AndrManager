from __future__ import annotations

from adb.manager import ADBManager


DEVICE_PROPERTIES = {
    "manufacturer": "ro.product.manufacturer",
    "model": "ro.product.model",
    "codename": "ro.product.device",
    "product": "ro.product.name",
    "android_release": "ro.build.version.release",
    "sdk": "ro.build.version.sdk",
    "fingerprint": "ro.build.fingerprint",
    "security_patch": "ro.build.version.security_patch",
    "cpu_abi": "ro.product.cpu.abi",
    "hardware": "ro.hardware",
    "kernel": "uname -r",
}


def collect_device_info(manager: ADBManager, serial: str) -> dict[str, str | None]:
    info: dict[str, str | None] = {}
    for name, prop in DEVICE_PROPERTIES.items():
        if prop.startswith("uname"):
            result = manager.shell(serial, prop.split())
        else:
            result = manager.shell(serial, ["getprop", prop])
        info[name] = result.stdout.strip() if result.ok and result.stdout.strip() else None

    for label, command in (
        ("screen_size", ["wm", "size"]),
        ("screen_density", ["wm", "density"]),
        ("uptime", ["uptime", "-p"]),
        ("selinux", ["getenforce"]),
    ):
        result = manager.shell(serial, command)
        info[label] = result.stdout.strip() if result.ok and result.stdout.strip() else None
    return info
