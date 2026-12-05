from __future__ import annotations

import shutil
from dataclasses import dataclass


@dataclass(frozen=True)
class MirroringCapability:
    scrcpy_path: str | None
    ffmpeg_path: str | None
    decoder_reported: bool
    embedded_stream_ready: bool

    def status(self) -> str:
        if not self.scrcpy_path:
            return "UNAVAILABLE: scrcpy is not installed"
        if not self.embedded_stream_ready:
            return "AVAILABLE EXTERNALLY: embedded Pygame decoder is not implemented"
        return "READY"


def detect_mirroring_capability() -> MirroringCapability:
    return MirroringCapability(
        scrcpy_path=shutil.which("scrcpy"),
        ffmpeg_path=shutil.which("ffmpeg"),
        decoder_reported=bool(shutil.which("ffmpeg")),
        embedded_stream_ready=False,
    )
