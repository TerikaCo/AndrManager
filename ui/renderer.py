from __future__ import annotations

import io
from datetime import datetime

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
        self._source_frame_bytes: bytes | None = None
        self._source_frame_surface = None
        self._scaled_frame_key: tuple[int, int] | None = None
        self._scaled_frame_surface = None

    def _color(self, value: str) -> tuple[int, int, int]:
        return self.theme.rgb(value)

    def _text(self, text: str, position: tuple[int, int], font: str = "body", color: str | None = None) -> None:
        font_object = self.fonts[font]
        surface = font_object.render(str(text), True, self._color(color or self.theme.text))
        self.screen.blit(surface, (int(position[0]), int(position[1])))

    def _fit_text(self, text: str, x: int, y: int, max_width: int, font: str = "body",
                  color: str | None = None) -> None:
        font_object = self.fonts[font]
        original = str(text)
        fitted = original
        while fitted and font_object.size(fitted)[0] > max_width:
            fitted = fitted[:-1]
        if fitted != original and len(fitted) > 3:
            fitted = fitted[:-3] + "..."
        self._text(fitted, (x, y), font, color)

    def _bar(self, x: int, y: int, width: int, value: float | None,
             color: str, height: int = 5) -> None:
        self.pygame.draw.rect(
            self.screen, self._color(self.theme.grid), (x, y, max(1, width), height)
        )
        if value is not None and width > 0:
            amount = max(0, min(width, int(width * max(0.0, min(100.0, value)) / 100)))
            if amount:
                self.pygame.draw.rect(
                    self.screen, self._color(color), (x, y, amount, height)
                )

    def _section(self, rect: Rect, title: str, identifier: str, status: str = "IDLE") -> None:
        pygame = self.pygame
        pygame.draw.rect(self.screen, self._color(self.theme.panel), (rect.x, rect.y, rect.width, rect.height))
        pygame.draw.rect(self.screen, self._color(self.theme.grid), (rect.x, rect.y, rect.width, rect.height), 1)
        pygame.draw.line(
            self.screen,
            self._color(self.theme.primary),
            (rect.x + 1, rect.y + 1),
            (min(rect.right - 1, rect.x + 42), rect.y + 1),
            2,
        )
        self._fit_text(
            title.upper(),
            rect.x + 10,
            rect.y + 8,
            max(1, rect.width - 64),
            "panel",
            self.theme.text,
        )
        self._text(identifier, (rect.right - 42, rect.y + 9), "small", self.theme.muted)
        color = self.theme.success if status == "LIVE" else self.theme.warning if status == "WARN" else self.theme.muted
        pygame.draw.circle(self.screen, self._color(color), (rect.x + 12, rect.y + 28), 3)
        self._text(status, (rect.x + 21, rect.y + 23), "small", color)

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
        self._section(layout.left, "Device telemetry", "01", "LIVE" if state.selected_device else "IDLE")
        self._draw_left(layout.left, state)
        self._section(
            layout.mirror,
            "Device screen",
            "02",
            "LIVE" if state.extra.get("screenshot") else "WARN" if state.extra.get("screenshot_error") else "IDLE",
        )
        self._draw_mirror_placeholder(layout.mirror, state)
        self._section(layout.right, "Processes / links", "03", "LIVE" if state.selected_device else "IDLE")
        self._draw_right(layout.right, state)
        self._section(layout.terminal, "ADB terminal", "04",
                      "LIVE" if state.selected_device and not state.extra.get("shell_error") else "IDLE")
        self._draw_terminal(layout.terminal, state)
        self._draw_footer(layout.footer, environment, state, elapsed)
        active = state.extra.get("active_panel", "overview")
        if active != "overview":
            self._draw_active_panel(layout.mirror, state, active)

    def _draw_background(self, width: int, height: int, elapsed: float) -> None:
        grid = 40
        grid_color = self._color(self.theme.grid)
        for x in range(0, width, grid):
            self.pygame.draw.line(self.screen, grid_color, (x, 0), (x, height), 1)
        for y in range(0, height, grid):
            self.pygame.draw.line(self.screen, grid_color, (0, y), (width, y), 1)

        self.scan_offset = (self.scan_offset + elapsed * 18.0) % max(height, 1)
        scan_y = int(self.scan_offset)
        scan = (*self._color(self.theme.primary), 14)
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
        compact = rect.width < 600
        self._text("DEX" if compact else "ANDROID", (rect.x + 12, rect.y + 5), "title", self.theme.primary)
        self._text("DEX // DEVICE CONSOLE", (rect.x + 13, rect.y + 29), "small", self.theme.muted)
        env_name = "TERMUX" if environment.termux else "ANDROID" if environment.android else "DESKTOP"
        adb_ready = bool(environment.adb_path)
        if compact:
            self._text("LINK " + state.connection.value,
                       (rect.x + rect.width * 0.52, rect.y + 14), "small",
                       self.theme.success if state.selected_device else self.theme.warning)
            self._text("ADB " + ("OK" if adb_ready else "OFF"),
                       (rect.x + rect.width * 0.77, rect.y + 14), "small",
                       self.theme.success if adb_ready else self.theme.error)
        else:
            self._text("HOST  " + env_name, (rect.x + rect.width * 0.37, rect.y + 14), "small", self.theme.secondary)
            self._text("ADB  " + ("READY" if adb_ready else "NOT FOUND"),
                      (rect.x + rect.width * 0.53, rect.y + 14), "small",
                      self.theme.success if adb_ready else self.theme.error)
            self._text("LINK  " + state.connection.value,
                       (rect.x + rect.width * 0.68, rect.y + 14), "small",
                       self.theme.success if state.selected_device else self.theme.warning)
        device_label = state.selected_device or "NO DEVICE"
        self._fit_text(device_label, rect.x + rect.width * (0.67 if compact else 0.80), rect.y + 29,
                       int(rect.width * (0.30 if compact else 0.12)), "small",
                       self.theme.success if state.selected_device else self.theme.warning)
        if rect.width > 1200:
            self._text(datetime.now().strftime("%H:%M:%S"), (rect.right - 72, rect.y + 8), "body", self.theme.text)

    def _draw_left(self, rect: Rect, state: AppState) -> None:
        inner = rect.inset(10)
        info = state.extra.get("info", {})
        memory = state.extra.get("memory") or {}
        battery = state.extra.get("battery") or {}
        cpu = state.extra.get("cpu")
        ram = memory.get("used_percent")
        charge = battery.get("level")
        available = int(memory["available_kb"]) if memory.get("available_kb") is not None else None
        total = int(memory["total_kb"]) if memory.get("total_kb") is not None else None
        device_name = info.get("model") or state.selected_device or "No device selected"
        self._fit_text(device_name, inner.x, inner.y + 42, inner.width, "panel", self.theme.text)
        self._text(
            f"ANDROID {info.get('android_release') or '—'}  /  SDK {info.get('sdk') or '—'}",
            (inner.x, inner.y + 62),
            "small",
            self.theme.muted,
        )
        if rect.height < 190:
            compact_measures = [
                ("CPU", cpu, f"{cpu:.0f}%" if cpu is not None else "—", self.theme.primary),
                ("RAM", ram, f"{ram:.0f}%" if ram is not None else "—", self.theme.secondary),
                ("BATTERY", charge, f"{charge}%" if charge is not None else "—", self.theme.success),
            ]
            column_width = max(1, inner.width // len(compact_measures) - 8)
            for index, (label, value, display, color) in enumerate(compact_measures):
                x = inner.x + index * (inner.width // len(compact_measures))
                self._text(label, (x, inner.y + 80), "small", self.theme.muted)
                self._text(display, (x, inner.y + 94), "body", color)
                self._bar(x, inner.y + 110, column_width, value, color, 4)
            return
        self.pygame.draw.line(
            self.screen, self._color(self.theme.grid),
            (inner.x, inner.y + 82), (inner.right, inner.y + 82), 1,
        )
        measures = [
            ("CPU LOAD", cpu, f"{cpu:.0f}%" if cpu is not None else "—", self.theme.primary),
            ("MEMORY", ram, f"{ram:.0f}%" if ram is not None else "—", self.theme.secondary),
            ("BATTERY", charge, f"{charge}%" if charge is not None else "—", self.theme.success),
        ]
        y = inner.y + 94
        for label, value, display, color in measures:
            self._text(label, (inner.x, y), "small", self.theme.muted)
            self._text(display, (inner.right - 45, y - 2), "body", color)
            self._bar(inner.x, y + 18, inner.width, value, color, 5)
            y += 38
        if available is not None and total:
            self._text(
                f"AVAILABLE {available / 1024:.0f} / {total / 1024:.0f} MiB",
                (inner.x, y + 2), "small", self.theme.muted,
            )
        if rect.height > 290:
            self._text("DEVICE ID", (inner.x, y + 29), "small", self.theme.muted)
            self._fit_text(state.selected_device or "—", inner.x, y + 45, inner.width, "small", self.theme.text)
            self._text(f"CPU HISTORY  {len(state.extra.get('cpu_history', []))} samples",
                       (inner.x, y + 69), "small", self.theme.muted)
            self._text(f"RAM HISTORY  {len(state.extra.get('ram_history', []))} samples",
                       (inner.x, y + 85), "small", self.theme.muted)

    def _draw_mirror_placeholder(self, rect: Rect, state: AppState) -> None:
        inner = rect.inset(12)
        available_h = max(1, inner.height - 38)
        screen_bytes = state.extra.get("screenshot")
        if screen_bytes:
            try:
                if screen_bytes != self._source_frame_bytes:
                    self._source_frame_surface = self.pygame.image.load(
                        io.BytesIO(screen_bytes), "device-screen.png"
                    )
                    self._source_frame_bytes = screen_bytes
                    self._scaled_frame_key = None
                image = self._source_frame_surface
                source_w, source_h = image.get_size()
                scale = min(inner.width / max(source_w, 1), available_h / max(source_h, 1))
                target = (max(1, int(source_w * scale)), max(1, int(source_h * scale)))
                if target != self._scaled_frame_key:
                    self._scaled_frame_surface = self.pygame.transform.smoothscale(image, target)
                    self._scaled_frame_key = target
                image = self._scaled_frame_surface
                self.screen.blit(
                    image,
                    (inner.x + (inner.width - target[0]) // 2,
                     inner.y + 30 + (available_h - target[1]) // 2),
                )
                self._text(
                    f"DEVICE FRAME  {source_w} x {source_h}  |  ADB SCREENSHOT",
                    (inner.x, inner.y + inner.height - 16), "small", self.theme.success,
                )
                return
            except (self.pygame.error, OSError, ValueError):
                pass
        self.pygame.draw.rect(
            self.screen,
            self._color(self.theme.panel_alt),
            (inner.x, inner.y + 24, inner.width, available_h),
            1,
        )
        cx = inner.x + inner.width // 2
        cy = inner.y + 24 + available_h // 2
        error = state.extra.get("screenshot_error")
        if state.selected_device and error:
            headline = "SCREEN CAPTURE UNAVAILABLE"
            detail = str(error)
        elif state.selected_device:
            headline = "WAITING FOR DEVICE FRAME"
            detail = "Capturing real device screenshot over ADB"
        else:
            headline = "CONNECT AN ANDROID DEVICE"
            detail = "Wireless debugging or authorized USB ADB"
        self._text(headline, (max(inner.x, cx - 120), cy - 12), "panel", self.theme.warning)
        self._fit_text(detail, inner.x + 8, cy + 12, max(1, inner.width - 16), "small", self.theme.muted)
        self._text("SCREEN PREVIEW  /  ADB screencap -p",
                   (inner.x, inner.y + inner.height - 16), "small", self.theme.muted)

    def _draw_right(self, rect: Rect, state: AppState) -> None:
        inner = rect.inset(10)
        devices = state.extra.get("devices", [])
        self._text("LIVE PROCESSES", (inner.x, inner.y + 42), "small", self.theme.secondary)
        processes = state.extra.get("processes", [])
        if rect.height < 165:
            process_count = len(processes)
            self._text(f"{process_count} processes available",
                       (inner.x, inner.y + 62), "small", self.theme.text)
            if devices:
                device = next((item for item in devices if item.state == "device"), devices[0])
                self._fit_text(
                    f"{device.state.upper()}  {device.serial}",
                    inner.x, inner.y + 80, inner.width, "small",
                    self.theme.success if device.state == "device" else self.theme.warning,
                )
            else:
                self._text("Waiting for device", (inner.x, inner.y + 80), "small", self.theme.muted)
            return
        if devices:
            for index, process in enumerate(processes[:min(7, max(1, (rect.height - 155) // 17))]):
                self._fit_text(
                    f"{process.pid:<6} {process.name}",
                    inner.x, inner.y + 60 + index * 17, inner.width, "small", self.theme.text,
                )
        else:
            self._text("No connected device", (inner.x, inner.y + 62), "small", self.theme.muted)
        base_y = inner.bottom - 82
        self.pygame.draw.line(
            self.screen, self._color(self.theme.grid),
            (inner.x, base_y - 8), (inner.right, base_y - 8), 1,
        )
        self._text("CONNECTED DEVICES", (inner.x, base_y), "small", self.theme.muted)
        for index, device in enumerate(devices[:3]):
            color = self.theme.success if device.state == "device" else self.theme.warning
            self._fit_text(
                f"{device.state.upper()}  {device.serial}",
                inner.x, base_y + 17 + index * 15, inner.width, "small", color,
            )

    def _draw_terminal(self, rect: Rect, state: AppState) -> None:
        inner = rect.inset(10)
        y = inner.y + 38
        lines = state.extra.get("terminal_lines", [])
        max_rows = max(1, (inner.height - 58) // 15)
        for index, line in enumerate(lines[-max_rows:]):
            self._fit_text(str(line), inner.x, y + index * 15, inner.width, "small", self.theme.text)
        if state.extra.get("shell_error"):
            self._fit_text(str(state.extra["shell_error"]), inner.x, y, inner.width, "small", self.theme.error)
        prompt = f"{state.selected_device or 'device'}:/ $ " if state.selected_device else "device:/ $ "
        terminal_input = str(state.extra.get("terminal_input", ""))
        cursor = "_" if int(self.scan_offset * 2) % 2 == 0 else " "
        self._fit_text(prompt + terminal_input + cursor, inner.x, inner.bottom - 20,
                       inner.width, "body", self.theme.primary)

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
        old_clip = self.screen.get_clip()
        self.screen.set_clip((inner.x + 1, inner.y + 32, max(0, inner.width - 2), max(0, inner.height - 33)))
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
            filter_help = "type filter..." if state.extra.get("process_search_active") else "/ filter | "
            self._text(f"{len(processes)} processes | {filter_help}S sort: {process_sort}", (inner.x + 10, y), "small", self.theme.success)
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
        self.screen.set_clip(old_clip)

    def _draw_footer(
        self,
        rect: Rect,
        environment: EnvironmentReport,
        state: AppState,
        elapsed: float,
    ) -> None:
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
        memory = state.extra.get("memory") or {}
        network = state.extra.get("network") or {}
        down = sum(item.get("download_bps", 0.0) for item in network.values()) / 1024
        up = sum(item.get("upload_bps", 0.0) for item in network.values()) / 1024
        cpu = state.extra.get("cpu")
        ram = memory.get("used_percent")
        fps = 1.0 / elapsed if elapsed > 0 else 0
        metrics = [
            ("LINK", state.connection.value, self.theme.success if state.selected_device else self.theme.warning),
            ("FPS", f"{fps:.0f}", self.theme.text),
            ("CPU", f"{cpu:.0f}%" if cpu is not None else "—", self.theme.primary),
            ("RAM", f"{ram:.0f}%" if ram is not None else "—", self.theme.secondary),
            ("NET", f"↓{down:.0f} ↑{up:.0f} KiB/s", self.theme.text),
        ]
        gap = 8 if rect.width < 600 else 12
        cell_width = max(1, (rect.width - 20 - gap * (len(metrics) - 1)) // len(metrics))
        for index, (label, value, color) in enumerate(metrics):
            x = rect.x + 10 + index * (cell_width + gap)
            self._text(label, (x, rect.y + 4), "small", self.theme.muted)
            self._fit_text(value, x, rect.y + 15, cell_width, "small", color)
        missing = missing_dependencies(environment)
        if missing and rect.width < 600:
            self._text("ENV INCOMPLETE", (rect.right - 92, rect.y + 4), "small", self.theme.warning)
