from __future__ import annotations

import math
from typing import Iterable

from core.environment import EnvironmentReport, missing_dependencies
from core.state import AppState
from ui.layout import DashboardLayout, Rect
from ui.theme import Theme
from ui.widgets.graph import draw_history


class Renderer:
    def __init__(self, pygame_module, screen, fonts: dict, theme: Theme) -> None:
        self.pygame = pygame_module
        self.screen = screen
        self.fonts = fonts
        self.theme = theme
        self.scan_offset = 0.0

    def _color(self, value: str) -> tuple[int, int, int]:
        return self.theme.rgb(value)

    def _text(self, text: str, position: tuple[int, int], font: str = "body", color: str | None = None) -> None:
        font_object = self.fonts[font]
        surface = font_object.render(text, True, self._color(color or self.theme.text))
        self.screen.blit(surface, position)

    def _panel(self, rect: Rect, title: str, identifier: str, live: bool = False) -> None:
        self.pygame.draw.rect(
            self.screen,
            self._color(self.theme.panel),
            (rect.x, rect.y, rect.width, rect.height),
        )
        self.pygame.draw.rect(
            self.screen,
            self._color(self.theme.grid),
            (rect.x, rect.y, rect.width, rect.height),
            1,
        )
        self._text(title, (rect.x + 10, rect.y + 8), "panel", self.theme.primary)
        self._text(identifier, (rect.x + rect.width - 48, rect.y + 10), "small", self.theme.muted)
        status_color = self.theme.success if live else self.theme.muted
        self.pygame.draw.circle(
            self.screen,
            self._color(status_color),
            (rect.x + 8, rect.y + rect.height - 9),
            3,
        )

    def render(
        self,
        layout: DashboardLayout,
        elapsed: float,
        environment: EnvironmentReport,
        state: AppState,
    ) -> None:
        width, height = self.screen.get_size()
        self.screen.fill(self._color(self.theme.background))
        self._draw_background(width, height, elapsed)

        self._draw_header(layout.header, environment, state)
        self._panel(layout.left, "DEVICE / TELEMETRY", "P-01")
        self._draw_left(layout.left, state)
        self._panel(layout.mirror, "DEVICE SCREEN", "P-02", False)
        self._draw_mirror_placeholder(layout.mirror)
        self._panel(layout.right, "PROCESS / STATUS", "P-03")
        self._draw_right(layout.right, state)
        self._panel(
            layout.terminal,
            "ADB TERMINAL",
            "P-04",
            bool(state.selected_device and not state.extra.get("shell_error")),
        )
        self._draw_terminal(layout.terminal, state)
        self._draw_footer(layout.footer, environment, state)
        active = state.extra.get("active_panel", "overview")
        if active != "overview":
            self._draw_active_panel(layout.mirror, state, active)

    def _draw_background(self, width: int, height: int, elapsed: float) -> None:
        grid = 32
        grid_color = self._color(self.theme.grid)
        for x in range(0, width, grid):
            self.pygame.draw.line(self.screen, grid_color, (x, 0), (x, height), 1)
        for y in range(0, height, grid):
            self.pygame.draw.line(self.screen, grid_color, (0, y), (width, y), 1)

        self.scan_offset = (self.scan_offset + elapsed * 18.0) % max(height, 1)
        scan_y = int(self.scan_offset)
        scan = (*self._color(self.theme.primary), 18)
        scan_surface = self.pygame.Surface((width, 1), self.pygame.SRCALPHA)
        scan_surface.fill(scan)
        self.screen.blit(scan_surface, (0, scan_y))

    def _draw_header(self, rect: Rect, environment: EnvironmentReport, state: AppState) -> None:
        self.pygame.draw.rect(
            self.screen,
            self._color(self.theme.panel_alt),
            (rect.x, rect.y, rect.width, rect.height),
        )
        self.pygame.draw.rect(
            self.screen,
            self._color(self.theme.grid),
            (rect.x, rect.y, rect.width, rect.height),
            1,
        )
        self._text("ANDROID-DEX", (rect.x + 12, rect.y + 10), "title", self.theme.primary)
        self._text(
            "ENV " + ("TERMUX" if environment.termux else "ANDROID" if environment.android else "DESKTOP"),
            (rect.x + rect.width * 0.42, rect.y + 14),
            "small",
            self.theme.success,
        )
        self._text("ADB " + ("READY" if environment.adb_path else "UNAVAILABLE"),
                  (rect.x + rect.width * 0.60, rect.y + 14),
                  "small",
                  self.theme.success if environment.adb_path else self.theme.error)
        device_label = state.selected_device or "NO DEVICE"
        self._text(device_label,
                   (rect.x + rect.width * 0.76, rect.y + 14),
                   "small",
                   self.theme.success if state.selected_device else self.theme.warning)

    def _draw_left(self, rect: Rect, state: AppState) -> None:
        inner = rect.inset(10)
        info = state.extra.get("info", {})
        memory = state.extra.get("memory") or {}
        battery = state.extra.get("battery") or {}
        ram_text = "N/A"
        if memory.get("used_percent") is not None:
            ram_text = f"{memory['used_percent']:.1f}%"
        battery_text = "N/A"
        if battery.get("level") is not None:
            battery_text = f"{battery['level']}%"
        rows = [
            ("MODEL", str(info.get("model") or "N/A")),
            ("ANDROID", str(info.get("android_release") or "N/A")),
            ("SDK", str(info.get("sdk") or "N/A")),
            ("CPU", f"{state.extra['cpu']:.1f}%" if state.extra.get("cpu") is not None else "N/A"),
            ("RAM", ram_text),
            ("BATTERY", battery_text),
        ]
        y = inner.y + 36
        for label, value in rows:
            self._text(label, (inner.x, y), "small", self.theme.muted)
            self._text(value, (inner.x, y + 14), "body", self.theme.text)
            y += 54

    def _draw_mirror_placeholder(self, rect: Rect) -> None:
        inner = rect.inset(18)
        cx = inner.x + inner.width // 2
        cy = inner.y + inner.height // 2
        self.pygame.draw.rect(
            self.screen,
            self._color(self.theme.panel_alt),
            (inner.x, inner.y, inner.width, inner.height),
            1,
        )
        self._text("AWAITING DEVICE CONNECTION", (cx - 105, cy - 8), "body", self.theme.muted)
        self._text("Live decoder not started", (cx - 79, cy + 14), "small", self.theme.muted)

    def _draw_right(self, rect: Rect, state: AppState) -> None:
        inner = rect.inset(10)
        devices = state.extra.get("devices", [])
        self._text("DEVICE TABLE", (inner.x, inner.y + 36), "small", self.theme.muted)
        if devices:
            for index, device in enumerate(devices[:4]):
                label = f"{device.serial} [{device.state}]"
                self._text(label, (inner.x, inner.y + 58 + index * 20), "small",
                           self.theme.success if device.state == "device" else self.theme.warning)
        else:
            self._text("No devices detected", (inner.x, inner.y + 58), "body", self.theme.muted)
        self._text("CONNECTION", (inner.x, inner.y + 110), "small", self.theme.muted)
        self._text(state.connection.value, (inner.x, inner.y + 132), "body",
                   self.theme.success if state.connection.value == "CONNECTED" else self.theme.error)
        self._text("ENVIRONMENT", (inner.x, inner.y + 184), "small", self.theme.muted)
        self._text("Pygame 2D shell", (inner.x, inner.y + 206), "body", self.theme.text)

    def _draw_terminal(self, rect: Rect, state: AppState) -> None:
        inner = rect.inset(12)
        y = inner.y + 34
        lines = state.extra.get("terminal_lines", [])
        for index, line in enumerate(lines[-3:]):
            self._text(str(line), (inner.x, y + index * 18), "small", self.theme.text)
        if state.extra.get("shell_error"):
            self._text(str(state.extra["shell_error"]), (inner.x, y), "small", self.theme.error)
        prompt = f"{state.selected_device or 'device'}:/ $ " if state.selected_device else "device:/ $ "
        terminal_input = str(state.extra.get("terminal_input", ""))
        self._text(prompt + terminal_input, (inner.x, inner.y + rect.height - 24), "body", self.theme.primary)

    def _draw_active_panel(self, rect: Rect, state: AppState, active: str) -> None:
        inner = rect.inset(18)
        self.pygame.draw.rect(
            self.screen,
            self._color(self.theme.panel_alt),
            (inner.x, inner.y, inner.width, inner.height),
        )
        self.pygame.draw.rect(
            self.screen,
            self._color(self.theme.primary),
            (inner.x, inner.y, inner.width, inner.height),
            1,
        )
        title = active.upper().replace("_", " ")
        self._text(title, (inner.x + 10, inner.y + 10), "panel", self.theme.primary)
        y = inner.y + 38

        if active == "device":
            info = state.extra.get("info", {})
            for label, key in (
                ("Manufacturer", "manufacturer"), ("Model", "model"), ("Codename", "codename"),
                ("Product", "product"), ("Android", "android_release"), ("SDK", "sdk"),
                ("Fingerprint", "fingerprint"), ("Security patch", "security_patch"),
                ("CPU ABI", "cpu_abi"), ("Hardware", "hardware"), ("Kernel", "kernel"),
                ("Screen", "screen_size"), ("Density", "screen_density"), ("Uptime", "uptime"),
                ("SELinux", "selinux"),
            ):
                value = str(info.get(key) or "N/A")
                self._text(f"{label}: {value}", (inner.x + 10, y), "small", self.theme.text)
                y += 18

        elif active == "processes":
            processes = state.extra.get("processes_filtered", state.extra.get("processes", []))
            process_filter = state.extra.get("process_filter", "")
            process_sort = state.extra.get("process_sort", "pid")
            self._text(f"{len(processes)} processes | / filter | S sort: {process_sort}", (inner.x + 10, y), "small", self.theme.success)
            y += 16
            if process_filter:
                self._text("Filter: " + process_filter, (inner.x + 10, y), "small", self.theme.primary)
            y += 22
            for process in processes[:12]:
                self._text(f"{process.pid:<7} {process.user:<10} {process.name}", (inner.x + 10, y), "small", self.theme.text)
                y += 16

        elif active == "filesystem":
            entries = state.extra.get("filesystem", [])
            error = state.extra.get("filesystem_error")
            path = state.extra.get("filesystem_path", "/sdcard")
            self._text(path, (inner.x + 10, y), "small", self.theme.primary)
            y += 18
            self._text("Enter: open | D: download | U: upload ~/Downloads", (inner.x + 10, y), "small", self.theme.warning)
            y += 18
            if error:
                self._text(error, (inner.x + 10, y), "small", self.theme.error)
                y += 18
            selected_index = state.extra.get("filesystem_index", 0)
            for index, entry in enumerate(entries[:20]):
                marker = "/" if entry.is_directory else ""
                color = self.theme.primary if index == selected_index else self.theme.text
                self._text(f"{entry.permissions} {entry.size:>8} {entry.name}{marker}",
                           (inner.x + 10, y), "small", color)
                y += 16
            filesystem_action = state.extra.get("filesystem_action")
            if filesystem_action:
                y += 8
                self._text(str(filesystem_action), (inner.x + 10, y), "small", self.theme.success)

        elif active == "network":
            network = state.extra.get("network", {})
            if not network:
                self._text("No network counters received", (inner.x + 10, y), "small", self.theme.warning)
            for name, values in list(network.items())[:8]:
                down = values["download_bps"] / 1024
                up = values["upload_bps"] / 1024
                self._text(f"{name}: DOWN {down:.1f} KiB/s  UP {up:.1f} KiB/s",
                           (inner.x + 10, y), "small", self.theme.text)
                y += 18
            graph_y = max(inner.y + inner.height - 80, y)
            graph_width = max(20, (inner.width - 30) // 2)
            draw_history(
                self.pygame, self.screen, self.theme,
                Rect(inner.x + 10, graph_y, graph_width, 60),
                state.extra.get("network_download_history", []),
                self.theme.primary,
                minimum=0.0,
                maximum=max(1.0, max(state.extra.get("network_download_history", [1.0]))),
            )
            draw_history(
                self.pygame, self.screen, self.theme,
                Rect(inner.x + 20 + graph_width, graph_y, graph_width, 60),
                state.extra.get("network_upload_history", []),
                self.theme.secondary,
                minimum=0.0,
                maximum=max(1.0, max(state.extra.get("network_upload_history", [1.0]))),
            )

        elif active == "battery":
            battery = state.extra.get("battery") or {}
            for label, key in (
                ("Level", "level"), ("Status", "status"), ("Temperature C", "temperature_c"),
                ("Voltage mV", "voltage_mv"), ("Health", "health"),
                ("Technology", "technology"), ("Power source", "source"),
            ):
                self._text(f"{label}: {battery.get(key, 'N/A')}", (inner.x + 10, y), "small", self.theme.text)
                y += 18
            thermal = state.extra.get("thermal", [])
            y += 8
            self._text("THERMAL", (inner.x + 10, y), "small", self.theme.muted)
            y += 18
            if not thermal:
                self._text("Thermal sensors unavailable", (inner.x + 10, y), "small", self.theme.warning)
            for sensor in thermal[:8]:
                self._text(f"{sensor['name']}: {sensor['temperature_c']:.1f} C",
                           (inner.x + 10, y), "small", self.theme.text)
                y += 16
            graph_y = max(inner.y + inner.height - 80, y)
            draw_history(
                self.pygame, self.screen, self.theme,
                Rect(inner.x + 10, graph_y, inner.width - 20, 60),
                state.extra.get("battery_history", []),
                self.theme.success,
                minimum=0.0,
                maximum=100.0,
            )

        elif active == "packages":
            packages = state.extra.get("packages", [])
            package_filter = state.extra.get("package_filter", "")
            self._text("Filter: " + package_filter, (inner.x + 10, y), "small", self.theme.primary)
            y += 18
            self._text("Type filter | Enter details | L launch | K force-stop", (inner.x + 10, y), "small", self.theme.warning)
            y += 22
            for package in packages[:20]:
                self._text(package.name, (inner.x + 10, y), "small", self.theme.text)
                y += 16
            action = state.extra.get("package_action")
            if action:
                y += 8
                self._text(str(action), (inner.x + 10, y), "small", self.theme.success)
            detail = state.extra.get("package_detail")
            if detail:
                y += 8
                name, lines = detail
                self._text("DETAIL: " + name, (inner.x + 10, y), "small", self.theme.primary)
                y += 16
                for line in lines[:5]:
                    self._text(str(line)[:90], (inner.x + 10, y), "small", self.theme.text)
                    y += 14

        elif active == "mirror":
            scrcpy = getattr(state, "scrcpy_available", False)
            status = state.extra.get("mirroring_status", "UNAVAILABLE")
            self._text("SCRCPY MIRROR: " + status, (inner.x + 10, y), "small", self.theme.warning)
            y += 20
            self._text("Live decoding is not claimed until real-device validation.", (inner.x + 10, y), "small", self.theme.text)
            y += 20
            self._text("See MIRRORING_FEASIBILITY.md", (inner.x + 10, y), "small", self.theme.primary)

        elif active == "settings":
            self._text("F11: Fullscreen", (inner.x + 10, y), "small", self.theme.text)
            y += 18
            self._text("Ctrl+L: Clear terminal", (inner.x + 10, y), "small", self.theme.text)
            y += 18
            self._text("Ctrl+Q: Quit", (inner.x + 10, y), "small", self.theme.text)
            y += 18
            self._text("Ctrl+Tab: Next connected device", (inner.x + 10, y), "small", self.theme.text)
            y += 18
            self._text("P: Pair wireless device | K: Auto-connect", (inner.x + 10, y), "small", self.theme.primary)
            y += 18
            pairing_prompt = state.extra.get("pairing_prompt")
            if pairing_prompt:
                self._text(str(pairing_prompt), (inner.x + 10, y), "small", self.theme.warning)
                y += 18
                self._text(str(state.extra.get("pairing_input", "")), (inner.x + 10, y), "small", self.theme.text)
            y += 18
            pairing_result = state.extra.get("pairing_result")
            if pairing_result:
                self._text(str(pairing_result), (inner.x + 10, y), "small", self.theme.success)
            y += 18
            auto_result = state.extra.get("wireless_auto_result")
            if auto_result:
                successes = auto_result.get("successes", [])
                failures = auto_result.get("failures", [])
                self._text(
                    f"Auto-connect: {len(successes)} connected, {len(failures)} candidates",
                    (inner.x + 10, y),
                    "small",
                    self.theme.success if successes else self.theme.warning,
                )

        elif active == "terminal":
            self._text("ADB shell active in the bottom panel", (inner.x + 10, y), "small", self.theme.text)

        if active in ("overview", "processes", "network", "battery"):
            graph_y = max(inner.y + inner.height - 90, y)
            graph_width = max(20, (inner.width - 30) // 2)
            draw_history(
                self.pygame,
                self.screen,
                self.theme,
                Rect(inner.x + 10, graph_y, graph_width, 70),
                state.extra.get("cpu_history", []),
                self.theme.primary,
            )
            draw_history(
                self.pygame,
                self.screen,
                self.theme,
                Rect(inner.x + 20 + graph_width, graph_y, graph_width, 70),
                state.extra.get("ram_history", []),
                self.theme.secondary,
            )

    def _draw_footer(self, rect: Rect, environment: EnvironmentReport, state: AppState) -> None:
        self.pygame.draw.rect(
            self.screen,
            self._color(self.theme.panel_alt),
            (rect.x, rect.y, rect.width, rect.height),
        )
        self.pygame.draw.rect(
            self.screen,
            self._color(self.theme.grid),
            (rect.x, rect.y, rect.width, rect.height),
            1,
        )
        missing = missing_dependencies(environment)
        status = " | ".join(missing) if missing else "All Phase 1 dependencies detected"
        self._text(status, (rect.x + 10, rect.y + 9), "small",
                   self.theme.warning if missing else self.theme.success)
