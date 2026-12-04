# P07 — Các điểm có thể hỏng của đường truyền ESP32-S3 (theo chặng)

> **Ngày tạo:** 29/11/2026 · **Cập nhật:** 29/11/2026
> Tạo 29/11/2026. Phiếu **theo dõi**: bảng các chỗ có thể hỏng, cái nào đã gặp, cái nào hệ thống tự thấy, việc còn lại, cách thử. Kiến thức ổn định (không đổi theo ngày) sau này chép sang `docs/07` mục 13; tình trạng, tick và nhật ký thử ở lại đây.
> Trạng thái: 🟡 đang theo dõi. Nguồn: hỏi đáp 29/11 với chủ dự án + log ESP và máy chủ cùng ngày (`esp/README.md`, `data/server-loi.txt`).

## 1. Mục tiêu
Biết **mỗi kiểu hỏng** của đường truyền (máy chủ ↔ Cloudflare ↔ ESP ↔ MKS) trông ra sao trong log, hệ thống có tự phát hiện không, và còn thiếu gì. Không tính ở đây các trường hợp đã có ở `esp/README.md` mục "Các tham số thời gian": WebSocket đứt, mạng lặng, PC mất mạng, mất điện, backend sập.

## 2. Bảng điểm hỏng (10 chặng, 31 trường hợp)
**Cột "Đã gặp":** ✅ = thấy thật trên máy bạn 29/11. Trống = suy ra từ mã hoặc kiến thức chung, **chưa thấy**.
**Cột "Tự thấy":** hệ thống có phát hiện và ghi log không.

| # | Chặng | Trường hợp | Đã gặp | Dấu hiệu | Tự thấy |
|---|---|---|---|---|---|
| 1a | Dây ESP ↔ MKS | dây lỏng, đứt, đảo TX/RX, mất GND chung | | `mks5=0` khi đang hỏi | fw 0.3b: sự kiện `MKS silent 10s` |
| 1b | | nhiễu động cơ làm sai ký tự UART | | dòng trạng thái hỏng, lệnh bị `error` | không |
| 1c | | bộ đệm nhận 128 B của MKS không đủ (chưa kiểm) | | lệnh bị mất | không |
| 1d | | nạp lại cấu hình MKS mà thiếu `uart_channel1` | | `mks5=0` | như 1a |
| 2 | MKS | treo, tự reset, Alarm, sụt nguồn 12 V | | trạng thái Alarm hoặc mất | Alarm: ESP bỏ kho; còn lại như 1a |
| 3a | ESP | treo mã, watchdog, hết bộ nhớ, lỗi PSRAM | | `reset=panic` / `task_wdt` / `int_wdt` ở dòng `boot` | sau khi khởi động lại |
| 3b | | sụt áp nguồn 5 V (không phải mất điện hẳn) | | `reset=brownout` | sau khởi động lại |
| 3c | | hai lõi giành khóa `lk` (mã mới, chưa gặp) | | MKS không được đẩy lệnh, ESP vẫn nối | không |
| 4a | Wi-Fi, router | nhiễu 2,4 GHz, nhiều thiết bị, đổi kênh | | `rssi` tụt, `gap` lớn | `rssi` trong log |
| 4b | | hết địa chỉ DHCP, chặn thiết bị lạ, tách client | | không lấy được IP | `[wifi] status` |
| 4c | | Wi-Fi trường có trang đăng nhập hoặc WPA2-Enterprise | | không vào được | fw 0.3: cổng cài Wi-Fi (không giải quyết loại này, chỉ cho đổi sang mạng khác) |
| 4d | | thiết bị mạng cắt kết nối nhàn rỗi (NAT) | | rớt định kỳ | heartbeat 10 s phòng được |
| 5 | Tra tên miền | DNS lỗi hoặc bị chặn | ✅ | `DNS Failed` | có |
| 6a | TLS | Cloudflare đổi hãng cấp chứng chỉ (ví dụ Google) | | `[ws] disconnected` lặp mãi dù Wi-Fi tốt | không nói rõ lý do |
| 6b | | bắt tay TLS chậm trên 4G (~9 đến 14 s) | ✅ | lõi mạng đứng | đã tách lõi |
| 6c | | thiếu bộ nhớ để mở TLS | | không nối được | không |
| 7a | Cloudflare | sự cố của Cloudflare, bị giới hạn tốc độ | | HTTP 5xx | log ESP |
| 7b | | bật chặn bot / quy tắc WAF với ESP (hiện chưa bật) | | HTTP 403 | log ESP |
| 7c | | **HTTP 502**: tới Cloudflare nhưng không gọi được PC | ✅ | `handshake failed - HTTP 502` | có |
| 8a | Đường ống cloudflared | tiến trình `cloudflared` chết. Trước 29/11 launcher khởi động một lần, không giám sát; nay có `launcher/giam_sat.ps1` (mục 3) | | 502 kéo dài (≤ ~35 s nếu giám sát chạy) | có (chưa thử vòng bật lại thật) |
| 8b | | mất kết nối tới Cloudflare, chặn cổng UDP | | `data/tunnel-loi.txt` | không tự báo |
| 8c | | hai máy cùng chạy một đường ống | | lúc được lúc không | không |
| 9a | PC | Windows tự khởi động lại, tự cập nhật, ngủ | | mất toàn bộ | không |
| 9b | | tường lửa hoặc diệt virus chặn | | | không |
| 9c | | CPU / RAM bận (xử lý ảnh nặng) làm máy chủ trả `ping` chậm | | `gap` lớn, web khóa | một phần |
| 9d | | máy chủ tự nạp lại (`--reload`) khi sửa mã | ✅ | ESP rớt một lần | máy rảnh: tự gắn lại |
| 10a | Giao thức, cấu hình | chìa khóa lệch (đổi khóa mà không nạp lại ESP) | | mã đóng 4401 | log máy chủ |
| 10b | | hai ESP cùng nối, phiên cũ bị thay | | | có |
| 10c | | tin quá lớn, kho tràn | | `store overflow` | có |
| 10d | | một dòng G-code sai làm MKS trả `error` | | ESP bỏ kho, tác vụ hỏng | có |
| 10e | | đổi tên miền nhưng ESP còn nhớ tên cũ | | không nối được | không |

