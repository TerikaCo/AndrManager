from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    width: int
    height: int

    @property
    def right(self) -> int:
        return self.x + self.width

    @property
    def bottom(self) -> int:
        return self.y + self.height

    def inset(self, amount: int) -> "Rect":
        return Rect(
            self.x + amount,
            self.y + amount,
            max(0, self.width - amount * 2),
            max(0, self.height - amount * 2),
        )


@dataclass(frozen=True)
class DashboardLayout:
    header: Rect
    left: Rect
    mirror: Rect
    right: Rect
    terminal: Rect
    footer: Rect


def build_layout(width: int, height: int) -> DashboardLayout:
    width = max(width, 320)
    height = max(height, 240)
    gap = 6
    header_h = max(44, int(height * 0.075))
    footer_h = max(30, int(height * 0.055))
    body_y = header_h + gap
    body_h = height - header_h - footer_h - gap * 2
    terminal_h = max(90, int(body_h * 0.30))
    panels_y = body_y
    panels_h = body_h - terminal_h - gap

    if width < 700:
        available = max(0, body_h - terminal_h - gap)
        left_h = int(available * 0.24)
        mirror_h = int(available * 0.52)
        right_h = available - left_h - mirror_h - gap * 2
        left = Rect(gap, panels_y, width - gap * 2, left_h)
        mirror = Rect(
            gap,
            panels_y + left_h + gap,
            width - gap * 2,
            mirror_h,
        )
        right = Rect(
            gap,
            mirror.y + mirror_h + gap,
            width - gap * 2,
            right_h,
        )
        terminal = Rect(gap, panels_y + available + gap, width - gap * 2, terminal_h)
        header = Rect(gap, gap, width - gap * 2, header_h)
        footer = Rect(gap, height - footer_h - gap, width - gap * 2, footer_h)
        return DashboardLayout(header, left, mirror, right, terminal, footer)

    left_w = int(width * 0.22)
    right_w = int(width * 0.24)
    mirror_w = width - left_w - right_w - gap * 2

    left = Rect(gap, panels_y, left_w, panels_h)
    mirror = Rect(gap * 2 + left_w, panels_y, mirror_w, panels_h)
    right = Rect(gap * 3 + left_w + mirror_w, panels_y, right_w, panels_h)
    terminal = Rect(gap, panels_y + panels_h + gap, width - gap * 2, terminal_h)
    header = Rect(gap, gap, width - gap * 2, header_h)
    footer = Rect(gap, height - footer_h - gap, width - gap * 2, footer_h)
    return DashboardLayout(header, left, mirror, right, terminal, footer)
