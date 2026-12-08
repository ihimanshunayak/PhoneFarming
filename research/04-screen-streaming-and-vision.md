# 04 — Screen Streaming and Visual Testing

## Two related but different problems

**Operator streaming** lets a person inspect or control a device remotely. **Automated visual testing** compares screenshots, identifies UI elements, and detects regressions. They may share capture infrastructure, but have different performance and correctness requirements.

## Screen-streaming references
- scrcpy: https://github.com/Genymobile/scrcpy
- DeviceFarmer/STF: https://github.com/DeviceFarmer/stf
- GADS: https://github.com/shamanec/GADS

Benchmark these properties:
- End-to-end latency and frame rate.
- Bandwidth per active device.
- CPU and memory use on the host.
- Reconnect behavior.
- Authentication and session isolation.
- Recording controls and retention.

A repository mentioning WebRTC, MJPEG, or streaming is not proof it meets a target latency/security requirement; benchmark it.

## Visual QA pipeline
1. Capture a screenshot at a defined test checkpoint.
2. Normalize dimensions and color format.
3. Compare against a versioned baseline or inspect defined regions.
4. Apply OCR only where text recognition is needed.
5. Record mismatch metrics and save the artifact.
6. Generate a human-readable report.

## Useful measurements
- Pixel-difference ratio.
- Structural similarity / perceptual difference.
- OCR text mismatch rate.
- Region-specific regression result.
- Screenshot capture duration.
- Artifact storage and retention volume.

## Privacy and correctness
- Screenshots can expose credentials, notifications, personal data, and user content.
- Use synthetic test accounts and data.
- Mask sensitive regions before storage/sharing.
- Version test baselines.
- Keep visual-test failure distinct from device/transport failure.

## References
- scrcpy: https://github.com/Genymobile/scrcpy
- DeviceFarmer: https://github.com/DeviceFarmer/stf
- GADS: https://github.com/shamanec/GADS
