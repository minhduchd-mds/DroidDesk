# Chuẩn UI MXUI 1.0 — DroidDesk

| Thuộc tính | Giá trị |
|---|---|
| Phạm vi | Desktop Android (kiểu macOS / Windows, Sáng / Tối), màn hình điện thoại, DroidDesk trên máy tính (Tk) |
| Chế độ sinh chuẩn | B. Chuẩn hoá: lấy giao diện Desktop 0.21 (theo ảnh mẫu của chủ dự án) làm gốc, gộp trùng, đưa về thang |
| Nguồn token duy nhất | `design/mxui/mxui.tokens.json` (1.0.0) → `generate.py` sinh `pc-connect/mxui_tokens.py`, tài nguyên Android |
| Kiểm tự động | `python3 design/mxui/mxui_lint.py <nguồn Android> pc-connect` và `design/mxui/test_tokens.py` |
| Phiên bản | 1.0.0, 12/12/2026. Trạng thái: nháp, chờ chủ dự án duyệt |

## 1. Nguyên tắc

1. Một nguồn sự thật: mọi màu, cỡ chữ, bo góc, khoảng cách lấy từ tệp token. Không gõ số tay.
2. Mọi cửa sổ trông và cư xử như nhau, kể cả cửa sổ ứng dụng Android.
3. Rõ hơn đẹp: chữ đạt tương phản 4,5:1, vùng bấm đủ lớn cho chuột.
4. Hai kiểu (macOS / Windows) chỉ khác vị trí và hình nút, không khác token.

## 2. Token

| Nhóm | Giá trị |
|---|---|
| Màu sáng | nền `#f4f7fb`, nền 2 `#eef4ff`, bề mặt `#ffffff`, bề mặt 2 `#f1f4f9`, viền `#d9e0ea`, chữ `#0e1a33`, chữ phụ `#5b6b85`, thương hiệu `#1554e6`, thương hiệu sáng `#2f6fe8` |
| Màu tối (kính xanh) | nền `#0e1a33`, nền 2 `#15233f`, bề mặt `#1e4690`, bề mặt 2 `#2a5aa6`, viền `#4a6fb0`, chữ `#ffffff`, chữ phụ `#d2def5`, nhấn `#6fb6ff` |
| Trạng thái | sáng: ok `#1f7a3a`, cảnh báo `#9a4a00`, lỗi `#b3261e` · tối: `#4fd08c`, `#ffb067`, `#ffb4ab` · nút đóng Windows `#e81123` |
| Chữ (sp/px) | 12 chú thích · 14 nội dung, tiêu đề cửa sổ · 16 tiêu đề nhỏ · 18 tiêu đề mục · 20 tiêu đề lớn · 24 tiêu đề trang |
| Khoảng cách | lưới 4: 4, 8, 12, 16, 20, 24, 32, 48. Ngoại lệ: 1–3 cho nét viền và chấm chỉ báo |
| Bo góc | 8 điều khiển nhỏ / cửa sổ Windows · 12 nút, ô nhập · 16 thẻ, ô · 10 cửa sổ macOS · 20 Dock · tròn hẳn cho viên thuốc |
| Cửa sổ | thanh tiêu đề 32, có thanh bên 48 (macOS) / 40 (Windows) · nút Windows 48 rộng · đèn macOS 12, vùng bấm 24 |
| Icon | 16 · 20 · 24 |

## 3. Thành phần

| Thành phần | Quy định | Mã |
|---|---|---|
| Thanh tiêu đề cửa sổ | `windowChrome()` duy nhất cho Ứng dụng, Tập tin, Cài đặt và cửa sổ ứng dụng Android | `DeskKit.kt` |
| Khung cửa sổ ứng dụng | `AppFrames`: thanh nổi ngay trên cửa sổ, kéo, nhấn đúp, thu nhỏ, đóng qua `WmHelper` | `AppFrames.kt`, `WmHelper.kt` |
| Nút chính | gradient `#2f6fe8 → #1554e6`, chữ trắng 14 Medium, bo 12, cao ≥ 40 | `DeskPalette.blueGradient` |
| Hàng cài đặt | cao ≥ 48, tiêu đề 14, mô tả 12 chữ phụ, giá trị bên phải | `settingRow` |
| Dock / thanh tác vụ | macOS: Dock trắng bo 20, ô 40; Windows: thanh dưới cao 56 | `dock()`, `taskbar()` |

## 4. Bảng rule

Kiểm: CODE = công cụ `mxui_lint.py`; TEST = bài test tự động; MAN = đọc mã / xem tay; MÁY = chỉ kiểm được trên điện thoại thật.

