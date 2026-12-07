# DroidDesk Connect 0.13.1 — Android Desktop Hotfix (experimental)
Portable Windows/macOS companion. Android apps run on the phone and appear in separate host windows through scrcpy virtual displays. No HDMI or DroidDesk APK required for this mode.

## Advanced Desktop
Dock and session list can request native focus, minimize and snap for owned scrcpy windows. macOS may ask for Accessibility/Automation permissions. Workspace saves a local app-list recipe and restores sequentially; Finder uploads only to shared Download after confirmation. Clipboard editor is local text only. See [Batch 07](../docs/BATCH-07-ADVANCED-DESKTOP.md).

## Desktop Experience
Open Native Desktop; use Ứng dụng for Launchpad, right-click or Ctrl-click an icon to pin, and Finder for bounded shared-file navigation and explicit copies. Control Center changes wallpaper and initial placement for new app windows. Activity history is local and does not include Android notifications. See [Batch 06](../docs/BATCH-06-DESKTOP.md).

## GPU & adaptive scheduler
Bundled scrcpy 5.0.1 uses GPU decode automatically when possible. Performance Lab offers auto/native/software decoder, read-only thermal/RAM admission for new streams and device-wide audio-only toggle. Task Manager offers confirmed release/reopen without Force Stop; it is not transparent suspend. See [Batch 05](../docs/BATCH-05-GPU-SCHEDULER.md). Android v0.12 remains compatible.

## Performance Lab
Install Android v0.12, connect, close streams, open Performance Lab and read encoder capabilities. Choose codec, orientation and experimental single-stream mode. Open an app from Native Desktop; confirm the mode. Set quality to Tắt to return to Balanced. FPS samples are measured log reports, not certification. See [Batch 04](../docs/BATCH-04-PERFORMANCE.md).

## Lifecycle and Task Manager
Open Task Manager from Connect or Native Desktop. Select a previously launched app to inspect PID/PSS, close its stream or opt in to confirmed Force Stop (eligible third-party media apps only). Disconnect and Connect exit clean local owned streams, not all Android processes. Reconnect inspection is read-only. Minimize does not suspend encoding; see [Batch 03](../docs/BATCH-03-LIFECYCLE.md).

## Real application icons
Install Android v0.11 debug APK and authorize ADB, then open Native Desktop and click Đồng bộ icon. Android renders the actual launcher icon and label; cached in memory per selected device. If catalog unavailable, package names and neutral placeholders remain. Search by label or package. See [Batch 02](../docs/BATCH-02-APP-LAUNCHPAD.md).

## Native desktop
Open Native Desktop for PC-rendered shell, bounded read-only Files pane and separate app windows. Escape closes Files. See [Batch notes](../docs/BATCH-01-SAFE-DESKTOP.md). Legacy Files requires Android v0.10. 60 FPS is experimental; 4K remains planned.

## Start
1. Download the All-in-One ZIP for your operating system and CPU. Extract the entire folder, keeping tools/ alongside the executable.
2. Windows x64: run DroidDeskConnect.exe. macOS Intel or Apple Silicon: open Launch-DroidDesk.command, or run ./DroidDeskConnect from Terminal in the extracted directory. If executable permissions are missing, use chmod +x DroidDeskConnect Launch-DroidDesk.command tools/adb tools/scrcpy. The companion is unsigned/not notarized; verify checksums before approving execution.
3. On Android, enable Developer options and USB debugging. Use a data-capable cable, unlock the phone, and approve only the trusted computer fingerprint. Some Windows phones need their OEM USB driver; never install random drivers.
4. Connect automatically scans every 3 seconds. Select the authorized device, then click Test connection. This checks ADB authorization, model, SDK and scrcpy CLI features.
5. Click Test app window to open Android Settings in an independent virtual display. Verify the window is visible, can resize and responds to keyboard/mouse. This is the physical test, not an automatic pass.
6. Search installed package identifiers and open selected app. Repeat for other apps; Mirror phone is the fallback.
7. Wi-Fi (Android 11+): on a trusted network, enable Wireless debugging. Click Pair Wi-Fi, enter the IP and pairing port plus six-digit code from the phone. Then click Connect Wi-Fi using the separate debugging port displayed on the main Wireless debugging screen. No legacy port 5555 exposure. Revoke access when done.

