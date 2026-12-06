# DroidDesk Connect 0.2.0 — All-in-One (experimental)
Portable Windows/macOS companion. Android apps run on the phone and appear in separate host windows through scrcpy virtual displays. No HDMI or DroidDesk APK required for this mode.

## Start
1. Download the All-in-One ZIP for your operating system and CPU. Extract the entire folder, keeping tools/ alongside the executable.
2. Windows x64: run DroidDeskConnect.exe. macOS Intel or Apple Silicon: open Launch-DroidDesk.command, or run ./DroidDeskConnect from Terminal in the extracted directory. If executable permissions are missing, use chmod +x DroidDeskConnect Launch-DroidDesk.command tools/adb tools/scrcpy. The companion is unsigned/not notarized; verify checksums before approving execution.
3. On Android, enable Developer options and USB debugging. Use a data-capable cable, unlock the phone, and approve only the trusted computer fingerprint. Some Windows phones need their OEM USB driver; never install random drivers.
4. Connect automatically scans every 3 seconds. Select the authorized device, then click Test connection. This checks ADB authorization, model, SDK and scrcpy CLI features.
5. Click Test app window to open Android Settings in an independent virtual display. Verify the window is visible, can resize and responds to keyboard/mouse. This is the physical test, not an automatic pass.
6. Search installed package identifiers and open selected app. Repeat for other apps; Mirror phone is the fallback.
7. Wi-Fi (Android 11+): on a trusted network, enable Wireless debugging. Click Pair Wi-Fi, enter the IP and pairing port plus six-digit code from the phone. Then click Connect Wi-Fi using the separate debugging port displayed on the main Wireless debugging screen. No legacy port 5555 exposure. Revoke access when done.

## Dependencies
Official scrcpy v3.3.4 static archive, ADB and server bundled unchanged in tools/. SHA-256 checked against pinned upstream docs during CI. Original notices are preserved; see THIRD-PARTY.txt. No separate Python, scrcpy or ADB installation for portable builds. No network download at runtime, except explicitly requested ADB Wi-Fi connection. ADB server uses local defaults; approve only trusted computers.

## Limits
App list uses package identifiers, not icons. Some non-launchable packages, secure screens, OEM policies, DRM, Android version and encoder constraints may prevent independent windows. Audio is off by default. Closing launcher leaves scrcpy windows open. Save work before closing a virtual display. Actual USB connection, app streaming and multi-window behavior require physical phone testing. This is not an Android emulator.

## QA
python -m unittest discover -p 'test_*.py' -v
CI verifies packaged ADB/scrcpy versions and CLI flags, not physical devices.
