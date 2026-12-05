from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.environment import EnvironmentReport
    from core.settings import Settings


@dataclass(frozen=True)
class FrameStats:
    fps: float
    elapsed: float


class PygameEngine:
    def __init__(self, settings: "Settings", environment: "EnvironmentReport") -> None:
        self.settings = settings
        self.environment = environment
        self.running = False
        self._pygame = None
        self._screen = None
        self._clock = None
        self._fonts = None

    def initialize(self) -> bool:
        if not self.environment.pygame_available:
            return False
        import pygame

        pygame.init()
        pygame.display.set_caption("ANDROID-DEX")
        fullscreen = self.settings.data["application"]["fullscreen"]
        if fullscreen:
            size = (0, 0)
            flags = pygame.FULLSCREEN
        else:
            display_info = pygame.display.Info()
            width = display_info.current_w if display_info.current_w > 0 else 800
            height = display_info.current_h if display_info.current_h > 0 else 600
            size = (max(320, min(width, 1600)), max(240, min(height, 1000)))
            flags = pygame.RESIZABLE
        self._screen = pygame.display.set_mode(
            size,
            flags,
        )
        self._clock = pygame.time.Clock()
        self._pygame = pygame
        self._fonts = {
            "title": pygame.font.SysFont("monospace", 20, bold=True),
            "panel": pygame.font.SysFont("monospace", 14, bold=True),
            "body": pygame.font.SysFont("monospace", 12),
            "small": pygame.font.SysFont("monospace", 10),
        }
        return True

    def quit(self) -> None:
        if self._pygame:
            self._pygame.quit()

    def poll_events(self) -> list[object]:
        if not self._pygame:
            return []
        events = list(self._pygame.event.get())
        for event in events:
            if event.type == self._pygame.QUIT:
                self.running = False
            elif event.type == self._pygame.KEYDOWN:
                if event.key == self._pygame.K_q and event.mod & self._pygame.KMOD_CTRL:
                    self.running = False
                elif event.key == self._pygame.K_F11:
                    self.toggle_fullscreen()
        return events

    def toggle_fullscreen(self) -> None:
        if not self._pygame:
            return
        self.settings.data["application"]["fullscreen"] = not self.settings.data["application"]["fullscreen"]
        flags = self._pygame.FULLSCREEN if self.settings.data["application"]["fullscreen"] else self._pygame.RESIZABLE
        size = self._screen.get_size()
        self._screen = self._pygame.display.set_mode(size, flags)

    def fps_limit(self) -> int:
        value = self.settings.data["application"]["fps_limit"]
        return max(1, int(value))

    def frame(self) -> FrameStats:
        elapsed = self._clock.tick(self.fps_limit()) / 1000.0
        fps = self._clock.get_fps()
        return FrameStats(fps=fps, elapsed=elapsed)
