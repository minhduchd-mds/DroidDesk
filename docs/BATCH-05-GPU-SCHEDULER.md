# Batch 05 — GPU acceleration and adaptive scheduler
Connect v0.10.0; Android v0.12.0 unchanged. Ten logical commits, one branch update.

## Implemented
- Official scrcpy 5.0.1 (2026-10-08) pinned per platform to GitHub release SHA-256. It fixes Windows HEVC hardware decoding issues from 5.0. Package build checks required command switches and upstream checksum. No runtime download.
- Performance Lab GPU decoder auto (default; upstream software fallback), native (VideoToolbox macOS / D3D11VA Windows, no silent software fallback) or disabled (software baseline). Applies to new streams, including legacy children. Actual decode backend depends on host/driver/codec; compare logs and CPU on hardware.
- Adaptive new-stream admission enabled by default: fresh read-only thermal status, MemAvailable and battery sensor before normal launches; existing streams unchanged. Sample selected connected device about every 25 seconds when idle and video active. Legacy bridge children use most recent cached sensor data. Unknown readings remain unknown; no artificial temperature.
- Advisory thresholds selected for conservative testing, not vendor-certified limits: thermal >=3 or battery >=43 C or available RAM <512 MiB selects Saver for new ordinary stream and rejects new Ultra; thermal >=4 or battery >=48 C rejects new video. With two video streams already active, selects Saver for the next ordinary launch; with at least one and High, selects Balanced. Active streams are not automatically killed. Disable adaptive to skip these software admission checks; Android hardware protections remain untouched. No proof that memory/thermal improvement has been achieved.
- Device-wide audio-only stream: one owner per device, no video/virtual display, no mic, no extra video slot. Toggle in Performance Lab, requires consent and no existing audio capture. If video already owns audio, close that stream first or use phone-only audio for app streams. Android 11+; duplicate audio needs 13+. Audio buffer 50/100/200 ms; no per-app audio isolation or automatic ownership transfer. Closing Connect/disconnecting cleans owned processes.
- Task Manager explicit Release video (no Force Stop) and Reopen. Release closes virtual display; save work first, reopening can create a new task. This is not transparent suspend/resume. Actual encoder release needs device verification; minimizing does not suspend encoding.
- Existing 60 FPS/4K capability gating, Ultra single-video rule, safe lifecycle and native desktop retained. New settings affect future sessions, not running codecs. Video buffer still adjustable in Ultra; lower buffer is not a latency guarantee. Native renderer/desktop polish and live focus-driven rate control remain future work.

## Device QA (not run in CI)
1. On Redmi Note 10 Pro with Mac Intel, install/keep Android v0.12; compare v0.9 and v0.10 with 720p60 moving content, same cable and app. GPU auto vs disabled vs native: actual backend logs, CPU/GPU, thermal, FPS, latency, audio. Repeat with two ordinary Balanced apps.
2. Check warning and downgrade rules using simulated sensor data first; test safe real conditions, never deliberately overheat phone. Verify unknown data, disconnected/reconnected device and no surprise force-stop.
3. Start audio-only, launch/close video apps, verify audio stays available and no additional video encoder, stop audio-only explicitly, unplug and reconnect. Test duplicate only on compatible Android.
4. Release/reopen app, check actual virtual display and encoder counts before/after. Confirm data warning and no auto Force Stop. Stress test 20 cycles.
5. Physical 4K60 certification requires decoded frame size and moving source FPS, 30-minute sustained run, device/host/USB/Wi-Fi metadata and measured latency. No such certification yet.

Sources: https://github.com/Genymobile/scrcpy/releases/tag/v5.0.1 ; https://github.com/Genymobile/scrcpy/blob/v5.0.1/doc/video.md ; https://github.com/Genymobile/scrcpy/blob/v5.0.1/doc/audio.md
