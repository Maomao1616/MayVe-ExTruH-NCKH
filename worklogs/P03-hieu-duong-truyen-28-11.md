# P03 — Hiểu đường truyền: Cloudflare, đường ống, chứng chỉ, HTTP / SSE / WebSocket, ESP32-S3

> **Ngày tạo:** 28/11/2026 · **Cập nhật:** 05/12/2026
> **Phiếu chỉ dẫn cho chủ dự án** (không phải phiếu giao việc). Gom các câu hỏi đáp ngày 28/11/2026 để đọc lại khi quên, hoặc đưa cho AI khác làm bối cảnh. Tên miền trong phiếu viết là `plotter.tenmien.com` (không ghi tên thật).
> Chi tiết kỹ thuật và số đo gốc: [docs/07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) (mạng, Cloudflare), [P01](P01-esp32-s3-cau-noi-27-11.md) (ESP32-S3), [P02](P02-do-mach-tai-nha-28-11.md) (số đo), [firmware/esp/README.md](../firmware/esp/README.md) (biên dịch, nạp).
> **Tình trạng 29/11/2026:** tệp tra cứu, không có việc phải làm. Ngưỡng trong tệp đã đối chiếu mã 29/11 (hai chỗ sai đã gạch + đính chính ở mục 1). Kiến thức đã chép sang `docs/07` mục 1–3, 11, 13.5.

## 0. Thông số đã chốt (đối chiếu mã 29/11/2026)

| Thông số | Giá trị | Đơn vị | Nguồn | Ngày |
|---|---|---|---|---|
| `LINK_SILENT_S` (kiểu `esp`) | 8 | s | `backend/app/links/esp_link.py:44` | 29/11 |
| `LINK_SILENT_S` (kiểu `wifi`) | 3 | s | `backend/app/links/telnet_link.py:20` | 26/11 |
| `CONNECT_TIMEOUT_S` (telnet) | 5 | s | `telnet_link.py:19` | 26/11 |
| `PING_S` (máy chủ → ESP) | 0,5 | s | `esp_link.py:41` | 28/11 |
| `SERVER_LOST_MS` (ESP tự `!`) | 6 | s | `esp/esp.ino:40` | 29/11 |
| `HB_PING_MS` / `HB_PONG_MS` | 10 / 8 | s | `esp/esp.ino:41-42` | 29/11 |
| `RECONNECT_GRACE_S` | 25 | s | `esp_link.py:42` | 29/11 |
| `POLL_ACTIVE_MS` | 3 | s | `esp/esp.ino:38` | 29/11 |
| `POLL.staleMs` (web khóa) | 2 | s | `frontend/js/core/config.js:37` | 27/11 |
| `CHUNK_LINES` | 200 | dòng | `esp_link.py:37` | 28/11 |
| `FLUSH_S` | 20 | ms | `esp_link.py:40` | 28/11 |


## 1. Bức tranh một hình

```
Điện thoại ──https / SSE──┐
                          ▼
                    máy Cloudflare  (tên miền trỏ về ĐÂY, không trỏ về PC)
                     ▲          ▲
   (A) đường ống     │          │  (B) WebSocket wss, cổng 443
   cloudflared       │          │  ESP tự gọi ra
   tự gọi ra         │          │
                     │          │
PC: phần mềm (cổng 8000) ⇄ cloudflared       ESP32-S3 ──dây UART 115200──> mạch MKS (FluidNC)
```

Ngày nay (chưa có ESP), máy chủ nối mạch bằng **USB** hoặc **telnet** (Wi-Fi trong nhà). ESP là đường thêm cho lúc máy chủ ở xa máy vẽ.

**Ba kiểu kết nối máy (Cài đặt → Kết nối), hỏi đáp 29/11:**

| Kiểu | Đường lệnh đi | Qua Cloudflare? | Điều kiện |
|---|---|---|---|
| USB (`serial`) | PC ──dây USB──► MKS | không | PC đặt cạnh máy |
| Telnet (`wifi`) | PC ──Wi-Fi, TCP cổng 23──► MKS | không | PC và MKS chung một mạng Wi-Fi |
| ESP32-S3 (`esp`) | PC ⇄ đường ống ⇄ Cloudflare ⇄ ESP (4G / Wi-Fi bất kỳ) ──dây UART──► MKS | **có** (ESP gọi tới, như điện thoại) | PC ở đâu cũng được; ESP cần Internet |

