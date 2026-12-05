from __future__ import annotations

import time
from pathlib import Path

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
            self.engine.poll_events()
            if not self.engine.running:
                break
            frame = self.engine.frame()
            width, height = self.engine._screen.get_size()
            layout = build_layout(width, height)
            renderer.render(layout, frame.elapsed, self.environment, self.state)
            pygame.display.flip()

        self.engine.quit()
        self.logger.info("ANDROID-DEX stopped")
        return 0
