# P01 — ESP32-S3 làm cầu nối máy chủ ↔ mạch MKS (chuẩn bị)

> **Ngày tạo:** 27/11/2026 · **Cập nhật:** 29/11/2026
> Tạo 27/11/2026. Trạng thái: ~~⏳ **đã chuẩn bị** (đọc sơ đồ mạch, đọc mã FluidNC, mô phỏng trễ). **Chưa mua mạch, chưa có dòng mã ESP nào, chưa ghi gì xuống MKS.**~~ → 🟡 **29/11/2026: đã mua ESP32-S3 N16R8, đã viết mã ESP, đã nạp và chạy trên chip thật** (fw 0.2); còn nút dừng cứng, trang cài Wi-Fi, thử C12 (Tiếp tục sau tự dừng).
> Quyết định gốc: `docs/08_QUYET_DINH_THIET_KE.md` P52. Tài liệu chính: `docs/07_MANG_KET_NOI_TRIEN_KHAI.md` mục 4 (số đo trễ), mục 13 (thiết kế).

## 0. Thông số đã chốt (29/11/2026)

| Thông số | Giá trị | Đơn vị | Nguồn | Ngày |
|---|---|---|---|---|
| Kho dòng trên ESP | 5000 | dòng | `esp/esp.ino:33` `STORE_LINES` | 27/11 |
| Nạp trước | 2000 | dòng | `esp/esp.ino:35` `PREFILL_LINES` | 27/11 |
| Cỡ gói | 200 | dòng | `backend/app/links/esp_link.py:37` `CHUNK_LINES` | 28/11 |
| Hỏi `?` | 100 | ms | `esp/esp.ino:37` `POLL_MS` | 27/11 |
| Tự dừng khi mất máy chủ | 6 | s | `esp/esp.ino:40` `SERVER_LOST_MS` | 29/11 |
| Heartbeat WebSocket (ping / chờ pong) | 10 / 8 | s | `esp/esp.ino:41-42` `HB_PING_MS` / `HB_PONG_MS` | 29/11 |
| ESP coi là mất tin | 8 | s | `esp_link.py:44` `LINK_SILENT_S` | 29/11 |
| Chờ ESP nối lại (máy rảnh) | 25 | s | `esp_link.py:42` `RECONNECT_GRACE_S` | 29/11 |
| UART ESP ↔ MKS | 115200 | baud | `esp/esp.ino:31` `MKS_BAUD` | 27/11 |
| Chân UART | GPIO17 TX, GPIO18 RX | — | `esp/esp.ino:29-30` | 27/11 |
| Chân EXP2 | IO19 = RX của MKS, IO23 = TX của MKS, GND chung | — | đo 28/11 (mục 2.1a) | 28/11 |
| Nút tạm dừng cứng | `gpio.34:low` | — | `config.yaml` mục `control:` | 27/11 |
| Nguồn ESP | Mini560 5 V, chung GND | V | chủ dự án | 27/11 |

## 0.1 Kết quả đã làm

| Ngày | Việc | Kết quả |
|---|---|---|
| 27/11 | Đọc sơ đồ MKS, đọc mã FluidNC, mô phỏng trễ | ✅ |
| 28/11 | Đo chân EXP2 bằng đồng hồ | ✅ IO23 không trở kéo, RESET 5,5 kΩ, GND thông, 3V3 = 3,3 V |
| 28/11 | Viết mã ESP (Arduino + PlatformIO), biên dịch | ✅ 43 s, RAM 14,4 %, flash 13,4 % |
| 29/11 | Nạp và chạy trên chip thật | ✅ vẽ hết tệp 1348 dòng; tắt máy chủ → tự `!` |
| 29/11 | Sửa ngưỡng: 2 → 6 s, thêm `RECONNECT_GRACE_S` 25 s, tách hai lõi | ✅ |

## 1. Mục tiêu
Máy chủ (PC nhà, sau này server cloud) chạy phần mềm như hiện nay. Quanh máy vẽ chỉ có **một ESP32-S3 N16R8**: tự gọi ra tên miền (WebSocket bảo mật) qua Cloudflare, nhận G-code theo gói, giữ trong kho, tự gửi từng dòng xuống MKS qua dây UART. USB, Wi-Fi telnet và điểm phát dự phòng của MKS **giữ nguyên** (thêm một phương pháp, không thay). Nút dừng cứng nối **thẳng MKS**, không qua ESP.

