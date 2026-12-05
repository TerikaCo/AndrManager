# ANDROID-DEX

ANDROID-DEX is a real Android device command center for Termux. It uses Pygame for the interface and ADB for Android device communication.

## Implementation status

Phase 1 foundation:

- Modular Python project structure
- Termux/Android/Desktop environment detection
- Pygame application initialization and full-screen-capable event loop
- Native-resolution fullscreen dashboard by default (`F11` switches window mode)
- Responsive eDEX-inspired dashboard layout
- Central theme and configuration
- Structured logging
- ADB/Pygame/display dependency diagnostics
- Unit tests for configuration, layout, and environment reporting

Phase 2 and later core modules:

- Real ADB executable detection, server start, device discovery, pairing/connect/disconnect, shell, and file transfer commands
- Real device property and telemetry parsers
- CPU, RAM, battery, network, thermal, storage, process, package, and filesystem helper modules
- Interactive ADB shell session support and Pygame terminal input
- Explicit unavailable mirroring state with a decoder feasibility report
- Embedded real-device screenshot preview using ADB `screencap` (not a fabricated feed)
- Pygame panel shortcuts and live CPU/RAM graphing
- Process, package, filesystem, thermal, network, battery, and settings views
- Confirmation-gated package force-stop command support
- Automatic wireless mDNS and LAN 5555 discovery with no user port entry
- Wireless pairing form and package/filesystem Pygame controls
- Configurable Pygame function-key shortcuts
- Package launch and force-stop actions
- Filesystem pull and push helpers
- Separate CPU and RAM history graphs

Live mirroring is not claimed until the [screen mirroring feasibility report](MIRRORING_FEASIBILITY.md) has been validated on a real Android/Termux/scrcpy environment.

## Requirements

- Python 3.11 or newer
- Pygame 2.6+
- Android + Termux for the intended target environment
- ADB available in `PATH` for later phases
- Termux:X11 for the graphical interface on Android

## Install on Termux

From the project directory:

```sh
bash install.sh
```

The installer detects Termux, installs `python` and `android-tools` through `pkg` when needed, and installs the Python dependencies. It does not overwrite `config.json`.

For a non-Termux environment:

```sh
python3 -m pip install -r requirements.txt
```

## Run

```sh
bash run.sh
```

Keyboard controls:

- `F11` toggles fullscreen
- `Ctrl+Q` exits
- `F1`–`F10` open Overview, Device, Processes, Terminal, Screen, Files, Network, Battery, Apps, and Settings
- In the Files panel: arrows select, `Enter` opens a directory, `Backspace` goes up, `D` downloads, `U` uploads from `~/Downloads`
- In the Apps panel: type to filter, `Enter` shows details, `L` launches, `K` asks before force-stopping
- In Settings: `P` pairs using the Android pairing address/code; `K` searches discovered wireless endpoints and connects without asking for the connect port

The center Screen panel displays periodically refreshed real ADB screenshots. It is not a low-latency scrcpy video stream.

## Diagnose

```sh
bash diagnose.sh
```

The diagnostic reports Python, Pygame, display, Termux:X11, ADB, FFmpeg, scrcpy, architecture, RAM, storage, and relevant environment paths.

## Configuration

Edit `config.json` to change application, theme, monitoring, mirroring, connection, and layout defaults. Missing values are merged from built-in defaults. Invalid JSON or invalid core values fall back to safe defaults.

## Tests

```sh
python3 -m pip install pytest
python3 -m pytest
```

For an opt-in real-device integration test:

```sh
ANDROID_DEX_INTEGRATION_SERIAL=<adb-serial> python3 -m pytest tests/test_integration.py -q
```

## Project layout

```text
core/       application, configuration, state, logging, and scheduling
ui/         Pygame rendering, layout, theme, and engine
tests/      Phase 1 unit tests
data/       runtime logs, cache, and history
```