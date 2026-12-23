# 0.2.0 — Aurora Desktop

- macOS-inspired desktop: menu bar, Dock, icon vector, wallpaper, Launchpad grid, traffic-light controls. Không sao chép artwork Apple.
- Thêm chẩn đoán USB Host, quét display category Presentation, trạng thái riêng USB/display, báo cáo clipboard.
- Activity launch kiểm tra policy thay vì từ chối sớm chỉ vì feature flag không khai báo.
- Thêm Presentation fallback giới hạn, không phải giải pháp driver HDMI.
- Giữ package ID, Android 10+, notes, SAF text reader, no internet/root. VersionCode 2; update giữ dữ liệu chỉ khi chữ ký giống bản cũ.
- Loại khỏi ZIP thư mục build/review cũ (cache, AVD, adb key, DEX, log và artifact cũ). Không phân phối khóa bí mật.
- Chưa build APK/lint hay thử màn hình vật lý cho phiên bản này.

Nguồn API: https://developer.android.com/reference/android/hardware/display/DisplayManager ; https://developer.android.com/reference/android/app/Presentation ; https://developer.android.com/develop/connectivity/usb/host ; https://developer.android.com/develop/adaptive-apps/guides/support-connected-displays
