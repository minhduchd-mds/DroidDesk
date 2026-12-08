# DroidDesk Connect v0.17.0 — Glass Control Center
Extract the complete new ZIP. Keep APK v0.13.0. Close previous Connect before starting.
- Main screen follows the supplied dark-blue reference: original rounded gradient artwork, rounded card borders, outline icons, connection chips, ADB tools and display/audio at left, Desktop and resource controls at right, app/package table below. Native Tk controls and OS title bar remain; no true background blur or exact pixel match.
- The app table is a device-scoped catalog inside the control panel, not a second desktop or Launchpad. Labels and icons come from Android. Missing icon uses a neutral fallback; missing verified catalog prevents direct launch. Filter by package or label, click headers to sort, select and press Mở ứng dụng đã chọn. Existing launch engine checks resource limits and session lifecycle. No fake catalog items.
- Android Desktop remains the only workspace. Use the live session tab for focus and confirmed close. Reconnect audio without closing desktop. All existing official engine, audio and lifecycle safeguards remain.
- Visual QA: check real Mac Intel layout, contrast and keyboard navigation; resize to narrow window, check tool wrapping; select device and sync app table, verify actual icons and labels; switch devices and confirm no stale entries; open Desktop, launch app, test audio recovery and close. Unit tests and packaged executable checks do not certify physical behavior.

[Technical notes](../docs/BATCH-15-GLASS-CONTROL.md)
