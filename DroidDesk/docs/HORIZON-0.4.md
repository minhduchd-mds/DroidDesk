# DroidDesk 0.4.0 Horizon — implementation notes

Baseline: v0.3.0, original history retained. This update keeps public Android API only in the app. No downloaded third-party code, no additional permissions, no Shizuku SDK dependency.

## Implemented
- Desktop shell: three original selectable wallpapers (stored in private preferences), translucent bordered Dock, new contrast palette, workspace date/status widget for wide screens, icon feedback.
- Launchpad: larger real app icons, search field, responsive column calculation, pin/recent behavior retained. Native placement remains a hint.
- Internal windows: draggable bottom-right resize handle, maximize/restore preserves previous dimensions. No external task resize is claimed.
- Mobile controller: connection-first layout, collapsible USB/HDMI details, search and launch real apps directly on selected external display. Android decides whether and how the activity opens. No arbitrary input injection.
- Optional companion shortcuts: Android Display Extend and Shizuku open installed launcher or upstream site; Display Mirror opens upstream site. These apps are separately installed and separately authorized by the user. No API integration or app-to-app command contract assumed.
- PC bridge: `python scripts/desktop_bridge.py pc` starts a scrcpy virtual display and requests DroidDesk controller; select the virtual display to open Desktop. `pc --empty` leaves out app startup. `display-info ID` and `tasks` read system info, `launch ID COMPONENT` remains a freeform request. Requires authorized ADB and compatible scrcpy. No global settings changes.

## Sources / independent research
- https://github.com/jqssun/android-display-extend (touchpad/keyboard, Shizuku)
- https://github.com/jqssun/android-display-mirror (virtual/physical sinks, companion)
- https://github.com/tohyas/DeskPad (alternative touchpad research; not bundled)
- https://github.com/Genymobile/scrcpy/blob/master/doc/device.md (virtual display/start app)
- https://developer.android.com/develop/adaptive-apps/guides/support-connected-displays
- https://developer.android.com/develop/adaptive-apps/guides/support-multi-window-mode
- https://android.googlesource.com/platform/frameworks/base/+/master/services/core/java/com/android/server/wm/WindowManagerShellCommand.java

## Acceptance tests (pending device/CI)
1. CI assembleDebug + lintDebug; install artifact; note Android version/model.
2. Preview desktop: select each wallpaper, reopen app, check preference retained. Verify Dock focus, keyboard, tooltip.
3. Resize internal notes window, maximize then restore, rotate, ensure clamped to canvas.
4. Launchpad search/empty results, narrow and wide displays, pin/unpin, icon after app removal.
5. HDMI attach/disconnect: report actual display and USB independently; test no DP Alt Mode; never claim signal from USB enumeration alone.
6. Phone app picker: select correct display, launch two apps, verify actual display and windowing mode with ADB tasks. Unplug before selecting app; explicit error expected.
7. Open companion shortcuts with/without app installed; no automatic grant. Test touchpad only through independently configured companion; compatibility varies.
8. PC bridge: start virtual display with current official scrcpy, select screen in controller, compare display-info with system. Disconnect and verify no stale session.
9. Verify accessibility at enlarged font, landscape, and small handset. No network permission; opening upstream links uses browser.

## Deferred
Native Shizuku privileged bridge, full cross-app pointer/keyboard injection inside DroidDesk, actual global task window management, density overrides, screen-off management, wired DisplayLink driver. These are not implemented. A passive monitor still needs supported video hardware or a compatible active receiver. No claim of DeX parity. Translucent UI is not live background blur. No build or hardware validation until CI/device run.
