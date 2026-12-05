# 07 — Mạng, kết nối và triển khai

> Viết cho người không học mạng. Gộp từ tài liệu "Triển khai" và "Mạng và tên miền" cũ (27/11/2026). Đọc phần mình cần.
> Ký hiệu: ✅ đã làm và thử · 🧪 làm rồi, chưa thử môi trường thật · ⏳ chưa làm (kế hoạch) · ⏸ tạm bỏ.
> Trạng thái 27/11/2026: giao diện mở được từ điện thoại qua 4G bằng tên miền riêng (đường ống Cloudflare chạy bằng launcher); bạn cùng dự án tải `data` + `cloudflared.exe` về máy mình cũng chạy được. Chưa đặt PIN, chưa bật Cloudflare Access. Nối mạch qua Wi-Fi bằng phần mềm: mã xong, **chưa thử trên mạch thật**. ESP32-S3 làm cầu nối: **kế hoạch**, chưa mua.

**Mục lục**
1. Bức tranh chung và sơ đồ truyền dữ liệu
2. Các phương án kết nối
3. Quy chuẩn và đường truyền
4. Số đo thời gian đi về (27/11/2026)
5. Bản mang đi Windows ✅
6. Phân quyền khách / quản lý ✅
7. Mạng LAN, phát 4G, demo không Internet
8. Chạy tay không dùng launcher, GitHub Codespaces
9. Tên miền và Cloudflare Tunnel (mở giao diện cho máy khác) ✅
10. Máy chạy cố định, máy thứ hai (máy mượn)
11. Wi-Fi (telnet) tới mạch MKS 🧪
12. WebUI của FluidNC và việc đổi giao diện
13. ESP32-S3 làm cầu nối và nút dừng cứng ⏳
14. MiniPC và máy nhỏ (Pi): tạm bỏ ⏸
15. Còn phải thử (mạng, kết nối)
16. Lịch sử (một dòng mỗi ý)

---

# 1. Bức tranh chung và sơ đồ truyền dữ liệu

Ví dụ đời thường: **phần mềm trên máy chủ là người điều phối**, **mạch MKS là người thợ**. Có nhiều đường để điều phối nói chuyện với thợ, và một đường để người ngoài **bấm thẳng vào thợ** mà không qua điều phối (WebUI, đường số 4: nguy hiểm nhất vì vượt PIN và khóa).

```
 Điện thoại / máy khác ── trình duyệt: HTTP + SSE (cổng 8000) ── ở xa thì qua tên miền + Cloudflare
                                   │
                                   ▼
 ┌───────────── Máy chủ: laptop (sau này PC nhà hoặc server cloud) ─────────────┐
 │ phần mềm ExtruXY: PIN, khóa chuyển động, gửi từng dòng G-code, dừng an toàn   │
 └───────┬────────────────────────┬─────────────────────────┬──────────────────┘
         │ (1) USB serial          │ (2) Wi-Fi telnet         │ (3) ESP32-S3 (kế hoạch)
         │ 115200 baud, CH340      │ TCP cổng 23              │ ESP32 tự gọi ra qua Cloudflare,
         │                         │                          │ rồi nối dây UART vào mạch
         ▼                         ▼                          ▼
 ┌─────────────── MKS DLC32 (ESP32 + FluidNC 4.1.1, không sửa firmware) ───────────────┐
 │ cổng USB · telnet 23 · WebUI (HTTP 80 + WebSocket) · UART phụ (khai trong config.yaml) │
 │ nút cứng (dừng / tạm dừng) nối thẳng vào chân của mạch, không qua mạng                │
 └─────────────────────────────────────────────────────────────────────────────────────┘
         ▲ (4) WebUI: điện thoại vào thẳng mạch (fluidnc.local hoặc địa chỉ điểm phát),
               KHÔNG qua phần mềm → vượt mọi khóa phần mềm
```

Ba điều cần nhớ:
- **Đường (1), (2), (3) đều đi qua phần mềm**, nên chịu PIN và khóa chuyển động (`REAL_MODES = ("serial", "wifi", "esp")` trong `services/machine.py:75`; `esp` thêm 29/11/2026).
- **Đường (4) không có khóa nào ngoài mật khẩu Wi-Fi** của mạch (mục 11).
- **Mạch nhận lệnh từ mọi cổng cùng lúc.** Đang vẽ qua phần mềm mà ai bấm jog hay Home trên WebUI thì mạch vẫn làm, phần mềm không chặn được. Đang vẽ thì không bấm gì trên WebUI.

# 2. Các phương án kết nối

| Phương án | Trạng thái | Qua phần mềm (PIN, khóa)? | Tốc độ | Cần gì | Rủi ro chính |
|---|---|---|---|---|---|
| **USB** | ✅ dùng hằng ngày | Có | ~125 dòng/giây (đo 13/11/2026, [02](02_PHAN_CUNG_MAY.md) F13) | Cáp USB, máy chủ cạnh máy vẽ | Rút cáp giữa bản vẽ: máy chạy nốt bộ đệm rồi dừng |
| **Wi-Fi telnet** | 🧪 mã xong 26/11 (`links/telnet_link.py`, test với mạch giả) | Có | chưa đo | Mạch và máy chủ cùng mạng | Telnet **không mật khẩu**; mất sóng thì bút có thể đang hạ |
| **WebUI của FluidNC** | ✅ chủ dự án đã vào `fluidnc.local` và địa chỉ điểm phát, điều khiển được | **Không** | thủ công | Điện thoại cùng mạng với mạch | Vượt mọi khóa; mật khẩu Wi-Fi là khóa duy nhất |
| **ESP32-S3 cầu nối** | 🟡 chạy thật 29/11 (fw 0.2; 15 test ở backend); còn nút cứng, trang cài Wi-Fi | Có (kiểu kết nối `esp`) | 29/11: vẽ hết tệp qua Wi-Fi nhà; đo tốc độ riêng: chưa | ESP32-S3 N16R8, 3 dây UART, nút cứng | Viết mã mới ở hai phía; mất Internet giữa bản vẽ |
| **MiniPC / máy nhỏ cạnh máy vẽ** | ⏸ tạm bỏ | Có | như USB | Mua máy | Chưa thử Linux (mục 14) |

Điểm phát dự phòng của mạch (`FluidNC`, `192.168.0.1`) luôn giữ làm đường cuối cùng, bất kể chọn phương án nào.

**Ba kiểu kết nối trong mã** (một chỗ khai: `services/machine.py:75`):

| Kiểu | Đường | Qua Cloudflare? | Điều kiện |
|---|---|---|---|
| `serial` | USB COM | Không | cáp USB, máy chủ cạnh máy vẽ |
| `wifi` | TCP cổng 23 (telnet) | Không | máy chủ cùng mạng với mạch |
| `esp` | ESP32-S3 tự gọi ra `/api/device/ws` (WebSocket) | Có | ESP có Internet + dây UART xuống MKS |
| `sim` | máy giả | Không | thử giao diện, không chạm máy thật |

`REAL_MODES = ("serial", "wifi", "esp")` — cả ba đều là **máy thật**, đều chịu khóa chuyển động; chỉ `sim` được tự do.

# 3. Quy chuẩn và đường truyền

| Đường | Quy chuẩn | Nguồn |
|---|---|---|
| USB ↔ mạch | Serial 115200 baud, chip CH340. Gửi **một dòng, chờ `ok`**, rồi dòng tiếp. Hàng đợi chuyển động của mạch 15 khối | [02](02_PHAN_CUNG_MAY.md) F13, `links/serial_link.py` |
| Wi-Fi ↔ mạch | TCP thô, cổng 23 (`$Telnet/Port`), mỗi lệnh một dòng kết thúc xuống dòng; ký tự tức thời (`?` `!` `~`, Ctrl-X) là một byte. Không mật khẩu. Mở kết nối chờ tối đa 5 s; **3 s không nhận byte nào thì coi là mất sóng** (`LINK_SILENT_S`) | `links/telnet_link.py`; mã FluidNC `TelnetClient.cpp` |
| Tên mạch | `$Hostname` = `fluidnc` → `fluidnc.local` (mDNS). Điểm phát dự phòng: tên mạng `FluidNC`, IP `192.168.0.1`; **mật khẩu mặc định của firmware công khai trong mã nguồn nên phải đổi** (`$AP/Password`) | `WifiConfig.cpp`, `NetSettings.cpp` |
| Giao diện ↔ phần mềm | HTTP + SSE (`/api/events`); trang hỏi `/api/status` 10 lần/giây; cổng 8000; chỉ nhận Host trong danh sách cho phép. Cách chọn HTTP+SSE: [08](08_QUYET_DINH_THIET_KE.md) A6 | `main.py`, [03](03_CAU_TRUC_PHAN_MEM.md) |
| WebUI ↔ mạch | HTTP `/command?plain=<lệnh>` và WebSocket. Mã ở ổ D đặt WebSocket tại `/` cổng 80 (bản ESP3D cũ dùng cổng 81): **chưa kiểm trên mạch thật** | `WebUIServer.cpp` |
| UART tới ESP32-S3 | 3,3 V, nối chéo TX–RX, chung GND. FluidNC nhận cổng UART phụ qua `uart` + `uart_channel` trong `config.yaml`, không phải sửa firmware. Tốc độ baud chưa chốt | `MachineConfig.cpp` dòng 60–61 |
| Ra Internet | HTTPS qua Cloudflare; gói Free giới hạn 100 MB mỗi yêu cầu (phần mềm giới hạn 64 MB nên không vướng). WebSocket lâu dài từ thiết bị nhỏ: chưa thử với đường ống này | mục 9 |

Telnet và WebSocket đều chạy trên TCP nên **độ ổn định như nhau**. Chọn telnet vì đơn giản: không cần thư viện, không đóng gói khung.

# 4. Số đo thời gian đi về (27/11/2026)

**Cách đo:** laptop gọi `https://<tên miền>/api/health` 25 lần qua một kết nối giữ nguyên, so với gọi `http://localhost:8000/api/health` 25 lần. Lệnh đi ra Cloudflare rồi quay về chính laptop; chặng ESP32 → Cloudflare → máy chủ cũng qua Cloudflare như vậy. Chỉ đọc, không đụng máy vẽ. Đây là **một lần đo ở một thời điểm**, chưa đo lúc khác trong ngày hay qua 4G.

| | Qua tên miền (Cloudflare) | Cục bộ |
|---|---|---|
| Lần đầu (mở kết nối mới) | 1,75 s | không đo riêng |
| Thấp nhất | 0,114 s | 0,0007 s |
| Phổ biến (trung vị) | ~0,13 s | ~0,001 s |
| Cao nhất | **1,16 s** (1 lần); một lần khác 0,22 s | 0,0012 s |

**Hệ quả (tính từ số đo, chưa thử trên máy thật):**

| Cách gửi G-code | Tốc độ | Nhận xét |
|---|---|---|
| Như hiện nay: một dòng, chờ `ok` | 1 ÷ 0,13 ≈ **8 dòng/giây** (USB: 125) | Chậm khoảng 16 lần; không dùng được qua Internet |
| Backend đếm ký tự, gửi dồn vài dòng | ≈ 90 dòng/giây (ước) | Lúc mạng vọt 1,16 s, hàng đợi trong mạch (15 khối, bộ đệm kênh mặc định 256 byte) chạy hết trước: máy khựng, **bút đang hạ thì có chấm mực** |
| **ESP32-S3 giữ sẵn nhiều dòng, tự gửi từng dòng xuống mạch tại chỗ** | gần USB | Mạng khựng cả giây vẫn không sao. Đây là cách được chọn (mục 13) |

