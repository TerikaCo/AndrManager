# ANDROID-DEX

ANDROID-DEX is a real Android device command center for Termux. It uses Pygame for the interface and ADB for Android device communication.

## Phase 1 status

The current implementation is the foundation phase:

- Modular Python project structure
- Termux/Android/Desktop environment detection
- Pygame application initialization and full-screen-capable event loop
- Responsive eDEX-inspired dashboard layout
- Central theme and configuration
- Structured logging
- ADB/Pygame/display dependency diagnostics
- Unit tests for configuration, layout, and environment reporting

ADB device control, live telemetry, mirroring, task management, and the shell are intentionally not claimed as implemented in this phase.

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

## Project layout

```text
core/       application, configuration, state, logging, and scheduling
ui/         Pygame rendering, layout, theme, and engine
tests/      Phase 1 unit tests
data/       runtime logs, cache, and history
```