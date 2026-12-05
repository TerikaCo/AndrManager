from __future__ import annotations

from mirroring.manager import MirroringCapability


def test_mirroring_status_never_claims_fake_stream() -> None:
    capability = MirroringCapability(
        scrcpy_path="/usr/bin/scrcpy",
        ffmpeg_path=None,
        decoder_reported=False,
        embedded_stream_ready=False,
    )

    assert "embedded Pygame decoder" in capability.status()


def test_mirroring_status_reports_missing_scrcpy() -> None:
    capability = MirroringCapability(None, None, False, False)

    assert capability.status().startswith("UNAVAILABLE")
