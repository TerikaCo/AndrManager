# Screen Mirroring Feasibility

## Platform constraint

ANDROID-DEX runs in Pygame on Android/Termux. Embedded mirroring requires a working H.264/H.265 stream decoder and an input bridge. A scrcpy server and client pipeline are not assumed to work merely because a package is installed.

## Phase 7 decision

No fake frame stream or placeholder video is enabled. The live mirror panel remains explicitly unavailable until this report is validated against a real Termux and scrcpy environment.

## Required validation

1. Confirm `adb` and `scrcpy` execute for the target Android ABI.
2. Confirm the target device accepts a scrcpy server and exposes a compatible encoder.
3. Confirm Pygame can receive decoded frames through a supported decoder.
4. Test frame latency, ARM64 decode performance, and audio separation.
5. Test touch and key input coordinate mapping.
6. Document permission and USB/wireless transport failures.

## Recommended architecture

- Keep scrcpy transport in `mirroring/scrcpy_client.py`.
- Move protocol and video decoding behind `mirroring/protocol.py` and `mirroring/video_decoder.py`.
- Use a bounded frame buffer and never decode on the Pygame event thread.
- Add an input bridge after decoded frames are demonstrably stable.

## Current status

Implementation status: **NOT STARTED** for live streaming. Capability detection and honest unavailable messaging are included in the Phase 1/2 foundation.