## Performance profiles (v0.5)
Default Balanced: Workspace 1280x720/120 at 15 FPS / 1 Mbps; app 540x960/180 at 30 FPS / 2 Mbps; maximum 3 total sessions per device. Saver: Workspace 960x540/120 at 12 FPS / 1 Mbps; app 480x854/160 at 20 FPS / 1 Mbps; max 3. High: Workspace 1920x1080/160 at 30 FPS / 4 Mbps; app 720x1280/240 at 45 FPS / 4 Mbps; max 4. H.264 selected; no added video buffer. FPS and bitrate are configured ceilings/targets, not measured throughput. Manual app layouts retain their orientation but are downscaled to profile budget. Changing profile does not reconfigure running scrcpy sessions: close/reopen to apply. Existing sessions are not automatically killed. Child requests are queued and spaced at least 1.2 s apart; ADB device scans slow while sessions are open; scrcpy help cached. One audio owner per device. Session manager lists configured size/FPS and closes a selected session with confirmation. Resource snapshot reads memory, CPU and thermal data on demand. No root, no changes to thermal controls or system clocks. Android v0.9 remains compatible.
Physical QA: on same USB/Wi-Fi link, compare v0.4.1 and v0.5 with desktop alone then two apps (one playing media), same content, 5 min per stage; record actual FPS/visible stutters, CPU, thermal status, memory and audio continuity. Minimized windows still encode. True pause/resume and a single-stream compositor are future architecture work.

## Independent windows from Workspace
Install Android v0.9 debug APK and use the Connect v0.4 "Mở Desktop DroidDesk" button. The authorized ADB connection writes an expiring session token in DroidDesk's private app directory using run-as. Desktop clicks on the scrcpy virtual display append a bounded package-launch request to that directory; Connect polls only this private mailbox. No network listener, root, global Android setting change or third-party overlay. If the PC is not active, the scrcpy desktop refuses to open a full-screen app rather than obscuring the Dock. The feature requires a debuggable APK and an Android display named scrcpy.
The host opens each app in an independent portrait virtual display, initially placed near the right side of the host screen. Use the OS title bar to minimize, maximize, resize or close. The workspace remains open behind it. Closing an app window destroys that virtual display (not a global force-stop); save work first. Up to three child sessions plus workspace; audio remains with the original owner. The device encoder can support fewer sessions. Native HDMI mode retains Android system freeform behavior; this feature does not grant native WindowManager privileges.
If routing fails, launch the app directly from Connect's package list. Physical validation: open Desktop, click app icon, verify separate window, close window, verify workspace remains; repeat with two apps and minimize/restore. Verify screen-off and audio. 

## Workspace and media
- Mobile (720×1280), Tablet (1280×800), Media (1920×1080/240 dpi), and Desktop (1920×1080/160 dpi) create separate virtual-display geometries. Applications may still enforce portrait or mobile UI.
- Install DroidDesk Android v0.9+ from Releases, then use "Mở Desktop DroidDesk" to request a Full HD desktop on a secondary virtual display. This is a real Android launcher session, not guaranteed OEM freeform support.
- "Tắt màn hình điện thoại khi mở" requests scrcpy screen-off at the start of the first session. "Giữ thức khi cắm sạc" requests stay-awake while charging. Unlock first, particularly on Android 11. Screen-off is not power-off or a lock-screen bypass. In a scrcpy window, left Alt+O turns the screen off, Alt+Shift+O restores it; physical power button is the fallback. Device-specific behavior must be verified.
- Audio defaults to computer; select "Điện thoại" to avoid capture. "Cả hai" needs Android 13+ and apps can opt out. Audio forwarding is whole-device, not per-app. One capture session per selected device in Connect; later windows can be opened muted. Closing the owner ends capture; reopen a window to resume. Do not run another audio-capturing scrcpy instance at the same time.
- If Opus encoding fails, choose AAC and reopen. If video works but sound does not, check the Windows output device/volume, unlock the phone, and test a normal local media file. DRM/secure content and OEM policies can prevent playback/capture.
- Physical QA: launch workspace, verify actual desktop and app routing; play music/video with screen on, then off; restore screen; resize portrait/landscape; unplug/reconnect. CI tests command construction only.

## Dependencies
Official scrcpy v3.3.4 static archive, ADB and server bundled unchanged in tools/. SHA-256 checked against pinned upstream docs during CI. Original notices are preserved; see THIRD-PARTY.txt. No separate Python, scrcpy or ADB installation for portable builds. No network download at runtime, except explicitly requested ADB Wi-Fi connection. ADB server uses local defaults; approve only trusted computers.

## Limits
App list uses package identifiers, not icons. Some non-launchable packages, secure screens, OEM policies, DRM, Android version and encoder constraints may prevent independent windows. Audio is forwarded to the computer by default for the first audio-enabled session. Closing Connect asks to close its owned scrcpy windows; no automatic package-wide Force Stop on exit. Save work before closing a virtual display. Actual USB connection, app streaming and multi-window behavior require physical phone testing. This is not an Android emulator.

## QA
python -m unittest discover -p 'test_*.py' -v
CI verifies packaged ADB/scrcpy versions and CLI flags, not physical devices.

## Ultra Edition test candidate
Read QUICK-TEST.md included in each ZIP. Official engine defaults remain unchanged; optional Lab is a separate experimental bundle. Run the bundled executable with `--self-test` for a headless startup check. See [Batch 10](../docs/BATCH-10-ULTRA.md).

## v0.13.1 hotfix
Use Desktop Android as primary workspace. Native Desktop is optional. See QUICK-TEST.md and [Batch 11](../docs/BATCH-11-LAUNCH-HOTFIX.md).