## 2. Phần cứng (chủ dự án báo 27/11/2026 + đọc sơ đồ `MKS DLC32 V2.1_003 SCH.pdf`)
**Đang dùng** (chủ dự án): 2 khe driver X, Y; chân **S của cổng TTL** (= `gpio.32`, nhãn `LC` trên sơ đồ trang 2: servo bút, khớp `output_pin: gpio.32` trong cấu hình); 2 cổng endstop X, Y (`gpio.36`, `gpio.35`). Driver chạy qua I2S (`gpio.16, 17, 21`). Còn lại trống. Cấu hình máy (bản sao 29/10 trong `data/config_backups`) để trống `spi`, `sdcard`, `control`.
**Nguồn ESP32-S3:** mạch hạ áp **Mini560 5 V** riêng (chủ dự án đã đặt). Bắt buộc **nối chung GND** với MKS. **Không** nối 5 V / 3V3 giữa hai mạch.

### 2.1 Chân còn trống có ra đầu cắm (đọc sơ đồ, CHƯA đo bằng đồng hồ)
| Đầu cắm (chân) | Nhãn sơ đồ | GPIO của MKS | Đặc điểm (sơ đồ) | Đề xuất |
|---|---|---|---|---|
| **EXP2 (6)** | LCD_MOSI | **IO23** | nối thẳng ESP32 | **TX của MKS** → RX của ESP32-S3 |
| **EXP2 (1)** | LCD_MISO | **IO19** | nối thẳng ESP32 | **RX của MKS** ← TX của ESP32-S3 |
| **EXP2 (9)** | GND | | | **GND chung** |
| EXP2 (2) | LCD_SCK | IO18 | nối thẳng ESP32 | dự phòng: nút Chạy tiếp (`gpio.18:low:pu`) |
| EXP2 (8) | RESET | EN | nối chân reset ESP32 | **KHÔNG đụng** (chạm GND là reset mạch) |
| EXP2 (10) | +3V3 | | nguồn 3,3 V của MKS | không dùng (ESP32-S3 có nguồn riêng) |
| EXP1 (8) | LCD_RS | IO33 | trông như nối thẳng (chưa chắc) | dự phòng |
| EXP1 (3, 4, 5, 7) | LCD_EN / RST / TOUCH_CS / CS | IO5 / 27 / 26 / 25 | đi qua IC đệm một chiều U7, U8 (chỉ **ra**) | **không** dùng làm RX; IO5 là chân khởi động |
| EXP1 (1) | BEEPER | — | ra từ IC dịch 74HC595 (QH), không phải GPIO | không dùng |
| EXP1 (10) | +5V | | | không dùng |
| J2 "I2C" (3, 4) | I2C_SDA / I2C_SCL | IO0 / IO4 | nối thẳng; **IO0 là chân khởi động** (kéo lên R4) | phương án UART thứ hai nếu EXP2 hỏng; tránh để IO0 bị kéo xuống lúc bật nguồn |
| J11 (Z-endstop) | Z- | **IO34** | **chỉ vào**; kéo lên 3V3 (R20) + lọc RC (R23, C19) | **nút Tạm dừng**: `feed_hold_pin: gpio.34:low` (nút nối chân tín hiệu với GND) |
| J12 (Probe) | Probe | IO22 | kéo lên (R24) + điện trở nối tiếp + diode kẹp | **cảm biến bút** (kế hoạch, docs/09 mục 3.1); hoặc nút Chạy tiếp nếu chưa làm cảm biến |

Không dùng chân endstop / probe làm UART: có tụ lọc RC làm méo cạnh xung ở 115200 baud.

### 2.1a Kết quả đo bằng đồng hồ (28/11/2026, chủ dự án đo)

Đo trên bo thật, chọn chân **theo nhãn** trên sơ đồ (chưa xác nhận số chân 1→10 in trên bo):

| Phép đo (mất điện) | Kết quả | Kết luận |
|---|---|---|
| IO23 ↔ 3V3 | **0,6 MΩ** | không có trở kéo → chân GPIO thường, không phải RESET ✅ |
| RESET ↔ 3V3 | **5,5 kΩ** | trở kéo lên của chân EN → chân cạnh 3V3 đúng là RESET ✅ (không chạm) |
| IO23 ↔ GND, IO19 ↔ GND | không thông (> 100 kΩ) | không chập, không tụ lớn ✅ |
| IO23 ↔ IO19 | hở | hai chân không dính nhau ✅ |
| 3V3 ↔ GND | không thông | nguồn 3,3 V không chập ✅ |

| Phép đo (có 12 V, máy đứng yên) | Kết quả | Kết luận |
|---|---|---|
| 3V3 ↔ GND | 3,3 V | mức logic 3,3 V ✅ |
| IO23, IO19 ↔ GND, **chưa khai `uart1`** | **≈ 0,135 V** | chân chưa được gán nhiệm vụ nên **lơ lửng** — số này không dùng để kết luận; phải khai `uart1` rồi khởi động lại, khi đó TX phải ~3,3 V |