Trình duyệt / điện thoại ở xa thì luôn đi qua Cloudflare, dù máy nối kiểu nào. Kiểu `esp` thêm Cloudflare vào cả đoạn máy chủ → máy, nên ESP giữ kho lệnh để mạng giật không làm khựng nét.

**Khi máy đứng yên (kiểu `esp`, đã bấm Kết nối):** ESP hỏi MKS `?` 10 lần/s và chuyển câu trả lời `<Idle|...>` lên máy chủ (`rx`); máy chủ gửi `ping` 2 lần/s, ESP đáp `pong`; thư viện WebSocket tự ping ~~5 s/lần~~ → **10 s/lần, chờ pong 8 s** (`HB_PING_MS`/`HB_PONG_MS`, `esp/esp.ino:41-42`; 29/11). Máy chủ ~~3 s~~ → **8 s** không nhận tin nào thì báo "no message for 8 s" (`LINK_SILENT_S` = 8,0, `links/esp_link.py:44`; 29/11). Ước ~1,3 KB/s (~4,5 MB/giờ 4G), tính từ độ dài tin, chưa đo.

**Ba lớp "còn sống không?" (fw 0.2, 29/11):**

| Lớp | Ai hỏi → ai đáp | Nhịp / ngưỡng | Hết hạn thì |
|---|---|---|---|
| Heartbeat WebSocket (thư viện tự làm, khung ping/pong của giao thức) | ESP → máy chủ (uvicorn tự đáp) | ping 10 s, chờ 8 s, trượt 2 lần | ESP đóng kết nối, tự nối lại |
| `ping` / `pong` JSON của mình | máy chủ → ESP, ESP đáp | 2 lần/s (chỉ khi đã bấm Kết nối) | đang vẽ mà ESP 6 s không nghe gì từ máy chủ → tự `!` (`SERVER_LOST_MS`) |
| Dòng trạng thái `rx` | ESP → máy chủ → web | 10 lần/s | máy chủ 8 s không nghe gì → báo mất (`LINK_SILENT_S`); web 2 s không có trạng thái mới → khóa điều khiển (`POLL.staleMs`) |

ESP hỏi MKS `?` **chỉ khi máy chủ đang dùng nó** (có tin máy chủ trong 3 s gần nhất, tức đã bấm Kết nối kiểu ESP) hoặc đang vẽ; dùng USB / telnet thì ESP im (sửa 29/11; trước đó hỏi liên tục từ lúc bật). Mạng lặng ≥ 2 s là web khóa, bất kể nguyên nhân.

## 2. Ai gọi ai (vì sao PC cần đường ống, ESP thì không)

| | Vai | Cần gì |
|---|---|---|
| Điện thoại, ESP | **Khách**: chỉ gọi ra | Không cần gì. Mọi máy đều gọi ra cổng 443 được, như mở một trang web |
| PC (phần mềm) | **Chủ nhà**: người khác phải tìm tới được | Một địa chỉ người ngoài gọi vào được. Wi-Fi nhà / 4G **không có** (địa chỉ nội bộ `192.168…`, `10…`, nhà mạng dùng chung một địa chỉ ngoài cho nhiều nhà) trừ khi có IP tĩnh + mở cổng |

**Đường ống (Cloudflare Tunnel) giải quyết bằng cách đảo chiều:** `cloudflared` trên PC **gọi ra** Cloudflare, giữ đường mở và báo "ai tìm tên miền này thì chuyển vào đây". PC phải luôn chạy `cloudflared` (launcher tự bật).

→ **Cả PC lẫn ESP đều chỉ gọi ra.** Cloudflare nối hai đường lại thành một ống thông suốt.

