# Kiến trúc

## Luồng
```mermaid
flowchart TD
 A[Mobile Controller] --> B[DisplayEngine: enumerate logical + presentation displays]
 B --> C{User selects target}
 C --> D[Policy + feature check]
 D -->|Allowed| E[DesktopActivity on requested display]
 D -->|Blocked| F[Explain reason / preview]
 E --> G[Desktop shell & internal tool panels]
 E --> H[AppCatalog]
 H --> I[Launch on selected display after ID check]
 I --> J[Android / OEM Window Manager]
 E --> K[SAF file picker + private notes]
 B --> L[Display listener: reconnect / unplug]
```

## Ranh giới module
| Module | Trách nhiệm | Hiện trạng |
|---|---|---|
| Mobile Controller | Chọn display, preview, thông tin capability | Source MVP |
| Display Engine | Public displays, policy, launch options | Source MVP |
| App Catalog | Launcher activities, icon, lọc | Source MVP |
| Desktop Shell | Taskbar, shortcuts, ứng dụng | Source MVP |
| Internal Window Controller | Floating panel nội bộ, move, minimize/maximize/restore/close | Source MVP, hiện nằm trong DesktopActivity |
| Notes | SharedPreferences riêng ứng dụng | Source MVP |
| File Access | SAF chỉ đọc văn bản | Source MVP |
| Input | Android mouse/keyboard tự nhiên | Platform, cần test |
| Remote touchpad/bridge | Thiết bị nhận + protocol xác thực | Planned |
| Freeform integration | Android/OEM desktop windowing | Research |

## Display contract
Controller liệt kê hợp nhất màn hình phụ hợp lệ và danh mục Presentation; đánh dấu private và chỉ cho mở Activity trên màn hình không private. Feature flag là tín hiệu tham khảo, policy hệ thống quyết định quyền thực tế. Sau khi người dùng chọn, controller mở task dạng document có URI riêng theo display ID. Bản xem thử dùng ID của màn hình mặc định. Desktop kiểm tra ID thực khi tiếp tục phiên, khi nhận focus và ngay trước khi mở app ngoài. Nếu mất màn hình hoặc ID khác yêu cầu, shell đóng phiên. Người dùng có thể chọn lại màn hình trên controller.

AppCatalog liệt kê các Activity có mục launcher mà Android cho phép truy vấn trong hồ sơ đang dùng. DisplayEngine lấy dịch vụ ActivityManager, kiểm tra quyền mở Activity rồi gửi Intent kèm `setLaunchDisplayId`. Android quyết định vị trí task bên ngoài. Kết quả `Started` chỉ ghi nhận việc gửi yêu cầu. Để xác nhận khi QA, quan sát app trên màn hình đích và đối chiếu task với display ID. Dùng Back, Recents hoặc controller để quay về desktop.

## Internal windows
Các panel là Android Views trong một Activity, không phải system task. State hiện tại giữ trong memory, không restore toàn bộ layout sau process death; ghi chú lưu local. Không đặt launch bounds, không thay đổi kích thước/cửa sổ app khác. Với future multi-window: sử dụng chế độ desktop do OEM hỗ trợ; đánh giá launcher role và secondary HOME riêng; không thay thế launcher mặc định trong MVP.

## Data
`workspace` SharedPreferences: key `notes`, private app storage; không đồng bộ. SAF URI grant tạm thời, không giữ quyền dài hạn; chỉ đọc content URI sau hành động chọn tệp. Giới hạn 64 KiB hiển thị, không render HTML/script. Tệp cloud provider do người dùng chọn có thể dùng mạng ngoài phạm vi app.

## Công nghệ
Native Kotlin, Views (không Compose ở MVP), Android 10/API 29+, SDK 35, JDK17, Gradle 8.9. Pin toolchain để tái lập; chưa claim mới nhất. Các API mới phải có guard SDK.

## 0.2.0 bổ sung
- MacVisuals: Drawable wallpaper/icon nguyên bản, icon ứng dụng thật từ PackageManager.
- MainActivity: DisplayListener + USB receiver + polling foreground; report không yêu cầu quyền mở thiết bị USB.
- DeskPresentation: fallback app-owned UI với ghi chú/thông tin, phụ thuộc Presentation display và vòng đời controller; dừng khi controller stop hoặc display mất. Không điều khiển ứng dụng khác.
- Không có driver DP Alt Mode/DisplayLink. USB device list không chứng minh hub/HDMI hoạt động.
