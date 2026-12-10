# P10 — Ổn định cầu nối ESP32-S3 và cho phép Tiếp tục ngay từ trạng thái Hold (04/12/2026)

> **Ngày tạo:** 04/12/2026 · **Cập nhật:** 10/12/2026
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

## Kiểm lại 05/12/2026 (Claude, đọc diff `e510dbc` + 24 tệp `data/job_logs/20261204-*`)
- **Nhật ký gốc buổi sáng 04/12 đã mất trên đĩa:** `data/server-loi.txt` bị ghi đè mỗi lần bật lại phần mềm, chỉ giữ một bản trước (`server-loi.truoc.txt`); lúc kiểm cả hai chỉ còn log tối 04/12. Bản trích dưới đây do agent Antigravity chép từ lúc đọc tệp ngày 04/12 (chủ dự án dán lại 05/12). Dòng `error:` UART1 của 10 job `failed` **không có trong bản trích** (mã lỗi chưa biết). **Đã sửa 05/12:** `launcher/start.ps1` chép thêm mỗi bản log cũ vào `data\nhat_ky\server-loi-<ngày giờ>.txt`, giữ 30 bản.
- **Trích log ESP 04/12 (giờ máy chủ):**
  ```text
  08:57:50 ESP event: boot fw=0.3-2026-11-29 reset=panic
  08:58:57 ESP event: boot fw=0.3-2026-11-29 reset=brownout
  09:09:50 ESP event: boot fw=0.3-2026-11-29 reset=brownout      (09:09:56 link lost -> Job #1 link_lost)
  11:16:24 ESP event: server lost -> feed hold age=6001ms         (Job #20)
  11:19:27 boot reset=poweron · 11:19:31 wifi up ssid=<hotspot điện thoại> rssi=-38
  11:21:51 server lost -> feed hold age=6001ms
  11:21:57..11:22:25 ws disconnected 'Connection lost' rồi 4 lần 'TCP connection cleanup', silent 12 -> 40 s, rssi -22..-30
  11:22:39 server lost -> feed hold · 11:23:47..11:24:04 ws disconnected, silent 6,8 -> 23,5 s
  11:33:57 boot reset=poweron · 11:34:01 wifi up ssid=<Wi-Fi nhà/trường> rssi=-59 · 11:35:11 ws disconnected reason='' silent=66935ms
  ```