**Sửa hai hiểu nhầm hay gặp:**
- Cloudflare **không cất dữ liệu chờ ESP tới hỏi**. ESP giữ WebSocket mở liên tục; tin PC gửi được Cloudflare **chuyển ngay** (vài chục mili-giây).
- ESP **chỉ báo về PC**, không báo thẳng lên điện thoại. PC là bộ não (kiểm PIN, khóa chuyển động, nhật ký), rồi PC gửi trạng thái xuống điện thoại.

```
Bấm lệnh:   Điện thoại → CF → ống → PC (kiểm, quyết định) → ống → CF → ESP → UART → MKS
Trạng thái: MKS → ESP → CF → ống → PC (cập nhật, ghi nhật ký) → ống → CF → điện thoại (SSE)
```

## 3. Ba giao thức

| | Cách chạy | Ví dụ đời thường | Dùng ở đâu |
|---|---|---|---|
| **HTTP** | Hỏi một lần → máy chủ làm → trả một lần → xong | Gửi thư, chờ thư trả lời | Bấm lệnh (jog, Chạy, Dừng), nạp tệp, đổi cài đặt, tải trang |
| **SSE** | Hỏi **một lần**, máy chủ giữ kết nối và có gì mới thì gửi xuống. **Một chiều** | Đài phát thanh | Trạng thái + nhật ký lên điện thoại (`/api/events`) |
| **WebSocket** | Hỏi một lần để mở; từ đó **bên nào có gì thì gửi**, hai chiều, **cùng lúc** được, không chờ lượt | Bộ đàm nói được cùng lúc | ESP32-S3 ↔ PC (`/api/device/ws`) |

- SSE và WebSocket đều **bắt đầu bằng một lần hỏi HTTP**. SSE vẫn là HTTP (câu trả lời kéo dài mãi); WebSocket dùng lần hỏi đó để chuyển sang giao thức khác.
- Ngoài ba loại trên: **telnet** tới mạch (kết nối TCP thô, hai chiều) và **UART** giữa ESP và MKS (dây nối thẳng).
- Vì sao điện thoại dùng SSE, ESP dùng WebSocket: điện thoại chủ yếu **nghe** trạng thái, lệnh bấm thưa nên dùng `POST` riêng là đủ; SSE tự nối lại khi rớt sóng. ESP phải **nói và nghe liên tục** (gói G-code xuống, trạng thái 10 lần/giây lên) nên cần hai chiều.

### Vòng lặp và "đánh thức"
Cả hai bên đều có vòng lặp do mình viết; thư viện chỉ lo phần byte, khung tin, mã hóa.

| Vòng lặp | Chỗ | Chờ gì |
|---|---|---|
| SSE gửi trạng thái | `backend/app/api/events.py` | **Chuông** "có trạng thái mới" hoặc tối đa 0,1 s |
| WebSocket nhận / gửi | `backend/app/api/device.py` (hai vòng: nhận, `_writer` gửi) | Tin từ ESP / hàng đợi có tin |
| Gom dòng G-code, `ping` | `backend/app/links/esp_link.py` `_loop` | 20 ms hoặc có dòng mới |
| Trên ESP | `esp/esp.ino` `loop()` | Chạy liên tục |

**Chuông SSE** (từ 27/11, commit `5891ef9`): có dòng mới từ máy → `machine.py` `_notify_change()` → bật cờ `wake` của mỗi luồng SSE → luồng dậy gửi ngay. Trước: ngủ đúng 0,1 s rồi mới nhìn (chờ trung bình ~32 ms); nay ~1,3 ms. SSE chỉ **gửi** khi trạng thái đổi, hoặc mỗi 2 s một lần (nhịp tim để Cloudflare không cắt vì im lặng).

## 4. Chứng chỉ

**Mã hóa chỉ giấu nội dung, chưa chứng minh bên kia là ai.** Chứng chỉ giống **căn cước**:

| Ngoài đời | Trong TLS (https / wss) |
|---|---|
| Căn cước ghi tên bạn | Chứng chỉ ghi tên miền |
| Công an cấp, có con dấu | Let's Encrypt cấp, có chữ ký số |
| Biết mẫu dấu thật để đối chiếu | Thiết bị có sẵn **chứng chỉ gốc** để đối chiếu chữ ký |
| Dấu thật + đúng người cần gặp | Chữ ký nối về gốc tin cậy + tên miền khớp |

