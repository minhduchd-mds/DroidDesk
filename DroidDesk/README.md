# DroidDesk 0.4.0 — Horizon

Latest update: [Horizon architecture, features and test plan](docs/HORIZON-0.4.md). Previous version notes below are historical.

# DroidDesk Android — 0.3.0 (Native Desktop Preview)

**Đọc trước:** [Native Desktop 0.3 — hướng dẫn, nghiên cứu và test matrix](docs/NATIVE-DESKTOP-0.3.md). Bản mới thêm secondary HOME, launch bounds, ghim Dock, hotplug tùy chọn và bridge ADB/scrcpy. Chưa biên dịch APK hoặc thử thiết bị thật. Phần dưới là hướng dẫn build và các chức năng cơ sở Aurora vẫn được giữ.


Môi trường desktop Android đa hãng, ưu tiên chạy cục bộ, lấy cảm hứng từ Samsung DeX. Đây là **mã nguồn thử nghiệm**, chưa có APK đã biên dịch hoặc chứng nhận tương thích phần cứng.

## 1. Hiện có
- Controller trên điện thoại: tự cập nhật danh sách màn hình phụ Android công bố, kích thước vật lý, tần số quét, chọn màn hình để khởi chạy desktop.
- Desktop shell: menu bar, Dock icon, wallpaper Aurora, Launchpad dạng lưới, icon hệ thống, mở Activity theo display ID nếu Android cho phép.
- Cửa sổ nội bộ cho ghi chú, ứng dụng, thông tin phiên và xem tệp: kéo, thu nhỏ, khôi phục, phóng to, đóng.
- Ghi chú lưu cục bộ; đọc tệp văn bản UTF-8 qua Storage Access Framework, tối đa 64 KiB hiển thị.
- Chuột và bàn phím vật lý qua cơ chế Android, chế độ preview trên điện thoại, thoát desktop.
- Không quyền Internet, không root, không ADB trong app, không quyền truy cập toàn bộ bộ nhớ.

**Chưa có:** điều khiển cửa sổ nổi tùy ý của app bên thứ ba; touchpad từ điện thoại, Wi-Fi streaming, DisplayLink, PC bridge tích hợp trong APK (đã có script scrcpy chạy trên PC), trình quản lý tệp đầy đủ, trình chiếu bảo mật DRM, 4K/60 FPS được kiểm chứng. Không cam kết mở được desktop độc lập trên mọi máy.

## 2. Cách nhanh nhất để lấy APK bằng GitHub Actions
1. Giải nén ZIP. Tạo repository GitHub riêng tư, ví dụ `DroidDesk-Android`.
2. Đưa toàn bộ nội dung thư mục lên repo (kể cả `.github/workflows/android-build.yml`), commit vào `main`.
3. Mở Actions → Android debug APK → Run workflow, hoặc xem lần chạy tự động sau khi push.
4. Chỉ khi job xanh: mở run → Artifacts → tải `DroidDesk-debug-APK`; giải nén và lấy `app-debug.apk`.
5. Chuyển APK vào điện thoại Android 10+, mở bằng trình quản lý tệp. Nếu được hỏi, chỉ cấp quyền cài app từ nguồn đó cho lần cài này; tắt lại sau đó. Không bỏ qua cảnh báo Play Protect một cách máy móc. APK debug chỉ dành cho thử nghiệm.
6. Mở DroidDesk, chọn preview trước; cắm hub USB-C/HDMI vào thiết bị có hỗ trợ xuất video. Nếu Android công bố màn hình phụ, chọn màn hình tương ứng. Dùng chuột/bàn phím USB hoặc Bluetooth.

Nếu CI thất bại: đọc log Gradle/Lint, dùng `AGENTS.md` để giao agent sửa; không dùng APK từ nguồn lạ. Workflow đã được viết nhưng chưa được thực thi ở đây.

## 3. Build trên Windows 11 hoặc macOS/Linux
Công cụ cố định: JDK 17, Gradle 8.9, Android SDK Platform 35 và Build Tools 34.0.0, AGP 8.7.3, Kotlin 2.0.21. Không cần NDK. Dự án dùng Android Views native để giảm phụ thuộc; Compose có thể bổ sung sau.

