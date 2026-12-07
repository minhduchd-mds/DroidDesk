# Batch 13 — Connect Control Center v0.15.0
Ten logical commits, one main update. Android APK v0.13.0 unchanged; v0.12 also compatible.
## UI
Implement approved dark navy macOS-inspired design using existing Tk/ttk stack, no additional runtime library. Header gradient drawn locally, grouped bordered panels, large blue Desktop Android action, readable dark dropdowns/check boxes, scrollable content, pinned status footer. No claim of pixel-identical mockup, true macOS blur, or native SwiftUI. No new assets downloaded.
Maintain the previous Android-only requirement: no PC launchpad and no PC app browser/open-selected-app. The approved mockup's package table is intentionally replaced by a live selected-device session table with real process state, requested profile/size/FPS cap, focus and confirmed close. Local session presence does not prove first frame or audible output. Catalog total is actual count; no guessed labels or invented telemetry.
## UX and operational changes
- Connection counts from ADB state, device-required actions disabled until authorized; Wi-Fi and troubleshooting remain available.
- Device change clears Finder and stale selected-device context using existing device_changed path; counters refresh on close and change, only write when changed.
- Audio status always visible and reconnect available; dropdown choices require explicit reconnect for a running session. Discard stale audio setup when mode/codec/buffer changed during preflight. Preserve one device-wide audio owner, AAC default, no per-app isolation.
- Performance Lab, diagnostics, resource reading, Finder, task manager and session controls use existing handlers. Desktop Android opens or focuses its owned window. Scrollable layout to fit smaller host screens.
- Existing scrcpy official engine, lifecycle and app bridge retained. No changes to Android desktop or custom experimental engine.
## QA
Pure state tests and real Tk widget construction/command dispatch test with fake host, no ADB/phone calls; Tk test explicitly skipped if display unavailable. CI builds frozen executable and self-tests dependencies; not a screenshot or real device test. On Mac Intel: check visual contrast, small window scrolling, authorized device selection, launch Android Desktop and two apps, audio reconnect and phone playback, Finder, selected session focus/close, unplug/reconnect, read errors. No new performance benchmark or claim of fixing physical audio.
