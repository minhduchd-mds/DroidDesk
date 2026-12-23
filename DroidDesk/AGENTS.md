## Latest milestone — 0.4.0 Horizon
Read `docs/HORIZON-0.4.md` first. Preserve public-API core, do not label companion shortcuts as native Shizuku integration. Run CI and hardware acceptance before further claims.

# DroidDesk — Agent handoff / quy tắc đóng góp

## Mục tiêu
Tạo Android desktop workspace chạy trên màn hình ngoài, không dựa riêng vào Samsung DeX. Giữ mobile controller độc lập; fallback preview khi hệ thống không cung cấp secondary display. Ưu tiên local-first, không root, không quyền hệ thống trái phép.

## Bắt đầu
1. Đọc README, docs/NATIVE-DESKTOP-0.3.md (ưu tiên mới nhất), docs/ARCHITECTURE.md, TEST_PLAN.md, ROADMAP.md, SECURITY.md trước khi sửa.
2. Đọc toàn bộ source hiện tại; xác minh API Android, không giả lập việc tính năng đã hoạt động.
3. Cài toolchain cố định hoặc dùng GitHub Actions. Chạy assembleDebug + lintDebug; sửa lỗi thật trước khi thêm tính năng. Lưu log và tên thiết bị/Android build.
4. Test preview bằng emulator; thử màn hình giả lập qua Developer options → Simulate secondary displays nếu được hỗ trợ. Thử USB-C/HDMI thật, không đánh đồng với emulator.
5. Mọi tính năng cần acceptance criteria, error state, disconnect/reconnect handling, UX có keyboard navigation và accessibility.

## Quy tắc kỹ thuật
- Không dùng reflection/hidden API, root, ADB trong app tiêu chuẩn; không bypass DRM/chính sách Android.
- Không tự mở Activity nền. Auto-launch chỉ khi controller đang resumed và người dùng bật tùy chọn.
- App ngoài phải dùng DisplayEngine; WindowPreset chỉ là hint Android, không bảo đảm windowing mode; Dock lưu yêu cầu mở, không phải danh sách đang chạy; không tự thao tác với app khác hoặc mô phỏng khả năng quản lý cửa sổ ngoài.
- Không thu thập danh sách app, file hoặc ghi chú lên cloud; không thêm permission nếu chưa có threat model.
- Cô lập display session và kiểm tra actual display ID; xử lý unplug, rotation, resize, process death.
- Không đưa secrets, debug signing key, APK chưa kiểm chứng vào repo. Không thay build pin khi chưa ghi rõ lý do.
- Giữ UI dark, dùng palette Ui.kt, spacing 4/8/12/16/24dp; hỗ trợ mouse, keyboard, screen reader; test font scale.

## Milestone tiếp theo (P0)
- Biên dịch thành công trên CI; đánh giá lint.
- Chụp màn hình preview + màn hình phụ; xác nhận app mở được đúng display.
- Test thiết bị Samsung/Pixel/Android OEM khác; ghi trạng thái native/mirror/blocked.
- Refactor DesktopActivity thành DesktopShell, InternalWindowController và ToolWindows sau khi baseline chạy.
- Thêm unit test cho state reducer cửa sổ và instrumentation test cho controller. Sau đó nghiên cứu Android Display Extend + Shizuku cho touchpad và native task control; không đánh đồng script ADB với APK.

## Definition of done
Build pass, lint pass hoặc có ngoại lệ được giải thích; test matrix có bằng chứng; tài liệu ghi đúng giới hạn; không gọi APK thử nghiệm là bản thương mại. Không cam kết DeX parity nếu chưa thử trên thiết bị thật.