- Cài Android Studio từ https://developer.android.com/studio ; SDK Manager → Android SDK 35 và Build Tools 34.0.0; chấp nhận giấy phép SDK.
- Cài JDK 17; đặt `JAVA_HOME` và `ANDROID_HOME` trỏ đúng thư mục SDK; thêm `platform-tools` vào PATH nếu dùng ADB. Android Studio có thể tạo `local.properties` tự động khi mở project.
- Tải Gradle 8.9 tại https://gradle.org/releases/ ; kiểm tra SHA-256 công bố ở https://gradle.org/release-checksums/ ; giải nén, thêm thư mục `bin` vào PATH.
- ZIP không chứa Gradle wrapper JAR vì môi trường tạo không có Gradle và không thể tải dependency. Khi đã cài Gradle, tạo wrapper chuẩn nếu muốn: `gradle wrapper --gradle-version 8.9` rồi commit các file wrapper sinh ra. Không tải JAR từ nguồn không rõ.
- Mở project trong Android Studio; Gradle JDK = JDK 17. Đồng bộ dự án rồi Build → Build Bundle(s) / APK(s) → Build APK(s), hoặc chạy lệnh bên dưới trong thư mục gốc.

```powershell
# Windows PowerShell
 gradle --no-daemon :app:assembleDebug :app:lintDebug
```
```bash
# macOS/Linux
bash scripts/build.sh
```
APK: `app/build/outputs/apk/debug/app-debug.apk`.

Cài qua ADB (tùy chọn; bật USB debugging, xác nhận đúng máy tính tin cậy rồi tắt sau khi thử):
```bash
adb devices
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

## 4. Cấu trúc
```
app/src/main/java/com/droiddesk/workspace/
  MainActivity.kt       Mobile controller
  DesktopActivity.kt    Desktop shell, công cụ nổi
  DisplayEngine.kt       Danh sách màn hình + kiểm tra policy + khởi chạy
  AppCatalog.kt         Danh sách Activity launcher
  Ui.kt                 Design primitives + system insets
  MacVisuals.kt          Wallpaper và icon vector gốc
  DeskPresentation.kt   Trình chiếu dự phòng giới hạn
app/src/main/AndroidManifest.xml
.github/workflows/android-build.yml
scripts/                Build local
AGENTS.md               Handoff cho Claude Code/Codex
 docs/                  Kiến trúc, roadmap, QA, bảo mật, nguồn tham khảo
```

## 5. Giới hạn vật lý
Cổng USB-C không đồng nghĩa có video-out. Hub thụ động không bổ sung DisplayPort Alt Mode cho máy thiếu phần cứng. Màn hình mirror không nhất thiết xuất hiện là display độc lập. Nếu máy có DeX/desktop mode riêng, OEM có thể chiếm quyền xử lý màn hình. DroidDesk đóng phiên nếu nhận thấy shell nằm sai màn hình. Vị trí thực tế của ứng dụng bên thứ ba cần kiểm tra trên từng cấu hình.

## 6. Trạng thái kiểm chứng
Bản 0.3.0 thay đổi mã nguồn, chưa có Android SDK/Gradle để build APK hoặc lint trong môi trường hiện tại; không kế thừa kết quả build của 0.1.0. Không có kiểm thử hub vật lý. Chạy workflow trước khi cài.

## 7. HDMI/USB — quy trình thử
1. Cắm nguồn PD vào hub nếu hub cần nguồn, chọn đúng HDMI input trên màn hình, thử cáp và hub bằng thiết bị đã biết có video-out.
2. Mở DroidDesk, cắm hub, đợi vài giây hoặc nhấn Quét lại kết nối. Controller theo dõi DisplayManager, USB attach/detach và kiểm tra định kỳ trong foreground.
3. Nếu thấy màn hình, thử Mở Desktop. Nếu Android chặn và màn hình có Presentation, thử Trình chiếu dự phòng (chỉ nội dung nội bộ, giữ controller ở foreground).
4. Nếu thấy USB nhưng không thấy display, kiểm tra thông số video-out/DP Alt Mode của đúng model điện thoại. USB Host chỉ là khả năng USB data, không xác nhận video-out. Nếu HDMI đang mirror, Android có thể không cung cấp display độc lập.
5. Nhấn Sao chép báo cáo kết nối và gửi cùng model hub, cáp, nguồn, ảnh trạng thái màn hình. Không chứa serial USB, nội dung file hay ghi chú; báo cáo có model điện thoại và VID/PID thiết bị USB.

Xem [changelog 0.3.0](docs/CHANGELOG-0.3.0.md) và [test matrix 0.3.0](docs/NATIVE-DESKTOP-0.3.md).

## Horizon 0.5.0 APK preview
See [release instructions](docs/RELEASE-0.5.md). Tag `v0.5.0` triggers a debug APK pre-release after CI succeeds.

## 0.6 Hardware & Window Lab
See [test protocol](docs/HARDWARE-LAB-0.6.md). New native two-task probes, visual confirmation, local event history and ADB evidence collection. Still not a privileged Window Manager replacement. For Windows APK CI, push main and tag `v0.6.0` only after integrating with the existing history. GitHub Actions runs Python tests, JVM unit tests, Android build and lint, then publishes a signed debug APK on tag push. Physical HDMI tests are mandatory before declaring compatibility.
