# esp/ — ESP32-S3 làm cầu nối máy chủ ↔ mạch MKS

**Tình trạng (28/11/2026):** mã đã viết, **biên dịch được** bằng PlatformIO (`pio run -d esp`, 43 s; lõi Arduino ESP32 2.0.17, WebSockets 2.7.3, ArduinoJson 7.4.3; RAM 47 176 B = 14,4 %, flash 877 017 B = 13,4 % của 6,25 MB; kho 5000 dòng xin PSRAM lúc chạy nên không tính vào RAM ở đây). **Chưa nạp, chưa thử trên chip thật.** Phía máy chủ đã thử với ESP giả (`backend/tests/test_esp_link.py`, 10 bài). ESP32-S3 N16R8 về khoảng 29/11. Thiết kế và lý do: [scripts/P01-esp32-s3-cau-noi.md](../scripts/P01-esp32-s3-cau-noi.md) mục 3.

## ESP làm gì (lời thường)
Giống một người trực máy ở cạnh máy vẽ:
- Máy chủ ở xa gửi bài vẽ thành từng gói. ESP **cất vào kho** (5000 dòng, trong PSRAM), rồi tự đưa từng dòng cho mạch MKS. Vì vậy mạng chậm hay giật cũng không làm nét vẽ khựng.
- ESP tự hỏi mạch "đang làm gì?" (`?`) 10 lần mỗi giây, rồi báo lên máy chủ.
- Bấm Tạm dừng / Tiếp tục / Reset trên web thì ESP chuyển **ngay**, không chờ kho.
- **Mất liên lạc với máy chủ quá 2 giây khi đang vẽ: ESP tự tạm dừng máy** (`!`). Có mạng lại, bấm Tiếp tục trên web.
- Nút tạm dừng cứng nối thẳng MKS vẫn là bắt buộc (P01 mục 2.2), vì ESP cũng có thể treo.

## Tệp
| Tệp | Là gì | Lên Git |
|---|---|---|
| `esp.ino` | Mã chạy trên ESP32-S3 (Arduino) | có |
| `bi_mat.example.h` | Mẫu tệp bí mật | có |
| `chung_chi.h` | Chứng chỉ gốc công khai để xác minh máy chủ (sinh bằng `build.ps1 -Certs`) | có |
| `bi_mat.h` | Wi-Fi, tên miền, chìa khóa thiết bị | **không** |
| `platformio.ini` | Cấu hình biên dịch bằng PlatformIO (cách chính) | có |
| `build.ps1` | Tạo chìa khóa (`-NewKey`); cài / biên dịch bằng arduino-cli (cách phụ) | có |
| `build/` | Tệp biên dịch ra | không |

Phía máy chủ: `backend/app/links/esp_link.py` (kiểu kết nối `esp`), `backend/app/api/device.py` (đường `/api/device/ws`, chìa khóa trong `data/esp_key.txt`).

## Làm lần đầu (bạn tự chạy, theo thứ tự)
**Máy đã có PlatformIO (6.2.0, kiểm 28/11) thì dùng PlatformIO, bỏ arduino-cli** (bước 1 ở bảng dưới):

| Bước | Lệnh (ở thư mục dự án) | Kết quả |
|---|---|---|
| A. Tạo chìa khóa | `powershell -ExecutionPolicy Bypass -File esp\build.ps1 -NewKey` rồi điền Wi-Fi / tên miền vào `esp\bi_mat.h` | như bước 2–3 dưới |
| B. Biên dịch | `pio run -d esp` | lần đầu tự tải nền tảng ESP32 + 2 thư viện (vài trăm MB); xong báo `SUCCESS` |
| C. Nạp ESP | `pio run -d esp -t upload --upload-port COM7` | chỉ nạp ESP, **không đụng MKS** |
| D. Xem log | `pio device monitor -d esp -p COM7` | `[esp] store 5000 lines, PSRAM yes`, `[ws] connected` |

Cấu hình bo trong `esp/platformio.ini` (bo `esp32-s3-devkitc-1`, PSRAM octal, flash 16 MB; số phiên bản chưa kiểm).

Cách cũ bằng arduino-cli (chỉ khi không dùng PlatformIO). Mở PowerShell ở thư mục dự án:

