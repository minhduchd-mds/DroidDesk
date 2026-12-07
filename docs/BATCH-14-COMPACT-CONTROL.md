# Batch 14 — Compact Control Center (v0.16.0)
Ten logical commits; one fast-forward update. The preceding v0.15.0 release successfully built, passed its macOS Intel real-widget test and published all three platforms.
## Changes
- Keep Android Desktop, Finder and mirror actions visible above the scrolling content. A separate diagnostic tab contains Wi-Fi/ADB/encoder tools; no PC app launcher.
- Compact navy theme, dark notebook tabs, tighter spacing, session table and two-column layout for wider viewports, stacking below 960 px.
- Status footer stays outside the scrollable content and shows bounded previews of audio/status/errors; a details dialog exposes full current text, refresh and explicit copy. It is not a saved log or telemetry upload. Copied details may contain package names, paths or identifiers.
- Device-dependent buttons disabled while disconnected or while an ADB task runs. New desktop requests may be queued during work using existing bounded launch queue; existing desktop focus waits until free. Closing/dead sessions are not eligible for focus/close; keep terminate deadline until exit, preventing repeated clicks extending it. This does not guarantee an unresponsive OS process will exit.
- Selected-device session list and audio recovery unchanged in scope. No new encoder, APK, permission, background monitoring, or claim of physical audio fix. Android v0.13.0 recommended; v0.12 compatible.
## Validation
Unit tests for action policy, status truncation, responsive breakpoint and actual Tk widgets with fake device callbacks. Platform CI validates frozen executable and bundles official tools. Prior release passed, current batch requires new CI verification. Real visual/layout test on Mac Intel and Android USB device remains necessary; test small window scroll, tabs, reconnect audio, open/close/focus and unplug. No pixel-identical mockup or native blur.
