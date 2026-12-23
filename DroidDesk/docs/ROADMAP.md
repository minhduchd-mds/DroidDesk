# Roadmap / phạm vi sản phẩm

## Mốc cần hoàn thiện trước

Trên một điện thoại có xuất hình độc lập, người dùng cắm màn hình, giữ controller trên điện thoại, mở **Ứng dụng** ở desktop và dùng một ứng dụng đã cài bằng chuột hoặc bàn phím. Ưu tiên chứng minh luồng này trên phần cứng trước khi phát triển touchpad hoặc quản lý cửa sổ.

1. Chạy workflow Android debug APK với Gradle 8.9 và lưu kết quả assemble/lint.
2. Dùng cùng APK để thử preview, màn hình phụ giả lập rồi USB-C/HDMI thật. Thử trình duyệt, trình xem ảnh và một ứng dụng bên thứ ba có sẵn trong hồ sơ thử. Ghi kết quả từng app, kể cả khi Android mở lại task cũ trên điện thoại.
3. Chỉ xác nhận một cấu hình hỗ trợ desktop độc lập khi thấy controller và app chạy trên hai màn hình riêng, quay lại được desktop, rút/cắm lại cáp được. Ghi riêng trường hợp chỉ phản chiếu, bị chặn hoặc không có tín hiệu. Các ca chi tiết nằm trong TEST_PLAN.md.

| Phase | Mục tiêu | Tiêu chí nghiệm thu |
|---|---|---|
| 0.1 | Baseline source và native secondary display | Build/Lint pass; preview; mở shell trên màn hình thật hỗ trợ; log fallback |
| 0.2 | Desktop polish, input, cửa sổ nội bộ | Keyboard shortcut, window state reducer, drag/resize, focus, rotate, accessibility, persisted layout |
| 0.3 | Local touchpad | Phone controller thao tác con trỏ trong DroidDesk qua session nội bộ; không tiêm input vào app khác; stop rõ ràng |
| 0.4 | OEM desktop compatibility | Thử Android desktop/freeform đã được OEM bật; lập bảng thiết bị, không ép bằng hidden API |
| 0.5 | PC Bridge (optional) | Client Windows/macOS có xác thực; demo scrcpy/ADB riêng, opt-in; USB chỉ là data transport, không phải HDMI |
| 0.6 | Wireless workspace | Receiver rõ ràng, pairing, encryption, revoke, latency benchmark; chỉ stream nội dung được phép |
| 1.0 | Release | Signed release, privacy policy, threat model, regression tests và thiết bị được xác minh |

4K/60 FPS chỉ là mục tiêu, không được chứng minh bởi mode của màn hình. Đo frame time, latency, nhiệt độ và RAM trên mỗi thiết bị. DisplayLink là hướng nghiên cứu với adapter/driver tương thích; mirror không phải desktop mở rộng. Không thêm Linux/AI trước khi baseline ổn định.

## Contribution / PR
- Branch `feat/<module>` hoặc `fix/<issue>`, PR ghi mục tiêu, test, screenshot, giới hạn.
- Một PR một thay đổi; giữ cấu hình build cố định trừ khi cần.
- Khi dùng OSS, kiểm tra license ở đúng commit, ghi NOTICE và nguồn; không sao chép mã chưa kiểm tra. Không áp đặt license cho source của anh nếu chưa quyết định phát hành.
