from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    background: str = "#05090B"
    panel: str = "#091216"
    panel_alt: str = "#0C181D"
    primary: str = "#00E5FF"
    secondary: str = "#00BFA5"
    success: str = "#00FF9C"
    warning: str = "#FFB74D"
    error: str = "#FF5252"
    text: str = "#D6F5F2"
    muted: str = "#55747A"
    grid: str = "#123139"

    def rgb(self, color: str) -> tuple[int, int, int]:
        color = color.lstrip("#")
        return tuple(int(color[index:index + 2], 16) for index in (0, 2, 4))


def theme_from_config(config: dict) -> Theme:
    theme = Theme()
    section = config.get("theme", {})
    return Theme(
        background=section.get("background", theme.background),
        panel=section.get("panel", theme.panel),
        panel_alt=theme.panel_alt,
        primary=section.get("primary", theme.primary),
        secondary=section.get("secondary", theme.secondary),
        success=theme.success,
        warning=theme.warning,
        error=theme.error,
        text=theme.text,
        muted=theme.muted,
        grid=theme.grid,
    )
