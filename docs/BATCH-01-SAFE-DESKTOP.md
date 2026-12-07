# Batch 01 — Safe Native Desktop
10 local-style commits, one ref update. Android v0.10 + Connect v0.6.
- Legacy Files does not invoke SAF on secondary display; bounded 82% x 80% panel, close/back, no maximize. Primary phone retains SAF.
- Native PC shell uses no desktop encoder; app streams remain separate. App identifiers, not real icons. Bounded Files browser lists shared folders only; no file content, download, deletion or private data access. Escape closes the pane. Legacy recovery closes only the legacy stream after confirmation; save work first.
- Single-stream 60 FPS cap is experimental. Encoder listing is not capability certification. 4K, hardware decode, adaptive live capture and polished icon grid remain planned.
- Native PC shell works with v0.9 APK or without APK for separate apps; legacy Files requires v0.10. Test on real Mac/Windows and Redmi: open Files, folder, Back, Escape, close; open two apps and verify desktop survives; test legacy Files, 60 FPS, audio and reconnect. No physical device benchmark yet.
