# firmware/esp/ — ESP32-S3 làm cầu nối máy chủ ↔ mạch MKS

**Tình trạng (10/12/2026):** ~~mã đã viết, biên dịch được 28/11; chưa nạp, chưa thử trên chip thật; 10 bài ESP giả~~ → **đã nạp và chạy trên chip thật 29–30/11** (`fw 0.2/0.3`: hai lõi, ngưỡng nới, tối đa 3 Wi-Fi + 3 NVS, cổng cài Wi-Fi đã thử thật, chỉ hỏi `?` khi được dùng; xác minh chứng chỉ máy chủ). Đợt sửa 04–05/12 (`fw 0.4-2026-12-05`: lọc byte rác, `MKS_RX_BYTES = 80`, `jobDone = 0` trong `clearAll()`, dòng dài hơn `MKS_RX_BYTES` khi `flCount == 0`) đã chạy trên chip thật tới 10/12; bản mới nhất **`fw 0.5-2026-12-10`** (đồng bộ từ `Remoter Lab`, đổi hàng đợi gửi lên `upBuf` từ 64 ô RAM thường sang vòng tròn `1024` ô PSRAM + `UPQ_BURST = 16` để xả `$CD` / `$LocalFS/Show` không rớt dòng/mất `ok`) **đã biên dịch sạch 10/12 (RAM 15,2 %, flash 14,2 %; chưa nạp chip)**. Phía máy chủ: **20 bài** ESP giả (`backend/tests/test_esp_link.py`). Biên dịch: PlatformIO (`pio run -d firmware/esp`, lõi Arduino ESP32 2.0.17, WebSockets 2.7.3, ArduinoJson 7.4.3; bản 10/12 chiếm RAM 15,2 % = 49 752 B, flash 14,2 % = 927 921 B; kho 5000 dòng và `upBuf` 1024 ô xin PSRAM lúc chạy nên không tính vào RAM ở đây). Thiết kế và lý do: [worklogs/P01-esp32-s3-cau-noi-27-11.md](../../worklogs/P01-esp32-s3-cau-noi-27-11.md) mục 3 và [P10](../../worklogs/P10-on-dinh-esp-va-tiep-tuc-tu-hold-04-12.md).

## ESP làm gì (lời thường)
Giống một người trực máy ở cạnh máy vẽ:
- Máy chủ ở xa gửi bài vẽ thành từng gói. ESP **cất vào kho** (5000 dòng, trong PSRAM), rồi tự đưa từng dòng cho mạch MKS. Vì vậy mạng chậm hay giật cũng không làm nét vẽ khựng.
- ESP tự hỏi mạch "đang làm gì?" (`?`) 10 lần mỗi giây, rồi báo lên máy chủ.
- Bấm Tạm dừng / Tiếp tục / Reset trên web thì ESP chuyển **ngay**, không chờ kho.
- ~~Mất liên lạc với máy chủ quá 2 giây khi đang vẽ: ESP tự tạm dừng máy~~ → **quá 6 giây** (`SERVER_LOST_MS`, `esp.ino:40`; 29/11: 2 → 6 s, vì 4G có lúc lặng 4–10 s): ESP tự tạm dừng máy (`!`), đèn tím. Có mạng lại, bấm Tiếp tục trên web.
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

## Bo ESP của chủ dự án (ảnh 29/11)
- Module `ESP32-S3-N16R8` (chữ in trên vỏ), bo 2 cổng USB-C, đèn RGB (GPIO48, `pins_arduino.h:13`), có ổ ăng-ten IPEX cạnh ăng-ten in trên mạch; hai nút RST / BOOT.
- Cổng COM của ESP khi nạp / xem log: **COM6** (MKS là COM5). **Cổng nào trong hai cổng USB-C là "USB", cổng nào là "COM": chưa kiểm** (ghi chú: cổng gắn thẳng chip hiện "USB JTAG/serial debug unit", cổng qua cầu nối hiện "USB-SERIAL CH34x"; chưa thấy tên thật trong Device Manager). Mã bật `ARDUINO_USB_CDC_ON_BOOT=1` nên log ra cổng gắn thẳng chip; log đã đọc được qua COM6.
- Chân UART nối MKS: GPIO17 (TX) → IO19, GPIO18 (RX) ← IO23, GND chung. 17 / 18 **không** phải chân mặc định của S3 (mặc định UART1 của lõi 2.0.17 là RX 15 / TX 16, `HardwareSerial.h:146-159`); chọn vì là chân thường, không dính khởi động / USB / PSRAM, và đổi được ở `MKS_TX_PIN` / `MKS_RX_PIN`.
- Sóng Wi-Fi đo 29/11 gần bộ phát: rssi −23 … −28 dBm (ăng-ten ổn).

