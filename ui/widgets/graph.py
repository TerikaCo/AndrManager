from __future__ import annotations

from typing import Iterable


def draw_history(pygame, screen, theme, rect, values: Iterable[float],
                 color: str, minimum: float = 0.0, maximum: float = 100.0) -> None:
    items = list(values)
    pygame.draw.rect(
        screen,
        theme.rgb(theme.panel_alt),
        (rect.x, rect.y, rect.width, rect.height),
    )
    pygame.draw.rect(
        screen,
        theme.rgb(theme.grid),
        (rect.x, rect.y, rect.width, rect.height),
        1,
    )
    if len(items) < 2:
        return
    usable_width = max(1, rect.width - 2)
    usable_height = max(1, rect.height - 2)
    span = max(0.0001, maximum - minimum)
    points = []
    for index, value in enumerate(items[-usable_width:]):
        ratio = (max(minimum, min(maximum, value)) - minimum) / span
        x = rect.x + index * usable_width / max(1, len(items[-usable_width:]) - 1)
        y = rect.y + usable_height - ratio * usable_height
        points.append((int(x), int(y)))
    if len(points) > 1:
        pygame.draw.lines(screen, theme.rgb(color), False, points, 2)