**Còn phải đo:** IO23 có lên **3,3 V** sau khi khai `uart1` (xác nhận đúng là TX của mạch); đầu nào là chân 1 trên bo; J11 (IO34) đủ kéo lên.

**Vị trí chân EXP2 trên bo (29/11, đối chiếu 2 ảnh nhãn chủ dự án gửi với bảng mục 2.1, chưa đo lại):** hai hàng 5 chân. Hàng trên từ trái: GND (9) · NC (7) · NC (5) · IO39 (3) · **IO19 (1)**. Hàng dưới từ trái: 3V3 (10) · RESET (8) · **IO23 (6)** · NC (4) · IO18 (2). Khớp số đo 28/11: chân cạnh RESET đo 3,3 V là IO23. Nối: ESP GPIO17 → IO19 (góc trên phải), ESP GPIO18 ← IO23 (giữa hàng dưới), GND ↔ góc trên trái. **IO18 của MKS (góc dưới phải) không dùng**, dù trùng số với GPIO18 của ESP.

**Bước đo TX (28/11, chuẩn bị bởi AI, chủ dự án nạp):**
- Bản cấu hình đang chạy trên mạch đã được tải về và sao lưu ở `data/config_backups/20261128-1657_tu-mach_ConfigNCKH-16.yaml`.
- Bản sửa chỉ thêm **4 dòng `uart1`** (đặt trước `spi:`), còn lại giữ nguyên.
- **Chưa thêm `uart_channel1`.** Lý do: FluidNC bật mọi `uartN` ngay khi khởi động, dù có kênh hay không (`Main.cpp` dòng 70–71: `config->_uarts[i]->begin()`). Vì vậy chân TX đã lên mức nghỉ 3,3 V mà chưa cần kênh. Khi chưa có kênh, nhiễu trên chân RX đang để hở cũng không bị mạch hiểu thành lệnh.
- Khi nào đấu ESP thì mới thêm `uart_channel1`.
- **Số đo sau khi nạp `uart1` (28/11, chủ dự án đo):** IO23 = **3,3 V** (đúng là TX, khai báo chạy). IO19 = **≈ 0,13 V**, không đổi so với trước khi khai. IO19 là chân **nhận**: không ai kéo nó thì đồng hồ chỉ thấy số lơ lửng, không phải lỗi. Mã `Uart.cpp:131-145` chỉ gán chân cho UART, không thấy dòng nào bật điện trở kéo lên; **chưa kiểm** ESP-IDF bên dưới có tự bật hay không (số đo cho thấy chưa). Khi ESP32-S3 nối vào và TX của nó (nghỉ ở mức cao) nối tới IO19 thì chân này lên 3,3 V; lúc đó đo lại. Nếu ESP chưa cắm mà muốn chặn nhiễu, thêm điện trở kéo lên ~10 kΩ từ IO19 lên 3V3 (chưa làm).
- Cùng lúc đó, WebUI trên flash là bản gốc cũ (giải nén ra 439 868 B, chưa có 3 nút bút). Sao lưu ở `data/backup/20261128-1657_tu-mach_index.html.gz`.

### 2.2 Đấu dây đề xuất (chưa đấu)
```
ESP32-S3 TX  ──► EXP2 chân 1 (IO19, RX của MKS)
ESP32-S3 RX  ◄── EXP2 chân 6 (IO23, TX của MKS)
ESP32-S3 GND ─── EXP2 chân 9 (GND)  ── GND của Mini560
Mini560 5V   ──► chân 5V của ESP32-S3       (không nối gì sang 5V / 3V3 của MKS)
Nút Tạm dừng: J11 chân tín hiệu (IO34) ── nút ── GND của J11
```
Chân UART phía ESP32-S3: đề xuất **GPIO17 (TX), GPIO18 (RX)**. **Sửa 29/11:** đây *không* phải chân mặc định của S3. Lõi Arduino 2.0.17 đặt UART1 mặc định của S3 là RX 15 / TX 16 (`HardwareSerial.h:146-159`); 17 / 18 là mặc định của S2. `esp.ino` truyền chân rõ ràng ở `MKS.begin(..., MKS_RX_PIN, MKS_TX_PIN)` nên chân nào cũng dùng được. Bo mua về (ảnh 29/11, module ghi `ESP32-S3-N16R8`) có chân 17, 18 ở hàng trái, cạnh 16 và 8; đèn RGB ở GPIO48 (`variants/esp32s3/pins_arduino.h:13`). ESP32-S3 định tuyến UART qua ma trận GPIO nên đổi được; **tránh** GPIO0, 3, 45, 46 (khởi động), 19, 20 (USB), 26–37 (flash / PSRAM octal của bản N16R8), 43, 44 (cổng log), 48 (đèn RGB) — **chưa kiểm chứng trên bo** (mới đọc mã lõi và tài liệu, chưa đo từng chân). Kiểm sơ đồ bo ESP32-S3 thật trước khi đấu.

