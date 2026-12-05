from __future__ import annotations

import time
from pathlib import Path
from concurrent.futures import Future

from adb.manager import ADBManager
from adb.device import collect_device_info
from monitoring.collector import Collector
from adb.shell import InteractiveShell
from core.state import ConnectionState
from core.scheduler import Scheduler
from core.environment import detect_environment, missing_dependencies
from core.logger import configure_logging
from core.settings import Settings
from core.state import AppState
from ui.engine import PygameEngine
from ui.layout import build_layout
from ui.renderer import Renderer
from ui.theme import theme_from_config


class Application:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or Path(__file__).resolve().parent.parent
        self.settings = Settings(self.root / "config.json")
        self.settings.load()
        self.environment = detect_environment()
        self.state = AppState(diagnostic_error="\n".join(missing_dependencies(self.environment)) or None)
        self.logger = configure_logging(self.root / "data" / "logs")
        self.engine = PygameEngine(self.settings, self.environment)
        self.adb = ADBManager(self.environment.adb_path)
        self.scheduler = Scheduler()
        self._poll_future: Future | None = None
        self._last_poll = 0.0
        self._collector: Collector | None = None
        self._collectors: dict[str, Collector] = {}
        self._shell: InteractiveShell | None = None
        self._terminal_input = ""
        self._terminal_lines: list[str] = []

    def run(self) -> int:
        self.logger.info(
            "ANDROID-DEX Phase 1 starting (Termux=%s, Pygame=%s)",
            self.environment.termux,
            self.environment.pygame_available,
        )
        if getattr(self.settings, "load_error", None):
            self.logger.warning("Configuration fallback used: %s", self.settings.load_error)

        if not self.engine.initialize():
            print("ANDROID-DEX Phase 1 cannot start because Pygame is unavailable.")
            print("Missing dependencies:")
            for item in missing_dependencies(self.environment):
                print(f"  - {item}")
            print(f"Install with: {self.root / 'install.sh'}")
            return 2

        theme = theme_from_config(self.settings.data)
        pygame = self.engine._pygame
        renderer = Renderer(pygame, self.engine._screen, self.engine._fonts, theme)
        self.engine.running = True

        while self.engine.running:
            events = self.engine.poll_events()
            self._handle_terminal_events(events)
            if not self.engine.running:
                break
            frame = self.engine.frame()
            self._poll_devices(frame.elapsed)
            self._drain_shell_output()
            width, height = self.engine._screen.get_size()
            layout = build_layout(width, height)
            renderer.render(layout, frame.elapsed, self.environment, self.state)
            pygame.display.flip()

        self.engine.quit()
        self.scheduler.shutdown(wait=False)
        self.logger.info("ANDROID-DEX stopped")
        return 0

    def _drain_shell_output(self) -> None:
        if not self._shell or not self._shell.running:
            return
        while True:
            try:
                line = self._shell.output.get_nowait()
            except Exception:
                break
            self._terminal_lines.append(line)
            self._terminal_lines = self._terminal_lines[-500:]
        self.state.extra["terminal_lines"] = self._terminal_lines

    def _poll_devices(self, elapsed: float) -> None:
        self._last_poll += elapsed
        if self._poll_future is not None:
            if not self._poll_future.done():
                return
            try:
                payload = self._poll_future.result()
                self._apply_poll_result(payload)
            except Exception as exc:
                self.state.connection = ConnectionState.ERROR
                self.logger.warning("ADB polling failed: %s", exc)
            finally:
                self._poll_future = None

        if self._last_poll < 2.0:
            return
        self._last_poll = 0.0
        self._poll_future = self.scheduler.submit(self._collect_real_state)

    def _collect_real_state(self) -> dict:
        if not self.adb.adb_path:
            return {"devices": [], "error": "ADB executable unavailable"}
        try:
            result = self.adb.start_server(timeout=5)
            if not result.ok:
                return {"devices": [], "error": result.stderr or "ADB server failed"}
            devices = self.adb.devices()
            connected = next((device for device in devices if device.state == "device"), None)
            if connected is None:
                return {"devices": devices, "error": None}
            collector = self._collectors.get(connected.serial)
            if collector is None:
                collector = Collector(self.adb, connected.serial)
                self._collectors[connected.serial] = collector
            info = collect_device_info(self.adb, connected.serial)
            cpu = collector.cpu()
            memory = collector.memory()
            battery = collector.battery()
            network = collector.network()
            return {
                "devices": devices,
                "selected": connected.serial,
                "info": info,
                "cpu": cpu,
                "memory": memory,
                "battery": battery,
                "network": network,
                "error": None,
            }
        except Exception as exc:
            return {"devices": [], "error": str(exc)}

    def _apply_poll_result(self, payload: dict) -> None:
        devices = payload.get("devices", [])
        if payload.get("error"):
            self.state.connection = ConnectionState.ERROR
            self.state.diagnostic_error = payload["error"]
        elif payload.get("selected"):
            self.state.connection = ConnectionState.CONNECTED
            self.state.selected_device = payload["selected"]
            self.state.diagnostic_error = None
        elif devices:
            self.state.connection = ConnectionState.UNAUTHORIZED
        else:
            self.state.connection = ConnectionState.DISCONNECTED

        self.state.extra["devices"] = devices
        if "info" in payload:
            self.state.extra["info"] = payload["info"]
        if "cpu" in payload:
            self.state.extra["cpu"] = payload["cpu"]
        if "memory" in payload:
            self.state.extra["memory"] = payload["memory"]
        if "battery" in payload:
            self.state.extra["battery"] = payload["battery"]
        if "network" in payload:
            self.state.extra["network"] = payload["network"]

        selected = payload.get("selected")
        if selected and (
            self._shell is None
            or self._shell.serial != selected
        ):
            if self._shell:
                self._shell.stop()
            self._shell = InteractiveShell(self.adb.require_adb(), selected)
            if not self._shell.start():
                self.state.extra["shell_error"] = "Interactive ADB shell could not start"
            else:
                self.state.extra["shell_error"] = None

        if self._shell and self._shell.running:
            while True:
                try:
                    line = self._shell.output.get_nowait()
                except Exception:
                    break
                self._terminal_lines.append(line)
                self._terminal_lines = self._terminal_lines[-500:]
            self.state.extra["terminal_lines"] = self._terminal_lines

    def _handle_terminal_events(self, events: list[object]) -> None:
        pygame = self.engine._pygame
        if not pygame:
            return
        changed = False
        for event in events:
            if event.type != pygame.KEYDOWN:
                continue
            if event.key == pygame.K_BACKSPACE:
                self._terminal_input = self._terminal_input[:-1]
                changed = True
            elif event.key == pygame.K_RETURN:
                command = self._terminal_input.strip()
                self._terminal_input = ""
                if command:
                    self._terminal_lines.append(f"device:/ $ {command}")
                    if self._shell:
                        if not self._shell.execute(command):
                            self._terminal_lines.append("Shell unavailable or disconnected")
                    else:
                        self._terminal_lines.append("No connected device")
                    self._terminal_lines = self._terminal_lines[-500:]
                    self.state.extra["terminal_lines"] = self._terminal_lines
            elif event.key == pygame.K_c and event.mod & pygame.KMOD_CTRL:
                if self._shell:
                    self._shell.interrupt()
            elif event.key == pygame.K_l and event.mod & pygame.KMOD_CTRL:
                self._terminal_lines.clear()
                self.state.extra["terminal_lines"] = self._terminal_lines
            elif event.unicode and event.key not in (pygame.K_TAB,):
                if not (event.mod & pygame.KMOD_CTRL):
                    self._terminal_input += event.unicode
                    changed = True
        if changed:
            self.state.extra["terminal_input"] = self._terminal_input
