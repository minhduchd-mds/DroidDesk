# Migration acceptance matrix
| Legacy subsystem | Alpha source | Before promotion |
|---|---|---|
| connect.py / bounded_io / log_tail | Rust process, session, device | compile, timeout/overflow tests, real USB/Wi-Fi |
| dashboard / theme / catalog_table | Tauri local UI | compare actual Mac UI, keyboard and device-state tests |
| catalog / bridge | catalog + session | real icons, request ack/recovery and multi-device |
| desktop_audio / host_media | session audio | physical playback, reconnect and cleanup |
| finder_core / file_transfer | list/download only | upload, user confirmation, race tests |
| lifecycle_policy / process_inspector | close owned host streams only | inspect, conservative protected app policy |
| adaptive_scheduler / stream_quality | fixed profile limits | measured thermal/RAM/codec admission |
| window_native | not migrated | native Windows/macOS controls |
| research/stream-lab | unchanged | separate verified Rust video engine research |
| Android patches | unchanged Kotlin/Java | JNI boundary and Android API compatibility |
| release packaging | CI binary only | locked deps, official tools, checksums, installer/signing |