## Làm lần đầu (bạn tự chạy, theo thứ tự)
**Máy đã có PlatformIO (6.2.0, kiểm 28/11) thì dùng PlatformIO, bỏ arduino-cli** (bước 1 ở bảng dưới):

| Bước | Lệnh (ở thư mục dự án) | Kết quả |
|---|---|---|
| A. Tạo chìa khóa | `powershell -ExecutionPolicy Bypass -File firmware\esp\build.ps1 -NewKey` rồi điền Wi-Fi / tên miền vào `firmware\esp\bi_mat.h` | như bước 2–3 dưới |
| B. Biên dịch | `pio run -d firmware/esp` | lần đầu tự tải nền tảng ESP32 + 2 thư viện (vài trăm MB); xong báo `SUCCESS` |
| C. Nạp ESP | `pio run -d firmware/esp -t upload --upload-port COM7` | chỉ nạp ESP, **không đụng MKS** |
| D. Xem log | `pio device monitor -d firmware/esp -p COM7` | `[esp] store 5000 lines, PSRAM yes`, `[ws] connected` |

Cấu hình bo trong `firmware/esp/platformio.ini` (bo `esp32-s3-devkitc-1`, PSRAM octal, flash 16 MB; số phiên bản chưa kiểm).

Cách cũ bằng arduino-cli (chỉ khi không dùng PlatformIO). Mở PowerShell ở thư mục dự án:

| Bước | Lệnh | Kết quả |
|---|---|---|
| 1. Cài công cụ (một lần, tải ~1 GB) | `powershell -ExecutionPolicy Bypass -File firmware\esp\build.ps1 -Setup` | `arduino-cli` vào `%USERPROFILE%\arduino-cli`, lõi esp32 3.0.7, thư viện WebSockets 2.6.1 + ArduinoJson 7.2.0 |
| 2. Tạo chìa khóa | `powershell -ExecutionPolicy Bypass -File firmware\esp\build.ps1 -NewKey` | `data\esp_key.txt` và `firmware\esp\bi_mat.h` cùng một chìa khóa (không in ra màn hình) |
| 3. Điền bí mật | mở `firmware\esp\bi_mat.h`, sửa `WIFI_SSID`, `WIFI_PASS`, `SERVER_HOST` | Wi-Fi 2,4 GHz (vd điểm phát điện thoại), tên miền máy chủ |
| 4. Biên dịch thử | `powershell -ExecutionPolicy Bypass -File firmware\esp\build.ps1` | báo `Compiled`; lỗi thì gửi ảnh cho AI |
| 5. Nạp xuống ESP | cắm ESP vào USB, xem cổng COM mới trong Device Manager, rồi `... firmware\esp\build.ps1 -Port COM7` | chỉ nạp ESP, **không đụng MKS** |
| 6. Xem log | `%USERPROFILE%\arduino-cli\arduino-cli.exe monitor -p COM7 -c baudrate=115200` | `[esp] store 5000 lines, PSRAM yes`, rồi `[ws] connected` |

Nếu bước 1 báo không có phiên bản: bỏ phần `@3.0.7` / `@2.6.1` / `@7.2.0` trong `build.ps1` (số phiên bản AI chọn theo trí nhớ, **chưa kiểm**).
Nếu bước 4 báo sai tùy chọn bo: chạy `arduino-cli board details -b esp32:esp32:esp32s3` xem tên đúng rồi sửa dòng `$Fqbn`.