### 2.3 Cấu hình MKS cần thêm (đề xuất; **chủ dự án tự ghi xuống mạch**, sao lưu trước)
Khóa đã kiểm trong mã FluidNC ở `D:\FluidNC-4.1.1` (`Uart.cpp`, `UartChannel.h`, `Control.cpp`, `MachineConfig.cpp` dòng 60–61), chưa thử trên mạch:
```yaml
uart1:
  txd_pin: gpio.23
  rxd_pin: gpio.19
  baud: 115200          # mặc định 115200; mode mặc định 8N1
uart_channel1:
  uart_num: 1           # report_interval_ms mặc định tắt: máy chủ tự hỏi `?` như hiện nay
control:
  feed_hold_pin: gpio.34:low
  # cycle_start_pin: gpio.18:low:pu   (nếu dùng nút Chạy tiếp)
```
**Thẻ SD (28/11): mạch "không nhận thẻ" vì cấu hình để `spi` và `sdcard` là `NO_PIN`, chưa chắc do thẻ.** Cấu hình mẫu chính thức cho MKS DLC32 V2.1 (`bdring/fluidnc-config-files`, `official/MKS_DLC32_21_XYZ.yaml`; nhật ký khởi động trong issue bdring/FluidNC #751 in ra đúng các chân này) khai:
```yaml
spi:
  miso_pin: gpio.12
  mosi_pin: gpio.13
  sck_pin: gpio.14
sdcard:
  cs_pin: gpio.15
  card_detect_pin: gpio.39
```
**Kết quả thử 28/11 (chủ dự án, thẻ 32 GB, cấu hình đã khai chân như trên):** `sdmmc_card_init failed code 0x106` → `SD card is inaccessible: ESP_ERR_NOT_SUPPORTED` → `error:60` → `Failed to mount device`. Nghĩa: **chân và khe thẻ đã chạy** (firmware tới được bước khởi tạo thẻ); thẻ hoặc driver từ chối ở bước khởi tạo. 0x106 = `ESP_ERR_NOT_SUPPORTED`. Nguồn ngoài (chưa kiểm trực tiếp trên mạch): có thẻ trả "lệnh không hợp lệ" cho CMD59 (bật CRC) làm ESP-IDF bỏ cả việc gắn thẻ dù thẻ không hỏng (FujiNet issue #1625); FluidNC issue #677 ghi thẻ cũ từng chạy rồi báo 0x106 sau khi cập nhật firmware. Cập nhật 28/11: thẻ là **SanDisk Ultra 32 GB mới mua** (khả năng hỏng thấp). Kết quả tìm kiếm cho thấy đây là lỗi tương thích đã biết của ESP-IDF ở đường SPI: espressif/esp-idf issue #15450 ("Failed to initialize the card with 0x106, but 64gb OK") nói thẻ cùng lô có cái lỗi 0x106 có cái chạy, và Espressif ghi đã có bản vá nháp cho riêng lỗi CMD59. Nghĩa là **thẻ tốt vẫn có thể bị từ chối**, mua thẻ khác là đánh cược (chưa có nguồn nào chỉ ra loại chắc chắn chạy). Không sửa được bằng cấu hình hay lệnh (không sửa firmware). Quyết định tạm: **không mua thêm thẻ**; kế hoạch ESP32-S3 (16 MB flash, "ESP giữ dữ liệu") đã thay vai trò thẻ nhớ.

Chưa thử trên mạch của mình; chân 12–15, 39 chưa bị khai ở chỗ nào khác trong cấu hình hiện tại. Thẻ nên là loại SDHC ≤ 32 GB định dạng **FAT32** (thẻ lớn hơn 32 GB thường là exFAT, FluidNC không đọc).

Cổng phụ vào cùng danh sách kênh với USB (`UartChannel.cpp` dòng 36): nhận G-code và ký tự tức thời như USB. **Mạch nhận lệnh từ mọi cổng cùng lúc** (USB, telnet, WebUI, UART phụ): đang vẽ qua ESP thì không bấm WebUI.

## 3. Phần mềm: hướng đã chốt (chủ dự án 27/11: "ESP giữ dữ liệu, tải dần")
**Chạy tệp nằm trên mạch thì vẫn xem và dừng được (đọc mã FluidNC 4.1.1, 28/11, chưa thử trên mạch):**
- `$LocalFS/Run=<tệp>` đưa tệp vào hàng việc nhúng của chính mạch (`FileCommands.cpp:256-286`, `Job::nest`). Mạch tự đọc từng dòng, **không cần máy chủ hay ESP đẩy**; cổng nào gửi lệnh chạy chỉ là cổng nhận kết quả.
- **Xem trạng thái:** `?` từ bất kỳ cổng nào vẫn trả được. Khi đang chạy tệp, báo cáo có thêm trường `SD:<phần trăm>,<đường dẫn>` (`InputFile.cpp:92-94`; nhãn "SD" dùng chung cả tệp flash). Máy chủ đọc trường này làm thanh tiến trình.
- **Dừng:** ký tự tức thời `!` (giữ), `~` (tiếp tục), `0x18` (Reset mềm) từ **bất kỳ cổng nào** có hiệu lực ngay, không đi qua hàng việc. Reset hủy việc đang chạy (`Protocol.cpp:1186-1197`, `Job::abort`).
- **Thử trên mạch 28/11 (chủ dự án):** `$LocalFS/Run=` từ WebUI chạy được. Trong lúc chạy, kể cả tạm dừng, các lệnh hỏi IP, đọc flash và mở trang WebUI đều không được. Đọc mã: lệnh tệp (`FileCommands.cpp:65, 100, 181, 204`) trả lỗi `IdleError` khi máy không ở Idle / Alarm, nên **đọc flash bị chặn là theo thiết kế**. Lệnh hỏi IP và việc không mở được WebUI thì **chưa tìm ra nguyên nhân** (chưa kiểm chứng). Ký tự tức thời (`?`, `!`, `~`, `0x18`) đi đường khác, xử lý ngay khi byte tới, không xếp hàng cùng lệnh (`Channel.cpp:368-403`), nên các lệnh bị chặn **chưa nói gì** về `0x18`. Cách thử: mở sẵn WebUI (hoặc phần mềm mình ở chế độ telnet) **trước** khi chạy tệp, bút nâng lên, rồi bấm Reset khi đang chạy.
- **Kết quả 28/11 (chủ dự án): Reset từ phần mềm mình qua telnet khi đang chạy → máy dừng ngay.** Trạng thái Alarm, "Reset khi đang chạy (3)", `ERROR 113` (= `Reset`, `Error.h:76`), vị trí còn giữ (X 39,631 / Y 147,669) nhưng cần Mở khóa ($X) và Home lại (`must_home: true`). Sau khi dừng, mở WebUI được lại.
- **Vì sao đang chạy thì WebUI bị chặn (đọc mã, chưa đo):** `execute_line` (`ProcessSettings.cpp:1351-1366`). Khi có việc đang chạy trên một cổng, mọi dòng từ cổng **khác** mà "cần ngữ cảnh giao thức" (gcode, lệnh ghi, `[ESPxxx]` lạ, tức lệnh mở đầu của WebUI) bị trả **lỗi 120 `AnotherInterfaceBusy`**; chỉ lệnh đọc không tác dụng phụ mới chạy được. Ký tự tức thời (`?`, `!`, `~`, `0x18`) không qua đường này nên vẫn chạy (đúng với kết quả Reset ở trên). Khi hàng lệnh đầy (`cmd_queue_defer` thất bại) cổng khác cũng nhận lỗi 120. WebUI thấy lỗi 120 hiện hộp "Connection failed! is your FW correct?" (khớp ảnh chủ dự án). Đây là hành vi của firmware 4.1.1, không đổi được bằng cấu hình.
- **Hệ quả cho ESP32-S3 (đọc mã, chưa thử):** cổng nào **sở hữu** việc đang chạy thì không bị chặn (`ProcessSettings.cpp:1355`: chỉ cổng khác `jc` mới bị lỗi 120). Nên ESP phải là cổng gửi `$LocalFS/Run=` hoặc tự đẩy G-code; WebUI / telnet của mạch lúc đó bị chặn (chấp nhận được). Nếu việc do cổng khác bắt đầu thì ESP chỉ còn `?`, `!`, `~`, `0x18`, nhưng bấy nhiêu là đủ xem trạng thái và dừng. Ký tự tức thời trên UART chỉ bị coi là thường trong đúng một trường hợp: `~` giữa chuỗi phím Delete khi bộ soạn dòng đang bật (`lineedit.cpp:350-358`).
- **Phần mềm mình:** nút Reset chỉ Reset mạch; tác vụ trong backend (`job.py`) vẫn còn cho tới khi bấm **Hủy tác vụ** (`machine.py:726`, chọn reset / soft / hard) hoặc mất kết nối (`job.py` chỉ `abort` ở `machine.py:191, 206`). Chưa kiểm tác vụ tự thất bại sau `RESPONSE_TIMEOUT_S` hay chờ mãi, và có nên cho Reset tự hủy tác vụ không (đổi hành vi, phải xem docs/08 trước).
- Hệ quả: đường tunnel và ESP chỉ cần mang `?`, `!`, `~`, `0x18` và một lệnh chạy; không phải đẩy từng dòng. Việc phải làm thêm ở phần mềm mình: tệp phải nạp lên flash trước (`views/boardfiles.js`), và mất hiển thị từng dòng như hiện nay (chỉ còn phần trăm).

**Số đo:** qua Cloudflare mỗi lượt ~0,13 s, có lần 1,16 s (docs/07 mục 4). **Mô phỏng** (`tools/mo_phong_gui_lenh.py`, mô hình, không phải số đo):

| Cách gửi (3000 dòng nét 0,5 mm, lý tưởng 11,2 s) | Trễ đo được | 4G giật (0,3 s, vọt 3 s, 8 %) |
|---|---|---|
| A. Từng dòng chờ `ok` qua mạng | 570 s, khựng mọi dòng | 1 888 s |
| B. Đếm ký tự qua mạng | 48 s, khựng 2 300 lần | 159 s |
| C. Kho ESP 5000 dòng, gói 1000, nạp trước 2000 | ~11,9 s, 0 khựng | 11,8–14,9 s, **0 khựng** (5 hạt) |

**Chốt (mô hình, đo lại khi có mạch):**
- ESP giữ **kho ≥ 5000 dòng** (~100 KB, để trong PSRAM 8 MB); máy chủ gửi ~~gói ~1000 dòng~~ → **đề xuất ~1000 dòng, thực tế 200 dòng** (`esp_link.py:37` `CHUNK_LINES`; 29/11); ESP **nạp trước ~2000 dòng** (hoặc cả bài nếu ngắn hơn) rồi mới bắt đầu.
- ESP gửi xuống MKS theo **đếm ký tự tại chỗ** (tổng byte chưa có `ok` ≤ bộ đệm nhận của MKS; mặc định kênh 256 byte, cổng UART phụ **chưa kiểm**: thử từ 128 byte cho an toàn).
- **Máy chủ quyết định, ESP thực hiện:** máy chủ giữ PIN, khóa chuyển động, nhật ký, quyết định chạy / dừng / chạy tiếp; ESP báo về số dòng đã được `ok` để máy chủ biết vị trí (dùng cho "Tiếp tục từ điểm dừng").
- **Ký tự tức thời** (`?` `!` `~` Ctrl-X) máy chủ gửi thì ESP chuyển **ngay**, không xếp sau kho. Ctrl-X: ESP **xóa kho**.
- **Mất kết nối với máy chủ quá N giây khi đang vẽ: ESP tự gửi `!`** (tạm dừng) xuống MKS. ~~N đề xuất 2 s (chưa chốt; ngắn hơn thì dừng oan khi mạng giật)~~ → **N = 6 s, chốt 29/11** (`SERVER_LOST_MS`, `esp.ino:40`); lý do: 4G 29/11 có lúc lặng 4–10 s, 2 s làm ESP dừng oan.
- Giữ kết nối liên tục (mở mới mất ~1,75 s, đo 27/11).

### 3.1 Giao thức máy chủ ↔ ESP (bản nháp, để bàn)
| Hướng | Tin | Nội dung |
|---|---|---|
| ESP → máy chủ | `hello` | mã thiết bị, chìa khóa (bí mật riêng, ở `data/`, không lên Git), phiên bản mã ESP, cỡ kho |
| máy chủ → ESP | `chunk` | mã tác vụ, số thứ tự dòng đầu, danh sách dòng |
| ESP → máy chủ | `ack` | mã tác vụ, đã `ok` tới dòng nào, kho còn trống bao nhiêu |
| máy chủ → ESP | `rt` | một ký tự tức thời (chuyển ngay) |
| ESP → máy chủ | `rx` | dòng mạch trả lời (`<...>` trạng thái, `ok`, `error:`, `ALARM:`, `[MSG:]`), chuyển nguyên văn để backend dùng lại `links/protocol.py` |
| máy chủ → ESP | `abort` | xóa kho, không gửi thêm |

Backend thêm một kiểu kết nối mới (vd `links/esp_link.py`, `kind="esp"`) cùng giao diện `BaseLink`, và một đường nhận WebSocket cho thiết bị (xác thực bằng chìa khóa thiết bị, **không** mở cho khách). `REAL_MODES` phải gồm `"esp"` (khóa chuyển động áp như USB).

### 3.2 Trạng thái lên điện thoại: trễ bao nhiêu, ai hỏi `?` (27/11, ước tính, chưa đo)
Hiện nay máy chủ hỏi `?` 10 lần/giây (`POLL_S = 0.1`, `backend/app/services/machine.py:79`). Từ 27/11 luồng SSE (`backend/app/api/events.py`) **đẩy ngay** khi có trạng thái / nhật ký mới (máy đánh thức luồng; trước đó chờ nhịp nhìn 0,1 s). Đo trên máy giả, PC i5-9400F: chờ trong máy chủ trước **32 ms** trung bình (lớn nhất 94), sau **1,3 ms** (lớn nhất 16 = bước đồng hồ Windows).

| Đường | Trạng thái tới điện thoại chậm (sau khi đẩy ngay) | Ghi chú |
|---|---|---|
| USB, máy chủ cạnh máy vẽ (hiện nay) | ~0,05–0,15 s | nhịp hỏi `?` 0,1 s là chính |
| Qua ESP, máy chủ ở nhà | ~0,15–0,3 s; lúc mạng vọt ~1 s | thêm 2 lượt Cloudflare (ESP → nhà, nhà → điện thoại) |
| Lệnh bấm trên web (jog, Tạm dừng) qua ESP | thêm ~0,15–0,2 s | vì thế **nút cứng nối thẳng MKS là bắt buộc** |

Ai hỏi trạng thái (chọn khi làm gói 5–6):

| Cách | Làm sao | Được | Mất |
|---|---|---|---|
| a. Máy chủ hỏi `?` qua mạng (như USB) | `rt "?"` mỗi 0,1 s | không đổi backend | mỗi `?` đi một lượt Internet; mạng giật thì trạng thái giật theo |
| b. **ESP tự hỏi `?` tại chỗ** (đề xuất) | ESP gửi `?` xuống UART mỗi 0,1 s, chuyển `<...>` lên máy chủ qua `rx` | trạng thái đều dù chiều xuống nghẽn; backend chỉ cần bỏ vòng hỏi khi `kind="esp"` | ESP phải lọc trùng nếu máy chủ cũng gửi `?` |
| c. MKS tự báo | `uart_channel1: report_interval_ms: 100` | ESP không cần hỏi | xem dưới |

Cách c, đọc mã FluidNC 4.1.1 (`UartChannel.h:68-79`, `Channel.cpp:242-300`): mặc định 0 (tắt); nhỏ nhất **50 ms**; ngoài nhịp đều còn báo **ngay** khi đổi trạng thái, đổi chân, bắt đầu / hết tác vụ; lúc đứng yên chỉ báo khi có thay đổi; **tự gửi thêm dòng `[GC:...]`** (chế độ G-code) khi đổi, nên ESP / `links/protocol.py` phải chịu được dòng không ai hỏi; bật mục này thì mạch **lặp lời chào đến khi thiết bị trả lời**, ESP phải đáp. Cách c ghi vào cấu hình mạch (chủ dự án ghi), nên thử b trước; c để dành nếu muốn ESP nhẹ hơn.

## 4. Các gói việc (theo thứ tự; mỗi gói hỏi chủ dự án trước khi làm)
| # | Gói | Ai | Kiểm chứng | Trạng thái |
|---|---|---|---|---|
| 1 | Đọc sơ đồ, chọn chân (mục 2) | Claude | bảng chân | ✅ 27/11 (chưa đo) |
| 2 | Mô phỏng trễ, chốt kho / gói / nạp trước (mục 3) | Claude | `tools/mo_phong_gui_lenh.py` + `tests/test_mo_phong_gui_lenh.py` | ✅ 27/11 (mô hình) |
| 3 | Đo bằng đồng hồ: IO19, IO23 không dính tụ / điện trở lạ; J11 đủ kéo lên | chủ dự án | ảnh + số | 🟡 28/11: IO23 / IO19 / GND / RESET xong (mục 2.1a); còn TX sau khi khai `uart1` và J11 |
| 4 | Mua ESP32-S3 N16R8; chụp sơ đồ chân bo mua về | chủ dự án | ảnh | ✅ 29/11 (đã mua, chạy thật; sơ đồ chân bo: `esp/README.md` mục "Bo ESP của chủ dự án") |
| 5 | ESP giả trong test + `links/esp_link.py` + `api/device.py` (`/api/device/ws`, chìa khóa `data/esp_key.txt`) + chọn chế độ ở Cài đặt | Claude | `backend/tests/test_esp_link.py` ~~11 bài~~ → **15 bài** (29/11): tác vụ chạy hết, cửa sổ nhỏ, lỗi đúng dòng, mất ESP, hủy xóa kho, `pong` khi chưa nối MKS, chìa khóa sai / đúng; `esp` thuộc `REAL_MODES` | ✅ 28/11 (ESP giả) · ✅ 29/11 chạy thật |
| 6 | Mã ESP32-S3 Arduino `esp/esp.ino`: Wi-Fi (trong `bi_mat.h`), WebSocket TLS, kho 5000 dòng PSRAM, nạp trước 2000 dòng / 300 ms, đếm ký tự 128 byte, tự hỏi `?` 0,1 s, tự `!` sau 6 s mất máy chủ, đèn RGB | Claude viết, chủ dự án nạp (`esp/build.ps1`) | thử theo `esp/README.md` (MKS **không lắp bút / nhấc bút**) | 🟡 28/11 viết xong, **biên dịch được** bằng PlatformIO (chủ dự án chạy; RAM 14,4 %, flash 13,4 %); ~~chưa nạp~~ → **đã nạp 29/11**; chưa có trang cài Wi-Fi; 28/11 **ESP xác minh chứng chỉ máy chủ** (`chung_chi.h`: ISRG X1/X2 + SSL.com, kiểm bằng openssl; chưa có gốc Google Trust Services); **29/11 nạp, chạy trên chip thật**, fw 0.2: tách hai lõi, `!` sau **6 s**, heartbeat 10 / 8 s, tối đa 3 mạng Wi-Fi (`WiFiMulti`), log `alive` (chi tiết `esp/README.md`); **fw 0.3 (29/11, biên dịch được cả hai chế độ, chưa nạp, chưa thử chip):** nhật ký sự kiện gửi lên máy chủ (`data\server-loi.txt`) + cổng cài Wi-Fi bằng điện thoại (`PORTAL_PASS`, NVS 3 mạng) + ngừng `ws.loop()` khi mất Wi-Fi |
| 7 | Thêm `uart1` / `uart_channel1` / `control` vào cấu hình MKS | chủ dự án ghi xuống mạch | `$CD` in ra có mục mới; `$I` ổn | 🟡 29/11 AI soạn `data/nap_mach_esp/ConfigFinal.yaml` (= bản trên mạch 28/11 17:07 + 2 dòng `uart_channel1: uart_num: 1`, CRLF, SD vẫn `NO_PIN`); ✅ 29/11 chủ dự án nạp; IO19 = 3,1 V khi ESP chạy; `$I` qua ESP ra `[VER:4.1 FluidNC v4.1.1 ...]` (`control` / nút cứng chưa thêm) |
| 8 | Đo thật: số dòng/giây, khựng (Biểu đồ + `log_read.py`), rút mạng giữa bản vẽ | chủ dự án | bài C7–C9 ở `docs/11` | 🟡 29/11 Wi-Fi nhà: tệp 1348 dòng hết 100 % (~1 ph 50 s), hàng đợi máy giữ 15 khối suốt bài (không khựng), trạng thái web trễ ~0,5–1 s; 4G điện thoại: TCP đứt ~1 lần/phút (`esp/README.md`); tắt backend giữa bài → ESP tự tạm dừng (đèn tím) ✅; **chưa thử rút Wi-Fi của ESP giữa bài** |

## 5. Xong khi
- Một bản vẽ thật chạy qua ESP32-S3 từ máy chủ ở xa, **không khựng** khi mạng thường, và **tự tạm dừng** khi rút mạng; "Tiếp tục từ điểm dừng" chạy được.
- Nút Tạm dừng cứng dừng máy dù mất mạng.
- USB và Wi-Fi telnet vẫn chạy như cũ; toàn bộ test qua.

## 6. Câu hỏi còn mở
- ✅ 28/11 chủ dự án duyệt viết mã gói 5–6 ("cứ thoải mái"); dùng **Arduino** (đề xuất, chủ dự án không phản đối). ESP32-S3 về khoảng 29/11, chủ dự án hàn dây và nạp.
- N (giây mất máy chủ thì tự `!`) và cỡ bộ đệm UART phụ của MKS: chốt sau khi đo.
- ✅ 28/11 Ai hỏi trạng thái `?`: **ESP tự hỏi tại chỗ** (cách b mục 3.2), máy chủ không gửi `?` khi `kind="esp"` (`EspLink.write_realtime` bỏ qua).
- Giao thức thực tế (28/11, khác bản nháp 3.1): thêm `begin` (đầu tác vụ), `ping` / `pong` (giữ liên lạc khi chưa nối MKS), `welcome`; `ack` gửi số dòng đã chạy cộng dồn; gói 200 dòng (giới hạn tin ~15 KB của thư viện WebSocket phía ESP, chưa kiểm). Nguồn chuẩn: docstring `backend/app/links/esp_link.py`.
- Máy chủ trả `ok` sớm khi dòng vào kho ESP (cửa sổ 4000 dòng), nên: tiến độ / điểm dừng dùng `job_executed` (số ESP báo), máy coi là còn chạy khi kho ESP còn dòng (`machine_state`), lỗi dòng tác vụ báo riêng (`err` → `JobRunner.on_link_error`).
- ✅ 28/11 **không dùng Cloudflare Access** (chủ dự án: để làm dự phòng sau cùng). ESP xác thực bằng chìa khóa thiết bị riêng ở `data/`.
