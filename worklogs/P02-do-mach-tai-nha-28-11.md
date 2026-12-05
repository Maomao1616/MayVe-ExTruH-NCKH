# P02 — Đo và kiểm mạch MKS tại nhà (USB → telnet → tên miền → bộ nhớ → WebUI mới)

> **Ngày tạo:** 28/11/2026 · **Cập nhật:** 05/12/2026
> Phiếu cho **chủ dự án** làm trên mạch thật, tối 28/11/2026. AI không bấm gì trên mạch. Mỗi bước ghi số vào **bảng kết quả** ở cuối, gửi lại cho AI.
> **Tình trạng 29/11/2026:** chặng A (USB), B (telnet), C (Cloudflare) **đã có số đo**; chặng D (bộ nhớ flash) và E (nạp WebUI mới) **chưa làm** — bảng kết quả điền 6/13 dòng.

## 0. Thông số đã chốt (đo trên mạch thật)

| Thông số | Giá trị | Đơn vị | Nguồn | Ngày |
|---|---|---|---|---|
| USB `$G` (giữa) | 9,0 | ms | `tools/do_duong_truyen.py --port COM5`, 20 lần | 28/11 |
| USB `?` (giữa) | 8,2 | ms | cùng lệnh | 28/11 |
| Telnet `$G` (giữa) | 16,3 | ms | `--host <IP mạch>`, 20 lần | 28/11 |
| Telnet `?` (giữa) | 15,4 | ms | cùng lệnh | 28/11 |
| Cloudflare `--url` (giữa) | 129,7 | ms | `--url`, 19 lần, đo từ PC | 28/11 |
| `$WiFi/PsMode` | `None` | — | ảnh chủ dự án gửi | 28/11 |
| Cổng COM | COM5 (MKS), COM6 (ESP) | — | `esp/README.md` | 29/11 |

## Mục tiêu
1. Biết Wi-Fi telnet có **ngang USB** không (cùng mạng nhà).
2. Biết chặng **Cloudflare** (điện thoại → máy chủ) trễ bao nhiêu.
3. Biết **bộ nhớ tệp** của mạch còn bao nhiêu, rồi nạp **WebUI mới** và kiểm từng nút.

