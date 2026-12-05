from __future__ import annotations

import logging
from pathlib import Path


def configure_logging(log_dir: Path, level: int = logging.INFO) -> logging.Logger:
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "android-dex.log"

    logger = logging.getLogger("android-dex")
    logger.setLevel(level)
    logger.propagate = False

    if not any(getattr(handler, "_android_dex_handler", False) for handler in logger.handlers):
        console = logging.StreamHandler()
        console._android_dex_handler = True
        console.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
        logger.addHandler(console)

        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler._android_dex_handler = True
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        )
        logger.addHandler(file_handler)

    return logger