**Chuỗi chứng chỉ** của tên miền (đọc 28/11 bằng `openssl s_client -showcerts`):
```
ISRG Root X2 (gốc; ISRG Root X1 ký chéo cho nó)
  └─ Root YE
       └─ YE2 (Let's Encrypt)
            └─ chứng chỉ tên miền (hạn 22/02/2027, Cloudflare tự gia hạn)
```

| Đoạn | Chứng chỉ | Tình trạng |
|---|---|---|
| Điện thoại / ESP ↔ Cloudflare | Chứng chỉ tên miền (Let's Encrypt) | ✅ |
| Cloudflare ↔ cloudflared | Giấy tờ riêng của đường ống (`data/cloudflared/`, không lên Git) | ✅ |
| cloudflared ↔ phần mềm (cùng PC) | Không cần | — |

**Vì sao ESP phải tự kiểm:** trình duyệt luôn kiểm và hiện cảnh báo đỏ; ESP không có ai nhìn cảnh báo. Không kiểm thì kẻ phát Wi-Fi giả / chen giữa mạng giả làm máy chủ được: lấy **chìa khóa thiết bị**, và tệ hơn **gửi G-code xuống ESP → máy vẽ chạy theo lệnh người lạ**.

**Đã làm 28/11:** `esp/chung_chi.h` chứa 4 gốc công khai lấy từ kho Windows (ISRG X1, X2, SSL.com RSA, ECC), sinh bằng `esp\build.ps1 -Certs`; `esp.ino` dùng `beginSslWithCA`. Kiểm bằng openssl: tên miền thật → `0 (ok)`, giả tên miền khác → `62 (hostname mismatch)`. Lõi Arduino 2.0.17 không so ngày hết hạn nên ESP không cần lấy giờ qua mạng.
**Rủi ro:** Cloudflare đổi hãng cấp sang Google Trust Services thì ESP từ chối nối (log `[ws] disconnected` lặp mãi). Sửa: thêm gốc GTS vào `chung_chi.h`, nạp lại.

**Cổng 443:** "cửa" chuẩn của mọi `https` / `wss`. Cloudflare mở 443 cho tên miền; ESP đi cửa này (`SERVER_PORT 443` trong `bi_mat.h`). Cloudflare chuyển vào PC ở cổng 8000.

## 5. Số đo trễ (28/11, chỉ lệnh đọc `$G` / `?`, 20 lần, không hỏng)

| Đường | Đi–về giữa | Lâu nhất | Ghi chú |
|---|---|---|---|
| USB (COM5) | 9 ms | 9,5 ms | đều nhất |
| Telnet (Wi-Fi điểm phát điện thoại) | 16 ms | 85 ms | `$WiFi/PsMode=None` (đã nhanh nhất) |
| Cloudflare (`GET /api/status`, đo từ PC) | 130 ms | 142 ms | lần đầu mở kết nối 455 ms |

- Trễ telnet so với USB là giới hạn của Wi-Fi, không bao giờ bằng dây.
- Jog / bấm nút: 7 ms chênh không cảm nhận được. **Đẩy G-code từng dòng chờ `ok`** thì chênh nhiều hơn (USB ~110 dòng/s, telnet ~48 dòng/s) → đường ESP không đẩy từng dòng qua mạng mà để **ESP giữ kho** và tự đẩy tại chỗ.
- Tunnel chỉ nằm ở đoạn trình duyệt ↔ máy chủ (bấm và xem); với USB / telnet nó không làm chậm việc đẩy dòng.

## 6. Luật của FluidNC cần nhớ (đọc mã 4.1.1, thử một phần trên mạch 28/11)
- **Ký tự tức thời** `?` `!` `~` Ctrl-X (`0x18`) được mạch xử lý ngay khi byte tới, từ **cổng nào cũng được**, không xếp hàng. Thử 28/11: Reset qua telnet khi đang chạy → dừng ngay (Alarm 3, `ERROR 113`), cần `$X` + Home lại.
- Đang chạy một việc thì lệnh từ **cổng khác** (G-code, lệnh ghi, WebUI) bị **lỗi 120** "Another interface is busy"; đọc flash bị chặn khi máy không Idle. → ESP phải là cổng **sở hữu** việc đang chạy; WebUI lúc đó không mở được là bình thường.
- Nút Reset chỉ dừng máy; tác vụ trong phần mềm vẫn còn tới khi bấm **Hủy tác vụ**.

## 7. ESP32-S3: Arduino, lõi, PlatformIO

| Khái niệm | Lời thường |
|---|---|
| Hãng Arduino | Công ty Ý làm bo Uno, Nano… (chip Microchip) |
| **Cách viết Arduino** | Bộ tên hàm chung mở mã nguồn (`setup`, `loop`, `Serial`, `millis`). Hãng nào cũng viết lại được cho chip mình |
| **ESP-IDF** | Bộ mã gốc của Espressif (C, FreeRTOS). Viết dài, chỉnh sâu |
| **Lõi Arduino cho ESP32** | Espressif xây **trên** ESP-IDF theo khung Arduino → viết ngắn (`WiFi.begin`). Không nằm sẵn trong chip: được **biên dịch cùng** mã của mình thành một `firmware.bin` |
| Ngôn ngữ | C++ (Arduino dùng lớp như `Serial.begin`) |

Đổi sang `framework = espidf` được nhưng phải viết lại gần hết `esp.ino` (300 → 600–800 dòng). Giữ Arduino cho tới khi chạy ổn với máy thật.

**PlatformIO** (máy đã có 6.2.0; không cần Arduino IDE / arduino-cli):
- `esp/platformio.ini` là **tờ ghi chú cho công cụ biên dịch** (bo nào, PSRAM, flash, thư viện), không phải mã, không nạp vào chip.
- Bo `esp32-s3-devkitc-1` mặc định là bản **không PSRAM, flash 8 MB** → tự thêm `memory_type = qio_opi`, `-DBOARD_HAS_PSRAM`, `flash_size = 16MB` cho bản **N16R8** (N16 = flash 16 MB, R8 = PSRAM 8 MB octal). Log phải có `PSRAM yes`.
- Biên dịch 28/11: `SUCCESS`, RAM 14,4 %, flash 13,5 %.

| Lệnh PlatformIO | Làm gì | Đụng ESP |
|---|---|---|
| Build / `pio run -d esp` | Biên dịch | không |
| Upload / `-t upload --upload-port COMx` | Biên dịch + nạp | **ghi flash ESP** |
| Monitor / `pio device monitor -d esp -p COMx` | Xem log | đọc |
| Clean / Full Clean | Xóa tệp biên dịch | không |
| Program Size | RAM / flash chiếm bao nhiêu | không |
| Erase Flash | **Xóa trắng flash ESP** | xóa |
| Filesystem Image (3 lệnh) | Ảnh hệ tệp | không dùng |

**Cảnh báo:** khi nạp ESP mà cáp mạch MKS (`COM5`, CH340) cũng cắm, phải ghi rõ cổng của ESP, nếu không Upload có thể ghi đè FluidNC.

**Thư mục build** (`esp/.pio/build/esp32s3/`, 48 MB, không lên Git, xóa được): `.o` / `.a` = mã đã dịch từng phần (của mình, lõi, thư viện); `firmware.elf` 15 MB = chương trình đủ kèm chú thích tra lỗi; `firmware.map` = bản đồ địa chỉ; **chỉ 3 tệp nạp xuống chip**: `bootloader.bin`, `partitions.bin`, `firmware.bin` (~0,9 MB).

**Baud ESP ↔ MKS:** giữ 115200 (chở ~400 dòng/s, gấp ~4 lần USB chờ `ok`). Tăng phải sửa **cả hai đầu** (`uart1: baud` trên MKS + `MKS_BAUD` trong `esp.ino`); chỉ tăng khi đo thấy khựng mà kho ESP vẫn đầy. `monitor_speed` chỉ là tốc độ xem log, không liên quan.
