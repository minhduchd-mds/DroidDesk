# DroidDesk

Dùng ứng dụng Android trên màn hình máy tính.

**Android · Windows · macOS**　·　[Trang dự án](https://minhduchd-mds.github.io/droiddesk/)　·　[CI](https://github.com/minhduchd-mds/DroidDesk/actions)

## Trải nghiệm chính

Chọn điện thoại → Xác nhận kết nối USB → Mở ứng dụng trên desktop.

> Âm thanh và thao tác bàn phím phụ thuộc phiên bản Android và ứng dụng.

## Bắt đầu

Xem [Download and connect](#download-and-connect) để chọn gói cài đặt và ghép nối thiết bị.

## Cấu trúc chính

[`pc-connect/`](pc-connect/)　·　[`docs/`](docs/)　·　[`research/`](research/)

---

## Tài liệu kỹ thuật

**Turn your Android phone into a desktop workspace on Windows and macOS.**

[Downloads](https://github.com/minhduchd-mds/DroidDesk/releases) · [Build status](https://github.com/minhduchd-mds/DroidDesk/actions) · [Report a bug](https://github.com/minhduchd-mds/DroidDesk/issues)

![DroidDesk conceptual connection diagram](docs/assets/connection.svg)

*Illustration of the connection architecture, not an actual product screenshot.*

## Features

- Android desktop streaming and interaction through ADB and scrcpy.
- USB device discovery and wireless debugging pairing.
- Installed app catalog and supported app launching.
- Desktop audio forwarding, subject to Android and app compatibility.
- Shared-storage Finder with bounded downloads.
- Legacy Python desktop client: compact glass controls, performance diagnostics and session management.
- Rust + Tauri desktop client: experimental migration, not yet feature-complete. Track [integration PR](https://github.com/minhduchd-mds/DroidDesk/pull/3).

## Download and connect

1. Download a compatible portable bundle from [GitHub Releases](https://github.com/minhduchd-mds/DroidDesk/releases). Extract the entire archive; keep bundled tools together.
2. Enable Developer options on your Android phone (tap Build number seven times; menu varies by manufacturer).
3. Enable USB debugging, unlock your phone, connect a data-capable USB cable and approve the RSA authorization prompt.
4. Open DroidDesk Connect on the computer. Select the authorized device and install the compatible DroidDesk Android APK (v0.13.0 for the documented Rust alpha).
5. Open Android Desktop, then test an app, audio and shared files.

### Wireless connection (Android 11+)

Connect phone and computer to the same trusted network. Open Developer options > Wireless debugging > Pair device with pairing code. Enter the pairing address, pairing port and six-digit code in DroidDesk. Then connect using the separate address and connection port shown on the Wireless debugging screen. Pairing and connection ports can differ. Do not expose ADB to the public internet.

### Troubleshooting

| Problem | Action |
| --- | --- |
| No device | Try a data cable, unlock phone, enable USB debugging, check `adb devices -l`. |
| Unauthorized | Approve the RSA prompt on the phone; reconnect if necessary. |
| Wi-Fi pairing succeeds but no device | Verify the separate connection port and trusted network. |
| No audio | Check Android version, app capture restrictions and host output device. |
| App closes | Inspect [Actions](https://github.com/minhduchd-mds/DroidDesk/actions) and report OS, device model and logs without secrets. |

Do not run legacy and Rust Connect against the same phone simultaneously. Disable debugging when finished. Windows Rust client requires WebView2; use the complete portable bundle.

## Source and testing

- [Legacy client](pc-connect/README.md)
- [Quick test](pc-connect/QUICK-TEST.md)
- [Security reporting](SECURITY.md)
- [Technical documentation](docs/)
- [Rust alpha source and build guide](https://github.com/minhduchd-mds/DroidDesk/tree/feat/rust-edition/rust-connect)

Rust build (on the Rust branch, with Rust stable and Tauri system dependencies):

```sh
cd rust-connect
cargo test -p droiddesk-core
node --test tests/ui.test.cjs
cargo build --release -p droiddesk-connect
```

CI does not certify physical phone compatibility, audio playback, latency, independent HDMI desktop output or feature parity. Rust is an alpha; use the stable bundle for normal use and avoid unsaved work during experiments.

## Giới thiệu tiếng Việt

DroidDesk hướng tới trải nghiệm máy tính từ điện thoại Android: kết nối USB hoặc Wi-Fi, hiển thị desktop, mở ứng dụng, truyền âm thanh và tải tệp chia sẻ. Tải bản phù hợp tại Releases, bật gỡ lỗi USB hoặc gỡ lỗi không dây và xác nhận quyền kết nối trên điện thoại. Bản Rust đang thử nghiệm, chưa thay thế hoàn toàn bản Python.

## Feedback

Please include the DroidDesk version, host OS, Android version, connection mode and reproducible steps when opening an issue. Never include pairing codes or private device data.
