# DroidDesk 0.6 — Hardware & Window Lab

Base: v0.5.0 (f7d7be7). Goal: distinguish physical HDMI evidence, Android logical displays, Activity routing and native windowing. No root, automatic global settings changes, hidden API reflection or direct Shizuku integration in this release.

## On-phone validation
1. Disconnect USB-C hub, open controller. Disable auto-launch while testing. Note model, OS build, adapter, cable, monitor input and hub power. Check baseline report.
2. Connect a known-good USB-C DisplayPort Alt Mode adapter or powered HDMI hub to a compatible phone, with the monitor on the correct HDMI input. Wait for Android to enumerate displays; press scan again. USB enumeration alone does not prove video, and an absent USB entry does not prove no cable.
3. On the selected external display card, press **Test HDMI + 2 cửa sổ Android thật**. Two separate resizable native document Activities are requested with left/right bounds hints. They show six-digit challenge, actual display ID, task ID, measured pixel size and `isInMultiWindowMode`. Check the real monitor, not a virtual display or phone. Enter its code from controller to record user-confirmed visibility. A wrong display closes its probe. A user confirmation is historical evidence, not transport detection or EDID authentication.
4. In the monitor, visually check simultaneous windows and Android system decorations. Drag, resize, maximize, restore and focus each. Record observed results. `TWO_MULTI_WINDOW_TASKS` means two distinct own tasks reported started/shown and multi-window on the requested display. It does not establish simultaneous unobscured visibility, actual freeform mode (split-screen also reports multi-window), correct left/right geometry, or third-party support. Verify those independently.
5. Try opening two third-party apps (e.g. browser and calculator) using remote app launcher. Check actual display and Android window mode using ADB. No task-wide control is available to normal APKs; system/OEM decides actual placement and resizing.
6. Unplug cable with probes open: controller or probe display listener invalidates the session, clears current results, and preserves process-local timeline. Replug and start a new test. End a test manually before enabling auto-launch again. Probe tasks close when they next observe expired session; use their close controls if still visible.
7. Copy report + timeline from controller. Process restart clears all validation state. Logs are local, bounded, no device serial collected by app. Do not share raw ADB logs without review.

## Evidence levels
- NO_EVIDENCE: no enumerated USB or secondary logical display; not a hardware diagnosis.
- USB_ONLY: USB enumerated but no secondary logical display; possibly incompatible hardware, cable, hub or OS mirror-only behavior.
- DISPLAY_UNAVAILABLE: secondary display exists but none public and ON.
- DISPLAY_READY: public ON logical display candidate, not proof of wired HDMI.
- User visual confirmation: code read from monitor and entered on phone, subject to tester accuracy.
- Window evidence: actual destination, task IDs, measured sizes and Android multi-window flag for own activities.
- True desktop freeform: verify system `dumpsys` evidence plus visual interaction. Never infer from return code of startActivity/am or feature flag alone.

## ADB evidence (Windows / macOS / Linux)
Requires Python 3, official platform-tools, explicit USB debugging authorization (prefer wireless debugging on trusted local network if USB-C is occupied by HDMI). Select correct device serial if multiple. No root needed. All capture files may contain package names, device IDs, window titles and other personal info; review and redact. No data transmitted automatically.

```sh
python scripts/hardware_lab.py capture qa-before
python scripts/hardware_lab.py capture qa-hdmi-connected
python scripts/hardware_lab.py capture qa-two-probes
python scripts/hardware_lab.py capture qa-after-unplug
```

Inspect `manifest.json` for missing/failed commands; a successful capture does not establish pass. Compare `display.txt`, `usb.txt`, `window-displays.txt`, `activity-tasks.txt`, `root-tasks.txt` and `input.txt`. Find probe/app task IDs, actual displayId, mode/windowingMode (freeform, not fullscreen or split-screen), bounds and visible state. OEM output formats differ; there is intentionally no brittle universal parser or automatic pass. Native HDMI transport should be corroborated by physical observation and display type/port in system dump where available.

Optional system commands, on a test device only:

```sh
# Example IDs ONLY: replace with verified external display ID and installed explicit component
python scripts/desktop_bridge.py launch 2 com.example.app/com.example.app.MainActivity
# Replace task 42 with confirmed task ID on target display, and choose in-range coordinates
python scripts/hardware_lab.py resize 42 50 50 850 650 --confirm
python scripts/hardware_lab.py capture qa-after-resize
```

The resize command requires explicit confirmation and valid bounds; it uses ADB shell `am task resize`, not public APK permissions. Verify actual bounds and task identity before/after; return code 0 means only request completed. OEM can reject or ignore it. No automatic resizing of unknown tasks. ADB launch script already uses `--windowingMode 5` (freeform hint); it is not guaranteed. Revoke debugging authorization after testing.

## Acceptance matrix (physical tests still pending)
| ID | Scenario | Expected evidence |
|---|---|---|
| H01 | No cable | no false HDMI pass |
| H02 | USB hub/data only | USB_ONLY if enumerated; no false display |
| H03 | Compatible direct DP/HDMI cable | logical display + observed code |
| H04 | Powered hub, mouse, keyboard | external picture and input events; system input dump |
| H05 | Monitor off/wrong input | no visual confirmation; logical display may remain |
| H06 | Unplug during test | invalidated session, no stale current pass |
| H07 | Replug 20 cycles | new test each cycle, no crash/duplicate desktop |
| H08 | 1080p/4K, rotation, resolution switch | dimensions update; no clipping |
| H09 | Two external/virtual displays | explicit selection and correct routing |
| H10 | Unsupported phone or mirror-only | honest diagnostic, no promised HDMI |
| W01 | Two native probes | different task IDs, expected display, measured bounds |
| W02 | System ignores freeform hint | report does not claim freeform |
| W03 | Move/resize/maximize/restore | verified mode and bounds before/after |
| W04 | Switch focus, mouse, keyboard | actual input routed to chosen window |
| W05 | Open 2 third-party apps | actual task/mode/display evidence |
| W06 | Close one probe | visibility false, no current two-window pass |
| W07 | Screen sleep/resume, lock/unlock | no stale result; retest if invalidated |
| W08 | Rotate / reconnect / process death | no stale visual pass after restart |
| W09 | OEM denies display launch | error or wrong-display evidence, no false pass |
| W10 | ADB resize denied or ignored | report actual bounds; no false success |

## References
- https://developer.android.com/reference/android/app/ActivityOptions#setLaunchBounds(android.graphics.Rect)
- https://developer.android.com/develop/ui/views/layout/support-multi-window-mode
- https://source.android.com/docs/core/display/multi-window
- https://source.android.com/docs/core/display/multi_display/testing-dev-environment
- https://android.googlesource.com/platform/frameworks/base/+/master/services/core/java/com/android/server/am/ActivityManagerShellCommand.java
