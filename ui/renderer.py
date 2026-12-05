from __future__ import annotations

import math
from typing import Iterable

from core.environment import EnvironmentReport, missing_dependencies
from core.state import AppState
from ui.layout import DashboardLayout, Rect
from ui.theme import Theme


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
        self._text("Mirroring starts in Phase 7", (cx - 79, cy + 14), "small", self.theme.muted)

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
