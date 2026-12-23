# Bảo mật & quyền riêng tư
- App không xin INTERNET, QUERY_ALL_PACKAGES, MANAGE_EXTERNAL_STORAGE, Accessibility Service, overlay, camera hoặc microphone.
- Manifest chỉ query launcher activities; đây không phải danh sách toàn bộ package.
- DesktopActivity không exported; MainActivity exported để có icon launcher. Không xử lý URI/command tùy ý từ app khác.
- File qua SAF, chỉ chọn bởi người dùng, hiển thị UTF-8 dạng text, không thực thi. Ghi chú ở private SharedPreferences; không mã hóa riêng, không coi là kho bí mật. Backup tắt; thiết bị bị root hoặc compromise có thể đọc.
- External display là môi trường có người khác quan sát: không tự mở file/ghi chú khi vừa kết nối; nhắc người dùng kiểm tra màn hình. Không kiểm soát DRM hoặc secure window app bên thứ ba.
- CI dùng quyền contents:read, không có signing secret; debug APK là thử nghiệm. Production: ký release bằng khóa do chủ dự án quản lý, không commit khóa, pin action commit SHA sau review, scan dependency và build provenance.
- Remote bridge tương lai: xác thực phiên, TLS, pairing có mã, consent, ngắt kết nối, không mở cổng public mặc định; không dùng quyền ADB nếu người dùng không chủ động cấp.
