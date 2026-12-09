# Rust Edition Alpha (v0.18.2)
This branch introduces an independent desktop implementation. Main's Python Connect v0.17.4 and Kotlin APK v0.13.0 stay unchanged. This is the first migration batch, not feature parity and not a finished all-Rust replacement.

## Implemented in Rust source
- Async subprocess runner with bounded stdout/stderr, bounded pairing stdin, timeout, kill-on-drop, no local shell interpreter. Device discovery, authorization, Wi-Fi IP/port and six-digit pairing validation.
- Real Android catalog with package/schema/PNG validation and caps, no fake entries. Tauri local commands and HTML/CSS/JS UI; no Python/Tk runtime. No third-party UI runtime or remote web assets. JS chosen for initial minimal dependency prototype rather than React. Native OS WebView renders the interface.
- Owned scrcpy video sessions, fixed profile admission and global 16-session ceiling, independent required audio stream, AAC/Opus, API check, close/reap and disconnect cleanup, bounded 64 KiB diagnostic tails per stream. Existing official scrcpy binary required. No replacement of codecs or Android server.
- Token-based Android Desktop request polling, request UUID dedupe, bounded queue and verified catalog. v0.18.2 heartbeats all active desktops and dispatches bridge requests round-robin in the background; Android file request currently reports a message (Finder opened via Control Center). Do not run legacy and Rust Connect simultaneously on same device; bridge markers are shared.
- Shared Finder roots, canonical path checks, bounded listing, bounded binary download, native save dialog, no overwrite. Same-size changes and device path races remain possible; physical validation needed.
- Local diagnostic model, Android API and RAM report. No remote code execution IPC, no generic shell/file commands. CSP and local capability defined. No claim of security audit completion.

## Remaining feature parity
Full Lifecycle Manager and protected force-stop policy, native window focus/position/minimize/maximize, mirror, upload, Android Finder bridge routing, thermal adaptive scheduler, real FPS and encoder report, Performance Lab, screen-off/keep-awake controls, configuration persistence, recovery, full session and UI accessibility tests, localization. Do not force-stop apps from Alpha. Android Kotlin UI/framework stays in place until a JNI port is validated. Upstream scrcpy C/Java remains required until a proven Rust streaming engine exists; no 4K60 certification. Full all-Rust rewriting is a separate engineering project.
## Build
Install Rust stable, system WebView prerequisites (Tauri v2), and official adb + scrcpy 5.0.1 from the stable bundle. Put official tools in a tools directory beside executable or on PATH; keep scrcpy-server and native libraries alongside scrcpy. From rust-connect:
```sh
cargo test -p droiddesk-core
cargo build --release -p droiddesk-connect
```
Run target/release/droiddesk-connect (or .exe). CI now packages official pinned tools into portable ZIPs, runs the Rust self-test, and publishes a prerelease only after all platform builds and regression tests pass. Not an installer or notarized app. Cargo dependency resolution is not yet locked in repo; CI uploads its Cargo.lock, pin reviewed lock before release. Do not use for unsaved work; close stable Connect before Alpha, unlock phone, use APK v0.13.0. Test catalog, Desktop, child app, audio, Finder and disconnect. All device and visual checks pending. Rust is not a guarantee against resource exhaustion or higher FPS.

## Batch 21 regression update
See [logic corrections and tests](../docs/RUST-ALPHA-LOGIC-FIX.md). Run `node --test tests/ui.test.cjs` from rust-connect. Tests use actual UI handlers in a simulated DOM/IPC harness, not physical phones or a rendered WebView.

## Batch 22 — Connection Alpha
Use the full ZIP from rust-v0.18.2 (once published); extract all files together. macOS: Launch-DroidDesk.command; Windows: droiddesk-connect.exe. System WebView is required (Windows WebView2). Do not run old Connect and Rust Connect simultaneously against one device. Use APK v0.13.0. See [connection acceptance checklist](../docs/RUST-CONNECTION-ALPHA.md).
