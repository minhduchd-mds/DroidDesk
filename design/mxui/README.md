# MXUI

- `mxui.tokens.json` là nguồn duy nhất. Sửa xong chạy `python3 design/mxui/generate.py` (kiểm tra tương phản và sinh CSS, XML, Kotlin, Python); `--check` để báo tệp lỗi thời.
- Tauri: `rust-connect/ui/mxui.css` + `mxui.js` (bảng lệnh Ctrl/⌘+K, hướng dẫn lần đầu). Mica (Windows 11) và Sidebar vibrancy (macOS) áp lúc chạy, thất bại thì giữ nền đặc. Khay hệ thống có Mở/Thoát.
- Android: chạy lần lượt các patch v0.7 → v0.13 rồi `python3 patches/v0.14.0-mxui-android.py <thư mục nguồn Android> design/mxui/android`. Chưa build, chưa thử trên máy thật; chưa có làm mờ nền thật (RenderEffect).
- Tk: `pc-connect/mxui_tokens.py` chỉ cấp màu cho theme cũ.
- Thử: `cd rust-connect && node --test tests/*.cjs`; `cargo check --target x86_64-pc-windows-msvc -p droiddesk-connect`.
