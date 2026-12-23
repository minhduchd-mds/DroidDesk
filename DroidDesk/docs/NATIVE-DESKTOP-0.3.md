# DroidDesk 0.3.0 — Native Desktop Preview

10 cumulative changes; one source ZIP, no third-party code vendored. No APK or device validation yet.

## How to use
1. Build via GitHub Actions (`Android debug APK`). Install artifact on trusted Android 10+ device.
2. Open controller, attach powered HDMI hub on a video-capable device. Choose display. Optional auto-launch only works while controller is resumed, for one eligible display.
3. In Launchpad choose system/default, center, left or right. Public launch bounds are hints; OEM can ignore them. Launchpad uses real installed launcher activities. Hold/right-click icon to pin. Dock lists pinned and requested launches, not verified running tasks.
4. Keyboard Ctrl+Shift+Space/N/F/W when DroidDesk has focus. Physical mouse and keyboard use OS routing.
5. For Android desktop mode, inspect Developer options (names vary). Secondary HOME declared, but Android picks launcher based on current HOME and OEM configuration. DroidDesk does NOT replace phone HOME; manual launch is fallback. No guarantee auto-selection.
6. No HDMI support? On computer with display, install official scrcpy and Android platform-tools. Enable USB debugging only for trusted computer, authorize manually. `python scripts/desktop_bridge.py pc` requests a separate virtual display. It does not turn a passive monitor into USB-C video-out. Launchpad may need to be opened manually on the created display.
7. `python scripts/desktop_bridge.py diagnose` reads system feature/display/USB info. Review before sharing. `python scripts/desktop_bridge.py launch DISPLAY_ID package/.Activity` requests windowing mode 5 via shell; only works on supported OEM/versions. No hidden API calls in APK. Disable USB debugging after test.
8. Optional Android Display Extend + Shizuku are separate apps; not bundled or integrated. Evaluate their licenses, permissions and compatibility before considering integration. No root required for base APK.

## Research references
- https://github.com/jqssun/android-display-extend — display routing, touchpad; many advanced features require Shizuku.
- https://github.com/farmerbb/Taskbar — freeform launcher and desktop mode on compatible devices.
- https://github.com/farmerbb/libtaskbar — integration with third-party launchers, depends on Taskbar/configuration.
- https://github.com/RikkaApps/Shizuku-API — opt-in privileged bridge; not added as dependency.
- https://github.com/Genymobile/scrcpy/blob/master/doc/virtual-display.md — PC virtual display.
- https://github.com/bravoyush/FreeformShell — experimental freeform overlay; investigate license and stability.
- https://github.com/bravoyush/lawnchair-desktop — experimental secondary launcher.
- https://github.com/coolchan03/Andesk — session-based launcher.
- https://source.android.com/docs/core/display/multi_display/system-decorations — system secondary HOME policy.
- https://developer.android.com/reference/android/app/ActivityOptions — launch display and bounds limits.

## Acceptance matrix (all hardware tests pending)
| ID | Test | Expected |
|---|---|---|
| T01 | Build and lint | Gradle exits 0; APK and checksum uploaded |
| T02 | Phone without video-out | No fake HDMI state; clear diagnostic |
| T03 | Compatible powered hub | Display ID appears; launch or explicit block |
| T04 | Hotplug with opt-in | One request per connected display; none when controller not resumed |
| T05 | Two displays | Manual selection; no automatic arbitrary selection |
| T06 | Unplug | Session closes or reports missing screen; no silent phone fallback |
| T07 | Two real apps | System windows on capable device; record actual display/windowing mode |
| T08 | Bounds center/left/right | OS may honor bounds or ignore; no fake success claim |
| T09 | Pin app/restart/uninstall | Dock persists pins; stale components not shown |
| T10 | Physical keyboard/mouse | Shortcuts in focused shell, long press/context pin |
| T11 | scrcpy PC virtual display | Display visible in Android, app launch subject to system policy |
| T12 | ADB freeform request | Explicit result; no global settings change |
| T13 | Secondary HOME system invocation | Correct display; no default-phone replacement |
| T14 | Permission/security audit | No internet, overlay, accessibility, root, or privileged permissions requested by APK |

## Not implemented yet
Privileged Shizuku service, true global app/task enumeration, cross-app resize/close/minimize, phone touchpad injecting into third-party apps, persistent background auto-launch, wireless streaming, DisplayLink driver. These need separate research and real-device validation. Do not market as DeX parity.
