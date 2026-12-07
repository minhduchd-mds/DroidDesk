# DroidDesk Ultra — 4K / 60 FPS roadmap
Updated: 2026-12-07. Status: proposed engineering roadmap, not implemented or device-certified.

## Baseline
Connect v0.5.0 is published; Android v0.9 debug APK routes clicks to separate scrcpy virtual displays. Existing Balanced defaults are 1280x720/15 FPS desktop + 540x960/30 FPS per child, maximum three sessions. Each display uses its own encoder. Current builds do not dynamically pause minimized sessions. Keep v0.5 as fallback.

## Target modes (initial bitrate budgets, not measured guarantees)
| Mode | Native stream | FPS cap | Target bitrate |
|---|---|---:|---:|
| Eco | 960x540 | 20 | 1–2 Mbps |
| Balanced | 1280x720 | 30 | 2–4 Mbps |
| Smooth | 1280x720 | 60 | 4–8 Mbps |
| Full HD | 1920x1080 | 60 | 8–16 Mbps |
| QHD | 2560x1440 | 60 | 12–24 Mbps |
| UHD | 3840x2160 | 30 | 16–30 Mbps |
| UHD Pro | 3840x2160 | 60 | 25–50 Mbps |

Modes above refer to an individual active stream, not every child simultaneously. Distinguish native capture resolution from PC output resolution and upscaling. A 4K monitor can display lower resolution streams; no claim of native 4K if source is smaller. A 60 FPS cap does not generate frames that an app does not render. Portrait layouts preserve aspect ratio and logical density.

## v0.6 Capability Lab + Smooth
- Query Android MediaCodecList hardware encoders, AVC/HEVC supported sizes/rates, bitrate ranges, alignment, performance points and concurrent-instance upper bounds; also capture SDK/model, host decoder capability, display and transport. Use Android-side probe with a versioned response; unavailable fields are unknown, not supported.
- Add 720p60/1080p60 presets, true 4K experimental capability probes; replace hardcoded 1920px size cap safely, validate both orientation and total pixels. Keep pinned scrcpy compatibility checks.
- Select hardware codec only after probe; H.264 fallback. HEVC is optional, not guaranteed faster.
- Instrument actual frame delivery, startup, dropped frames, disconnects, thermal status and resource snapshots; report configured vs measured separately. No fake FPS counters. Do not claim 60 FPS without animated source test.
- On encoder failure, prompt/retry lower mode with visible reason, never loop or silently kill existing apps. No clock/thermal overrides.

## v0.7 Host Native Workspace + session scheduler
- Render shell, launcher, wallpaper, icons, taskbar/dock and window list on PC, so shell requires zero Android video encoders. Keep Android launcher as legacy fallback. Obtain launchable app metadata with authorization.
- Independent native windows with keyboard/mouse, resize, minimize, focus, close, restore and clear back/home controls.
- Budget foreground app up to 60 FPS and secondary apps 15–30 FPS; enforce device session budget across all entry points. Avoid multiple audio captures. Audio owner independent of window lifetime if validated.
- Prototype actual suspend/resume of capture for minimized windows; do not treat minimized rendering or a black frame as stopped encoding. Stock scrcpy CLI may require restarting streams; preserve task state when supported and warn before interruption. Do not promise seamless live FPS/bitrate changes until custom protocol is implemented.
- Replace polling-heavy private mailbox with authenticated local USB/ADB transport or a secured versioned IPC; no public listener or blanket permissions.

## v0.8 UHD transport and renderer
- Native 1440p60, 4K30, 4K60 experimental single-focus modes; only expose verified combinations. Reduce background streams or ask user to close them.
- Host hardware decode and GPU presentation: VideoToolbox on macOS, D3D11VA/DXVA on Windows, benchmark against current path. Maintain software fallback with visible warnings. No CPU-only 4K60 promise.
- USB preferred; Wi-Fi on trusted network using authenticated pairing. Measure sustained throughput, packet jitter, frame queue, input latency; choose buffering vs low latency profiles. 4K60 target bitrate requires measured headroom, not a USB link-speed label.
- Media passthrough/direct file playback on host as a separate opt-in path for authorized non-DRM files, not a replacement for interactive screen capture. No bypass of secure content.

## v0.9–1.0 Adaptive runtime and architecture feasibility
- Prototype dynamic encoder rate control, foreground/background policy, thermal-aware hysteresis and adaptive resolution; distinguish reconfiguration requiring restart.
- Evaluate a single-stream compositor only if Android permits capture/composition and per-app input routing without privileged APIs; host shell + per-app streams remains baseline. Do not assume Android freeform or arbitrary cross-app surface access.
- Stable release gate: verified Windows/macOS Intel/ARM64, multiple Android device tiers, 30-minute sustained tests, reconnect, audio/video sync, sleep/restore, no data loss; document incompatibilities.

## QA gates
Use deterministic moving test scene (not a static launcher), same phone, cable/network and workload; record device model/OS, encoder, actual capture/output resolution, delivered FPS, p95 input-to-photon latency, dropped frames, thermal status, RAM, CPU and audio continuity. Compare one app vs two apps and foreground vs minimized, 5-minute warm-up + 30-minute run. Candidate acceptance for a certified 60 FPS mode: mean delivered >=57 FPS on 60 FPS source, <2% dropped frames, p95 input-to-photon <=120 ms on USB, no crash/disconnect or severe thermal throttling. For 4K verify decoded frames 3840x2160. Targets subject to physical results; report failure/downgrade rather than advertise certification. USB and Wi-Fi results separate. Redmi Note 10 Pro: prioritize 720p60 then 1080p60 single app; 4K30 probe only, 4K60 unsupported/unverified until device evidence. 4K60 is a platform goal for capable devices, not a Redmi guarantee.
 
## References
- https://github.com/Genymobile/scrcpy/blob/master/doc/video.md
- https://developer.android.com/reference/android/media/MediaCodecInfo.VideoCapabilities
- https://developer.android.com/reference/android/media/MediaCodecInfo.CodecCapabilities
- https://www.qualcomm.com/smartphones/products/7-series/snapdragon-732g-mobile-platform
