from __future__ import annotations

from ui.layout import build_layout


def test_layout_fills_available_window() -> None:
    layout = build_layout(1280, 720)

    assert layout.header.width == 1268
    assert layout.footer.width == 1268
    assert layout.header.height >= 44
    assert layout.left.width > 0
    assert layout.mirror.width > 0
    assert layout.right.width > 0
    assert layout.terminal.height >= 90


def test_layout_reflows_for_small_portrait_window() -> None:
    layout = build_layout(320, 240)

    assert layout.left.width == layout.mirror.width == layout.right.width
    assert layout.left.x == layout.mirror.x == layout.right.x
    assert layout.left.y < layout.mirror.y < layout.right.y
    assert layout.right.bottom <= layout.terminal.y


def test_portrait_layout_uses_device_screen_as_largest_panel() -> None:
    layout = build_layout(430, 900)

    assert layout.mirror.height > layout.left.height
    assert layout.mirror.height > layout.right.height
    assert layout.terminal.width == 418