| Bước | Lệnh | Kết quả |
|---|---|---|
| 1. Cài công cụ (một lần, tải ~1 GB) | `powershell -ExecutionPolicy Bypass -File esp\build.ps1 -Setup` | `arduino-cli` vào `%USERPROFILE%\arduino-cli`, lõi esp32 3.0.7, thư viện WebSockets 2.6.1 + ArduinoJson 7.2.0 |
| 2. Tạo chìa khóa | `powershell -ExecutionPolicy Bypass -File esp\build.ps1 -NewKey` | `data\esp_key.txt` và `esp\bi_mat.h` cùng một chìa khóa (không in ra màn hình) |
| 3. Điền bí mật | mở `esp\bi_mat.h`, sửa `WIFI_SSID`, `WIFI_PASS`, `SERVER_HOST` | Wi-Fi 2,4 GHz (vd điểm phát điện thoại), tên miền máy chủ |
| 4. Biên dịch thử | `powershell -ExecutionPolicy Bypass -File esp\build.ps1` | báo `Compiled`; lỗi thì gửi ảnh cho AI |
| 5. Nạp xuống ESP | cắm ESP vào USB, xem cổng COM mới trong Device Manager, rồi `... esp\build.ps1 -Port COM7` | chỉ nạp ESP, **không đụng MKS** |
| 6. Xem log | `%USERPROFILE%\arduino-cli\arduino-cli.exe monitor -p COM7 -c baudrate=115200` | `[esp] store 5000 lines, PSRAM yes`, rồi `[ws] connected` |

Nếu bước 1 báo không có phiên bản: bỏ phần `@3.0.7` / `@2.6.1` / `@7.2.0` trong `build.ps1` (số phiên bản AI chọn theo trí nhớ, **chưa kiểm**).
Nếu bước 4 báo sai tùy chọn bo: chạy `arduino-cli board details -b esp32:esp32:esp32s3` xem tên đúng rồi sửa dòng `$Fqbn`.

## Đèn trên ESP (nếu bo có đèn RGB)
| Màu | Nghĩa |
|---|---|
| Đỏ | vừa khởi động, chưa nối máy chủ |
| Cam | mất kết nối máy chủ, đang thử lại mỗi 2 s |
| Xanh lá | đã nối máy chủ |
| Tím | mất máy chủ giữa lúc vẽ: đã tự tạm dừng máy |

## Thử theo thứ tự (máy **không lắp bút** hoặc nhấc bút)
1. ESP cắm USB, **chưa nối MKS**: log có `PSRAM yes`, `[ws] connected`; Cài đặt → Kết nối → "Máy thật (qua ESP32-S3)" → Kết nối được (chưa có trạng thái vì chưa nối mạch).
2. Hàn dây theo P01 mục 2.2 (ESP GPIO17 → IO19, GPIO18 ← IO23, chung GND; **kiểm sơ đồ bo trước**). Thêm `uart_channel1` vào cấu hình MKS (P01 mục 2.3; AI soạn tệp, bạn nạp). Đo IO19 lên ~3,3 V.
3. Kết nối lại: tab Điều khiển có trạng thái, vị trí. Gõ `$I` ở terminal.
4. Jog nhỏ, Home, rồi một tệp vuông ngắn.
5. Rút Wi-Fi điện thoại giữa bài: máy phải tự tạm dừng trong ~2 s (đèn tím).
6. Bài dài (vài nghìn dòng) xem có khựng không (Biểu đồ + `tools/log_read.py`).

## Chứng chỉ (ESP xác minh máy chủ, thêm 28/11)
ESP chỉ nối khi máy chủ đưa ra chứng chỉ **đúng tên miền** và chuỗi chứng chỉ dẫn về một **gốc** trong `chung_chi.h`. Nhờ vậy kẻ giả làm máy chủ không lấy được chìa khóa thiết bị.
- `chung_chi.h` là chứng chỉ gốc **công khai** (không bí mật, lên Git), sinh bằng `esp\build.ps1 -Certs` từ kho gốc của Windows: ISRG Root X1, ISRG Root X2 (Let's Encrypt), SSL.com RSA, SSL.com ECC.
- Kiểm 28/11 bằng `openssl s_client -CAfile`: tên miền thật → `Verify return code: 0 (ok)`; giả tên miền khác → `62 (hostname mismatch)`. Chuỗi Cloudflare gửi: tên miền → YE2 → Root YE → ISRG Root X2 (X1 ký chéo).
- **Rủi ro:** Cloudflare có thể đổi hãng cấp chứng chỉ (Let's Encrypt / Google Trust Services / SSL.com). Đổi sang **Google Trust Services** thì ESP từ chối nối (gốc GTS không có trong kho Windows máy này nên chưa thêm được). Dấu hiệu: log `[ws] disconnected` lặp mãi dù Wi-Fi tốt. Cách sửa: thêm gốc GTS vào `chung_chi.h` rồi nạp lại ESP.

## Rủi ro đã biết, chưa xử lý
- **Cỡ bộ đệm nhận của MKS ở cổng UART phụ chưa kiểm**: ESP dùng 128 byte cho an toàn (`MKS_RX_BYTES`). Đo rồi tăng nếu thấy chậm.
- **Chưa có trang cài Wi-Fi**: đổi Wi-Fi phải sửa `bi_mat.h` rồi nạp lại.
- Tiến độ và "Tiếp tục từ điểm dừng" dùng số dòng ESP báo đã chạy (không phải số dòng đã gửi). Thử thật ở bước 5.
- Máy chủ gửi `ok` sớm cho các dòng đã vào kho ESP, nên chỉ biết dòng nào lỗi khi ESP báo lại (`err`).