| Mã | Rule | Mức | Kiểm |
|---|---|---|---|
| TOK-01 | Màu chỉ lấy từ `DeskPalette` / `MX` (màu minh hoạ ô Tập tin đặt tên trong `MX.FILE_TILES`) | Bắt buộc | CODE |
| TOK-02 | Desktop, điện thoại, PC dùng cùng một tệp token | Bắt buộc | CODE (PRJ-01) |
| TOK-03 | Chữ thường đạt tương phản ≥ 4,5:1 ở cả Sáng và Tối | Bắt buộc | CODE |
| TYP-01 | Cỡ chữ chỉ thuộc thang 12/14/16/18/20/24 | Bắt buộc | CODE |
| TYP-02 | Tiêu đề cửa sổ 14 Medium ở mọi cửa sổ | Bắt buộc | CODE |
| SPC-01 | Mọi số đo trên lưới 4 (trừ nét 1–3) | Bắt buộc | CODE |
| SHP-01 | Bo góc thuộc thang 8/12/16/20/28/tròn | Bắt buộc | CODE |
| SHP-02 | Cửa sổ macOS bo 10 (chỉ 2 góc trên của thanh tiêu đề), Windows bo 8 | Bắt buộc | CODE |
| CMP-01 | Mọi cửa sổ dùng chung `windowChrome()` | Bắt buộc | CODE |
| CMP-02 | Mọi cửa sổ: kéo bằng thanh tiêu đề, nhấn đúp phóng to, thu nhỏ, đóng | Bắt buộc | TEST |
| CMP-03 | Thứ tự nút: macOS Đóng · Thu nhỏ · Phóng to bên trái; Windows Thu nhỏ · Phóng to · Đóng bên phải | Bắt buộc | TEST |
| CMP-04 | Thanh tiêu đề cao 32 (macOS) / 40 (Windows) | Bắt buộc | CODE |
| STA-01 | Cửa sổ đang dùng nổi rõ hơn cửa sổ nền (chữ phụ, đèn xám) | Khuyến nghị | MAN |
| STA-02 | Danh sách rỗng có câu giải thích | Bắt buộc | MAN |
| STA-03 | Thiếu quyền / thiếu bộ điều khiển: báo một lần, không lặp | Bắt buộc | TEST |
| LAY-01 | Cửa sổ mới mở trong vùng làm việc, không đè thanh trên / Dock, chừa chỗ thanh tiêu đề | Bắt buộc | MAN |
| LAY-02 | Kéo cửa sổ luôn chừa ≥ 96dp để kéo lại | Bắt buộc | TEST |
| NAV-01 | Phím tắt giống nhau ở hai kiểu: Ctrl/⌘ K, Ctrl/⌘ ,, Ctrl/⌘ Shift F, Ctrl/⌘ W | Bắt buộc | TEST |
| NAV-02 | Bấm ứng dụng đang mở thì đưa cửa sổ đó lên, không mở thêm | Bắt buộc | MAN |
| CNT-01 | Tiếng Việt, viết câu thường, nút là động từ | Khuyến nghị | MAN |
| CNT-02 | Giờ 24h `HH:mm`; macOS `T7 12 thg 12`, Chủ nhật `CN` (Figma Section C, hàm `menuDate`); Windows `dd/MM/yyyy` | Bắt buộc | CODE |
| A11Y-01 | Vùng bấm ≥ 24dp cho nút phụ dùng chuột, ≥ 40dp cho nút chính | Bắt buộc | MAN |
| A11Y-02 | Nút chỉ có icon phải có `contentDescription` và tooltip | Bắt buộc | TEST |
| PRJ-01 | Hằng số trong mã (`MX`, `DeskPalette`, `L`) khớp tệp token | Bắt buộc | CODE |

## 5. Migration (giá trị cũ → token)

| Cũ (0.21) | Mới |
|---|---|
| Nút xanh bắt đầu `#3d8bff` (chữ trắng 3,3:1) | `#2f6fe8` (4,6:1) |
| Chữ phụ trên kính 80% trong suốt | `#e3ecff` đặc |
| Bộ màu ngọc `#0f6e78` + vàng `#ffc85a` trong tệp token, Tk | Xanh MXUI (như Desktop) |
| Cỡ chữ 13 / 13,5 / 14,5 / 15 / 22 | 14 / 14 / 14 / 16 / 24 |
| Bo cửa sổ 24 (macOS) / 10 (Windows), Dock 30 | 20 / 8, Dock 28 |
| Thanh tiêu đề 54 (macOS) / 42 (Windows) | 44 / 40 |
| Khoảng cách 5, 6, 7, 9, 10, 14, 17, 18, 19, 22, 26, 30… | làm tròn về lưới 4 (hoà thì lên) |

## 6. Ngoại lệ đã duyệt

- Nét viền 1dp, chấm chỉ báo 2–3dp, chấm thông báo: ngoài lưới 4.
- Màu minh hoạ ô Tập tin và icon bóng (GlossIcon): đặt tên trong `DeskKit.kt`, không dùng cho chữ / nút.

## 7. Chờ duyệt

- Bộ màu xanh thay cho bộ ngọc + vàng đề xuất ở kế hoạch MXUI ban đầu (chọn theo ảnh mẫu Desktop của chủ dự án).
- Tương phản thực tế trên kính trong suốt phụ thuộc hình nền: mới kiểm theo màu đặc.