## 3. Đã làm (29/11)
- **fw 0.3 nhật ký sự kiện** (`esp.ino`, `esp_link.py: log_device_events`, 2 test): ESP nhớ 20 sự kiện cuối, gửi lên khi nối được, máy chủ ghi `data\server-loi.txt` giờ máy chủ. Xem `esp/README.md` mục "Chạy ở nơi khác" và `docs/08` P62.
- **fw 0.3b phát hiện dây ESP ↔ MKS** (`esp.ino`, loop): dòng `alive` có `mks5=` (số dòng MKS trả trong 5 s). Đã hỏi ≥ 20 lần trong 5 s mà `mks5=0` hai lần liên tiếp thì ghi sự kiện `MKS silent 10s after N polls`; có trả lời lại thì ghi `MKS answering again`. Biên dịch được cả hai chế độ; **chưa nạp, chưa thử chip**.
- **Giám sát `cloudflared`** (8a, chủ dự án chốt "làm luôn" 29/11): `launcher/tunnel.ps1` (hàm chung tìm / bật cloudflared), `launcher/giam_sat.ps1` (mỗi 30 s kiểm tiến trình theo tên đường ống trong `data\mang.txt`; chết thì bật lại và ghi `data\tunnel-giam-sat.txt`; chết nhanh < 120 s 5 lần liền thì nghỉ 600 s; chỉ một bản chạy nhờ mutex). `start.ps1` gọi nó chạy ẩn ở cuối (kể cả khi server đã chạy sẵn), `stop.ps1` tắt nó trước khi tắt cloudflared. Cùng lần: `start.ps1` giữ `data\server-loi.txt` lần trước thành `server-loi.truoc.txt` (khởi động lại PC giữa đêm không mất log sự kiện ESP), lỗi cloudflared lần trước ở `tunnel-loi.truoc.txt`.
  - **Đã kiểm:** 4 tệp qua bộ phân tích cú pháp PowerShell, 0 lỗi; `Get-PlotterTunnelProc` tìm đúng cloudflared đang chạy và không tìm thấy tên giả; `Resolve-PlotterTunnelCmd` ra lệnh hợp lệ; `giam_sat.ps1 -DryRun` báo "đang chạy: không cần làm gì".
  - **Đã thử thật (29/11 18:52, chủ dự án tự kết thúc `cloudflared.exe`):** `data	unnel-giam-sat.txt` ghi `bat lai (lan 1)` rồi `da bat lai (PID ...)` sau 5 s; tiến trình mới sống, `tunnel-loi.txt` mới có 4 dòng "Registered tunnel connection". **Chưa thử:** chết nhanh 5 lần liền (nghỉ 600 s); ESP nối lại máy chủ sau lần bật này chưa có log. Bài thử giả lập bằng `ping.exe` đổi tên bị bộ phân loại từ chối nên không dùng.
  - **Còn hở:** chỉ cloudflared được giám sát; backend sập vẫn không tự dậy.