Lần đầu mở kết nối mất 1,75 s: thiết bị nhỏ phải **giữ kết nối liên tục**, không mở lại mỗi lệnh. Thời gian chờ mất sóng 3 s của telnet cục bộ qua Internet phải đặt riêng.

---

# 5. Bản mang đi Windows ✅

## 5.1 Gồm gì
```
ExtruXY/
├─ Python/          Python 3.12 embeddable 64-bit + pip + thư viện (không lên Git, vài trăm MB)
├─ backend/ frontend/
├─ launcher/        start.vbs · start.ps1 · tunnel.ps1 · giam_sat.ps1 · stop.vbs · stop.ps1 · tao_bieu_tuong.vbs · cap_nhat.ps1 · icon.ico
├─ data/            dữ liệu của bạn (tự tạo, không lên Git)
├─ Cap nhat.bat     cập nhật mã, giữ nguyên Python/ và data/
└─ tools/dong_goi.ps1   (máy phát triển) tạo zip bản cập nhật / bản đầy đủ vào export/
```
Máy dùng **không cần cài Python, venv hay Git**. Chỉ chạy trên Windows 64-bit. Launcher tìm Python theo thứ tự `backend\.venv\Scripts\python.exe` → `Python\python.exe` (máy mượn: mục 10).

## 5.2 Chuẩn bị `Python/` (một lần, trên máy phát triển)
1. Tải *Windows embeddable package (64-bit)* Python **3.12.x** ở python.org, giải nén vào `Python/`.
2. Sửa `Python/python312._pth` thành đúng 4 dòng: `python312.zip`, `.`, `..\backend`, `import site`. Thiếu `..\backend` thì server và tiến trình con xử lý ảnh không tìm thấy mã.
3. Ở thư mục gốc:
   ```powershell
   Invoke-WebRequest https://bootstrap.pypa.io/get-pip.py -OutFile .\Python\get-pip.py
   .\Python\python.exe .\Python\get-pip.py
   .\Python\python.exe -m pip install --no-warn-script-location -r backend\requirements.txt
   .\Python\python.exe -c "import fastapi, cv2, vpype; print('ok')"
   ```

## 5.3 Chuyển sang máy khác
| Cách | Gửi gì |
|---|---|
| GitHub + zip Python | người nhận tải *Code → Download ZIP*; bạn gửi thêm zip `Python/` (Drive hoặc GitHub **Releases**, tối đa 2 GB / tệp) |
| Một zip đầy đủ | `powershell -ExecutionPolicy Bypass -File tools\dong_goi.ps1 -Kieu daydu` → `export\VMU_PlotterPen_daydu-<ngày>.zip` |