## Treo PC ở nhà, máy vẽ ở nơi khác (hỏi đáp 29/11; chưa thử trọn một ngày)
**Lỗi đã gặp 29/11:** chủ dự án **chép** `start.vbs` vào `shell:startup` (tệp 22/11): vô dụng, vì `start.vbs` tìm `start.ps1` **cùng thư mục với chính nó** (`GetParentFolderName(WScript.ScriptFullName)`, `launcher/start.vbs` dòng 3) mà Startup không có `start.ps1`. Phải đặt **lối tắt (Shortcut)** trỏ tới `launcher\start.vbs`, cột Type phải ghi "Shortcut". Mỗi lần khởi động launcher mở thêm một cửa sổ trình duyệt (`start.ps1:143`).
**PC (làm một lần):** Power → Sleep = Never, tắt Hibernate; cắm dây mạng nếu được; launcher tự chạy khi đăng nhập (đặt **lối tắt** `launcher\start.vbs` vào `shell:startup`, bật đường ống trong cấu hình mạng của launcher); Windows Update đặt giờ hoạt động để không tự khởi động lại; BIOS "Restore on AC power loss = On" nếu muốn mất điện có lại tự bật (khi đó Windows phải tự đăng nhập, nếu không launcher không chạy).
**Đỡ tốn điện mà vẫn trực:** PC **không được ngủ** (ngủ là mất phần mềm + đường ống); thay vào đó tắt màn hình sau 1 phút (hoặc tắt hẳn nút nguồn màn hình), gói điện Balanced, Processor minimum state 5 %, tắt đèn RGB, rút thiết bị USB thừa, đóng trình duyệt / ứng dụng trên PC; card mạng bỏ tích "Allow the computer to turn off this device to save power" (nếu không mạng tự tắt). Đo bằng ổ cắm đo điện; số W máy để bàn lúc rảnh **chưa đo**.
**ESP (làm một lần):** khai trong `bi_mat.h` các mạng ở nơi đặt máy (`WIFI_SSID2/3`). Wi-Fi trường có trang đăng nhập (captive portal) hoặc kiểu doanh nghiệp (WPA2-Enterprise, đăng nhập bằng tài khoản) thì ESP **không vào được** (mã chưa hỗ trợ) → dùng điểm phát điện thoại (4G đo 29/11: rớt ~1 lần/phút) hoặc bộ phát riêng. Nguồn ESP từ XL4005 5 V, chung GND với MKS.
**Giám sát đường ống (29/11):** `launcher\giam_sat.ps1` chạy ẩn, mỗi 30 s kiểm `cloudflared`; chết thì bật lại, ghi `data\tunnel-giam-sat.txt`. Bật cùng launcher (bấm icon, hoặc lối tắt Startup sau khi khởi động PC; bấm icon lần nữa không sinh thêm bản thứ hai). `stop.vbs` tắt nó trước. Log lần trước giữ ở `data\server-loi.truoc.txt` và `data\tunnel-loi.truoc.txt`. Backend sập thì **không** tự dậy. Vòng bật lại đã thử thật 29/11 (kết thúc cloudflared bằng Task Manager, ~5 s sau lần kiểm có `da bat lai`); xem `worklogs/P07` mục 3.
**Trang cài Wi-Fi (đã thử thật 29/11):** mục "Khai sẵn trong mã" liệt kê tên mạng trong `bi_mat.h` (tối đa 3); mục "Đã lưu qua trang này" là mạng thêm bằng trang (lưu NVS, tối đa 3 ô; mạng thứ 4 đè ô cũ nhất, lưu lại đúng tên cũ chỉ đổi mật khẩu). ESP thử cả hai nhóm, tức tối đa 6 mạng. Lưu xong ESP tự khởi động lại và vào mạng đó. Dòng log `nvs_get_str ... NOT_FOUND` là ô trống, không phải lỗi.
**Mỗi ngày:** bật máy vẽ → đợi đèn ESP xanh → điện thoại mở tên miền → đăng nhập quản lý → Cài đặt → Kết nối → "Máy thật (qua ESP32-S3)" → Kết nối. Máy chủ **không tự kết nối** khi khởi động; ESP rớt quá 25 s lúc máy rảnh, hoặc rớt khi đang vẽ, thì bấm Kết nối lại.