- **Trang cài Wi-Fi (portal) đã mở được trên điện thoại** (29/11, ảnh chủ dự án). Mục "Đã lưu" ban đầu chỉ liệt kê mạng lưu qua trang (NVS) nên hiện "(chưa có)" dù `bi_mat.h` có 3 mạng → dễ hiểu nhầm. Đã sửa trang: thêm mục "Khai sẵn trong mã" (chỉ tên, không mật khẩu). **Đã nạp và thử thật (29/11):** lưu mạng qua trang → log `wifi saved via portal slot=0` → ESP tự khởi động lại (`rst:0xc`) → `wifi connected` mạng vừa lưu → `ws connected`. Giới hạn: 3 mạng khai trong `bi_mat.h` + 3 ô lưu qua trang (mạng thứ 4 lưu qua trang đè ô cũ nhất, `esp.ino:398`) = tối đa 6 mạng được thử. Dòng log `nvs_get_str ... NOT_FOUND` là ô nhớ trống, vô hại.

## 4. Còn phải làm
| # | Việc | Ai | Cỡ | Ghi chú |
|---|---|---|---|---|
| 1 | Nạp fw 0.3b, đặt `PORTAL_PASS` trong `bi_mat.h` | chủ dự án | S | |
| 2 | Thử từng điểm hỏng theo mục 5 | chủ dự án | M | |
| 3 | **Giám sát `cloudflared`** (8a): ✅ viết xong 29/11 (mục 3); còn **thử vòng bật lại thật** (mục 5, dòng 8a) | chủ dự án thử | S | cần bấm icon một lần để giám sát chạy |
| 4 | Báo chặng 1 lên web (hiện web chỉ khóa sau 2 s, không nói "dây ESP ↔ MKS không thông"): máy chủ đọc sự kiện `MKS silent` (hoặc ESP gửi trường riêng) rồi hiện cảnh báo | AI | M | cần quyết cách báo |
| 5 | Phát hiện lý do rớt do chứng chỉ (6a): ghi rõ vào log khi TLS lỗi, hiện chỉ thấy `disconnected` | AI | S | |
| 6 | Gửi `log` có xác nhận từ máy chủ (hiện ESP xóa dòng ngay khi gọi gửi, đường chết lặng thì mất) | AI | M | chưa gấp |
| 7 | Chép phần kiến thức ổn định của bảng mục 2 sang `docs/07` mục 13 | AI (P04) | S | |

## 5. Cách thử (máy **đứng yên**, không lắp bút; bạn tự làm, tôi không gây lỗi)
| Thử | Cách | Mong thấy |
|---|---|---|
| 1a | Kết nối kiểu ESP, rút dây ESP GPIO18 (nhận từ IO23), chờ 12 s, cắm lại | log ESP `mks5=0`; sau ~10 s sự kiện `MKS silent`; web khóa; cắm lại: `MKS answering again` |
| 8a | Bấm icon một lần (để giám sát chạy), rồi Task Manager → kết thúc `cloudflared.exe`; đợi 35 s | ESP thấy `HTTP 502` hoặc rớt, rồi **tự nối lại**; `data\tunnel-giam-sat.txt` có dòng "bat lai" và "da bat lai (PID ...)" (✅ đạt 29/11 18:52) |
| 4c / cổng cài | tắt điểm phát Wi-Fi mà ESP đang dùng, đợi > 60 s | đèn xanh dương, thấy Wi-Fi tên `DEVICE_ID`; vào `http://192.168.4.1` lưu mạng mới; ESP khởi động lại, `portal off` |
| sự kiện lên máy chủ | rớt mạng ESP vài giây rồi cho nối lại | `server-loi.txt` có `ESP event: wifi down`, `ws disconnected ...` với giờ đúng |

## 6. Xong khi
- Mỗi dòng mục 2 có trạng thái thật (đã gặp / đã thử gây lỗi / chỉ suy luận) và cách phát hiện đã kiểm.
- Việc 3 (giám sát `cloudflared`) có quyết định: làm hoặc bỏ kèm lý do.
- Phần kiến thức đã chép sang `docs/07` (dòng `→ đã chốt vào docs/...` cuối mục tương ứng).
