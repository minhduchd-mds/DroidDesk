# DroidDesk 0.5.0 — Horizon installation preview

Changes: stronger primary CTA for an available external display or local preview, explicit re-scan, dedicated settings icon, and tag-based GitHub APK release. No direct Shizuku integration or new platform privileges.

- CI builds with JDK 17, Gradle 8.9, Android SDK 35. Assemble, lint, and apksigner verification gate publication.
- Tag v0.5.0 triggers a debug-signed APK pre-release. After CI succeeds, open https://github.com/minhduchd-mds/DroidDesk/releases/tag/v0.5.0 and download DroidDesk.apk. This URL is not available before publication.
- Android 10+. If prompted, allow installation from the specific browser/file manager. Keep Play Protect enabled. CI debug certificates may change; back up notes before uninstalling a previous build if an update is rejected for a certificate mismatch. Uninstalling deletes local app data. Use a private persistent signing key for production.
- Test local preview, then connect HDMI and choose the external display. Missing DP Alt Mode or OEM desktop restrictions cannot be corrected by an APK.
- Local SDK/Gradle and physical device unavailable. No compilation or physical HDMI test is claimed.
