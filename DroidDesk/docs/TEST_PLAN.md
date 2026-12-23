# QA checklist — tất cả ca runtime chưa chạy

| ID | Ca thử | Kỳ vọng | Trạng thái |
|---|---|---|---|
| B01 | Gradle assembleDebug | APK sinh ra | Bị chặn trước khi task chạy, xem bên dưới |
| B02 | lintDebug | Không lỗi chặn | Bị chặn trước khi task chạy, xem bên dưới |
| M01 | Mở app không có display | Hiển thị chưa kết nối, preview khả dụng | Chưa chạy |
| M02 | Preview | Shell mở; taskbar hoạt động | Chưa chạy |
| M03 | Simulated display | Hiện ID, chọn được hoặc báo lý do bị chặn | Chưa chạy |
| H01 | USB-C DP Alt Mode + HDMI hub | Hệ thống phát hiện display độc lập nếu hỗ trợ | Chưa chạy |
| H02 | Điện thoại chỉ mirror/không video | Không hứa mở display độc lập, không crash | Chưa chạy |
| H03 | Rút cáp khi desktop chạy | Android hoặc app kết thúc/di chuyển phiên an toàn, không crash | Chưa chạy |
| H04 | Cắm lại, đổi độ phân giải | Danh sách cập nhật, khởi chạy lại | Chưa chạy |
| A01 | Tìm/mở app bên thứ ba | Mở đúng màn hình nếu policy cho phép; thông báo nếu bị chặn | Chưa chạy |
| A02 | App không resizeable | Android xử lý; không tự ép freeform | Chưa chạy |
| A03 | Mở preview, mở desktop ngoài, rồi mở lại cùng màn hình từ controller | Phiên đúng ID. Mở lại cùng đích không tạo thêm task desktop. Controller vẫn ở điện thoại | Chưa chạy |
| A04 | Đang dùng app ngoài thì rút cáp, quay lại shell rồi cắm lại | Phiên cũ đóng khi nhận biết mất đích. Mở lại desktop bằng cách chọn màn hình. Không tự mở app trên điện thoại | Chưa chạy |
| A05 | App đã có task trên điện thoại, sau đó chọn app đó ở desktop | Ghi display thực của task khi mở và khi quay lại. Chỉ đánh dấu đạt khi người dùng thật sự thấy app trên màn hình ngoài | Chưa chạy |
| W01 | Kéo panel/thu nhỏ/restore/max/close | Panel nội bộ hoạt động, không ra khỏi canvas | Chưa chạy |
| W02 | Xoay màn hình, split-screen | Không crash; panel state có thể reset ở MVP | Chưa chạy |
| N01 | Nhập ghi chú, mở lại | Nội dung được lưu | Chưa chạy |
| F01 | Chọn TXT UTF-8, file >64 KiB | Hiển thị phần đầu, không vượt giới hạn | Chưa chạy |
| F02 | Hủy picker/tệp lỗi | Không crash, thông báo thích hợp | Chưa chạy |
| I01 | Mouse, keyboard USB/Bluetooth | Click, nhập, cuộn qua Android | Chưa chạy |
| I02 | Tab, TalkBack, font scale | Kiểm tra focus, nhãn, clipping | Chưa chạy |
| P01 | Offline | Shell/notes không cần mạng | Chưa chạy |

## Ghi kết quả
Model / OEM / Android build / loại adapter / mode hiển thị / display ID thực / ảnh / logcat / kết quả PASS-FAIL-SKIP. Không ghi thông tin cá nhân hoặc nội dung ghi chú vào log.

## Lần kiểm tra 06/12/2026

| Kiểm tra | Kết quả và bằng chứng |
|---|---|
| Biên dịch mã gốc với Android SDK 35 | Lỗi `unresolved reference 'isActivityStartAllowedOnDisplay'` trong DisplayEngine. SDK khai báo đây là phương thức của đối tượng ActivityManager. |
| Kotlin sau sửa | Đã biên dịch 5 file với JDK 17.0.11, compiler 2.3.10 ở chế độ ngôn ngữ 2.0, stdlib 2.0.21 và android.jar API 35. |
| Tài nguyên và DEX | AAPT2 biên dịch/liên kết tài nguyên với manifest thử lấy namespace, phiên bản và mức SDK từ cấu hình dự án. D8 tạo classes.dex với min API 29. Hai phép thử dùng Build Tools 35.0.0. |
| Lint CLI 8.9.0 chạy độc lập | 0 lỗi, 5 cảnh báo với source, tài nguyên, manifest thử, class đã biên dịch và stdlib. Hai cảnh báo ghép chuỗi giao diện, một cảnh báo tiếp cận ở tiêu đề kéo cửa sổ, một về quy tắc backup và một về target SDK. Xem [log lint](qa/lint-cli-2026-12-06.txt). Task Gradle lintDebug vẫn cần chạy. |
| Assemble/lint chuẩn | Máy thiếu Gradle 8.9, AGP 8.7.3 và Build Tools 34.0.0. Không phân giải được máy chủ tải. Lần thử Gradle có sẵn ở chế độ offline dừng trước task với lỗi kết nối daemon. Thư mục làm việc không có Git remote để xác định workflow cần chạy. |
| Emulator | AVD thử nghiệm Pixel 7, Google APIs x86_64 API 36, dừng khi khởi động với `x86_64 emulation currently requires hardware acceleration`. Chưa có Android build đang chạy, ảnh chụp hoặc kết quả màn hình phụ giả lập. |
| Thiết bị thật | Chưa có kết quả USB-C/HDMI, model, Android build hay ảnh hai màn hình. |

Khi chạy A01/A05, ghi ứng dụng, display ID được chọn và display thực quan sát. Có thể dùng `adb shell dumpsys activity activities` trên máy QA để đối chiếu task với display trong khi app đang mở. Chỉ trích phần task thử nghiệm vào biên bản. Ghi rõ kết quả cho từng cấu hình: desktop độc lập, chỉ phản chiếu, Android từ chối, mở sai màn hình hoặc không có tín hiệu.

## Regression 0.2.0 (chưa chạy trên thiết bị)
| Ca | Kết quả mong đợi |
|---|---|
| Cắm/rút USB mouse/USB hub | Danh sách USB cập nhật trong foreground; không cần xin quyền mở USB |
| USB có, HDMI không có | Hiển thị chẩn đoán riêng, không báo đã nhận màn hình |
| HDMI tạo public display | Hiện ID/mode và nút Desktop, kiểm tra display ID thực |
| Presentation-only | Hiện lựa chọn dự phòng; ghi chú/thông tin hiển thị, rút cáp thì đóng |
| Controller background | Dừng polling và presentation, không leak window |
| Preview 360dp / màn hình 1080p | Dock cuộn nếu hẹp, Launchpad lưới icon thật, không tràn panel |
| Cửa sổ | Ba nút màu đóng/thu nhỏ/phóng to, kéo tiêu đề, khôi phục từ Dock |
| Clipboard report | Có model, API, display, VID/PID; không có serial/file/ghi chú |
| Build và cài update | assembleDebug + lintDebug; versionCode 2, cùng chữ ký để giữ dữ liệu |
