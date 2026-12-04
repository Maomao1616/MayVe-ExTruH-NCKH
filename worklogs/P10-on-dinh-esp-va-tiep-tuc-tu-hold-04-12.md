# P10 — Ổn định cầu nối ESP32-S3 và cho phép Tiếp tục ngay từ trạng thái Hold (04/12/2026)

> **Ngày tạo:** 04/12/2026 · **Cập nhật:** 04/12/2026
> Trạng thái: 🟡 Phần mềm + mã nguồn firmware `0.4-2026-12-04` đã sửa (đã commit `e510dbc`); chờ chủ dự án nối thêm dây GND trực tiếp từ Mini560 sang ESP32-S3, biên dịch + nạp ESP và thử lại trên mạch thật.

## Mục tiêu
1. Phân tích log thật ngày 04/12/2026 (`data/tunnel-loi.txt`, `data/tunnel-giam-sat.txt`, `data/server-loi.txt`, 24 lần chạy `data/job_logs/20261204-*`) để tách đúng nguyên nhân rớt / Hold.
2. Cho phép bấm **Tiếp tục tác vụ** ngay cả khi máy đang đứng ở trạng thái `Hold` (máy chủ tự `Reset` về `Idle` rồi nâng bút và chạy tiếp, không phải tự bấm Reset tay).
3. Vá hai lỗi đồng bộ khi tiếp tục/Reset qua ESP (`resume_job()` chưa gọi `begin_job()`, `Reset` khi đang chạy làm `acked` về `0` trước khi ghi điểm dừng) và chỉnh thông số bộ đệm UART1 trên `firmware/esp/esp.ino`.