## Năm chặng, bảy bước (tên dùng chung cả dự án)
Phiếu này là **chỗ chủ** của cách thử mạng trên mạch. Tài liệu khác chỉ trỏ về đây, không chép lại các bước: [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 11.6 và 12.4, [11](../docs/11_THU_NGHIEM.md) bài C4–C8, [12](P00-viec-can-lam.md) mục 4.2–4.3.

| Chặng | Bước | Việc | Đụng máy? |
|---|---|---|---|
| **A · USB** | 1–2 | kiểm phiên bản / bộ nhớ tệp, đo chặng USB (mốc) | chỉ đọc |
| **B · telnet** | 3 | nối trong Wi-Fi nhà, đo chặng telnet | chỉ đọc |
| **C · Cloudflare** | 4 | đo chặng qua tên miền (4G) | chỉ đọc |
| **D · bộ nhớ flash** | 5 | Total / Used, tính chỗ trống trước khi nạp | chỉ đọc |
| **E · WebUI mới** | 6–7 | nạp tệp, kiểm từng nút, cách cứu khi hỏng | **ghi xuống mạch** |

## Bối cảnh: ba chặng khác nhau, đo riêng
```
Điện thoại ──(C) Cloudflare──> PC máy chủ ──(B) telnet Wi-Fi nhà──> mạch MKS
                                    └──────(A) USB (mốc để so)─────────┘
```
- Hiện nay máy chủ đặt **cạnh** máy vẽ: lệnh vẽ đi chặng A hoặc B, **không đi qua Cloudflare**. Cloudflare chỉ chở việc người dùng bấm trên web và trạng thái gửi lên điện thoại, mỗi lượt ~0,13 s (đo 27/11, [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 4), nên không làm chậm bản vẽ.
- Sau này máy chủ ở xa, mạch nối qua ESP32-S3 ([P01](P01-esp32-s3-cau-noi-27-11.md)): lúc đó lệnh vẽ **có** đi qua Cloudflare, nên mới cần kho lệnh trên ESP.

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
| 0.4 | Lấy tệp WebUI mới: `webui\index.html.gz` (~123 KB, đã đóng gói 28/11) | Tệp không lên Git; thiếu thì chạy lại theo [firmware/mks-webui/README.md](../firmware/mks-webui/README.md) |

Mọi lệnh `python` dưới đây chạy ở **thư mục gốc dự án**, bằng `backend\.venv\Scripts\python`.

## Bước 1 (chặng A · USB) — Kiểm mạch qua USB (chỉ đọc)
Phần mềm → Cài đặt → Kết nối → Máy thật (USB) → nối. Tab Điều khiển → Terminal, gõ lần lượt:

| Lệnh | Để biết |
|---|---|
| `$I` | Phiên bản firmware (phải là 4.1.1) |
| `$LocalFS/Size` | **Bộ nhớ tệp:** Total / Used (`FileCommands.cpp:26`) |
| `$LocalFS/List` | Tệp đang có (`config.yaml`, `index.html.gz`, …) và cỡ từng tệp |
| `$WiFi/Mode` · `$Telnet/Enable` · `$Telnet/Port` · `$WiFi/PsMode` | Chế độ Wi-Fi, telnet có bật, cổng (23), tiết kiệm điện (`None` là nhanh nhất) |
| `$System/IP` | **IP của mạch** (dùng ở bước 3) |

Xong thì bấm **Ngắt kết nối** (bước 2 cần cổng COM trống).

**Hoặc xem bằng giao diện (28/11, mới, chưa thử mạch thật):** nối USB, mở Cài đặt → **Bộ nhớ mạch (flash)** → Làm mới. Hiện Total / Used, % và danh sách tệp. Khối này gọi máy chủ web của mạch nên cần Wi-Fi của mạch bật; báo "Mạch chưa có Wi-Fi" thì dùng lệnh `$LocalFS/Size` ở trên. Từ đây tải về `index.html.gz` và `config.yaml` (bước 6.2) và nạp WebUI mới được luôn (bước 6.3), thay cho WebUI cũ.

## Bước 2 (chặng A · USB) — Đo chặng A: USB (mốc)
```
backend\.venv\Scripts\python tools\do_duong_truyen.py --port COM5
```
(thay `COM5` bằng cổng của mạch, xem ở Cài đặt → Kết nối). Chép 6 dòng in ra vào bảng kết quả.

## Bước 3 (chặng B · telnet) — Đo chặng B: telnet trong Wi-Fi nhà
PC và mạch phải **cùng một mạng Wi-Fi**.
```
backend\.venv\Scripts\python tools\do_duong_truyen.py --host <IP mạch ở bước 1>
```
Rồi nối thử bằng phần mềm: Cài đặt → Kết nối → Máy thật (Wi-Fi), địa chỉ = IP mạch → **chỉ xem** trạng thái, không chạy ([11](../docs/11_THU_NGHIEM.md) bài C6). Tắt Wi-Fi của mạch / điểm phát một lúc: đếm số giây đến khi phần mềm báo mất sóng (mã đặt 3 s).

**Đọc kết quả:** telnet "ngang USB" khi số lần/giây của `$G` và thời gian đi–về gần bằng bước 2. Chậm hơn nhiều hoặc hay hỏng → giữ USB làm chính ([07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 11.6 việc 6).

## Bước 4 (chặng C · Cloudflare) — Đo chặng C: qua tên miền (không cần mạch)
- **Bằng điện thoại** (tắt Wi-Fi, dùng 4G): mở tên miền, xem trạng thái có cập nhật đều không; gõ `$G` ở Terminal, ước chừng bao lâu thì thấy `ok`.
- **Bằng số:** chạy trên laptop bắt 4G của điện thoại (giống đường điện thoại nhất). Không có laptop thì chạy trên chính PC (đi ra Cloudflare rồi vòng về):
```
backend\.venv\Scripts\python tools\do_duong_truyen.py --url https://plotter.tenmien.com
```
(thay bằng tên miền thật; **không** gửi tên miền cho AI, chỉ gửi số). Mốc 27/11: giữa ~130 ms, có lần 1,16 s ([11](../docs/11_THU_NGHIEM.md) bài C8).

## Bước 5 (chặng D · bộ nhớ flash) — Bộ nhớ tệp trước khi nạp
Ghi **Total / Used** ở bước 1. Nạp đè được khi: `Total − Used + cỡ index.html.gz cũ ≥ cỡ tệp mới` (mạch ghi đè tại chỗ, không cần gấp đôi chỗ: `WebUIServer.cpp:1407-1423`). Tệp mới **122 999 byte**, tệp cũ **111 625 byte** → cần trống thêm **11 374 byte (~11 KB)**.

## Bước 6 (chặng E · WebUI mới) — Nạp WebUI mới (ghi xuống mạch: chủ dự án bấm)
1. Trình duyệt mở `http://<IP mạch>` (WebUI cũ) → tab FluidNC → nút quản lý tệp (thư mục `/`).
2. **Tải về** `index.html.gz` và `config.yaml` đang có, cất cạnh `D:\index.html.gz` (sao lưu).
3. Tải lên `webui\index.html.gz`. Tên phải đúng **`index.html.gz`**, tên khác thì mạch không hiện ([07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 12.2).
4. Gõ lại `$LocalFS/Size`, ghi Used sau khi nạp.
5. Tải lại trang (Ctrl+F5).

## Bước 7 (chặng E · WebUI mới) — Kiểm WebUI mới (mạch không lắp bút)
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
| `$WiFi/Mode` · `$Telnet/Enable` · `$Telnet/Port` · `$WiFi/PsMode` | `$WiFi/PsMode=None` (28/11, chủ dự án gửi ảnh): Wi-Fi không tiết kiệm điện, đã ở mức nhanh nhất; các mục còn lại chưa ghi |
| USB `$G`: giữa / 95 % / lâu nhất ms · lần/giây · hỏng | **28/11, COM5 (CH340), 20 lần, hỏng 0:** giữa 9,0 ms · 95 % 9,1 ms · lâu nhất 9,5 ms · 110,8 lần/giây |
| USB `?`: giữa / 95 % / lâu nhất ms · lần/giây · hỏng | **28/11, COM5, 20 lần, hỏng 0:** giữa 8,2 ms · 95 % 10,1 ms · lâu nhất 10,2 ms · 117,5 lần/giây |
| Telnet `$G`: như trên | **28/11, 20 lần, hỏng 0:** giữa 16,3 ms · 95 % 44,5 ms · lâu nhất 85,0 ms · 48,0 lần/giây (`tools/do_duong_truyen.py --host`, mạng điện thoại phát, mạch IP 10.x; mạng nhà chưa đo) |
| Telnet `?`: như trên | **28/11, 20 lần, hỏng 0:** giữa 15,4 ms · 95 % 20,7 ms · lâu nhất 24,2 ms · 62,6 lần/giây (cùng điều kiện) |
| Tắt Wi-Fi → phần mềm báo mất sau … s | |
| Cloudflare `--url`: lần đầu · giữa / 95 % / lâu nhất · hỏng · mạng (4G / Wi-Fi) | **28/11, đo từ chính PC máy chủ (không phải điện thoại), 19 lần, hỏng 0:** lần đầu 455,4 ms · giữa 129,7 ms · 95 % 142,3 ms · lâu nhất 142,3 ms · 6,5 lần/giây · không phải mở lại kết nối. Mạch ở chế độ `sim`, nên chỉ đo chặng tunnel, chưa tính chặng tới mạch. Cần đo thêm từ điện thoại 4G |
| Điện thoại 4G: cảm nhận trạng thái / `$G` | |
| `$LocalFS/Size` sau nạp | |
| Bước 7: mục nào sai (số mục + ảnh) | |

## Xong khi
Bảng kết quả đủ số; WebUI mới chạy (hoặc đã trả bản cũ); AI ghi số vào [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 4 và 11, [11](../docs/11_THU_NGHIEM.md) bài C6–C8, [12](P00-viec-can-lam.md).