**ESP vẫn cắm khi dùng USB / telnet:** từ 29/11 (fw 0.2 bản sau) ESP **chỉ hỏi `?` khi máy chủ đang dùng nó** (có tin máy chủ trong `POLL_ACTIVE_MS` = 3 s, tức đã bấm Kết nối kiểu ESP) hoặc kho đang có bài; dùng USB / telnet thì ESP im. Trước đó ESP hỏi liên tục từ lúc bật: vô hại (MKS trả về đúng cổng đã hỏi) nhưng tốn việc cho MKS. ESP **không tự gửi `!`** khi kho rỗng. Cùng lần sửa: tuổi tin máy chủ tính có dấu (`serverAge`), tránh phép trừ tràn làm ESP tự `!` nhầm.

## Các tham số thời gian (chốt 29/11; nguồn là mã, đổi ở đó rồi sửa bảng này)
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

## Đọc log (`pio device monitor -d firmware/esp -p COM6`, fw 0.2+)
| Dòng / trường | Nghĩa | Bình thường |
|---|---|---|
| `[esp] fw ..., store 5000 lines, upq 1024, PSRAM yes` | khởi động: bản mã, cỡ kho, cỡ hàng đợi gửi lên, có PSRAM | `PSRAM yes` (NO = chọn sai bo, kho chỉ 200 dòng, upq 64) |
| `[wifi] status N` | Wi-Fi đổi trạng thái: 1 không thấy tên mạng, 4 sai mật khẩu, 6 đang thử / mất | thoáng qua lúc bật |
| `[wifi] connected ip= rssi= dns=` · `[wifi] ssid=` | đã vào Wi-Fi, địa chỉ, sóng, máy tra tên miền, tên mạng | — |
| `[ws] connected` | WebSocket tới máy chủ (qua Cloudflare) đã mở, đã gửi chìa khóa | đèn xanh |
| `[ws] disconnected reason= silent=` | WebSocket đứt; `Connection lost` = TCP đứt thật, rỗng = heartbeat hết hạn / máy chủ đóng; `silent` = ms từ tin máy chủ cuối | hiếm |
| `[ws] error ...` | thư viện báo lỗi (vd chứng chỉ) | không có |
| `alive ws=` | 1 đang nối máy chủ, 0 đứt | 1 |
| `in=` | tổng tin nhận từ máy chủ (cộng dồn) | +10 / 5 s khi web đã bấm Kết nối (ping 2/s); đứng yên khi chưa bấm |
| `out=` | tổng tin gửi lên máy chủ | +50 / 5 s (trạng thái 10/s) |
| `mks=` | tổng dòng MKS trả về | +50 / 5 s; đứng ở 0 = dây / `uart_channel1` sai |
| `drop=` | tin bỏ vì hàng chờ gửi (`UPQ_LEN = 1024`, lùi 64 nếu thiếu PSRAM) đầy lúc mạng kẹt hoặc gửi WebSocket lỗi | đứng yên ở `0` |
| `gap=` | lặng dài nhất giữa 2 tin máy chủ trong 5 s vừa qua | ~500 ms khi đã Kết nối (0 khi chưa bấm) |
| `rssi=` | sóng Wi-Fi, dBm | −30 … −60 tốt; < −75 yếu |
| `[esp] server lost -> feed hold` | đang vẽ, 6 s không nghe máy chủ → ESP tự `!` | không có |

## Chạy ở nơi khác: lấy log và đổi Wi-Fi (fw 0.3, 29/11; chưa thử trên chip)
**Lấy log khi không có cáp USB:** ESP nhớ 20 sự kiện cuối và gửi lên máy chủ mỗi khi nối được; máy chủ ghi vào `data\server-loi.txt` dạng `HH:MM:SS ESP event: ...` (giờ máy chủ, tính ngược từ `uptime` của ESP). Tối về mở tệp đó, tìm `ESP event`. Các sự kiện:

| Sự kiện | Nghĩa |
|---|---|
| `boot fw=... reset=...` | ESP vừa khởi động. `reset=brownout` = **nguồn yếu / sụt áp** (XL4005, dây nguồn), `panic` / `task_wdt` / `int_wdt` = mã bị treo hoặc lỗi, `poweron` = mới cắm điện, `sw` = tự khởi động lại (vd sau khi cài Wi-Fi) |
| `wifi up ssid= rssi=` / `wifi down` | vào / mất Wi-Fi, tên mạng và sóng |
| `ws connected` / `ws disconnected reason= silent= rssi=` | WebSocket nối / rớt (cách đọc `reason`, `silent` ở mục "Đọc log") |
| `server lost -> feed hold age=...ms` | đang vẽ, mất máy chủ, ESP tự `!` |
| `portal on ssid= ip=` / `portal off` / `wifi saved via portal` | cổng cài Wi-Fi bật / tắt / có người lưu mạng mới |

Chỉ gửi được lên khi ESP nối được máy chủ. Nếu ESP **không nối được mạng nào cả** thì sự kiện nằm trong RAM chờ tới lần nối sau; **mất điện là mất** (20 sự kiện cuối chỉ ở RAM). Muốn xem trực tiếp thì cắm USB vào ESP: `pio device monitor -d firmware/esp -p COMx -f time -f log2file` (có `[ev]` cùng nội dung).

**Đổi Wi-Fi mà không nạp lại:** thêm `#define PORTAL_PASS "..."` (>= 8 ký tự, tự đặt) vào `firmware\esp\bi_mat.h` rồi nạp **một lần**. Sau đó, khi ESP không vào được Wi-Fi nào quá 60 s (đèn xanh dương), trên điện thoại chọn Wi-Fi tên `DEVICE_ID` (mặc định `esp32s3-mayve`), nhập `PORTAL_PASS`, mở `http://192.168.4.1`, nhập tên + mật khẩu Wi-Fi 2,4 GHz mới, bấm Lưu; ESP khởi động lại và thử vào. Lưu tối đa 3 mạng (NVS) cộng các mạng khai sẵn trong `bi_mat.h`; nút "Xóa mạng đã lưu" xóa phần NVS. Wi-Fi có trang đăng nhập (captive portal) vẫn không dùng được. Lưu ý: khi cổng này đang bật, ESP không quét Wi-Fi lúc có người đang cài (để khỏi rớt kết nối của điện thoại).

## Đèn trên ESP (nếu bo có đèn RGB)
| Màu | Nghĩa |
|---|---|
| Đỏ | vừa khởi động, chưa nối máy chủ |
| Cam | mất kết nối máy chủ, đang thử lại mỗi 2 s |
| Xanh lá | đã nối máy chủ |
| Tím | mất máy chủ giữa lúc vẽ: đã tự tạm dừng máy |
| Xanh dương | (fw 0.3) mất mọi Wi-Fi quá 60 s, đang phát Wi-Fi cài đặt (cần `PORTAL_PASS`) |

## Thử theo thứ tự (máy **không lắp bút** hoặc nhấc bút)
**Kết quả 29/11:** bước 1–4 xong (nạp, nối dây, `$I`, jog, Home); bước 5 xong (tắt máy chủ → tự dừng, đèn tím); bước 6 xong (tệp 1348 dòng, hết 100 %). Xem mục "Thử lần đầu" bên dưới.
1. ESP cắm USB, **chưa nối MKS**: log có `PSRAM yes`, `[ws] connected`; Cài đặt → Kết nối → "Máy thật (qua ESP32-S3)" → Kết nối được (chưa có trạng thái vì chưa nối mạch).
2. Hàn dây theo P01 mục 2.2 (ESP GPIO17 → IO19, GPIO18 ← IO23, chung GND; **kiểm sơ đồ bo trước**). Thêm `uart_channel1` vào cấu hình MKS (P01 mục 2.3; AI soạn tệp, bạn nạp). Đo IO19 lên ~3,3 V.
3. Kết nối lại: tab Điều khiển có trạng thái, vị trí. Gõ `$I` ở terminal.
4. Jog nhỏ, Home, rồi một tệp vuông ngắn.
5. Rút Wi-Fi điện thoại giữa bài: máy phải tự tạm dừng trong ~~~2 s~~ **6 s** (đèn tím; `SERVER_LOST_MS` 2 → 6 s, 29/11).
6. Bài dài (vài nghìn dòng) xem có khựng không (Biểu đồ + `tools/doc_log_chay.py`).

