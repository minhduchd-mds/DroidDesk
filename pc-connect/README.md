# DroidDesk Connect 0.3.0 — Workspace & Media (experimental)
Portable Windows/macOS companion. Android apps run on the phone and appear in separate host windows through scrcpy virtual displays. No HDMI or DroidDesk APK required for this mode.

## Start
1. Download the All-in-One ZIP for your operating system and CPU. Extract the entire folder, keeping tools/ alongside the executable.
2. Windows x64: run DroidDeskConnect.exe. macOS Intel or Apple Silicon: open Launch-DroidDesk.command, or run ./DroidDeskConnect from Terminal in the extracted directory. If executable permissions are missing, use chmod +x DroidDeskConnect Launch-DroidDesk.command tools/adb tools/scrcpy. The companion is unsigned/not notarized; verify checksums before approving execution.
3. On Android, enable Developer options and USB debugging. Use a data-capable cable, unlock the phone, and approve only the trusted computer fingerprint. Some Windows phones need their OEM USB driver; never install random drivers.
4. Connect automatically scans every 3 seconds. Select the authorized device, then click Test connection. This checks ADB authorization, model, SDK and scrcpy CLI features.
5. Click Test app window to open Android Settings in an independent virtual display. Verify the window is visible, can resize and responds to keyboard/mouse. This is the physical test, not an automatic pass.
6. Search installed package identifiers and open selected app. Repeat for other apps; Mirror phone is the fallback.
7. Wi-Fi (Android 11+): on a trusted network, enable Wireless debugging. Click Pair Wi-Fi, enter the IP and pairing port plus six-digit code from the phone. Then click Connect Wi-Fi using the separate debugging port displayed on the main Wireless debugging screen. No legacy port 5555 exposure. Revoke access when done.

## Workspace and media
- Mobile (720×1280), Tablet (1280×800), Media (1920×1080/240 dpi), and Desktop (1920×1080/160 dpi) create separate virtual-display geometries. Applications may still enforce portrait or mobile UI.
- Install DroidDesk Android v0.8+ from Releases, then use "Mở Desktop DroidDesk" to request a Full HD desktop on a secondary virtual display. This is a real Android launcher session, not guaranteed OEM freeform support.
- "Tắt màn hình điện thoại khi mở" requests scrcpy screen-off at the start of the first session. "Giữ thức khi cắm sạc" requests stay-awake while charging. Unlock first, particularly on Android 11. Screen-off is not power-off or a lock-screen bypass. In a scrcpy window, left Alt+O turns the screen off, Alt+Shift+O restores it; physical power button is the fallback. Device-specific behavior must be verified.
- Audio defaults to computer; select "Điện thoại" to avoid capture. "Cả hai" needs Android 13+ and apps can opt out. Audio forwarding is whole-device, not per-app. One capture session per selected device in Connect; later windows can be opened muted. Closing the owner ends capture; reopen a window to resume. Do not run another audio-capturing scrcpy instance at the same time.
- If Opus encoding fails, choose AAC and reopen. If video works but sound does not, check the Windows output device/volume, unlock the phone, and test a normal local media file. DRM/secure content and OEM policies can prevent playback/capture.
- Physical QA: launch workspace, verify actual desktop and app routing; play music/video with screen on, then off; restore screen; resize portrait/landscape; unplug/reconnect. CI tests command construction only.

## Dependencies
Official scrcpy v3.3.4 static archive, ADB and server bundled unchanged in tools/. SHA-256 checked against pinned upstream docs during CI. Original notices are preserved; see THIRD-PARTY.txt. No separate Python, scrcpy or ADB installation for portable builds. No network download at runtime, except explicitly requested ADB Wi-Fi connection. ADB server uses local defaults; approve only trusted computers.

## Limits
App list uses package identifiers, not icons. Some non-launchable packages, secure screens, OEM policies, DRM, Android version and encoder constraints may prevent independent windows. Audio is forwarded to the computer by default for the first audio-enabled session. Closing launcher leaves scrcpy windows open. Save work before closing a virtual display. Actual USB connection, app streaming and multi-window behavior require physical phone testing. This is not an Android emulator.

## QA
python -m unittest discover -p 'test_*.py' -v
CI verifies packaged ADB/scrcpy versions and CLI flags, not physical devices.
