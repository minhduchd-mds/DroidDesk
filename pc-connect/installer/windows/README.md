# Bộ cài DroidDesk cho Windows

`DroidDesk-Setup-0.20.0.exe` (NSIS, cài theo người dùng, không cần quyền quản trị).

Gồm: CPython 3.12.16 có tkinter (python-build-standalone 20261211), scrcpy 5.0.1 + adb chính thức, máy chủ scrcpy build lại mang tên DroidDesk (`app/engine`), mã Connect, trình khởi động `DroidDesk.pyw`.

Cài vào `%LOCALAPPDATA%\Programs\DroidDesk`, tạo lối tắt Desktop và Start Menu, gỡ được trong Settings > Apps.
Lỗi khởi động ghi vào `%LOCALAPPDATA%\DroidDesk\logs\start-error.log`.

Dựng lại (Linux): đặt runtime vào `stage/runtime`, mã + `tools/` vào `stage/app`, rồi `makensis DroidDesk.nsi` (đường dẫn trong .nsi trỏ tới /tmp/inst).