## Bối cảnh (tóm tắt đo và log ngày 04/12/2026)
- **Cloudflare Tunnel trên PC:** khởi động từ `07:42`, không tự sập suốt buổi (`tunnel-giam-sat.txt`). Lúc `08:26` có 2/4 kênh QUIC timeout rồi tự nối lại sau 2–16 s; các dòng `ERR ... canceled by remote` trên `/api/events` là trình duyệt đóng/tải lại trang, không phải tunnel đứt.
- **08:57 – 09:09 (`Tenda_0999B0`):** `server-loi.txt` ghi 1 lần `reset=panic` và 2 lần `reset=brownout` (`08:58:57`, `09:09:50`, làm Job #1 `link_lost`). ESP đang chạy firmware cũ `0.3-2026-11-29`, chưa nạp bản lọc byte rác (commit `093f00b`).
- **09:09:57 – 11:16:24 (`Tenda_0999B0`, hơn 2 giờ):** không có bất kỳ lần rớt WebSocket hay `server lost` nào trong `server-loi.txt`, khoảng cách mẫu CSV đều (`0,16–0,83 s`). Tuy nhiên có **10 job `failed`** (`#4, #5, #7, #8, #9, #13, #14, #15, #16, #19`) do MKS trả `error:` ngẫu nhiên trên UART1 → máy chủ lập tức giữ máy (`!` Hold) và lưu điểm dừng; khi chạy lại đúng đoạn G-code đó lại qua bình thường. Trong CSV `bf_rx` thường tụt về `23–36` byte (do `MKS_RX_BYTES = 128` không chừa biên) và dây GND ESP hiện mới đi vòng qua MKS (chưa nối thẳng về `OUT-` Mini560). Riêng Job #10 mất báo cáo 10,03 s (`status_lost`); Job #11, #21, #22 dừng sau 0,6–1,3 s nghi do `ALARM`.
- **11:16:24 (Job #20):** mạng Tenda giật 2 nhịp ~2,6 s liên tiếp → ESP tự bắn `!` (`server lost -> feed hold age=6001ms`). WebSocket lúc đó chưa rớt, kho ESP vẫn giữ lệnh; bấm **Reset** tay trong lúc tác vụ chưa hủy làm xóa kho và `acked` về `0` trước khi bấm Hủy (`11:17:14`).
- **11:19 – 11:36 (cuối buổi, hotspot `OppoFindX9S` và `Tenda_0999B0`):** dù RSSI rất khỏe (`-22..-38 dBm`), WebSocket rớt liên tục (`Connection lost`, `TCP connection cleanup`, lặng `12–40 s`, `no message for 8 s`, thêm 2 lần `server lost -> feed hold`), và khi quay lại Tenda vẫn lặng `66,9 s` rồi rớt `11:35:12`, `11:36:41` → nghẽn mạng Internet đầu ESP làm web mất luồng SSE `/api/events`.

## Được sửa (đã làm trong phần mềm & mã nguồn firmware)
| Tệp | Thay đổi |
|---|---|
| `backend/app/services/machine.py` | Thêm `_clear_hold_for_resume()` (khi máy đang `Hold`, chờ `Hold:0` nếu đang `Hold:1`, tự gửi `Reset` về `Idle`, giữ nguyên từ chối `Alarm`); khóa `_resuming` chống gọi song song; `resume_job()` gọi `begin_job()` trên link ESP (như `start_job()`); `_send_realtime("reset")` gọi `self._job.abort("reset", ...)` trước khi gửi `0x18` để bảo toàn `acked` vào `resume.json`. |
| `frontend/js/views/control.js`, `frontend/index.html`, `frontend/locales/vi.json`, `frontend/locales/en.json` | Cho phép nút `▶ Tiếp tục` (`#resume-run-btn`) bật cả khi máy ở `Hold` (chỉ từ chối `Alarm` / chưa mở khóa); thêm dòng chú thích `#resume-modal-hold` trong hộp xác nhận (`control.resume.holdNote`) và cập nhật `control.resume.needIdle` (khớp 100 % khóa `vi.json` / `en.json`). |
| `esp/esp.ino` → `firmware/esp/esp.ino` | Nâng `FW_VERSION` → `0.4-2026-12-04` (chứa luôn bản lọc byte rác dòng 255); hạ `MKS_RX_BYTES` từ `128` → `80` (chừa biên 48 byte); thêm `jobDone = 0;` trong `clearAll()` khi nhận `Ctrl-X`. *(Chưa biên dịch / nạp vào mạch thật.)* |
| `backend/app/links/sim_link.py` | Sửa lỗi khóa chéo AB-BA giữa `SimLink._lock` và `MachineService._lock` lộ ra khi `send_realtime("reset")` lúc tác vụ đang chạy: `_emit()` gom dòng vào `_out`, chỉ phát `super()._emit()` ở `_flush()` ngoài khóa. |
| `backend/tests/test_resume.py`, `backend/tests/test_esp_link.py` | Cập nhật `MKS_RX = 80` và `self.done = 0` trong `FakeEsp`; thêm 5 test cho `resume_job()` tự Reset từ `Hold:0`, vẫn từ chối `Alarm`, `resume_job()` trên ESP gọi `0x18` + `begin`, và `send_realtime("reset")` giữ đúng số dòng đã chạy vào `resume.json`. |

## Việc phần cứng của chủ dự án (chưa làm)
1. **Đi lại dây GND cấp nguồn cho ESP32-S3 (giải thích cả `brownout` và lỗi UART1):**
   - Dùng một dây riêng, ngắn và đủ tiết diện nối thẳng từ **`OUT-` của Mini560** vào chân **`GND` sát chân `5V` trên ESP32-S3** (không cho dòng đỉnh 300–500 mA của Wi-Fi đi vòng qua đường tín hiệu MKS).
   - Giữ dây **`GND` cặp tín hiệu** đi song song sát cặp `TX/RX` giữa ESP32-S3 (`IO17/IO18`) và MKS (`IO19/IO23`) để tham chiếu áp logic sạch.
   - Đấu **`IN-` của Mini560** và **mass của MKS** chụm gọn về **cực `V-` nguồn MeanWell 14 V** (hình sao).
2. **Biên dịch và nạp lại `firmware/esp/esp.ino`** (lên `fw 0.4-2026-12-04`) vào ESP32-S3 qua Arduino IDE (chỉ AI không tự nạp).
3. **Thao tác vận hành khi lag mạng ngắn:** nếu ESP tự `server lost -> feed hold` và mạng hồi lại (chưa rớt WebSocket hẳn), chỉ cần bấm **Tiếp tục (`~`)** trên thanh điều khiển để máy vẽ tiếp, **không cần bấm Reset và không cần Hủy**. Nếu tác vụ đã bị hủy/lỗi và đứng ở `Hold`, bấm thẳng **▶ Tiếp tục** (máy chủ sẽ tự Reset về `Idle` rồi vẽ tiếp).

## Kiểm chứng
- Backend (sau lần sửa mã cuối, chạy ngoài sandbox do `TestClient` trên Windows): `769 passed in 31.63s` (`cd backend; .\.venv\Scripts\python.exe -m pytest -q`, đã gồm 5 test mới ở `test_resume.py` và `test_esp_link.py`).
- Frontend (sau lần sửa giao diện cuối): `76 passed` trên toàn bộ 11 tệp `frontend/tests/*.mjs` (gồm `locales.test.mjs`).
- An toàn tài liệu: kiểm tra `worklogs/P10-*.md`, `worklogs/README.md`, `worklogs/P00-*.md` không chứa tên miền thật, UUID tunnel, mật khẩu, key ESP hay PIN.
- Mạch thật (**chưa thử**): nạp `fw 0.4-2026-12-04`, nối thêm dây GND Mini560 ↔ ESP32-S3, kiểm không còn `brownout` / `error:` UART1 và thử bấm Tiếp tục thẳng từ `Hold`.

## Xong khi
- Toàn bộ test tự động backend + frontend qua.
- Chủ dự án đã nối lại dây GND Mini560 ↔ ESP32-S3, nạp `firmware/esp/esp.ino` bản `0.4-2026-12-04`, xác nhận chạy thật ổn định (không còn `brownout` và bấm Tiếp tục từ `Hold` chạy trơn tru) rồi ghi kết quả vào đây và cập nhật `docs/07` / `P00`.
