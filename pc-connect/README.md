# DroidDesk Connect 0.1.0 (experimental)
Windows/macOS companion for DroidDesk Android. Runs Android apps on the PHONE and displays each session in a real resizable host window using scrcpy virtual displays. Does not execute Android binaries natively on desktop. HDMI is not required.

## Setup
- Install official recent scrcpy with --new-display and --start-app: https://github.com/Genymobile/scrcpy/releases
- Windows: extract official scrcpy ZIP; place adb.exe, scrcpy.exe and ALL accompanying files in a tools folder beside DroidDeskConnect.exe, or add official scrcpy folder to PATH.
- macOS: install scrcpy and adb (Homebrew: brew install scrcpy; brew install --cask android-platform-tools). Launch the binary from Terminal if GUI PATH is missing. The experimental binary is not Apple-notarized. Alternatively run source using Python 3.11+ with tkinter: python3 connect.py.
- Enable Android Developer options and USB debugging; connect a DATA cable, unlock phone and approve the computer fingerprint. Do not approve unknown computers.
- Android 11+ wireless: enable Wireless debugging on a trusted private network, use adb pair IP:PAIR_PORT and enter the code interactively, then adb connect IP:DEBUG_PORT (different port). Refresh devices in Connect. No automatic legacy port 5555 exposure. Disconnect and turn off debugging when finished.
- Select device, load packages, choose an app, open selected app. Repeat for different packages. Use Mirror phone if virtual displays are unsupported. Search com.droiddesk.workspace to find DroidDesk if installed under that package.
- App list contains package identifiers, including non-launchable system packages. Some Android/OEM policies, DRM, secure screens, camera, single-task apps and encoder limits can prevent independent display sessions. Audio is off by default to reduce simultaneous session conflicts.
- Closing a virtual display may move apps back to the phone or terminate their Activity; save work first. Closing Connect leaves scrcpy windows open.
- Local only, no server, account, telemetry, APK installation or third-party downloads at runtime. ADB is powerful: use trusted devices and revoke access when done.

## Tests
python -m unittest discover -s . -p 'test_*.py' -v
Tests cover parsing and command construction; physical Android connection, real app windows and macOS/Windows GUI runtime require device testing.
