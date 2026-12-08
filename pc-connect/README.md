# v0.17.2 — Compact Glass geometry fix
CI v0.17.1 failed on Windows (11px table) and macOS ARM64 (22px table), below the 65px assertion. Do not lower or remove that test. Root cause: fixed-height control panels used too much vertical space on mapped windows. Allocate minimum 190 logical pixels to catalog panel, adapt to actual window and fixed chrome height; on short windows collapse ADB and secondary shortcut panels into the always-available Công cụ menu. Retain Desktop Android, display/audio and performance controls. Restore full panel order on a taller window. Compact status previews keep the full text in Chi tiết trạng thái.
Unit test height policy, mapped 1120x800 / 1000x650 resize roundtrip (where screen supports sizes), visible row, 65px table minimum and 54px primary button maximum, menu dispatch and offline gating. Print actual geometry in CI. The APK and streaming engine are unchanged; no separate PC Launcher. Physical visual/audio testing is still required. 
Use a fresh ZIP; keep Android v0.13.0. At short heights use Công cụ to access ADB, Wi-Fi, Finder, task manager and Performance Lab.

[Technical notes](../docs/BATCH-17-GEOMETRY-FIX.md)
