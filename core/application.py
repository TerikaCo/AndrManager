from __future__ import annotations

import time
from pathlib import Path
from concurrent.futures import Future

from adb.manager import ADBManager
from adb.device import collect_device_info
from monitoring.collector import Collector
from adb.shell import InteractiveShell
from adb.packages import list_packages, package_force_stop
from filesystem.explorer import list_directory
from monitoring.processes import parse_ps
from monitoring.thermal import parse_thermal_dump
from monitoring.storage import parse_df
from monitoring.history import History
from adb.packages import list_packages, package_force_stop
from filesystem.explorer import list_directory
from monitoring.processes import parse_ps
from monitoring.thermal import parse_thermal_dump
from monitoring.storage import parse_df
from monitoring.history import History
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
        self._active_panel = "overview"
        self._cpu_history = History(300)
        self._ram_history = History(300)
        self._confirmation_package: str | None = None
        self.state.extra["scrcpy_available"] = bool(self.environment.scrcpy_path)
        self._active_panel = "overview"
        self._processes = []
        self._packages = []
        self._filesystem_entries = []
        self._confirmation_package: str | None = None
        self._cpu_history = History(300)
        self._ram_history = History(300)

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
            ps_result = self.adb.shell(connected.serial, ["ps", "-A"])
            processes = parse_ps(ps_result.stdout) if ps_result.ok else []
            packages = list_packages(self.adb, connected.serial)
            fs_entries, fs_error = list_directory(self.adb, connected.serial, "/sdcard")
            thermal_result = self.adb.shell(connected.serial, ["dumpsys", "thermalservice"])
            thermal = parse_thermal_dump(thermal_result.stdout) if thermal_result.ok else []
            df_result = self.adb.shell(connected.serial, ["df", "-k", "/data"])
            storage = parse_df(df_result.stdout) if df_result.ok else []
            return {
                "devices": devices,
                "selected": connected.serial,
                "info": info,
                "cpu": cpu,
                "memory": memory,
                "battery": battery,
                "network": network,
                "processes": processes,
                "packages": packages,
                "filesystem": fs_entries,
                "filesystem_error": fs_error,
                "thermal": thermal,
                "storage": storage,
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
            if self._shell:
                self._shell.stop()
                self._shell = None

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
        for key in ("processes", "packages", "filesystem", "filesystem_error", "thermal", "storage"):
            if key in payload:
                self.state.extra[key] = payload[key]
        if payload.get("cpu") is not None:
            self._cpu_history.append(float(payload["cpu"]))
            self.state.extra["cpu_history"] = self._cpu_history.snapshot()
        memory = payload.get("memory")
        if memory and memory.get("used_percent") is not None:
            self._ram_history.append(float(memory["used_percent"]))
            self.state.extra["ram_history"] = self._ram_history.snapshot()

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
            if event.key == pygame.K_F1:
                self._active_panel = "overview"
            elif event.key == pygame.K_F2:
                self._active_panel = "device"
            elif event.key == pygame.K_F3:
                self._active_panel = "processes"
            elif event.key == pygame.K_F4:
                self._active_panel = "terminal"
            elif event.key == pygame.K_F5:
                self._active_panel = "mirror"
            elif event.key == pygame.K_F6:
                self._active_panel = "filesystem"
            elif event.key == pygame.K_F7:
                self._active_panel = "network"
            elif event.key == pygame.K_F8:
                self._active_panel = "battery"
            elif event.key == pygame.K_F9:
                self._active_panel = "packages"
            elif event.key == pygame.K_F10:
                self._active_panel = "settings"
            elif event.key == pygame.K_TAB and event.mod & pygame.KMOD_CTRL:
                devices = self.state.extra.get("devices", [])
                if len(devices) > 1:
                    serials = [d.serial for d in devices if d.state == "device"]
                    if serials:
                        current = serials.index(self.state.selected_device) if self.state.selected_device in serials else -1
                        selected = serials[(current + 1) % len(serials)]
                        self.state.selected_device = selected
                        self._shell_stop_for_selection(selected)
            elif self._confirmation_package:
                if event.key == pygame.K_y:
                    package = self._confirmation_package
                    result = package_force_stop(self.adb, self.state.selected_device or "", package)
                    self.state.extra["package_action"] = (
                        "OK: " + result[1] if result[0] else "DENIED/FAILED: " + result[1]
                    )
                    self._confirmation_package = None
                elif event.key == pygame.K_n or event.key == pygame.K_ESCAPE:
                    self.state.extra["package_action"] = "Force-stop cancelled"
                    self._confirmation_package = None
            elif event.key == pygame.K_k and self._active_panel == "packages":
                packages = self.state.extra.get("packages", [])
                if packages:
                    self._confirmation_package = packages[0].name
                    self.state.extra["package_action"] = f"Confirm force-stop {packages[0].name}? Y/N"
            if event.key == pygame.K_BACKSPACE and self._active_panel == "terminal":
                self._terminal_input = self._terminal_input[:-1]
                changed = True
            elif event.key == pygame.K_RETURN and self._active_panel == "terminal":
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
            elif event.key == pygame.K_c and event.mod & pygame.KMOD_CTRL and self._active_panel == "terminal":
                if self._shell:
                    self._shell.interrupt()
            elif event.key == pygame.K_l and event.mod & pygame.KMOD_CTRL and self._active_panel == "terminal":
                self._terminal_lines.clear()
                self.state.extra["terminal_lines"] = self._terminal_lines
            elif event.unicode and event.key not in (pygame.K_TAB,) and self._active_panel == "terminal":
                if not (event.mod & pygame.KMOD_CTRL):
                    self._terminal_input += event.unicode
                    changed = True
        if changed:
            self.state.extra["terminal_input"] = self._terminal_input
        self.state.extra["active_panel"] = self._active_panel
        self.state.extra["confirmation_package"] = self._confirmation_package

    def _shell_stop_for_selection(self, selected: str) -> None:
        if self._shell:
            self._shell.stop()
            self._shell = None
        self._shell = InteractiveShell(self.adb.require_adb(), selected)
        if not self._shell.start():
            self.state.extra["shell_error"] = "Interactive ADB shell could not start"
