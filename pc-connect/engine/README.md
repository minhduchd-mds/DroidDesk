# Máy chủ scrcpy mang tên DroidDesk

Điện thoại hiện tên màn hình ảo và tên chuột / bàn phím ảo do máy chủ scrcpy đặt. Bản chính thức đặt cứng là "scrcpy";
`scrcpy-server` ở đây là scrcpy **v5.0.1** build lại từ mã nguồn với `droiddesk-names.patch`, chỉ đổi các tên đó thành "DroidDesk".
Giao thức, tên kênh kết nối và số phiên bản giữ nguyên, nên vẫn khớp `DroidDesk-Engine.exe` (scrcpy 5.0.1 chính thức, không sửa).

DroidDesk trên máy tính dùng tệp này qua biến `SCRCPY_SERVER_PATH` (`ultra_engine.clean_engine_env`). Thiếu tệp thì dùng bản chính thức trong `tools/`.

Build lại khi nâng scrcpy: `python build_server.py --sdk <Android SDK>` (cần git, JDK 17, platform 36, build-tools 36.0.0), rồi sửa `VERSION`.

Giấy phép: scrcpy theo Apache License 2.0 (https://github.com/Genymobile/scrcpy); thay đổi của DroidDesk nằm trong `droiddesk-names.patch`.
