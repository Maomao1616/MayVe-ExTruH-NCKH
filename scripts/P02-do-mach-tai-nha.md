# P02 — Đo và kiểm mạch MKS tại nhà (USB → telnet → tên miền → bộ nhớ → WebUI mới)

> Phiếu cho **chủ dự án** làm trên mạch thật, tối 28/11/2026. AI không bấm gì trên mạch. Mỗi bước ghi số vào **bảng kết quả** ở cuối, gửi lại cho AI.

## Mục tiêu
1. Biết Wi-Fi telnet có **ngang USB** không (cùng mạng nhà).
2. Biết chặng **Cloudflare** (điện thoại → máy chủ) trễ bao nhiêu.
3. Biết **bộ nhớ tệp** của mạch còn bao nhiêu, rồi nạp **WebUI mới** và kiểm từng nút.

## Bối cảnh: ba chặng khác nhau, đo riêng
```
Điện thoại ──(C) Cloudflare──> PC máy chủ ──(B) telnet Wi-Fi nhà──> mạch MKS
                                    └──────(A) USB (mốc để so)─────────┘
```
- Hiện nay máy chủ đặt **cạnh** máy vẽ: lệnh vẽ đi chặng A hoặc B, **không đi qua Cloudflare**. Cloudflare chỉ chở việc người dùng bấm trên web và trạng thái gửi lên điện thoại, mỗi lượt ~0,13 s (đo 27/11, [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 4), nên không làm chậm bản vẽ.
- Sau này máy chủ ở xa, mạch nối qua ESP32-S3 ([P01](P01-esp32-s3-cau-noi.md)): lúc đó lệnh vẽ **có** đi qua Cloudflare, nên mới cần kho lệnh trên ESP.

## An toàn
- Bước 1–5 chỉ dùng **lệnh đọc** (`$I`, `$G`, `?`, `$LocalFS/...` không có `=`): mạch không chuyển động.
- Bước 6–7 **ghi xuống mạch** (nạp tệp) và có **chuyển động** (nút bút, jog). Làm khi mạch **không lắp bút**; có động cơ thì để khung trống, tay gần công tắc nguồn.
- Telnet **không có mật khẩu**: chỉ thử trong Wi-Fi nhà / điểm phát của mình ([07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 11.5).
- Không gửi mật khẩu Wi-Fi, tên miền thật hay PIN cho AI.

## Chuẩn bị
| # | Việc | Ghi chú |
|---|---|---|
| 0.1 | Cắm USB và nguồn cho mạch | USB cắm suốt buổi: là đường cứu mạch |
| 0.2 | Kiểm `D:\index.html.gz` (111 625 byte) **còn đó** | Bản WebUI cũ để trả lại |
| 0.3 | Tắt / bật lại launcher | Để phần mềm chạy mã SSE mới (27/11) |
| 0.4 | Lấy tệp WebUI mới: `webui\index.html.gz` (~123 KB, đã đóng gói 28/11) | Tệp không lên Git; thiếu thì chạy lại theo [webui/README.md](../webui/README.md) |

Mọi lệnh `python` dưới đây chạy ở **thư mục gốc dự án**, bằng `backend\.venv\Scripts\python`.

## Bước 1 — Kiểm mạch qua USB (chỉ đọc)
Phần mềm → Cài đặt → Kết nối → Máy thật (USB) → nối. Tab Điều khiển → Terminal, gõ lần lượt:

| Lệnh | Để biết |
|---|---|
| `$I` | Phiên bản firmware (phải là 4.1.1) |
| `$LocalFS/Size` | **Bộ nhớ tệp:** Total / Used (`FileCommands.cpp:26`) |
| `$LocalFS/List` | Tệp đang có (`config.yaml`, `index.html.gz`, …) và cỡ từng tệp |
| `$WiFi/Mode` · `$Telnet/Enable` · `$Telnet/Port` · `$WiFi/PsMode` | Chế độ Wi-Fi, telnet có bật, cổng (23), tiết kiệm điện (`None` là nhanh nhất) |
| `$System/IP` | **IP của mạch** (dùng ở bước 3) |

Xong thì bấm **Ngắt kết nối** (bước 2 cần cổng COM trống).

## Bước 2 — Đo chặng A: USB (mốc)
```
backend\.venv\Scripts\python tools\do_duong_truyen.py --port COM5
```
(thay `COM5` bằng cổng của mạch, xem ở Cài đặt → Kết nối). Chép 6 dòng in ra vào bảng kết quả.

## Bước 3 — Đo chặng B: telnet trong Wi-Fi nhà
PC và mạch phải **cùng một mạng Wi-Fi**.
```
backend\.venv\Scripts\python tools\do_duong_truyen.py --host <IP mạch ở bước 1>
```
Rồi nối thử bằng phần mềm: Cài đặt → Kết nối → Máy thật (Wi-Fi), địa chỉ = IP mạch → **chỉ xem** trạng thái, không chạy ([11](../docs/11_THU_NGHIEM.md) bài C6). Tắt Wi-Fi của mạch / điểm phát một lúc: đếm số giây đến khi phần mềm báo mất sóng (mã đặt 3 s).

**Đọc kết quả:** telnet "ngang USB" khi số lần/giây của `$G` và thời gian đi–về gần bằng bước 2. Chậm hơn nhiều hoặc hay hỏng → giữ USB làm chính ([07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 11.6 việc 6).

## Bước 4 — Đo chặng C: Cloudflare (không cần mạch)
- **Bằng điện thoại** (tắt Wi-Fi, dùng 4G): mở tên miền, xem trạng thái có cập nhật đều không; gõ `$G` ở Terminal, ước chừng bao lâu thì thấy `ok`.
- **Bằng số:** chạy trên laptop bắt 4G của điện thoại (giống đường điện thoại nhất). Không có laptop thì chạy trên chính PC (đi ra Cloudflare rồi vòng về):
```
backend\.venv\Scripts\python tools\do_duong_truyen.py --url https://plotter.tenmien.com
```
(thay bằng tên miền thật; **không** gửi tên miền cho AI, chỉ gửi số). Mốc 27/11: giữa ~130 ms, có lần 1,16 s ([11](../docs/11_THU_NGHIEM.md) bài C8).

## Bước 5 — Bộ nhớ tệp trước khi nạp
Ghi **Total / Used** ở bước 1. Nạp đè được khi: `Total − Used + cỡ index.html.gz cũ ≥ cỡ tệp mới` (mạch ghi đè tại chỗ, không cần gấp đôi chỗ: `WebUIServer.cpp:1407-1423`). Tệp mới ~123 KB, tệp cũ ~112 KB, tức cần trống thêm khoảng **12 KB**.

## Bước 6 — Nạp WebUI mới (ghi xuống mạch: chủ dự án bấm)
1. Trình duyệt mở `http://<IP mạch>` (WebUI cũ) → tab FluidNC → nút quản lý tệp (thư mục `/`).
2. **Tải về** `index.html.gz` và `config.yaml` đang có, cất cạnh `D:\index.html.gz` (sao lưu).
3. Tải lên `webui\index.html.gz`. Tên phải đúng **`index.html.gz`**, tên khác thì mạch không hiện ([07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 12.2).
4. Gõ lại `$LocalFS/Size`, ghi Used sau khi nạp.
5. Tải lại trang (Ctrl+F5).

## Bước 7 — Kiểm WebUI mới (mạch không lắp bút)
| # | Kiểm | Đúng khi |
|---|---|---|
| 7.1 | Giao diện sáng, Dashboard hai cột | Trái: Controls + SD Files; phải: GRBL + Commands |
| 7.2 | Không còn Spindle, Flood, Mist, trục A | Không thấy |
| 7.3 | Unlock | Khi mạch báo Alarm thì nút chuông hiện; bấm thì gửi `$X`, hết Alarm |
| 7.4 | Home (góc bánh xe) | Gửi `$H` (xem khung Commands) |
| 7.5 | Ba nút Bút | Lên / Giữa / Xuống gửi `$J=G90 G21 F3000 Z5 / Z3 / Z0`; ô Z đổi đúng 5 / 3 / 0 |
| 7.6 | Jog Y | Vùng **trên** bánh xe gửi `Y-…`, vùng **dưới** gửi `Y…` (dương); đầu bút đi **xuống** (về phía người) khi bấm dưới |
| 7.7 | Tab Tablet | Nút `Y-` ở trên, `Y+` ở dưới; phím ↑ gửi `Y-` |
| 7.8 | Pause / Resume / Reset | Pause hiện khi đang chạy; Resume khi đang Hold; Reset luôn có |
| 7.9 | Điện thoại mở WebUI (cùng Wi-Fi) | Một cột, đọc được, bấm được |

## Nếu WebUI mới hỏng
1. Mở `http://<IP mạch>/?forcefallback=yes`: mạch hiện **trang quản lý tệp dựng sẵn** trong firmware, không phụ thuộc `index.html.gz` (`WebUIServer.cpp:665-675`). Tải lên `D:\index.html.gz`.
2. Không vào được Wi-Fi: giữ USB, gõ `$LocalFS/List`; nạp tệp qua USB bằng `$Xmodem/Receive` (`FileCommands.cpp:723`) cần phần mềm terminal có XModem: **chưa thử**, hỏi AI trước khi làm.

## Bảng kết quả (điền, gửi lại AI)
| Mục | Số / ghi chú |
|---|---|
| `$I` (phiên bản) | |
| `$LocalFS/Size` trước nạp (Total / Used) | |
| `$LocalFS/List` (tệp + cỡ) | |
| `$WiFi/Mode` · `$Telnet/Enable` · `$Telnet/Port` · `$WiFi/PsMode` | |
| USB `$G`: giữa / 95 % / lâu nhất ms · lần/giây · hỏng | |
| USB `?`: giữa / 95 % / lâu nhất ms · lần/giây · hỏng | |
| Telnet `$G`: như trên | |
| Telnet `?`: như trên | |
| Tắt Wi-Fi → phần mềm báo mất sau … s | |
| Cloudflare `--url`: lần đầu · giữa / 95 % / lâu nhất · hỏng · mạng (4G / Wi-Fi) | |
| Điện thoại 4G: cảm nhận trạng thái / `$G` | |
| `$LocalFS/Size` sau nạp | |
| Bước 7: mục nào sai (số mục + ảnh) | |

## Xong khi
Bảng kết quả đủ số; WebUI mới chạy (hoặc đã trả bản cũ); AI ghi số vào [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 4 và 11, [11](../docs/11_THU_NGHIEM.md) bài C6–C8, [12](../docs/12_VIEC_CAN_LAM.md).