## Chứng chỉ (ESP xác minh máy chủ, thêm 28/11)
ESP chỉ nối khi máy chủ đưa ra chứng chỉ **đúng tên miền** và chuỗi chứng chỉ dẫn về một **gốc** trong `chung_chi.h`. Nhờ vậy kẻ giả làm máy chủ không lấy được chìa khóa thiết bị.
- `chung_chi.h` là chứng chỉ gốc **công khai** (không bí mật, lên Git), sinh bằng `firmware\esp\build.ps1 -Certs` từ kho gốc của Windows: ISRG Root X1, ISRG Root X2 (Let's Encrypt), SSL.com RSA, SSL.com ECC.
- Kiểm 28/11 bằng `openssl s_client -CAfile`: tên miền thật → `Verify return code: 0 (ok)`; giả tên miền khác → `62 (hostname mismatch)`. Chuỗi Cloudflare gửi: tên miền → YE2 → Root YE → ISRG Root X2 (X1 ký chéo).
- **Rủi ro:** Cloudflare có thể đổi hãng cấp chứng chỉ (Let's Encrypt / Google Trust Services / SSL.com). Đổi sang **Google Trust Services** thì ESP từ chối nối (gốc GTS không có trong kho Windows máy này nên chưa thêm được). Dấu hiệu: log `[ws] disconnected` lặp mãi dù Wi-Fi tốt. Cách sửa: thêm gốc GTS vào `chung_chi.h` rồi nạp lại ESP.

## Thử lần đầu trên chip thật (29/11, ESP nối 4G điện thoại, cấp nguồn USB)
- Module ghi `ESP32-S3-N16R8`; nạp được; Wi-Fi + TLS + chìa khóa qua Cloudflare **chạy** (đèn xanh). Lỗi đầu tiên `DNS Failed` là do điểm phát chưa bật 4G.
- Dây 17 → IO19, 18 ← IO23 đúng: IO19 đo **3,1 V**; log `alive` cho `mks` tăng ~10 dòng/s (MKS trả lời `?`), `out` ~10 tin/s, `in` ~2 tin/s (ping máy chủ) khi đã bấm Kết nối.
- **Vấn đề:** mạng 4G có lúc lặng **~2–3 s** (log: `in` có khoảng chỉ +5 rồi +15, `out` +34 rồi +57 trong 5 s), và WebSocket rớt rồi tự nối lại khoảng 35–80 s một lần. Ngưỡng hiện tại quá sát cho 4G: máy chủ cắt sau 3 s im (`LINK_SILENT_S`), web khóa sau 2 s (`POLL.staleMs`), ESP tự `!` sau 2 s khi đang vẽ (`SERVER_LOST_MS`), heartbeat ESP 5 s / chờ 3 s / 2 lần. Sau khi ESP nối lại, máy chủ **không tự gắn lại**: phải bấm Kết nối lần nữa. Log cũng cho thấy lúc ESP nối lại thì cả vòng lặp đứng tới ~14 s (thư viện WebSocket nối kiểu chặn).
- WebSocket rớt **cả khi chưa bấm Kết nối** (máy chủ chưa ping), nên nguyên nhân không phải ngưỡng 3 s của máy chủ.
- **Đã sửa 29/11 (chủ dự án duyệt; đã chạy trên chip cùng ngày, xem mục "Thử lần đầu"):** fw `0.2-2026-11-29` tách **hai lõi** (mạng ở lõi 0 `netTask`, MKS ở lõi 1 `loop()`, khóa `lk`, hàng `upq`), nối lại không còn làm đứng việc đẩy lệnh. Ngưỡng: `SERVER_LOST_MS` 2 → **6 s**; heartbeat ping 10 s / chờ 8 s / 2 lần (~16 s lặng mới ngắt); máy chủ `LINK_SILENT_S` 3 → **8 s**; ESP nối lại khi máy **rảnh** thì máy chủ tự gắn lại (`EspLink._reattach` / `_detached`), đang chạy tác vụ thì vẫn báo mất. Web vẫn khóa sau 2 s không có trạng thái (chốt an toàn, giữ nguyên). Log `alive` có thêm `drop=` (tin bỏ vì hàng đầy) và `gap=`; log rớt in `reason=` và `silent=`.
- **Log fw 0.2 (29/11, ESP qua 4G điện thoại, ~4 phút):** mọi lần rớt đều `reason='Connection lost'` (**TCP đứt thật**, không phải heartbeat) — 4 lần, `silent` 5,1 / 44,3 / 8,6 / 5,2 s. Lúc đang nối, `gap` (lặng dài nhất / 5 s, ping 0,5 s) thường 0,5–2,7 s, có lúc 4,1 và 10,2 s. Có 1 lần ESP vẫn tưởng nối (`ws=1`, `out` gần như đứng) suốt ~44 s trước khi biết đứt. `drop` lên 146 / 284 lúc mạng kẹt (hàng 64 tin đầy, mất dòng trạng thái — chấp nhận được). Mạng 4G điện thoại → Cloudflare tệ hơn nhiều so với PC qua Wi-Fi nhà (129,7 ms, max 142 ms, 0 hỏng ngày 28/11). Bước tiếp: thêm `rssi=` vào `alive`; thử ESP nối **Wi-Fi nhà** (đổi một thứ) để tách lỗi ăng-ten ESP khỏi lỗi 4G.
- **Kết quả tách lỗi (29/11, ESP qua Wi-Fi nhà, cùng mã, ~4,5 phút):** **0 lần rớt**; `rssi` −23 … −28 dBm (ăng-ten ổn, đặt gần bộ phát); `gap` đa số 0,50–0,53 s (= nhịp ping 0,5 s), lác đác 0,8–1,9 s, lớn nhất **2,46 s**; `in` +9…+11 / 5 s, `drop` không tăng sau lúc nối. ⇒ **Lỗi do đường 4G điện thoại**, không do ESP. Còn gap ~2,5 s cả ở Wi-Fi nhà (chưa rõ đoạn nào: PC ↔ Cloudflare hay ESP ↔ Cloudflare) → web có thể thoáng khóa (ngưỡng 2 s).
- **Chạy thật qua ESP (29/11, Wi-Fi nhà, nhấc bút):** `$I` ra `[VER:4.1 FluidNC v4.1.1 (esp32-wifi) :]`; jog, Home được; tệp 1348 dòng chạy **hết 100 %** trong ~1 phút 50 s; Biểu đồ: **hàng đợi lệnh trong máy giữ 15 khối suốt bài** (không đói lệnh, không khựng), tốc độ trung bình ~3000 mm/phút. Trạng thái trên web cập nhật trễ ~0,5–1 s (chủ dự án ước; ước tính: hỏi `?` ≤ 0,1 s + ESP → Cloudflare → PC + PC → Cloudflare → trình duyệt, mỗi lượt Cloudflare ~0,13 s; chưa đo từng đoạn). Chưa thử: rút mạng giữa bài.
- **Mất máy chủ giữa bài (29/11, chủ dự án thử):** tắt backend khi đang chạy → ESP chuyển **đèn tím** (tự `!` tạm dừng, `SERVER_LOST_MS` 6 s) ✅. Chưa thử: rút Wi-Fi của ESP giữa bài. **Tiếp tục sau khi có lại máy chủ (29/11, chủ dự án):** nút chạy được, nhưng **không có máy vẽ nên chưa kiểm máy có vẽ tiếp đúng chỗ không**. Điểm cần kiểm khi có máy (nhấc bút): ESP giữ kho khi tự `!` (`esp.ino`, không xóa kho); tác vụ ở máy chủ thì bị hủy khi mất kết nối (`machine.py:212` `job.abort("link_lost")`), nên bấm Tiếp tục có thể làm ESP **chạy nốt kho cũ trong khi web không còn tác vụ**; `begin_job` (`machine.py:685`) và Reset (0x18, `clearAll`) mới xóa kho. Chưa đọc kỹ đường này, chưa chứng minh là an toàn.
- **Cách tiếp tục đúng sau khi mất kết nối giữa bài (đề xuất, chưa thử trên máy):** nút "Tiếp tục" trên thanh điều khiển chỉ nhả tạm dừng (`~`), không phải nút vẽ tiếp. Tác vụ đã bị hủy nên dùng thẻ **"Tác vụ đã dừng giữa chừng"** (`control.resume.*` ở `frontend/locales/vi.json:838-855`, `machine.py:702-745`) bấm "▶ Tiếp tục": máy tiếp từ điểm dừng, lùi một đoạn, cần Home và giữ nguyên Zero. Để chắc ESP không còn kho cũ: bấm **Reset** (Ctrl-X, ESP xóa kho `clearAll`) → mở khóa / Home → thẻ "▶ Tiếp tục".
- **Sửa 29/11 (15 bài test; chưa thử tay trên máy vẽ):** ESP nối lại khi máy rảnh, hoặc bấm Kết nối, thì máy chủ **tự gửi `abort`** (`EspLink._drop_stale_store`, `esp_link.py`) để ESP bỏ kho tác vụ cũ; ESP `abort` còn đặt `jobDone = 0` (`esp.ino`); máy chủ kẹp `ack` theo số dòng đã gửi (ack muộn của tác vụ cũ không làm `_done` vượt `_sent`). Vẫn nên Reset + nâng bút sau khi mất mạng giữa nét: `abort` chỉ xóa kho ESP, **không** dừng MKS và **không** nâng bút (dòng đã vào bộ đệm MKS vẫn chạy nốt). 15 bài ESP, backend 759 qua.
- **Ngắt mạng giữa bài (29/11 16:08:32, chủ dự án thử):** ESP log `Connection lost` → `server lost -> feed hold` (đèn tím) ✅; máy chủ `ESP link lost: ESP32-S3 disconnected` (đang chạy → báo mất ngay, đúng thiết kế). Nối lại bị `WebSocket handshake failed - HTTP 502` = tới được Cloudflare nhưng Cloudflare không tới được phần mềm trên PC (đường ống / PC đang mất mạng).
- **Rớt tự nhiên lúc máy rảnh (server-loi.txt 16:06:30, Wi-Fi nhà):** tin từ ESP ngừng tới máy chủ ~6 s rồi WebSocket đóng `code=1005` (đóng không mã); ESP nối lại sau **9 s** (16:06:39) nhưng máy chủ đã báo mất lúc 16:06:32 vì đếm 8 s từ tin cuối. Sửa: máy rảnh thì chờ ESP nối lại **25 s tính từ lúc rớt** (`RECONNECT_GRACE_S`). Nguyên nhân ngừng tin ~6 s vẫn chưa rõ.

## Rủi ro đã biết, chưa xử lý
- **Cỡ bộ đệm nhận của MKS ở cổng UART phụ chưa kiểm**: từ fw `0.4-2026-12-04` hạ `MKS_RX_BYTES` 128 → **80 byte** cho an toàn (chừa biên 48 byte). CSV 04/12 chưa ủng hộ việc hạ (bộ đệm hiếm khi gần đầy, xem P10 mục Kiểm lại 05/12); từ `0.4-2026-12-05` dòng dài hơn giới hạn vẫn gửi khi không còn dòng chờ `ok`.
- **Cài Wi-Fi bằng điện thoại (fw 0.3, đã thử trên chip):** xem mục "Chạy ở nơi khác". Không khai `PORTAL_PASS` thì tính năng tắt và đổi Wi-Fi phải sửa `bi_mat.h` rồi nạp lại. Từ 29/11 khai được **tối đa 3 mạng** (`WIFI_SSID2/3`, `WIFI_PASS2/3`, xem `bi_mat.example.h`): ESP dùng `WiFiMulti`, quét rồi vào mạng sóng mạnh nhất; **đang nối thì không tự đổi** sang mạng mạnh hơn, chỉ chọn lại khi mất mạng. Log in `[wifi] ssid=...` để biết đang ở mạng nào.
- Tiến độ và "Tiếp tục từ điểm dừng" dùng số dòng ESP báo đã chạy (không phải số dòng đã gửi). Thử thật ở bước 5.
- Máy chủ gửi `ok` sớm cho các dòng đã vào kho ESP, nên chỉ biết dòng nào lỗi khi ESP báo lại (`err`).
