# Nghiên cứu: cắm điện thoại vào máy tính chưa cài DroidDesk vẫn mở được Desktop

Ngày: 23/12/2026 · Áp dụng cho: DroidDesk 0.23.x (Android 10+, máy tính Windows / macOS / Linux)

## Mục tiêu

Người dùng cắm cáp USB vào một máy tính **chưa cài DroidDesk** (máy ở công ty, máy mượn) mà vẫn mở được giao diện Desktop C, không phải cài phần mềm.

## Ràng buộc thật của Android

| Ràng buộc | Hệ quả |
|---|---|
| Ứng dụng thường chỉ được mở **hoạt động của chính nó** trên màn hình ảo nó tạo; mở ứng dụng khác lên đó cần quyền hệ thống `ACTIVITY_EMBEDDING` ([AOSP: Activity launch policy](https://source.android.com/docs/core/display/multi_display/activity-launch)) | Không có ADB thì không dựng được "Desktop nhiều cửa sổ ứng dụng" như hiện nay, chỉ chiếu lại màn hình điện thoại |
| Ứng dụng không được tự bơm chạm / phím vào ứng dụng khác | Điều khiển không có ADB phải qua Trợ năng (`AccessibilityService.dispatchGesture`), chậm và bị hạn chế |
| Android không bắt máy tính mở trang web hay chạy chương trình khi cắm cáp (tự chạy đã bị Windows tắt; thông báo "WebUSB landing page" của Chrome cần mô tả USB trong firmware, ứng dụng không đặt được) | Luôn cần **một thao tác** trên máy tính: mở một địa chỉ web |
| Chế độ webcam USB (UVC) của Android 14 QPR1 chỉ phát camera ([AOSP](https://source.android.com/docs/core/camera/webcam)) | Không dùng để truyền màn hình |
| Xuất hình qua cáp (DisplayPort Alt Mode) phụ thuộc phần cứng; đa số máy tầm trung không có | Không dựa vào được |

## Các hướng

### A. DroidDesk Web: trình duyệt nói chuyện thẳng với điện thoại qua WebUSB (khuyên dùng)

Chrome / Edge có WebUSB, nên một trang web có thể tự làm việc của ADB: đẩy máy chủ scrcpy lên điện thoại, nhận luồng H.264, giải mã bằng WebCodecs và gửi chuột / phím. Thư viện **ya-webadb (Tango)**, giấy phép MIT, đã làm đúng việc này và có sẵn bộ khách scrcpy ([GitHub](https://github.com/yume-chan/ya-webadb), [tài liệu USB](https://docs.tangoapp.dev/tango/daemon/usb)).

Luồng người dùng:
1. Cắm cáp; điện thoại hiện thẻ "Máy tính chưa có DroidDesk? Mở Chrome hoặc Edge vào `<địa chỉ DroidDesk Web>`" kèm mã QR.
2. Trên máy tính mở địa chỉ đó, bấm "Kết nối", chọn điện thoại trong hộp thoại của trình duyệt (bắt buộc, vì lý do bảo mật).
3. Trang web chạy đúng các bước của DroidDesk trên máy tính (dựng màn hình ảo, mở DesktopActivity, chạy bộ điều khiển cửa sổ WmHelper) và hiện Desktop C trong tab, có thể bấm toàn màn hình.

Điều kiện:
- Bật Gỡ lỗi USB (như hiện nay). Lần đầu điện thoại vẫn hỏi "Cho phép gỡ lỗi USB".
- Trình duyệt nhân Chromium (Chrome, Edge, Opera). Safari và Firefox không có WebUSB.
- Windows: cổng ADB phải dùng trình điều khiển WinUSB; máy chưa từng cài driver ADB có thể phải cài một lần (vd. Zadig). Không được có chương trình ADB khác đang giữ điện thoại, vì Windows chỉ cho một bên mở cổng ([ghi chú WebUSB](https://www.github.com/xiongyihui/webusb)). macOS không cần driver.
- Trang phải chạy trên HTTPS (vd. GitHub Pages). Có thể đóng gói thành PWA để lần sau mở được khi không có mạng.

Ưu điểm: giữ nguyên toàn bộ tính năng Desktop (nhiều cửa sổ, thanh tiêu đề, kéo dãn), dùng chung mã Android hiện có, chạy trên Windows, macOS, Linux, ChromeOS.
Nhược điểm: phải viết lại phần máy tính (Python) bằng TypeScript; âm thanh cần thêm WebAudio; hiệu năng giải mã phụ thuộc trình duyệt.

### B. Điện thoại tự làm máy chủ web, không cần Gỡ lỗi USB

Điện thoại bật chia sẻ mạng qua USB (hoặc cùng Wi-Fi), chạy máy chủ web nhỏ; máy tính mở `http://<địa chỉ điện thoại>`. Hình lấy bằng MediaProjection, điều khiển bằng Trợ năng.

- Chỉ **chiếu lại** màn hình điện thoại (theo ràng buộc ở trên), không có Desktop nhiều cửa sổ.
- Mỗi phiên phải đồng ý quay màn hình; quyền Trợ năng nhạy cảm và bị Google Play soát chặt.
- macOS không có sẵn driver RNDIS cho chia sẻ mạng USB; dùng Wi-Fi thì được.

Hợp làm **chế độ dự phòng** khi không bật được Gỡ lỗi USB.

### C. Mang bản DroidDesk "không cài" theo điện thoại

Điện thoại giữ sẵn bản DroidDesk chạy ngay (portable) trong bộ nhớ; người dùng chép ra máy tính rồi chạy. Vẫn là chạy chương trình trên máy lạ (SmartScreen cảnh báo, máy công ty thường chặn), nên chỉ là phương án phụ.

### D. Samsung DeX làm thế nào, có học theo được không

DeX "cắm là nhận" vì đầu kia là **màn hình**, không phải máy tính:

| Cách | Giao thức | Ghi chú |
|---|---|---|
| Cáp USB-C sang HDMI, dock | **DisplayPort Alt Mode**: cổng USB-C của điện thoại xuất thẳng tín hiệu hình ([NextTools](https://nexttools.net/does-samsung-dex-work-with-usb-c-to-hdmi/)) | Cần phần cứng hỗ trợ; cổng USB-C của laptop chỉ xuất hình, không nhận hình |
| Không dây | **Miracast** tới TV Samsung từ 2018, Smart Monitor ([hướng dẫn DeX](https://samscopes.com/samsung-dex-guide/)) | macOS không có bộ nhận Miracast |
| DeX for PC / Mac | Ứng dụng cài trên máy tính, nối qua USB hoặc Wi-Fi | Đã ngừng: macOS từ 01/2022 ([SamMobile](https://www.sammobile.com/news/samsung-dex-shutting-down-windows-7-macos/), [Android Community](https://androidcommunity.com/samsung-to-discontinue-dex-for-pc-mac-by-january-2022-20211115/)); Windows theo lộ trình ngừng ([Thurrott](https://www.thurrott.com/mobile/313957/samsung-sunsetting-dex-app-for-windows)) |

Kết luận: chính Samsung cũng cần cài phần mềm khi đầu kia là máy tính. Cách DisplayPort chỉ dùng được cho máy có xuất hình qua USB-C, và ra màn hình rời chứ không ra laptop.

### E. Android Open Accessory 2.0: kênh USB không cần Gỡ lỗi USB

AOA là giao thức USB chính thức cho phụ kiện ([AOSP AOA 2.0](https://source.android.com/docs/core/interaction/accessories/aoa2), [AOA 1.0](https://source.android.com/docs/core/interaction/accessories/aoa)). Máy chủ USB (ở đây là trang web dùng WebUSB) gửi yêu cầu điều khiển để đưa điện thoại vào chế độ phụ kiện; **không cần bật Gỡ lỗi USB**. AOA 2.0 còn cho máy chủ đăng ký **chuột và bàn phím HID** với điện thoại, nên điều khiển được mà không cần Trợ năng.

Ghép với hướng B: trang web bật chế độ phụ kiện và gửi chuột / phím qua HID; app DroidDesk quay màn hình (MediaProjection) và gửi hình qua kênh phụ kiện. Vẫn chỉ là **chiếu lại** màn hình điện thoại. Tài liệu AOA không nói về truyền hình, nên phần hình là thiết kế riêng cần làm thử.

### Trên macOS

Không có cách cắm là tự hiện, kể cả với Samsung. Hướng A chạy trên Chrome / Edge cho Mac và **không cần cài driver**, nên Mac là nơi dễ nhất cho DroidDesk Web. scrcpy chạy tốt trên Mac nhưng phải cài. Mac có bộ nhận AirPlay sẵn, nhưng Android không phát AirPlay; tự làm bên phát dùng giao thức không công khai, không khuyên dùng.

## Đề xuất lộ trình

1. **Thử nghiệm nhanh (1–2 ngày):** chạy Tango trên Chrome với điện thoại thật, trên Windows và macOS. Đo: có phải cài WinUSB không, độ trễ, số hình/giây ở 2472 × 1392.
2. **Điện thoại nhận biết máy chưa cài:** cắm cáp mà sau vài giây máy tính không gửi `pcHello` thì hiện thẻ hướng dẫn + QR (thay đổi nhỏ trong `MainActivity` / `PcLink`).
3. **DroidDesk Web 0.24:** chuyển luồng kết nối (`connect.py`, `shell_model.py`) sang TypeScript trên ya-webadb, dùng lại giao thức `bridge*`, `wm*` của `AppCatalogProvider` và `WmHelper`.
4. **Chế độ dự phòng B + E** (chiếu lại qua AOA) nếu cần dùng ở nơi không cho bật Gỡ lỗi USB.
