# DroidDesk Connect v0.17.1 — Compact Glass
User feedback from actual macOS v0.17.0: tiny labels, excessive button heights, header decoration, whitespace and hidden app table. 
Fix image-element padding and intrinsic dimensions; compact controls and status chips, readable pixel-based fonts, two aligned columns, a flexible table region with only table scrollbar, and a shorter footer. Empty catalog gives a useful message rather than a blank panel. No fake device/app data. The catalog and app action remain a utility inside Connect, never a separate PC Desktop or Launcher. 
Close old Connect, extract new ZIP, keep Android APK v0.13.0. Check the table header and rows are visible at startup, resize, connect USB, sync actual apps, choose a row, launch and test Desktop/audio. Test empty state and status details. Existing Android engine and lifecycle unchanged. 
CI verifies mapped Tk geometry when screen supports 1120x800 / 1000x650, including visible row and primary button requested height, in addition to previous state/dispatch tests. This is not a visual comparison or physical MacBook/phone test. True OS blur is not implemented.

[Technical notes](../docs/BATCH-16-COMPACT-GLASS.md)
