from __future__ import annotations


def draw_gauge(pygame, screen, theme, center: tuple[int, int], radius: int,
               value: float | None, label: str) -> None:
    percent = max(0.0, min(100.0, value if value is not None else 0.0))
    pygame.draw.circle(screen, theme.rgb(theme.grid), center, radius, 3)
    if value is not None:
        start = -90
        end = start + percent * 3.6
        pygame.draw.arc(
            screen,
            theme.rgb(theme.success),
            (center[0] - radius, center[1] - radius, radius * 2, radius * 2),
            start * 3.14159 / 180,
            end * 3.14159 / 180,
            4,
        )
