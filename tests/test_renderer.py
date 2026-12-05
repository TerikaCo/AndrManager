from __future__ import annotations

import io

import pytest

from core.environment import detect_environment
from core.state import AppState, ConnectionState
from ui.layout import build_layout
from ui.renderer import Renderer
from ui.theme import Theme


def test_renderer_draws_dashboard_views_headlessly(monkeypatch) -> None:
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    pygame = pytest.importorskip("pygame")
    pygame.init()
    try:
        screen = pygame.display.set_mode((640, 480), pygame.RESIZABLE)
        fonts = {
            "title": pygame.font.SysFont("monospace", 20, bold=True),
            "panel": pygame.font.SysFont("monospace", 14, bold=True),
            "body": pygame.font.SysFont("monospace", 12),
            "small": pygame.font.SysFont("monospace", 10),
        }
        frame = pygame.Surface((90, 180))
        frame.fill((15, 70, 80))
        frame_bytes = io.BytesIO()
        pygame.image.save(frame, frame_bytes)

        state = AppState(
            connection=ConnectionState.CONNECTED,
            selected_device="test-device",
        )
        state.extra.update({
            "info": {"model": "Test phone", "android_release": "15", "sdk": "35"},
            "cpu": 22.0,
            "memory": {"used_percent": 57.0, "available_kb": 2048, "total_kb": 4096},
            "battery": {"level": 80, "status": "Charging"},
            "screenshot": frame_bytes.getvalue(),
            "cpu_history": [10.0, 20.0, 22.0],
            "ram_history": [50.0, 55.0, 57.0],
        })
        renderer = Renderer(pygame, screen, fonts, Theme())
        environment = detect_environment()

        for size in ((640, 480), (360, 640)):
            screen = pygame.display.set_mode(size, pygame.RESIZABLE)
            renderer.screen = screen
            layout = build_layout(*size)
            for panel in (
                "overview", "device", "processes", "filesystem", "network",
                "battery", "packages", "mirror", "settings", "terminal",
            ):
                state.extra["active_panel"] = panel
                renderer.render(layout, 1 / 60, environment, state)
                pygame.display.flip()
    finally:
        pygame.quit()
