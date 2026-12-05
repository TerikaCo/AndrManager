#!/usr/bin/env python3
from __future__ import annotations

from core.application import Application


def main() -> int:
    app = Application()
    return app.run()


if __name__ == "__main__":
    raise SystemExit(main())