- **Đọc thêm từ bản trích (Claude):** `reset=panic` là **chương trình ESP bị lỗi rồi tự khởi động lại**, khác `brownout` (sụt nguồn) — dây GND không giải thích được lần này; chưa có dấu vết nguyên nhân (cần log Serial lúc panic). Từ 11:19, sóng rất mạnh mà WebSocket vẫn đứt, ESP thử lại 7 s một lần đều hỏng: đường Internet từ điện thoại / Cloudflare tới ESP hỏng, **không phải sóng Wi-Fi**; lúc 11:33 ESP vừa khởi động lại vẫn lặng 67 s, nên không phải ESP treo dần. Job #21, #22 hỏng sau 0,5–0,7 s ở trạng thái `Idle` với `acked = 4001` (đúng cửa sổ nạp trước), khớp nghi vấn ALARM lúc bắt đầu, không phải đường truyền.
- **Mã backend đúng:** thứ tự khóa `MachineService._lock → JobRunner._cond → EspLink._lock` giữ một chiều (`job_executed` không lấy `_lock`, `machine.py:287`); `abort("reset")` tính `executed` ngay trong `_record_stop` (`job.py:239`) **trước** `write_realtime`, nên điểm dừng giữ đúng số dòng; `_done = max(...)` ở `esp_link.py:348` nên `jobDone = 0` từ ESP không kéo lùi số đã chạy.
- **`MKS_RX_BYTES` 128 → 80 chưa có số đo ủng hộ:** đọc CSV, `bf_rx` lúc máy chạy dưới 40 byte chỉ ở **≤ 0,1 %** số mẫu (thấp nhất 23–36 ở vài job, nhiều job thấp nhất 92–128); job #9 và #11 lỗi khi `bf_rx` không xuống dưới 128 → lỗi `error:` **không trùng** lúc bộ đệm MKS gần đầy. Hạ 80 an toàn nhưng có thể giảm tốc độ đẩy lệnh ở bản vẽ nét ngắn dày (2–3 dòng trên đường thay vì 3–5); đo lại `starved_pct` sau khi nạp (`tools/doc_log_chay.py`). Nghi vấn chính vẫn là dây GND / nhiễu (chưa kiểm).
- **Bẫy tiềm ẩn ở `pump()` (`esp.ino:208`):** dòng dài hơn `MKS_RX_BYTES − 1` (nay **79** ký tự, trước 127) không bao giờ được gửi, kho ESP kẹt. G-code tạo từ tab vẽ dài nhất **45** ký tự (đo 16 tệp `data/drafts`), nên bản vẽ không chạm; lệnh tay / cấu hình dài thì có thể. **Đã sửa 05/12 (chủ dự án duyệt):** `esp.ino:208-209` cho gửi dòng dài khi `flCount == 0` (không còn dòng nào chờ `ok`, cách Grbl); `FW_VERSION` → `0.4-2026-12-05`. Chưa biên dịch, chưa nạp.
- CSV: khoảng lặng báo cáo lớn nhất 2,5 s (#19), 3,0 s (#20), 4,4 s (#23); các job `failed` đều dừng khi máy đang `Run`.
- **Đã sửa 05/12 (chủ dự án duyệt):** nhật ký job (`data/job_logs/<id>.json`) nay ghi `error` gồm mã, `error:NN` / `ALARM:N`, số dòng và nguyên văn dòng G-code bị từ chối; ô chọn lần chạy ở Biểu đồ hiện kèm. Lần thử tới gửi tệp `.json` của job hỏng là biết MKS từ chối lệnh gì (mã `error:` tra [docs/02](../docs/02_PHAN_CUNG_MAY.md) / bảng lỗi FluidNC).
- Test 05/12: backend `777 passed`, frontend `80 passed`. ESP chưa biên dịch / nạp.

## Phân tích log buổi chạy 10/12/2026 (Claude, chỉ đọc log)
- **Nguồn:** `data/server-loi.txt`, `data/job_logs/20261210-*.json` (26 job qua ESP), `data/tunnel-loi.txt` (che tên miền).
- **Lỗi dòng G-code:** 17 job dừng vì MKS từ chối dòng trên tổng **132 055 dòng** đã `ok` (~1 lỗi / 7 800 dòng): `error:1` ×10, `error:2` ×3, `error:33` ×2, `error:36` ×2. Mọi dòng máy chủ ghi trong `error.gcode` đều **đúng cú pháp** (vd `G1 X66.421 Y245.289`) → dòng bị hỏng **sau khi rời máy chủ**.
- Chủ dự án thấy `.` thành `*`, ký tự lạ `E`, `@`, `???`, và **3 lần lệch tọa độ không báo lỗi**. `.` = 0x2E, `*` = 0x2A: lệch đúng **1 bit** (0x04). Chữ số cũng có thể lật 1 bit mà vẫn là chữ số hợp lệ (vd `6` 0x36 → `2` 0x32) → máy chạy tới tọa độ sai, không có `error` → khớp với "lệch tọa độ".
- **Kết luận (suy luận, chưa đo dây):** hỏng ở **dây UART ESP ↔ MKS** (115200 8N1, không có bit chẵn lẻ / tổng kiểm, nên byte hỏng lọt qua), **không** phải mạng: Wi-Fi / Cloudflare chạy TLS trên TCP, gói hỏng bị loại hoặc làm rớt kết nối, không bao giờ giao ký tự bị lật bit. Nghi nhiễu từ động cơ / nguồn lên dây tín hiệu hoặc đất chung kém.
- **Hold:** `server lost -> feed hold` lúc 17:18, 17:30, 17:33 khi ESP mất WebSocket (17:30 ESP mất 95 s mới nối lại, `TCP connection cleanup`); đúng thiết kế `SERVER_LOST_MS` 6 s. Reset `brownout` lúc 16:11 và 16:37 (fw 0.4); từ 16:53 (fw 0.5) chỉ còn `poweron` / `other`.
- **cloudflared:** 133 dòng `ERR`, 120 dòng là `stream canceled by remote` của `/api/events` (trình duyệt đóng / tải lại trang, vô hại); 4 lần đường ống nối lại (16:28, 17:16, 17:46), tự hồi trong vài giây; giám sát không phải bật lại lần nào; 19:06 tắt bình thường.
- **Đọc mã FluidNC (nhánh `main`, commit `d694c1b`, 21/09/2026; CHƯA đối chiếu bản trên mạch):** (a) không có tổng kiểm dòng G-code (tìm `checksum` chỉ ra mã VFD); (b) `uart` có `mode` chẵn lẻ (`src/Uart.cpp:344`, vd 8E1) nhưng lỗi chẵn lẻ chỉ thành sự kiện của driver (`esp32/fnc_idf_uart_idfbuild.c:1296-1304`), `src/` không xử lý `UART_PARITY_ERR` → byte sai nhiều khả năng vẫn tới bộ đọc G-code: **bật 8E1 phía MKS chưa chắc chặn được gì**; (c) có cài đặt **`$GCode/Echo`** (`src/SettingsDefinitions.cpp:110`, mặc định tắt): MKS in lại `[echo: <dòng>]` mỗi dòng nhận được TRƯỚC khi chạy (`src/Protocol.cpp:483-485`) → ESP so với dòng đã gửi, lệch thì `!` ngay (dòng hỏng còn nằm trong hàng đợi 15 khối, chưa chạy) rồi tiếp tục từ dòng đó. Mã hóa sửa lỗi kiểu Hamming không dùng được: hai đầu phải cùng hiểu mã, MKS chạy FluidNC gốc (không sửa firmware).
- **Việc đề xuất (chờ chủ dự án):** (1) dây TX / RX xoắn với GND, ngắn, đi xa dây động cơ và 24 V; (2) thử gửi `?` / `$G` liên tục 10 phút qua ESP khi động cơ **tắt** rồi khi động cơ **giữ** (bật) để xem nhiễu có từ động cơ không; (3) cân nhắc hạ baud 115200 → 57600 (đổi cả `uart1: baud` của MKS — người ghi xuống mạch — và `MKS_BAUD`); (4) phần mềm: tự gửi lại một lần dòng bị `error:1/2/33/36` (dòng bị từ chối thì chưa chạy) — không chữa được lỗi lệch tọa độ im lặng.