Người nhận: chuột phải zip → Properties → **Unblock** → giải nén (zip Python giải nén **vào trong** thư mục mã, cạnh `backend\`) → bấm `launcher\tao_bieu_tuong.vbs` **một lần** → bấm icon **VMU PlotterPen** → lần đầu cho phép tường lửa ở **Mạng riêng tư**. 🧪 Máy sạch có thể đòi *Microsoft Visual C++ Redistributable x64* cho OpenCV (bài D ở [11](11_THU_NGHIEM.md)). Máy thứ hai / máy mượn: mục 10.


## 5.4 Dùng hằng ngày
| Việc | Làm gì |
|---|---|
| Bật | bấm icon. Server chạy ẩn, trình duyệt mở `http://<IP LAN>:8000` |
| Tắt | không cần: đóng hết trang 10 phút thì tự tắt (đang vẽ thì chờ xong). Tắt ngay: `launcher\stop.vbs` |
| Máy khác cùng mạng | mở đúng địa chỉ trình duyệt đang hiện. Đã đặt PIN quản lý thì máy khác vào là khách |
| **Đặt PIN** | tệp `data\pin.txt`, một dòng `admin=<PIN>` (định dạng PIN, cách đổi: mục 6.3). Tệp này không lên Git, không vào bản đóng gói. **Đừng dùng số dễ đoán** khi cho người ngoài vào mạng |
| Đổi icon | `launcher\icon.ico` phải là tệp .ico thật (đổi đuôi .png không hiện). Chuyển bằng Pillow rồi bấm lại `tao_bieu_tuong.vbs` |

## 5.5 Cập nhật bằng `Cap nhat.bat`
Người đóng gói: `powershell -ExecutionPolicy Bypass -File tools\dong_goi.ps1` → `export\VMU_PlotterPen_capnhat-<ngày-giờ>.zip` (~0,3 MB: `backend/`, `frontend/`, `launcher/`).
Người dùng: Unblock zip → chép **nguyên tệp zip** cạnh `Cap nhat.bat` → bấm đúp → chờ **XONG** → bấm icon (Ctrl+F5 nếu giao diện còn cũ).

`Cap nhat.bat`: tắt server → giải nén vào thư mục tạm, kiểm có `backend\app\main.py` và `frontend\index.html` → cất bản đang dùng vào `_ban_cu\` → thay `backend\ frontend\ launcher\` (không đụng `Python\`, `data\`, `.venv`) → `requirements.txt` đổi thì tự `pip install` (**cần Internet**). Quay lại bản cũ: tắt server, chép ba thư mục trong `_ban_cu\` ra.

## 5.6 Khi có lỗi
| Hiện tượng | Cách xử lý |
|---|---|
| "Server khong bat len duoc" kèm `No module named …` | `Python\` thiếu thư viện → chạy lại lệnh pip ở mục 5.2 |
| `Khong tim thay …\Python\python.exe` | thư mục `Python` sai chỗ / sai tên |
| Trang báo `bad_host` | địa chỉ lạ: dùng địa chỉ trình duyệt tự mở, hoặc `http://localhost:8000` trên chính máy đó (mục 9.5) |
| Máy khác không vào được | tường lửa chặn `python.exe` (cho phép ở Private), hoặc khác mạng |
| Cổng 8000 bị chiếm | tắt chương trình đó, hoặc sửa `$port` trong `start.ps1` và `stop.ps1` |
| Lỗi khác | xem `data\server-loi.txt` |


Ghi chú kỹ thuật: `start.ps1` đặt `EXTRUXY_ALLOWED_HOSTS=localhost,127.0.0.1,<IP>`, `EXTRUXY_DATA_DIR`, `EXTRUXY_IDLE_EXIT_MIN=10`, chạy uvicorn `--host 0.0.0.0 --port 8000`. Chọn IP: card mạng có tuyến ra router ưu tiên cao nhất, bỏ `169.254.x.x`. Tệp `launcher/*.ps1, *.vbs` viết ASCII không dấu (PowerShell 5.1 đọc UTF-8 không BOM sai dấu).

---

# 6. Phân quyền khách / quản lý

## 6.1 Nguyên tắc ✅
Máy vẽ chỉ có một: người cần vẽ liên hệ chủ máy, chủ máy đặt giấy, bút, tạo nét, bấm chạy. **Máy chủ chặn thật**, giao diện chỉ ẩn nút cho gọn. **Chặn mặc định**: route nào không nằm trong danh sách mở cho khách thì cần quản lý — route thêm sau này tự bị chặn.

## 6.2 Hai vai trò ✅
| Việc | Khách (không đăng nhập) | Quản lý (PIN) |
|---|---|---|
| Xem trạng thái máy, tiến độ, đèn công tắc · nạp G-code + bấm **Xem trước** (chỉ vẽ đường chạy trong trình duyệt, không gửi lệnh) · tải ảnh, cắt, xem trước sáng tối, chọn khổ giấy (mọi thứ chạy trong trình duyệt) | ✔ chỉ đọc | ✔ |
| **Gửi ảnh cho người vận hành** (`data/customer/`, tự xóa sau vài ngày) | ✔ | – |
| Tạo nét, G-code, bản thảo · điều khiển máy, terminal, macro, cấu hình, lưu trữ | ✘ | ✔ |


## 6.3 Đăng nhập quản lý ✅ (`app/auth.py`, `api/auth.py`, `core/auth.js`, `views/auth.js`)
| Mục | Cách làm |
|---|---|
| PIN | dòng `admin=` trong `data/pin.txt` (chữ / số / ký hiệu, 4–64 ký tự, không khoảng trắng, không dấu tiếng Việt; máy chủ tự đọc, **đổi ngay trong Cài đặt → PIN quản lý** từ 09/11/2026 — nhập PIN cũ + PIN mới hai lần, áp dụng ngay, các trình duyệt khác bị đăng xuất, chưa có PIN thì chỉ nhập PIN mới). Không có tệp thì dùng biến `EXTRUXY_ADMIN_PIN`. Dòng `unlock=` **không dùng** (không ghi dòng đó thì bấm mở khóa là mở luôn). Sai 5 lần khóa 60 giây; đổi PIN sai PIN cũ cũng tính vào bộ đếm đó |
| So PIN, phiên | `secrets.compare_digest` (chống đoán theo thời gian); phiên = mã ngẫu nhiên `secrets.token_urlsafe(32)` lưu trong RAM, cookie `HttpOnly`, `SameSite=Strict` (thêm `Secure` khi qua HTTPS), hết hạn 12 giờ. Sai 5 lần liên tiếp → khóa đăng nhập 60 giây cho **mọi nguồn** (qua tunnel mọi yêu cầu đều từ 127.0.0.1) |
| Chưa đặt PIN | ai vào cũng là quản lý, giao diện hiện nhãn cam "Chưa đặt PIN quản lý". **Bắt buộc đặt** khi cho máy khác vào mạng |
| Đăng xuất | tự khóa chuyển động lại; trang tải lại để mọi khối khởi động đúng vai trò |

Route: `POST /api/auth/login {pin}`, `POST /api/auth/logout`, `GET /api/auth/me` → `{role, pin_set}`.
**Hai lớp khóa chuyển động độc lập**: (1) người gọi phải là quản lý, (2) máy phải đang mở khóa có hẹn giờ (+ PIN mở khóa nếu đặt). Khách biết PIN mở khóa cũng không chạy được máy.

Mở cho khách (`GUEST_ROUTES`): `GET /api/health`, `/api/status`, `/api/events` (SSE, khách chỉ nhận trạng thái), `/api/connection`, `/api/draw/schema`, `/api/auth/*`, **`POST /api/customer`** (gửi ảnh), tệp giao diện. Thêm route cho khách = thêm đúng một dòng vào danh sách **và** sửa `tests/test_auth.py` (test quét mọi route, route ngoài danh sách phải trả 401).

## 6.4 Khách gửi ảnh vào `customer/` ✅ (09/11/2026; `api/customer.py`, `services/customer.py`, `views/customer.js`)
| Bước | Cách làm |
|---|---|
| Khách | chọn ảnh ở tab Tạo bản vẽ: cắt, khổ giấy / lề / kích thước / xoay (khung ảnh trên tờ giấy, không có nét), chỉnh tông, chọn preset / kiểu nét mong muốn (chỉ xem trước **ảnh xám**, không mô phỏng G-code), điền tên + ghi chú (không bắt buộc), bấm **"Gửi ảnh"**. Khách không thấy mục "Thông số vẽ" (tốc độ, Z, chờ) và không gửi được các số đó |
| Gửi lên máy chủ | trình duyệt thu nhỏ ảnh còn ≤ 1600 px (JPEG) rồi `POST /api/customer` (multipart: `file` + `meta` = `{name, note, params}`). Máy chủ **giải mã rồi ghi lại thành JPEG** (không bao giờ lưu nguyên tệp khách gửi; bỏ EXIF; nền trong suốt thành trắng), tối đa 3 MB / 60 triệu điểm; thông số chỉ nhận khóa `[a-z0-9-]`, giá trị chuỗi ≤ 40 ký tự / số / bool, tổng ≤ 8 KB |
| Lưu, tự xóa | `data/customer/<giờ>-<8 ký tự ngẫu nhiên>/` (`image.jpg` + `meta.json`), **tự xóa sau `customer_days` ngày** (mặc định **5**, chỉnh 1–30 ở Cài đặt → Bản thảo → "Ảnh khách gửi giữ"); dọn mỗi lần gửi / liệt kê, không có luồng nền. Bản thảo (SVG, G-code, JSON) **không** tự xóa, theo hạn mức 50 bản / MB |
| Giới hạn | **6 ảnh / giờ** theo từng nguồn (qua Cloudflare dùng `CF-Connecting-IP`), tối đa **100 mục** và **300 MB** (đầy thì báo "hộp ảnh đầy") |
| Quản lý | hộp thư "Ảnh khách gửi" trong tab Tạo bản vẽ (ảnh nhỏ, tên, ghi chú, giờ gửi, ngày tự xóa; chấm ● = chưa xem; làm mới mỗi 30 s). **Mở** = nạp ảnh + điền lại vùng cắt và các ô thông số khách chọn (danh sách trắng: tiền xử lý / kiểu nét / màu / bố trí / cỡ bút) rồi **bạn tự bấm "Tạo nét"**; **Xóa** = hộp xác nhận rồi xóa khỏi máy chủ |

API: `POST /api/customer` (khách); `GET /api/customer`, `GET /api/customer/{id}/image`, `POST /api/customer/{id}/seen`, `DELETE /api/customer/{id}` (quản lý).

---

# 7. Mạng LAN, phát 4G, demo không Internet

| Điều | Trạng thái |
|---|---|
| Launcher mở cho mạng | `--host 0.0.0.0`, tự thêm IP vào danh sách Host |
| Giao diện khi **không có Internet** | ✅ chạy được: không tải gì từ ngoài (không CDN, không font Google) |
| Wi-Fi của mạch MKS | **không cần** vào mạng (USB là đủ). Vào thì có thêm đường điều khiển qua WebUI FluidNC, **vượt mọi khóa của phần mềm**: tắt hoặc đặt mật khẩu mạnh trước demo |
| PIN quản lý (`admin=`) | đặt trước khi cho người khác vào mạng (mục 5.4); PIN mở khóa chuyển động chưa dùng |

**Vào giao diện từ điện thoại (khi laptop đã có Wi-Fi)**
1. Nối laptop vào Wi-Fi **trước**, rồi mới bấm icon **VMU PlotterPen** (launcher đọc IP lúc bật). Đã bật rồi mới nối Wi-Fi: chạy `launcher\stop.vbs`, bấm icon lại.
2. Trang tự mở trên laptop với địa chỉ dạng `http://192.168.x.x:8000`: đó là địa chỉ cần dùng. Không thấy thì mở PowerShell gõ `ipconfig`, lấy dòng *IPv4 Address* của Wi-Fi, thêm `:8000`.
3. Điện thoại nối **cùng Wi-Fi** (tắt 4G cho chắc), gõ đúng địa chỉ đó, bắt đầu bằng `http://` (không phải `https://`).
4. Lần đầu Windows hỏi tường lửa: chọn **Mạng riêng tư**. Không hỏi mà điện thoại vẫn không vào: Settings → Network & internet → Wi-Fi → mạng đang nối → **Private network**.
5. Chưa đặt PIN thì ai vào cũng là quản lý: đặt `admin=` trước (mục 5.4).

| Triệu chứng | Thường là |
|---|---|
| điện thoại xoay mãi, laptop thì vào được | Wi-Fi công cộng (trường, quán) không cho hai máy thấy nhau ("client isolation"): dùng điện thoại phát Wi-Fi hoặc router mini |
| trang báo `bad_host` | gõ địa chỉ khác địa chỉ launcher mở (tên máy, IP cũ). IP đổi mỗi lần nối lại mạng: bấm lại icon, dùng địa chỉ mới |
| chỉ vào được khi tắt tường lửa | mạng đang xếp là Public: đổi sang Private (bước 4) |

| Cách phát Wi-Fi cho demo | Internet | Ghi chú |
|---|---|---|
| **Router du lịch / router mini** (cắm USB 5 V) | không cần | ổn định nhất, nhiều máy vào cùng lúc; giữ chỗ IP → in sẵn **mã QR** địa chỉ |
| Router 4G bỏ túi | có | như trên + dùng được Cloudflare Quick Tunnel |
| Điện thoại phát 4G | có | dễ nhất (buổi thử 03/11); số máy vào giới hạn, IP đổi mỗi lần, có thể tự tắt khi màn hình tắt. Windows thường xếp mạng phát là **Public** → đổi sang Private; Android thường `192.168.43.x`, iPhone `172.20.10.x`; dữ liệu giữa laptop và điện thoại không ra Internet nên gần như không tốn 4G |
| Laptop Windows "Mobile hotspot" | ⚠ | Windows thường đòi có kết nối để chia sẻ |

**Cho người ở xa xem** (cần 4G): `cloudflared tunnel --url http://localhost:8000` tạo địa chỉ tạm `*.trycloudflare.com`, không cần tài khoản (chỉ để thử, tối đa 200 yêu cầu đồng thời). **Chỉ dùng sau khi đặt PIN quản lý.** Đường ổn định (tên miền riêng, `data\mang.txt`, nút QR): mục 9.

💡 Ý tưởng chưa thử: cổng đón (captive portal) bằng dnsmasq để điện thoại vào Wi-Fi là tự mở giao diện.


---

# 8. Chạy tay không dùng launcher, GitHub Codespaces

**Máy chỉ có `Python\`:**
```powershell
cd backend
$env:EXTRUXY_ALLOWED_HOSTS = "localhost,127.0.0.1,192.168.43.10"   # IP thật của laptop (ipconfig); chỉ dùng trên laptop thì bỏ
$env:EXTRUXY_UNLOCK_PIN = "đổi-số-này"
$env:EXTRUXY_ADMIN_PIN = "đổi-số-này"
..\Python\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Cửa sổ phải để mở; lỗi hiện ngay trên đó; tắt bằng Ctrl+C; không tự tắt sau 10 phút. Máy có venv thì thay bằng `.venv\Scripts\python.exe`.

**GitHub Codespaces** 🧪 (thử tab vẽ trên cloud, không dùng được máy thật vì cổng USB ở chỗ bạn):
```bash
cd backend && pip install -r requirements.txt
EXTRUXY_ALLOWED_HOSTS="*" python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Tab Ports → cổng 8000 → để **Private**. ⚠ Cổng chuyển tiếp có thể đổi Host / Origin (báo `bad_origin` thì sửa chỗ kiểm ở `main.py`). Xóa Codespace là mất `data/`.

---

# 9. Tên miền và Cloudflare Tunnel (mở giao diện cho máy khác) ✅

Đường **chạy ngay trên laptop**, đã chạy thật. Dùng Cloudflare Tunnel + mã QR.

## 9.1 Bức tranh một dòng

```
Điện thoại / máy khác ──► https://plotter.tenmien.com ──► Cloudflare ══(đường ống)══► laptop: cloudflared ──► phần mềm (cổng 8000)
```

Laptop **tự gọi ra** Cloudflare và giữ một đường ống. Người ngoài vào địa chỉ trên, Cloudflare chuyển qua đường ống về phần mềm. **Không mở cổng router, không cần IP công cộng, có sẵn HTTPS (khóa).**

## 9.2 Các từ sẽ gặp (lời thường)

| Từ | Nghĩa |
|---|---|
| **Tên miền** (`tenmien.com`) | "Tên nhà" trên Internet, lấy `.tech` miễn phí 1 năm từ Student Pack; hết năm phải trả tiền nếu muốn giữ |
| **Tên con** (subdomain, `plotter.`) | phần đứng **trước** tên miền: `plotter.tenmien.com`, như một "phòng" trong nhà. Tạo bao nhiêu cũng được, miễn **khớp ở mọi chỗ** (mục 9.5). Tên miền gốc để trống cho việc khác |
| **DNS** | "danh bạ" Internet: đổi tên chữ thành địa chỉ máy |
| **Nameserver** | máy giữ danh bạ của tên miền bạn; đổi sang của Cloudflare để Cloudflare tạo được mục `plotter.` và nối vào đường ống |
| **Cloudflare** | công ty cung cấp đường ống miễn phí (gói Free) |
| **`cloudflared`** | chương trình nhỏ trên laptop, tạo và giữ đường ống |
| **Tunnel (đường ống)** | kết nối do laptop mở **ra ngoài** → không cần mở cổng vào |
| **Host** | tên người ta gõ để vào; phần mềm chỉ nhận Host nằm trong danh sách cho phép (chống trang lạ giả mạo), `data\mang.txt` thêm tên của bạn |


## 9.3 Đã làm xong những gì

| Việc | Ở đâu |
|---|---|
| Tên miền đưa vào Cloudflare (gói Free) | trang Cloudflare ✅ |
| Đổi nameserver ở nhà đăng ký `.tech` sang `<tên-1>.ns.cloudflare.com` + `<tên-2>.ns.cloudflare.com` | trang nhà đăng ký ✅ (đã lan ra, tên miền Active) |
| Cài `cloudflared` | laptop ✅ |
| Launcher đọc `data\mang.txt` (thêm tên miền, giữ server không tự tắt, bật đường ống, đặt địa chỉ cho QR); `stop` tắt luôn đường ống | `launcher/start.ps1`, `stop.ps1` ✅ (đã chạy thật 24/11/2026, mở được từ 4G) |
| Máy chủ nhận tên miền con dạng `.trycloudflare.com` (dấu chấm đầu = mọi tên con) | `backend/app/main.py` |
| **Nút QR trên header**: hiện 2 mã, địa chỉ Internet và địa chỉ trong mạng nhà (điện thoại cùng Wi-Fi). **Khách cũng thấy nút**, nhưng chỉ nhận mã địa chỉ Internet (IP mạng nhà chỉ cho quản lý). Hộp thoại vừa màn điện thoại, có hiệu ứng mở (tắt khi máy bật chế độ giảm chuyển động) | `api/share.py`, `services/share.py`, `views/share.js`, `polish.css` |

## 9.4 Các bước đã làm (24/11/2026, tên miền đã **Active**; giữ lại để làm lại ở máy khác)

Tên miền Active khi Cloudflare báo email "is now active" hoặc trang tên miền hiện chữ Active.

**Bước C — tạo đường ống** (PowerShell, mỗi lệnh một lần):
1. `cloudflared tunnel login` → trình duyệt mở ra, chọn tên miền `tenmien.com`, bấm Authorize; ghi `cert.pem` vào `%USERPROFILE%\.cloudflared\`.
2. `cloudflared tunnel create plotter` → in ra **mã dài** (Tunnel ID) + tệp `<mã>.json` (chìa khóa đường ống, **bí mật**: không lên Git, không gửi cho ai).
3. `cloudflared tunnel route dns plotter plotter.tenmien.com` → tạo mục `plotter.` trong danh bạ, trỏ vào đường ống.

**Bước D — tệp cấu hình** `%USERPROFILE%\.cloudflared\config.yml`:
```yaml
tunnel: <mã dài ở bước C2>
credentials-file: <thư mục người dùng>\.cloudflared\<mã dài>.json
ingress:
  - hostname: plotter.tenmien.com
    service: http://localhost:8000
  - service: http_status:404
```
Hai dòng `ingress`: tên `plotter.…` thì chuyển vào phần mềm (cổng 8000), tên khác thì trả 404.

**Tệp `data\mang.txt`** (không lên Git):
```
host=plotter.tenmien.com
url=https://plotter.tenmien.com
giu_bat=1
tunnel=plotter
```
| Dòng | Tác dụng |
|---|---|
| `host=` | thêm tên vào danh sách Host được phép |
| `url=` | địa chỉ hiện ở mã QR Internet |
| `giu_bat=1` | server không tự tắt sau 10 phút đóng trang (có dòng `tunnel=` thì **tự coi như `giu_bat=1`**, nếu không server tắt mà đường ống mồ côi; tắt bằng icon **Tắt**) |
| `tunnel=` | launcher chạy `cloudflared tunnel run plotter` cùng server |

**Bước E — thử:** tắt rồi bật lại bằng icon (launcher chỉ đọc `mang.txt` khi bật server mới) → điện thoại tắt Wi-Fi, dùng 4G, quét mã QR "Từ bất kỳ đâu". Lỗi đường ống: `data\tunnel-loi.txt`; lỗi server: `data\server-loi.txt`.

**Chỉ cần thử nhanh, không tên miền** (địa chỉ đổi mỗi lần): `host=.trycloudflare.com` trong `mang.txt`, rồi chạy tay `cloudflared tunnel --url http://localhost:8000` và mở địa chỉ `https://….trycloudflare.com` mà nó in ra.


## 9.5 Chỗ dễ sai

| Triệu chứng | Nguyên nhân thường gặp |
|---|---|
| "Host không được phép" (403, `bad_host`) | tên trong `host=` không khớp tên đang gõ; chưa tắt / bật lại launcher |
| Vào được nhưng không đăng nhập được | đang vào bằng `http://` chứ không phải `https://`; hoặc PIN chưa đặt (mục 9.6) |
| Không vào được từ 4G, trong nhà vẫn vào | đường ống chưa chạy (`tunnel-loi.txt`), hoặc laptop ngủ |
| Hộp thoại "Đường hầm Cloudflare bị tắt ngay lúc khởi động" | xem mục 16 (25/11/2026) — launcher đã tự chép `cloudflared.exe` sang thư mục tạm và báo hộp thoại; kiểm `Get-FileHash` + `cloudflared.exe --version` |
| Sửa giao diện xong, điện thoại vẫn hiện bản cũ | máy chủ đã gửi `Cache-Control: no-cache` cho tệp giao diện (từ 26/11/2026) nên chỉ cần **khởi động lại phần mềm** rồi tải lại cứng; Cloudflare còn giữ bản cũ thì Caching → Purge Everything (hoặc đợi vài giờ) |
| Chạy được vài phút rồi mất | laptop vào chế độ ngủ: Cài đặt Windows → Nguồn → không ngủ khi cắm sạc |
| QR chỉ hiện "Chưa có địa chỉ" | không bật bằng launcher (icon), hoặc `mang.txt` thiếu dòng `url=` |
| QR mạng nhà không quét được | điện thoại không cùng Wi-Fi; hoặc Windows xếp mạng là Public (đổi sang Private, mục 7) |

## 9.6 An toàn (đọc kỹ)
- Chủ dự án **chọn không bắt buộc PIN** khi mở ra ngoài. Hệ quả: **chưa đặt PIN thì bất kỳ ai có địa chỉ đều là quản lý và mở khóa được máy**, kể cả cho máy chạy G-code. Tên `plotter.…` không bí mật (lộ qua lịch sử trình duyệt, ảnh chụp màn hình, mã QR).
- Máy thật vẫn mặc định **chỉ đọc**; chạy được là sau khi mở khóa chuyển động (tự khóa lại sau 15 phút). Nên **đặt PIN trước khi nhờ người khác thử**: dòng `admin=<số>` trong `data\pin.txt` (`unlock=` không dùng).
- Trước khi cho **người ngoài** vào lâu dài, cân nhắc **Cloudflare Access** (đăng nhập bằng email; có gói miễn phí cho nhóm nhỏ, số người chưa kiểm): lớp khóa thứ hai trước cả PIN. Chưa làm.
- Chìa khóa đường ống (`<mã>.json`, `cert.pem` trong `%USERPROFILE%\.cloudflared\`) nằm **ngoài** thư mục dự án; đừng chép vào repo.

## 9.7 Tắt, giới hạn

**Tắt:** icon **Tắt** dừng server và dừng đường ống (chỉ tiến trình `cloudflared` chạy đúng tên trong dòng `tunnel=`, không đụng đường ống khác). Tắt hẳn việc mở ra ngoài: xóa `data\mang.txt` rồi bật lại. Ngắt hẳn từ phía Cloudflare: xóa mục DNS `plotter` hoặc `cloudflared tunnel delete plotter`.

**Giới hạn đã biết:**
- Máy chủ (laptop) phải bật, có mạng và **không ngủ**. Máy chủ ở nhà hoặc trên cloud kèm ESP32-S3 sẽ bỏ ràng buộc "cạnh máy vẽ" (mục 13).
- Mỗi trang hỏi `/api/status` 10 lần/giây: nhiều người cùng xem thì nên giãn nhịp cho khách. IP nguồn qua đường ống luôn là 127.0.0.1 → phân biệt người bằng cookie phiên, không bằng IP.
- Đã thử (24/11/2026): mở giao diện từ điện thoại qua 4G thành công. Chưa thử: đăng nhập PIN và thao tác ghi qua tên miền (Origin / cookie), nhiều người cùng lúc, laptop ngủ rồi bật lại — xem mục 15.


---

# 10. Máy chạy cố định, máy thứ hai (máy mượn)

**Chủ dự án chốt 26/11/2026:** laptop của bạn cùng dự án là **máy chạy cố định**; máy ở nhà chỉ để code; bỏ cách mang SSD đi (mục 16). Gửi cả `data\` (kể cả `pin.txt`, chìa khóa `cloudflared\`) cho bạn đó (người cùng dự án, chủ dự án chấp nhận). Trên laptop đó: clone repo, chạy `Cai may moi.bat`, tải `cloudflared.exe` từ GitHub (kiểm mã băm), cập nhật mã bằng `git pull`. **`data\` trên laptop đó là bản chính**; `data\` ở nhà chỉ để thử. **Chỉ máy đó bật đường ống**: máy ở nhà bỏ dòng `tunnel=` trong `data\mang.txt` (hai máy cùng bật thì Cloudflare chia người xem sang cả hai). **27/11:** bạn đó tải `data` (zip) cùng `cloudflared.exe` về máy mình và chạy được (chủ dự án báo); chưa nối được mạch vì chưa biết cài Wi-Fi cho mạch (mục 11).

**Chạy trên máy thứ hai — chưa thử** (việc: [P00](../worklogs/P00-viec-can-lam.md) mục 4.2 việc 7):

| Việc | Cách làm | Vì sao |
|---|---|---|
| Python | mang theo thư mục `Python\` (bản không cần cài, 3.12 x64, ~590 MB, đủ thư viện), **không chép `.venv`**; `Cai may moi.bat` chỉ là đường dự phòng. Launcher thử chạy thật `.venv` rồi `Python\`; không cái nào chạy được thì báo chạy `Cai may moi.bat`. `requirements.txt` đổi thì cập nhật một lần vào `Python\` (cần Internet). Muốn chạy test: một lần `Python\python.exe -m pip install -r backend\requirements-dev.txt` | `.venv` ghi cứng đường dẫn Python của máy đã tạo nó (`pyvenv.cfg`), sang máy khác thì hỏng |
| Chạy đường ống | mỗi máy chỉ **chạy** đường ống `plotter` bằng **chìa khóa `.json`** (không cần `cert.pem`, không đăng nhập Cloudflare); `launcher\cloudflared.exe` mang theo, không cài; chìa khóa ở `data\cloudflared\` (Git bỏ qua); **một máy một lúc** | `cert.pem` chỉ cần khi **tạo** đường ống; hai máy cùng chạy thì Cloudflare chia người vào cho cả hai |
| Sửa mã ở máy khác | **fork** kho gốc, clone fork, push lên fork, **Pull Request** về kho gốc; kho gốc duyệt rồi gộp; máy kia `git pull`. Đăng nhập GitHub phải là tài khoản sở hữu fork, **đăng xuất sau khi dùng** | Credential Manager nhớ tài khoản |
| Mang theo (đều bị Git bỏ qua) | `Python\`, `data\` (~5 MB: bản thảo, hồ sơ, `pin.txt`, `mang.txt`, `cloudflared\`), `launcher\cloudflared.exe` | `data\` là bản duy nhất: sao lưu định kỳ, **không đưa lên Git** (có PIN) |
| Không cần mang | `backend\.venv` (~580 MB), `export\` (~570 MB), `.playwright-mcp\`, `__pycache__\`. Ghi nhớ của Claude nằm ngoài kho (`~\.claude\projects\…\memory` của từng máy) | tạo lại / chép riêng thư mục nào cần |
| Máy Linux / Pi | ⏸ tạm bỏ (mục 14); `data\` chép sang, chìa khóa `.json` dùng được trên Linux | mục 14 |

**Còn phải kiểm:** `PYTHONPATH` vào tiến trình con xử lý ảnh; Git "dubious ownership" trên ổ ngoài; máy mượn đủ Python 3.12 x64; Docker đọc ghi `data` trên exFAT; Zero Trust gói Free có đòi thẻ khi đăng ký không (nếu đòi thì **không dùng**, cách USB vẫn đủ).


---

# 11. Wi-Fi (telnet) tới mạch MKS 🧪

Mục đích: thêm **một lựa chọn** nối máy chủ với mạch không cần dây USB, vẫn giữ USB. Mã đã xong và có test với mạch giả; **chưa nối thử mạch thật bằng phần mềm** (bạn cùng dự án thử 27/11 chưa nối được vì chưa biết cài Wi-Fi cho mạch).

## 11.1 Đã chốt (chủ dự án, 26–27/11/2026)
- Firmware **4.1.1** (chủ dự án tự nạp, xác nhận). Mạch đặt chế độ vào Wi-Fi có sẵn trước (`STA>AP`: điểm phát 4G của điện thoại); không vào được thì **tự phát điểm phát dự phòng**. Chủ dự án tự cài và đã vào được cả `fluidnc.local` lẫn địa chỉ điểm phát để điều khiển bằng WebUI (27/11).
- Máy chủ nối thẳng mạch qua telnet, không qua WebUI, không đăng nhập. Mất sóng: 3 giây không có dữ liệu thì coi là đứt.
- Backend gửi G-code **từng dòng, chờ `ok`** (`services/job.py`); mạch không chạy tệp từ bộ nhớ, không cần thẻ SD.
- **Không sửa firmware FluidNC.** Không thay WebUI của FluidNC bằng tab Điều khiển của mình (mục 12).
- Giao diện ↔ máy chủ giữ HTTP + SSE ([08](08_QUYET_DINH_THIET_KE.md) A6), không đổi WebSocket.

## 11.2 Đọc mã FluidNC (chỉ đọc, `D:\FluidNC-4.1.1`; thư mục không có Git nên chưa chắc giống hệt bản trên mạch)
| Điều | Mã nói | Tệp (thư mục `FluidNC/src/`) |
|---|---|---|
| Telnet | Mặc định bật, cổng 23 (`$Telnet/Enable`, `$Telnet/Port`); số máy nối cùng lúc = trần mặc định của thư viện ESP32 (chưa kiểm) | `WebUI/TelnetServer.cpp` |
| Nhận gì, mất kết nối | Chỉ bỏ chuỗi điều khiển telnet bắt đầu bằng byte 0xFF; rơi kết nối thì **không tạm dừng, không nâng bút**, mạch chạy hết ~15 lệnh đã nhận rồi đứng | `TelnetClient.cpp`, `TelnetClient::closeOnDisconnectLocked` |
| Mạng dự phòng | `FluidNC`, IP `192.168.0.1`; mật khẩu mặc định (công khai trong mã nguồn, **phải đổi**: `$AP/Password`) | `WifiConfig.cpp` 681–683; chế độ `STA>AP` dòng 35–42 |
| Tiết kiệm điện Wi-Fi | `$WiFi/PsMode` mặc định `None` (phản hồi nhanh nhất) | `esp32/WifiImpl.cpp` |
| Tên, IP, lệnh cài Wi-Fi | `$Hostname` = `fluidnc` (mDNS `fluidnc.local`); IP xem bằng `$System/IP`; cài bằng `$WiFi/Mode`, `$Sta/SSID`, `$Sta/Password`, `$AP/SSID`, `$AP/Password` | `NetSettings.cpp`, `WifiConfig.cpp` 678–698 |
| Bộ nhớ tệp, nạp WebUI, trang cứu | flash **192 KB** (`min_littlefs.csv`, `FileCommands.cpp` 26, 699–703) chứa `config.yaml` + `index.html.gz` (~110 KB); nạp đè **tại chỗ** (đủ khi chỗ trống + cỡ tệp cũ ≥ cỡ mới; đứt giữa chừng thì xóa phần dở — `WebUIServer.cpp` 1407–1423); thiếu `index.html.gz` thì mạch tự hiện **trang quản lý tệp dựng sẵn**, `http://<IP>/?forcefallback=yes` mở trang đó bất cứ lúc nào (`WebUIServer.cpp` 665–675). Xem, nạp, cứu: [P02](../worklogs/P02-do-mach-tai-nha-28-11.md) chặng D–E |
| Bộ nhớ tệp trong phần mềm của mình (28/11) | Cài đặt → **Bộ nhớ mạch (flash)**: Total / Used + thanh %, danh sách tệp, Tải về / Nạp / Chạy / Xóa (gọi máy chủ web của mạch nên **mạch phải có Wi-Fi**). Chi tiết + test: [P00](../worklogs/P00-viec-can-lam.md) mục 4.3 | `services/board_files.py` |

## 11.3 Đã làm trong phần mềm (26/11/2026, commit `3962d63`; rà lại 27/11)
- `links/telnet_link.py` (mới): `TelnetLink(BaseLink)`, `kind="wifi"`; mở kết nối chờ 5 s, mất sóng 3 s, luồng đọc thức dậy mỗi 0,5 s, ghi có thời hạn riêng.
- `services/machine.py`: `connect(..., host, tcp_port)`, `mode="wifi"`; **`REAL_MODES = ("serial", "wifi", "esp")`** nên khóa chuyển động áp cho cả Wi-Fi và ESP (sửa an toàn; `esp` thêm 29/11/2026, `machine.py:75`).
- `api/machine.py`: `ConnectRequest` thêm `mode="wifi"`, `host` (chỉ chữ, số, `.`, `-`), `tcp_port` 1–65535. Cài đặt → Kết nối có "Máy thật (Wi-Fi, telnet)", ô địa chỉ (mặc định `fluidnc.local`), cảnh báo không mật khẩu.
- `tests/test_telnet_link.py`: mạch giả qua TCP — nối; Wi-Fi vẫn khóa chuyển động; chạy trọn tác vụ; mất sóng giữa chừng thì dừng và chạy tiếp được; im lặng thì báo mất; cổng đóng thì báo lỗi gọn; thiếu host thì từ chối.

## 11.4 Rà lại 27/11/2026
- **Đã sửa** (bạn cùng dự án rà mã, Claude đối chiếu): `TelnetFilter` lọc đủ chuỗi điều khiển telnet và giữ trạng thái qua các lần đọc; ghi lỗi / quá hạn thì báo mất kết nối **ngay** (một lần); ô baud chỉ kiểm khi dùng USB; test lên **23 bài** (đã kiểm đột biến). Số test cả bộ: [P00](../worklogs/P00-viec-can-lam.md) mục 1.
- **Chưa kiểm chứng:** nối mạch thật; đo tốc độ; đối chiếu lại mã FluidNC trên máy bạn (máy đó không có `D:\FluidNC-4.1.1`). Các bước kiểm: chặng B của [phiếu P02](../worklogs/P02-do-mach-tai-nha-28-11.md).


## 11.5 Rủi ro đã biết
| Rủi ro | Cách giảm |
|---|---|
| Telnet không mật khẩu: ai cùng mạng gửi lệnh thẳng vào mạch, **vượt PIN và khóa** | Chỉ dùng điểm phát điện thoại có mật khẩu mạnh; không dùng Wi-Fi trường, quán |
| Mạng dự phòng còn mật khẩu mặc định | Đổi `$AP/Password` (11.6 chặng A) |
| Mất sóng giữa bản vẽ: bút có thể đang hạ → loang mực | Chạy tiếp bằng "Tiếp tục từ điểm dừng"; đo số giây báo mất ở 11.6 chặng B |
| Điện thoại gọi điện, tắt màn, hết pin → tắt điểm phát | Cắm sạc; đo ở 11.6 chặng B |
| Mạch rơi về mạng dự phòng → máy chủ vào mạng `FluidNC` → mất Internet → mất đường ống Cloudflare | Chỉ điều khiển tại chỗ lúc đó |
| Dừng khẩn không qua Wi-Fi được | Nút cứng (mục 13) |
| **Mạch nhận lệnh từ mọi cổng cùng lúc** (telnet, WebUI, USB) | Đang vẽ thì không bấm gì trên WebUI; mật khẩu Wi-Fi là khóa chung |
| Telnet khóa bằng sửa firmware (`ENABLE_AUTHENTICATION`) | **Không làm:** chỉ khóa việc đọc / ghi cài đặt `$`, không khóa G-code; lại phải biên dịch và nạp lại firmware. Khóa thật là mật khẩu điểm phát |

## 11.6 Việc còn phải làm (cùng tên chặng với [phiếu P02](../worklogs/P02-do-mach-tai-nha-28-11.md))
| Chặng · bước | Việc | Ai |
|---|---|---|
| **A · USB** (bước 1) | đọc `$I`, `$WiFi/Mode`, `$Telnet/Enable`, `$Telnet/Port`, `$WiFi/PsMode`, `$System/IP`, `$LocalFS/Size` — không gửi mật khẩu cho ai. Đổi `$AP/Password` hoặc đặt `$WiFi/Mode=STA` | chủ dự án (ghi xuống mạch = người bấm) |
| **B · telnet** (bước 3) | nối bằng phần mềm **chỉ xem trạng thái**, không chạy (khởi động lại phần mềm trước); đo `$G` và `?` bằng `tools/do_duong_truyen.py --host`; tắt điểm phát giữa chừng: ghi số giây báo mất, mạch chạy thêm bao lâu, bút ở đâu | chủ dự án |
| **C · Cloudflare** (bước 4) | `--url <tên miền>` qua 4G | chủ dự án |
| Quyết theo số đo | gần bằng USB thì dùng; chậm thì gửi dồn; hay rớt thì giữ USB làm chính | cùng quyết |

Công cụ đo (✅ 28/11): `tools/do_duong_truyen.py` — 500 lần `$G` và `?` (chỉ đọc), in giữa / 95 % / lâu nhất, lần/giây, số lần hỏng; `--port COMx` / `--host <IP>` / `--sim` / `--url <tên miền>` ([P00-thu-nghiem](../worklogs/P00-thu-nghiem.md) bài C7–C8).


# 12. WebUI của FluidNC và việc đổi giao diện

## 12.1 Ba thứ riêng biệt (hay nhầm)
| Thứ | Nằm ở đâu | Việc của nó |
|---|---|---|
| Firmware FluidNC (C++) | Bộ nhớ chương trình của ESP32, đã nạp sẵn | Nhận từng dòng G-code, điều khiển động cơ, trả `ok` và trạng thái. Đây là "lõi" |
| `config.yaml` + `index.html.gz` | Bộ nhớ tệp (flash) **192 KB** — số, nguồn, cách xem: mục 11.2 | `config.yaml` khai máy; `index.html.gz` (~110 KB) là trang WebUI |
| Trang WebUI đang chạy | **Trình duyệt** của điện thoại / laptop | JS của WebUI gửi lệnh về firmware qua HTTP `/command?plain=` hoặc WebSocket |

Ví dụ đời thường: firmware là người thợ trong xưởng; WebUI là cái bảng nút bấm gắn trên tường; bấm nút chỉ là đưa cho thợ tờ giấy "làm việc này".

Nguồn gốc (suy luận, chưa có nguồn nói thẳng ở phần lịch sử): Grbl gốc chỉ có cổng serial; Grbl_ESP32 (2018) lấy phần mạng (máy chủ web, telnet) từ ESP3D của Luc Lebosse (đầu tệp `WebUIServer.cpp`, `TelnetServer.cpp` ghi "Copyright (c) 2014 Luc Lebosse"). WebSocket có để **đẩy chữ trả lời của máy lên trình duyệt ngay**. Không có WebUI vẫn bấm qua cổng 80 được: mạch có sẵn trang nhỏ ~6,8 KB nhúng trong firmware (`NoFile.h`) và đường `http://fluidnc.local/command?plain=<lệnh>`.

## 12.2 Tệp WebUI của chủ dự án
`D:\index.html.gz` (**111 625 byte**, bản trên mạch — giữ lại để trả về) là ESP3D-WEBUI `@a690c889`. Mã nguồn đã chép vào **`firmware/mks-webui/`**; cỡ tệp, cách đóng gói, luật sửa (`giữ mọi id`), danh sách đã sửa: **[firmware/mks-webui/README.md](../firmware/mks-webui/README.md)**.
Mạch **chỉ phát tệp tên đúng `index.html.gz`** (`WebUIServer.cpp` dòng 667); tệp tên khác bị **tải về** thay vì hiện (dòng 708–709). Nạp: [P02](../worklogs/P02-do-mach-tai-nha-28-11.md) chặng E.

## 12.3 Vì sao không đưa tab Điều khiển của mình vào mạch
Tab Điều khiển chỉ là vỏ; **khóa chuyển động, PIN, gửi từng dòng, dừng an toàn, chạy tiếp, nhật ký đều nằm ở backend Python**, mạch không có Python. Trang trên điện thoại mà tự gửi từng dòng thì điện thoại tắt màn là bản vẽ dừng. Thêm một cửa điều khiển nữa không qua PIN cũng là giảm an toàn. Kết luận: giữ WebUI gốc làm đường cứu hộ; mọi điều khiển bản vẽ đi qua phần mềm.

## 12.4 Đổi giao diện WebUI, giữ nguyên chức năng (chốt 27/11: **cách B**; bản đầu đã làm 28/11, chưa nạp)
**Đã làm 28/11:** giao diện sáng theo `tokens.css`, Dashboard hai cột như tab Điều khiển, ẩn Override / spindle / flood / mist / trục A, đảo vị trí nút Y (↑ = Y−), thêm 3 nút Bút Z5 / Z3 / Z0. Danh sách tệp đã sửa: [firmware/mks-webui/README.md](../firmware/mks-webui/README.md). Tệp nạp: `firmware\mks-webui\index.html.gz` (không lên Git). Nạp và kiểm theo [P02](../worklogs/P02-do-mach-tai-nha-28-11.md) **chặng D–E, bước 5–7**.

| | Cách A: chèn CSS của mình vào tệp có sẵn | Cách B: build lại từ mã nguồn GitHub (**đã chọn**) |
|---|---|---|
| Làm gì | Giải nén, thêm một khối `<style>` đè lên Bootstrap, nén lại thành `index.html.gz` | Tải mã nguồn về thư mục riêng, sửa HTML/CSS, build bằng Node |
| Chức năng | Không đổi (không đụng JS) | Dễ lỡ tay đổi; phải thử kỹ |
| Làm được | Màu, chữ, nút to cho ngón tay, khoảng cách; **sắp lại khối thì hạn chế** | Sắp lại thành khối như tab Điều khiển của mình |
| Dung lượng | Tăng vài KB (CSS của mình nén khoảng 9 KB) | Bản thảo 28/11: 122 999 byte; ước tính vẫn nằm trong 192 KB nhưng **chưa xác nhận trên mạch** |

**Chủ dự án chốt 27/11:** khung phải **dễ nhìn như web của mình**; máy chỉ dùng bút nên **ẩn spindle / laser**; macro hiện không có nút để bấm; **giữ nguyên mọi chức năng JS**, chỉ đổi giao diện. Tệp thành phẩm để **ở gốc repo, cùng cấp README** (tên tệp: chưa chốt), ghi chú ở `firmware/mks-webui/README.md`. Chủ dự án tự tải tệp mới lên bộ nhớ tệp của mạch; **Claude không ghi xuống mạch**. **Chưa kiểm chứng:** chức năng thật chỉ thử được sau khi nạp; dung lượng còn trống trên mạch.

Phương án khác (ý 26/11, ~~chưa quyết~~ → **không làm trang riêng**: chủ dự án xác nhận 29/11 "trang cứu hộ" chính là WebUI mới ở trên (cách B, chỉ sửa giao diện WebUI gốc), **đã nạp xuống mạch**; mã ở `firmware/mks-webui/`, commit `d5be5b8`, `fe6719b`, `fbfdd81`): một **trang cứu hộ riêng** ≤ 30 KB nén chỉ có trạng thái và tọa độ, Mở khóa, Home, jog, bút lên xuống, Tạm dừng / Chạy tiếp / Dừng; không xử lý ảnh, không gửi từng dòng. Chi tiết quyết định: [phiếu P06](../worklogs/P06-wifi-telnet-26-11.md) mục 0 và 5d.

# 13. ESP32-S3 làm cầu nối và nút dừng cứng 🟡 (chạy thật 29/11; còn nút cứng, trang cài Wi-Fi)

Ý của chủ dự án (27/11): máy chủ (PC ở nhà hoặc server cloud) chạy phần mềm; quanh máy vẽ chỉ cần **một ESP32-S3** nối vào Internet và nối dây tín hiệu vào mạch MKS (sơ đồ 4 đường ở mục 1, đường số 3). Không cần cấu hình chung Wi-Fi nội bộ giữa máy chủ và mạch; vẫn giữ điểm phát dự phòng. **Đây là thêm một phương pháp**, USB và telnet giữ nguyên.

## 13.1 Vì sao ESP32 phải "tự gọi ra" và có kho lệnh
| Điều | Vì sao |
|---|---|
| ESP32 phải gọi **ra** tên miền | `cloudflared` chạy trên Windows / Linux / Mac, **không chạy trên ESP32** → đảo chiều: ESP gọi tới tên miền, Cloudflare chuyển về máy chủ; backend thêm một kiểu kết nối mới nhận thiết bị này |
| ESP vẫn cần mạng có Internet | cài Wi-Fi cho ESP **một lần** (trang cài riêng trên ESP). Wi-Fi công cộng / bắt đăng nhập qua trang web thì ESP không qua được: mang điện thoại phát 4G, để sẵn hai mạng |
| Chia việc | **máy chủ quyết định** (chạy, dừng, chạy tiếp, biết dòng nào), **ESP thực hiện** (giữ sẵn nhiều dòng, tự gửi từng dòng xuống mạch tại chỗ, chờ `ok` tại chỗ). Số đo mục 4 cho thấy **không thể gửi một dòng rồi chờ `ok` qua Internet**. 10 000 dòng ≈ 200 KB; ESP32-S3 N16R8 có 512 KB RAM + 8 MB PSRAM (thông số hãng), dư sức; lưu lượng thật ~2,5 KB/giây |
| Dừng an toàn, chạy tiếp | chia việc giữa máy chủ và ESP là phần việc lớn nhất ([08](08_QUYET_DINH_THIET_KE.md), `services/machine.py`); sửa `JobRunner` phải hỏi chủ dự án trước |
| **Chốt hướng (27/11)** | kho ≥ 5000 dòng trong PSRAM, gói ~~~1000 dòng~~ → **đề xuất ~1000 dòng, thực tế 200 dòng** (`CHUNK_LINES`, `backend/app/links/esp_link.py:37`; 29/11), nạp trước ~2000 dòng (hoặc cả bài nếu ngắn hơn) rồi mới chạy; ESP gửi xuống MKS bằng đếm ký tự tại chỗ; ký tự tức thời chuyển ngay, Ctrl-X xóa kho. Chi tiết, giao thức nháp, gói việc: [phiếu P01](../worklogs/P01-esp32-s3-cau-noi-27-11.md) |

**Mô hình trễ** (`tools/mo_phong_gui_lenh.py`, 27/11; **mô hình, chưa đo**): 3000 dòng nét 0,5 mm (lý tưởng 11,2 s) — gửi từng dòng chờ `ok` qua mạng 570 s; đếm ký tự qua mạng 48 s (khựng ~2 300 lần); **kho ESP 5000 dòng / gói 1000 / nạp trước 2000: ~11,9 s, 0 khựng** kể cả 4G giật (0,3 s, vọt 3 s, 8 %). Gói nhỏ 200 dòng vẫn khựng khi mạng giật.

**Mã (28/11, đã chạy thật 29/11):** máy chủ `backend/app/links/esp_link.py` + `api/device.py` (ESP gọi `wss://plotter.tenmien.com/api/device/ws`, xác thực bằng chìa khóa `data/esp_key.txt`; WebSocket không qua middleware Host / phiên quản lý nên route tự kiểm chìa khóa). **Cơ chế chìa khóa (`device.py:28-67`, `esp.ino:304`):** ESP chủ động gửi tin `hello` đầu tiên chứa `key`; máy chủ so bằng `secrets.compare_digest` với dòng đầu của `data/esp_key.txt` (≥ 16 ký tự). Nếu thiếu tệp chìa khóa thì từ chối mọi ESP; nếu sai, thiếu `hello` hoặc quá `HELLO_TIMEOUT_S = 5 s` thì đóng WebSocket mã `4401`; phiên kết nối chỉ giữ trường công khai (`id`, `ver`, `store`), không lưu chìa khóa. **Máy chủ không gửi chìa khóa xuống ESP** — hai bên phải nạp trùng nhau trước; còn việc ESP tin máy chủ là qua chứng chỉ TLS (`chung_chi.h`), là lớp riêng. ESP `firmware/esp/esp.ino`, cách biên dịch / nạp / thử: `firmware/esp/README.md`. Giải thích bằng lời thường: [worklogs/P03](../worklogs/P03-hieu-duong-truyen-28-11.md).

## 13.2 Phía mạch MKS (không sửa firmware)
FluidNC 4.1.1 nhận thêm một cổng UART qua `config.yaml` (`uart:` và `uart_channel:`, `MachineConfig.cpp` dòng 60–61); cổng phụ vào cùng danh sách kênh với USB (`UartChannel.cpp` dòng 36) nên nhận G-code và trả trạng thái giống USB. Mới đọc mã, **chưa thử trên mạch**. Không dùng chung cổng UART của USB (CH340). Baud mặc định 115200, 8N1 (`Uart.cpp`); bộ đệm nhận của cổng phụ **chưa kiểm** (kênh mặc định 256 byte).

**Chân (đọc sơ đồ 27/11; đo bằng đồng hồ 28/11: IO23 không trở kéo, RESET 5,5 kΩ, GND thông, 3V3 = 3,3 V — chưa xác nhận TX của mạch; bảng đầy đủ + cách đấu dây + nguồn: [phiếu P01](../worklogs/P01-esp32-s3-cau-noi-27-11.md) mục 2):**
| Việc | Kết quả |
|---|---|
| UART phụ | **EXP2 chân 6 = IO23 (TX của MKS), chân 1 = IO19 (RX của MKS), chân 9 = GND**, nối thẳng ESP32, không qua IC đệm. EXP2 chân 8 là RESET: không đụng. EXP1 chân 3–7 đi qua IC đệm một chiều nên không dùng làm RX |
| Nút Tạm dừng cứng | **J11 (cổng Z-endstop) = IO34**, chỉ vào, đã có kéo lên + lọc RC: `feed_hold_pin: gpio.34:low` |
| Đã dùng, không đụng | 2 driver X, Y (I2S `gpio.16, 17, 21`); chân S của cổng TTL = `gpio.32` (servo bút); endstop X, Y = `gpio.36`, `gpio.35` |
| Để dành | Probe J12 (IO22) cho cảm biến bút ([09](09_HUONG_PHAT_TRIEN.md) mục 3.1) hoặc nút Chạy tiếp |

## 13.3 Nút dừng cứng (nối thẳng vào chân của MKS, không qua mạng)
Khai trong `config.yaml` mục `control:` (`Control.cpp`):
| Chân | Việc FluidNC làm |
|---|---|
| `feed_hold_pin` | Tạm dừng, như gửi `!`. **Dùng làm nút chính** (êm, giữ vị trí, chạy tiếp được) |
| `cycle_start_pin` | Chạy tiếp, như gửi `~` (cặp với nút tạm dừng) |
| `reset_pin` | Reset mềm, như Ctrl-X |
| `estop_pin` (và `fault_pin`, cùng việc) | Dừng gấp, **không giảm tốc (có thể mất vị trí)**, báo động nghiêm trọng chỉ reset mềm mới gỡ. Chú thích trong mã: nút này chỉ dừng ở mức tín hiệu điều khiển, dừng khẩn thật còn phải cắt nguồn. Có thêm hay không: chủ dự án quyết |

Lớp an toàn: (1) nút cứng thẳng MKS, mất Internet hay ESP treo vẫn chạy; (2) ESP **tự gửi `!`** khi mất kết nối với máy chủ quá **6 s** lúc đang vẽ (`SERVER_LOST_MS`, `esp.ino:44`; chốt 29/11); (3) điểm phát dự phòng của mạch.

## 13.4 An toàn và các việc còn mở
- Lệnh chuyển động từ Internet vào máy thật: ESP32 và máy chủ có **chìa khóa bí mật riêng** (trong `data\`, không lên Git); PIN và khóa chuyển động vẫn ở backend; Cloudflare Access cân nhắc.
- Máy chủ chuyển lên cloud: đo RAM đỉnh bằng `tools/do_thoi_gian.py` trước khi chọn gói; backend **chưa từng chạy trên Linux**. Camera khi máy chủ ở xa: **chưa chốt** (ESP32-CAM chỉ để xem, hoặc webcam + máy nhỏ cạnh máy vẽ).
- Thứ tự: (1) tài liệu ✅; (2) đọc sơ đồ MKS ✅, đo chân 28/11 ✅; (3) mô hình trễ ✅; (4) mua ESP32-S3 N16R8 ✅ 29/11; (5) mạch giả ESP + kiểu kết nối `esp` ở backend ✅; (6) mã ESP ✅ 29/11 chạy trên chip thật (fw 0.2), nay đã biên dịch `fw 0.4-2026-12-05` (05/12: RAM 15,2 %, flash 14,2 %; chưa nạp). Gói việc: [phiếu P01](../worklogs/P01-esp32-s3-cau-noi-27-11.md) mục 4, [P10](../worklogs/P10-on-dinh-esp-va-tiep-tuc-tu-hold-04-12.md).


## 13.5 Tham số thời gian và ba lớp "còn sống không?"

Bảng dưới chép nguyên từ `firmware/esp/README.md` mục "Các tham số thời gian" (cập nhật 04/12; nguồn là mã, đổi ở đó rồi sửa cả hai chỗ):

| Tham số | Giá trị | Ở đâu | Là gì / hết thì sao |
|---|---|---|---|
| `POLL_MS` | 100 ms | `esp.ino:41` | ESP hỏi MKS `?` (chỉ khi được dùng) |
| `POLL_ACTIVE_MS` | 3 s | `esp.ino:42` | ESP coi là "đang được dùng" nếu máy chủ gửi tin trong chừng này giây |
| `ACK_MS` | 50 ms | `esp.ino:43` | ESP báo số dòng đã chạy lên máy chủ tối đa 20 lần/s |
| `PREFILL_WAIT_MS` | 300 ms | `esp.ino:40` | chờ gói mới không tới thì coi đã nhận hết bài và bắt đầu vẽ (cùng nạp trước 2000 dòng) |
| `SERVER_LOST_MS` | 6 s | `esp.ino:44` | đang vẽ mà không nghe máy chủ: ESP gửi `!` tạm dừng, đèn tím |
| `HB_PING_MS` / `HB_PONG_MS` | 10 s / 8 s | `esp.ino:45-46` | heartbeat WebSocket; 2 lần trượt thì ESP đóng WebSocket (tối đa ~16 s) |
| `setReconnectInterval` | 2 s | `esp.ino:458` | WebSocket đứt thì thử nối lại mỗi 2 s |
| Quét Wi-Fi | 3 s / lần, chặn tới 8 s | `esp.ino:491` (`wifiMulti.run(8000)`) | mất Wi-Fi thì quét lại, chọn mạng mạnh nhất (chỉ lõi mạng chờ) |
| `PING_S` | 0,5 s | `esp_link.py:42` | máy chủ gửi `ping` JSON cho ESP (chỉ sau khi bấm Kết nối) |
| `LINK_SILENT_S` | 8 s | `esp_link.py:45` | máy chủ không nhận tin nào từ ESP: báo mất kết nối |
| `RECONNECT_GRACE_S` | 25 s | `esp_link.py:43` | máy rảnh mà ESP rớt: chờ nối lại chừng này rồi mới báo mất (đang vẽ: báo ngay) |
| `FLUSH_S` | 20 ms | `esp_link.py:41` | máy chủ gom dòng tối đa chừng này rồi gửi một gói (tối đa `CHUNK_LINES` = 200 dòng) |
| `HELLO_TIMEOUT_S` | 5 s | `device.py:30` | ESP mới mở WebSocket phải gửi chìa khóa trong 5 s, quá thì bị cắt |
| `POLL.statusMs` | 100 ms | `frontend/js/core/config.js:35` | trình duyệt hỏi trạng thái |
| `POLL.staleMs` | 2 s | `frontend/js/core/config.js:37` | trạng thái cũ hơn 2 s: web khóa điều khiển (chốt an toàn, không nới) |

**Thứ tự khi mạng chết hẳn lúc đang vẽ** (từ lần tin cuối): 2 s web khóa → 6 s ESP tự `!` → 8 s máy chủ báo mất và hủy tác vụ (nếu chưa thấy WebSocket đóng) → ~8–16 s ESP đóng WebSocket và thử nối lại mỗi 2 s. Máy rảnh thì máy chủ chờ thêm tới 25 s. Thứ tự cố ý: báo người dùng trước, dừng máy, rồi mới bỏ cuộc. Số 6 s và 8 s chọn theo log 4G 29/11 (khoảng lặng thường 0,5–2,7 s, có lúc 4–10 s); chưa có số đo dài ngày.

**Ba lớp "còn sống không?"** (ai hỏi ai, nhịp, hết thì sao):
1. **Heartbeat WebSocket** — ESP gửi ping mỗi 10 s, chờ pong 8 s; trượt 2 lần thì ESP đóng WebSocket và thử nối lại mỗi 2 s (`esp.ino:45-46`, `:458`). Lớp này bắt "đường ống đứt" (Cloudflare, Wi-Fi) mà không cần máy chủ trả lời.
2. **`ping` JSON của máy chủ** — máy chủ gửi `ping` mỗi 0,5 s (`esp_link.py:41`); ESP trả `pong`. ESP đếm: quá 6 s không nghe máy chủ **khi đang vẽ** thì tự `!` (`SERVER_LOST_MS`).
3. **Dòng `rx`** — ESP đọc dòng trả lời của MKS rồi gửi lên máy chủ; máy chủ quá 8 s không nhận dòng nào thì báo mất kết nối (`LINK_SILENT_S`). Lớp này bắt "MKS im" (dây UART đứt, MKS treo).

**Phía ESP** (29/11, fw 0.2): hai lõi — lõi 0 lo mạng (Wi-Fi + WebSocket + TLS), lõi 1 lo MKS (UART + kho lệnh); khóa `lk` bảo vệ kho (`esp.ino:72`); hàng `upq` 64 tin (`UPQ_LEN`, `esp.ino:47`); kho 5000 dòng trong PSRAM (`STORE_LINES`, `esp.ino:37`). Wi-Fi: `WiFiMulti`: tối đa **3 mạng khai trong `bi_mat.h`** (`esp.ino:434-440`) **+ 3 ô lưu qua trang cài Wi-Fi** (`esp.ino:443`, `loadSavedNetworks`) = 6, chọn mạng mạnh nhất, đang nối thì không nhảy. TLS: xác minh chứng chỉ máy chủ bằng CA gốc (`chung_chi.h`, sinh từ kho Windows), nối lại TLS có thể mất tới ~25 s (`RECONNECT_GRACE_S`). Chân cấm của ESP32-S3: 0, 3, 45, 46 (khởi động), 19, 20 (USB), 26–37 (flash và PSRAM), 43, 44 (cổng log), 48 (đèn RGB) — **chưa kiểm chứng trên bo**.

**Nhật ký sự kiện và cổng cài Wi-Fi** (fw 0.3, 29/11; cổng cài Wi-Fi đã thử trên chip, tự khởi động lại và nối lại): ESP nhớ 20 sự kiện cuối trong RAM và gửi lên máy chủ tin `log`; máy chủ ghi mỗi sự kiện vào `data\server-loi.txt` dạng `HH:MM:SS ESP event: ...` với giờ máy chủ. Xem sau khi chạy ở nơi khác: mở `server-loi.txt` (bản các lần chạy trước: `data\nhat_ky\server-loi-<ngày giờ>.txt`, giữ 30 bản, từ 05/12), tìm `ESP event`. Gồm `boot ... reset=` (`brownout` = nguồn yếu), `wifi up/down`, `ws connected/disconnected reason= silent= rssi=`, `server lost -> feed hold`, `portal on/off`. Cổng cài Wi-Fi: khai `PORTAL_PASS` (>= 8 ký tự) trong `bi_mat.h`; mất mọi Wi-Fi 60 s thì ESP phát Wi-Fi tên `DEVICE_ID`, đèn xanh dương; điện thoại vào, mở `http://192.168.4.1`, nhập tên + mật khẩu (2,4 GHz); ESP lưu và khởi động lại. Tối đa 3 mạng lưu trong NVS cộng các mạng khai sẵn trong `bi_mat.h`. **Bản sửa mã 04–05/12 (`fw 0.4-2026-12-05`, chưa nạp lên chip):** dòng dài hơn `MKS_RX_BYTES` vẫn gửi khi không còn dòng chờ `ok` (05/12); hạ `MKS_RX_BYTES` từ `128` → `80` (chừa biên cho bộ đệm UART), `clearAll()` đặt lại `jobDone = 0` khi nhận `Ctrl-X`, và lọc byte ≥ 0x80 / ký tự điều khiển từ MKS.

**Đèn RGB trên bo ESP (`esp.ino:524-533`):** **đỏ** = vừa bật; **cam** = rảnh, chưa / mất máy chủ (vẫn thử nối WebSocket lại mỗi `2 s`, `esp.ino:459`; mất Wi-Fi thì quét `3 s/lần`, quá `60 s` sang cổng cài đặt, `esp.ino:49, 487`); **xanh lá** = đã nối WebSocket tới máy chủ; **tím** = `heldForLoss`, chỉ bật khi đang `busy` mà quá `6 s` không nhận khung từ máy chủ (`esp.ino:607`); **xanh dương** = đang phát Wi-Fi cài đặt (`http://192.168.4.1`). ESP không tự ngắt vì bắt tay chậm. Ý tưởng "ngủ sâu khi mất máy chủ > 30 s" đã bàn nhưng **chưa làm** (ngủ sâu = khởi động lại, mất nhật ký RAM và kho lệnh).

**Đọc log** (`pio device monitor -d firmware/esp -p COM6`): dòng `alive ... ws=... rssi=... drop=... gap=...`; `[ws] connected` / `[ws] disconnected`; `[esp] server lost -> ...`. Chi tiết từng trường: `firmware/esp/README.md` mục "Đọc log".

## 13.6 Số đo 29/11 (chạy thật, fw 0.2) và cách xử lý sự cố

| Việc | Số đo / kết quả | Ghi chú |
|---|---|---|
| Vẽ hết một tệp qua ESP | 1348 dòng, 100 %, ~1 ph 50 s; hàng đợi máy đầy 15 khối suốt bài | Wi-Fi nhà; ESP là đường lệnh, mạch vẫn chạy bình thường |
| 4G điện thoại | rớt ~1 lần/phút (TCP `Connection lost`), khoảng lặng `gap` 4–10 s | lý do nới `SERVER_LOST_MS` 2 → 6 s |
| Wi-Fi nhà | rssi −25; `gap` thường ~0,5 s, thỉnh thoảng 1,5–4 s; có lần rớt tự nhiên (log máy chủ 16:06:30, nối lại sau 9 s) | nguyên nhân rớt chưa rõ, đang ghi log hai đầu |
| Trạng thái web khi ESP nối | trễ ~0,5–1 s (ước, **chưa đo từng đoạn**) | do `ping` 0,5 s + `POLL_ACTIVE_MS` 3 s |
| Tắt backend giữa bài | ESP tự `!` (tạm dừng), đèn tím ✅ | bài thử C10 ở `docs/11` |
| Ngắt Wi-Fi giữa bài | `HTTP 502` khi vào lại (tới Cloudflare, không tới PC) | bài thử C11; **chưa thử** rút Wi-Fi của ESP |
| Tiếp tục sau khi tự dừng | đã mở phép bấm **▶ Tiếp tục** thẳng từ `Hold` (`machine.py` tự `Reset` về `Idle`, sửa `resume_job()` gọi `begin_job()`, bảo toàn `acked`, **04/12**, [P10](../worklogs/P10-on-dinh-esp-va-tiep-tuc-tu-hold-04-12.md)); **chưa thử lại trên máy vẽ** | nghi vấn ESP chạy nốt kho cũ khi web đã hủy → đã thêm `abort` khi nối lại lúc rảnh; `test_esp_link.py` **19 bài**; bài C12 |

**Số đo 30/11 (chạy thật ở trường, fw 0.3, Wi-Fi Tenda rssi −59…−67):** 2 bài, ~1 giờ vẽ (tệp 119 831 dòng, tiếp từ dòng 49 569). Máy không đói lệnh (`starved_pct` 0 %, 15 khối trong hàng đợi máy). Kho PSRAM đủ chứa 4001 dòng chưa ack suốt bài.

| Hiện tượng | Số liệu (log máy chủ + CSV tác vụ) | Đọc ra |
|---|---|---|
| `server lost -> feed hold` (đèn tím) | 5 lần trong 2 bài (09:18:36, 09:21:47, 09:22:17, 09:58:04, 09:58:25), mỗi lần `age=6001ms` | luật 6 s của **ESP** ([esp.ino:607](../firmware/esp/esp.ino)), không phải heartbeat WebSocket: ESP không nhận **khung nào** từ máy chủ 6 s, trong khi máy chủ gửi `ping` 0,5 s/lần |
| Ngắt hẳn sau hold | 09:21:58 (`silent=17327ms`), 09:22:22 (`silent=10550ms`) | heartbeat WebSocket (ping 10 s, chờ pong 8 s) cắt thêm ~10 s sau hold; hold luôn đến **trước** |
| CSV tác vụ lúc rớt | `sent`/`acked` đứng yên 3–18 s, rồi hàng chục mẫu cùng mốc thời gian (vd t = 2119,9 s) | khung bị giữ giữa đường rồi xả một lượt: nghẽn **mạng** hai chiều, không phải PC chậm |
| Đường hầm | `tunnel-loi.txt` chỉ có `stream … canceled by remote` ở `/api/events` (trình duyệt đóng luồng); không dòng mất kết nối cloudflared nào quanh các giờ rớt | cloudflared **không** rớt; nghẽn nằm ở chặng ESP ↔ Cloudflare (Wi-Fi trường, 4 lần trong ~50 phút) hoặc Cloudflare ↔ PC (chưa tách được) |
| `Invalid UTF-8 sequence` (08:19:20, :28, :35; code 1007) | byte 0x80/0xb4/0xf0 ở vị trí 15–16 của khung `{"t":"rx","s":"…` = byte đầu của dòng MKS | MKS (lúc cấp nguồn lại) phát byte rác; ESP đưa nguyên vào JSON → máy chủ cắt WebSocket. Đã vá ở [esp.ino:255](../firmware/esp/esp.ino) (`fw 0.4`, byte ≥ 0x80 hoặc điều khiển → `?`), **chờ nạp vào mạch** |

**Tải cấu hình qua ESP báo `HTTP 502` (30/11, từ máy bạn ở trường qua tên miền):** nút Tải cấu hình gửi 3 lệnh (`$Config/Filename`, `$CD`, `$LocalFS/Show=/<tệp>`), hai lệnh sau trả ~200 dòng mỗi lệnh ([machine_config.py:162-167](../backend/app/services/machine_config.py)). Web chỉ in chữ `HTTP 502` trơn khi phản hồi **không phải JSON** ([api.js:36](../frontend/js/core/api.js)); backend luôn trả JSON có `error.message`, nên trang 502 này **không do backend**, mà do Cloudflare (HTML). Cùng lúc `tunnel-loi.txt` không có dòng lỗi nào và backend vẫn sống (localhost trả 401 JSON) → yêu cầu bị cắt trước khi tới PC; **chưa tách được** Wi-Fi trường hay Cloudflare. ~~Nghi vấn hàng `upq` (64 tin, [esp.ino:47](../firmware/esp/esp.ino)) đầy nên ESP bỏ dòng~~ → **đã rút lại**: kiểu lỗi đó cho JSON `bad_config`, không cho HTML 502. Cách chốt: (1) bấm 3 lần liên tiếp, xem 502 lúc nào cũng có hay chập chờn; (2) ở PC nhà mở `http://localhost:8000`, bấm Tải cấu hình khi ESP đang nối: lỗi nếu có sẽ hiện chữ tiếng Việt thật.

**Cổng COM trên laptop:** COM6 = ESP32-S3 (nạp / xem log), COM5 = MKS (USB). **Chưa kiểm** cổng USB-C nào của bo ESP là "USB" (dùng cổng nào cũng được, miễn thấy COM6).

**Treo PC ở nhà (máy chính tắt / ngủ giữa bài):** Windows đặt Sleep = Never, tắt màn hình (không sleep); Power Plan Balanced + CPU tối thiểu 5 %; bỏ tích "cho phép tắt card mạng để tiết kiệm điện"; Startup phải là **lối tắt** tới `start.vbs` (bản chép rời vô dụng vì tìm `start.ps1` cùng thư mục). Wi-Fi trường có trang đăng nhập / WPA2-Enterprise thì ESP **không vào được** (chỉ Wi-Fi nhà / điểm phát điện thoại). Số W lúc rảnh **chưa đo**. Từ 29/11 `launcher\giam_sat.ps1` (chạy ẩn) kiểm `cloudflared` mỗi 30 s và bật lại khi chết, ghi `data\tunnel-giam-sat.txt` (✅ vòng bật lại thử thật 29/11; backend sập vẫn không tự dậy). Wi-Fi của ESP: 3 mạng khai trong `bi_mat.h` + 3 ô lưu qua trang cài Wi-Fi (`http://192.168.4.1` khi mất Wi-Fi 60 s), tối đa 6 mạng được thử.

**Đổi máy treo làm máy chủ (vd mang máy bạn thay PC nhà):**

| Cách | Chuyển / sửa gì | Phải nạp lại ESP? | Lưu ý |
|---|---|---|---|
| **A. Dùng lại đường ống cũ** | chép `data/cloudflared/<UUID>.json`, `data/mang.txt` và `data/esp_key.txt` (trùng `bi_mat.h`) sang máy mới | **không** | **phải tắt `cloudflared` ở PC nhà**, nếu không hai máy cùng nhận một đường ống sẽ bị Cloudflare chia tải yêu cầu |
| **B. Tạo đường ống mới** (vd `plotter2.tenmien.com`) | đổi tên miền và/hoặc key trong `firmware/esp/bi_mat.h` + `data/esp_key.txt`, biên dịch và nạp lại ESP | **có** | **chưa kiểm** chứng chỉ gốc trong `chung_chi.h` còn khớp tên miền mới không |

**Lỗi giao diện thường gặp:** thanh đầu trang hiện *"Đang kiểm tra backend…"* (`frontend/index.html:46`, khóa `header.backend.checking`) là trạng thái tạm lúc trang mới mở trong khi chờ hỏi máy chủ; `/api/health` (`backend/app/api/machine.py:73`) trả `{"ok": true, ...}` khi backend sống. Nếu đứng mãi ở dòng này là backend chưa chạy hoặc bị chặn Host/mạng.

---

# 14. MiniPC và máy nhỏ (Pi): tạm bỏ ⏸

**Chủ dự án chốt 26–27/11/2026: bỏ MiniPC cho đến khi có quyết định mới** (lý do: [08](08_QUYET_DINH_THIET_KE.md) P52). Máy chính là PC đang code ở nhà (Intel i5-9400F, 6 luồng, 15,9 GB, tên máy DESKTOP-JMHBARS; cũng là máy sẽ treo làm máy chủ); hướng IoT chọn ESP32-S3 (mục 13). Nội dung cũ (so sánh Docker và systemd, `Dockerfile`, `docker-compose.yml`, tên cổng USB cố định bằng `udev`, IP cố định, Cloudflare Tunnel trên Linux) **không còn trong tệp này**: `git show 062ff85:docs/08_TRIEN_KHAI.md` (mục E, F).
Nếu sau này mua máy nhỏ: ARM 64-bit, RAM theo số đo `do_thoi_gian.py`, Ubuntu 24.04 (có sẵn Python 3.12), nguồn tốt; tránh Android box — tiêu chí chung, chưa kiểm cho mẫu nào. Camera (ESP32-CAM hay webcam + máy nhỏ): **chưa chốt** (mục 13.4).


# 15. Còn phải thử (mạng, kết nối)

Việc chưa làm chỉ có **hai danh sách**: cần thử → [P00-thu-nghiem](../worklogs/P00-thu-nghiem.md) mục C–D; cần code / cần chọn → [P00](../worklogs/P00-viec-can-lam.md) mục 4.2–4.3. Riêng các bước kiểm trên mạch (`$I`, `$LocalFS/Size`, telnet, Cloudflare, nạp WebUI): **[phiếu P02](../worklogs/P02-do-mach-tai-nha-28-11.md)**, năm chặng A → E.
Ở đây chỉ giữ điều **chưa chốt** của riêng phần mạng:

| Việc | Vì sao còn mở |
|---|---|
| Origin / Host / cookie qua Cloudflare khi **ghi** (đăng nhập PIN, thao tác) | mới thử đọc; chưa thử ghi qua tên miền |
| Chưa đặt PIN thì mở ra ngoài sao | **không bắt buộc** (chủ dự án chọn 24/11/2026, launcher không chặn): ai có địa chỉ cũng là quản lý và mở khóa được máy. Nên đặt trước khi đưa địa chỉ (mục 9.6) |
| WebUI: bản trên mạch có phải `a690c889`, WebSocket cổng nào | xem trên mạch (mục 12) |
| Đo độ trễ Cloudflare lúc khác trong ngày và qua 4G | lặp lại cách ở mục 4 (bài C8 ở 11) |
| Máy chủ mới (cloud / Linux): thời gian xử lý ảnh, RAM | `tools/do_thoi_gian.py` ([11](11_THU_NGHIEM.md) mục 9) |

# 16. Lịch sử (một dòng mỗi ý; chi tiết đầy đủ ở Git)

| Ngày | Việc đã thử rồi bỏ / đã xong, không còn ảnh hưởng việc hiện tại |
|---|---|
| 24–25/11 | Mang theo bằng **SSD exFAT + `Python\`** (máy mượn) → **bỏ 26/11** khi có máy chạy cố định (mục 10) |
| 25/11 | Thử trên máy chính: tạm đổi tên `~\.cloudflared`, bật bằng icon với `launcher\cloudflared.exe` + chìa khóa trong `data\cloudflared\` → mở được từ 4G |
| 25/11 | `cloudflared.exe` sập ngay khi khởi động trên máy mượn (`panic` / `0xc0000005`, chưa rõ nguyên nhân: USB thiếu dòng, máy cũ, diệt virus) → launcher **chép exe sang thư mục tạm** rồi chạy ở đó + báo hộp thoại |
| 26/11 | `telnet_link.py` commit `3962d63` (mã xong, **10** bài test lúc đó → **23** bài sau khi sửa 27/11); MacroPanel / nút đổi tốc độ bỏ (P51) |
| 27/11 | Bạn cùng dự án rà mã trên commit `062ff85`: 3 điểm thấp (lọc chuỗi telnet, ghi quá hạn, ô baud) đã sửa cùng ngày; số test lúc đó xem Git, số hiện hành ở [P00](../worklogs/P00-viec-can-lam.md) mục 1 |
| 27/11 | Gộp tài liệu "Triển khai" + "Mạng và tên miền" + phiếu Wi-Fi thành tệp 07 này (15 mục); đánh lại số tài liệu 01–12 |
| 27/11 | MiniPC / Pi: **tạm bỏ**, nội dung cũ (Docker, systemd, `udev`) rời tệp này — `git show 062ff85:docs/08_TRIEN_KHAI.md` mục E, F (mục 14) |
| 22–24/11 | Cloudflare Tunnel: tên miền Active, mở từ 4G, nút QR (mục 9.3–9.4) |

