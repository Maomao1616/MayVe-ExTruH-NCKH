# 02 — Phần cứng và thông số máy

> Dành cho người đọc. Một nơi cho mọi con số của máy thật: linh kiện, cấu hình FluidNC, hành vi firmware đã kiểm, kết quả thử.
> Ký hiệu: ✅ đã xác nhận trên máy thật · ⚠ chưa đo / suy luận · ⏳ còn phải thử.
> Đổi một con số ở đây thì đổi cả chỗ tương ứng trong mã (cột "Trong phần mềm").

## 1. Sơ đồ khối phần cứng

```
Nguồn Mean Well 12 V 6 A ──┬──► MKS DLC32 V2.1 (ESP32, FluidNC v4.1.1) ◄── USB (CH340) ── máy chủ
                           │        ├─ driver TMC2209 #1 ──► động cơ NEMA17 (X)  ┐ khung CoreXY,
                           │        ├─ driver TMC2209 #2 ──► động cơ NEMA17 (Y)  ┘ đai GT2, puly 20 răng
                           │        ├─ gpio.32 (tín hiệu PWM 50 Hz) ──► servo nâng bút
                           │        ├─ gpio.36 ◄── công tắc hành trình X
                           │        └─ gpio.35 ◄── công tắc hành trình Y
                           └──► hạ áp XL4005 → 5,3 V ──► nguồn servo (GND nối chung với MKS)
```

## 2. Linh kiện

| Phần | Linh kiện | Ghi chú |
|---|---|---|
| Khung | **CoreXY**, mẫu Extruh pen plotter (Printables 734327); đủ 3 mẫu in + video lắp ráp ở [README](../README.md) mục *Phần cứng* | vùng làm việc **285 × 318 mm**, Z (nâng bút) **5 mm** |
| Cơ cấu bút | bút **hạ xuống giấy nhờ trọng lực**, servo chỉ **nâng** cụm bút | lực bút = trọng lượng cụm bút (muốn nét chắc hơn thì thêm khối nặng). Hạ chậm = đáp nhẹ, đỡ gãy ngòi |
| Servo | **JX PS-1109MG** 9 g, bánh răng kim loại, analog | 4,8–6 V; 0,12 s/60° ở 4,8 V, 0,10 s/60° ở 6 V (theo nơi bán) |
| Nguồn servo | hạ áp **XL4005**, đặt **5,3 V** (22/11/2026; trước ~5,9 V) | chủ dự án: 5,3 V servo trông ổn định hơn (chưa đo gợn áp). GND phải nối chung với MKS. Nên có tụ 470–1000 µF sát servo |
| Động cơ | 2 × **NEMA17 17HS4401** | ~1,5–1,7 A mỗi pha (nhà bán ghi không thống nhất ⚠) |
| Driver | 2 × **TMC2209**, điện trở đo **R100** (0,1 Ω), Vref **1,4 V** | Irms ≈ 0,766 × Vref ≈ **1,07 A** (đỉnh ≈ 1,5 A). Dải Vref cho phép 0,2–2,2 V |
| Truyền động | đai **GT2**, puly **20 răng**, vi bước **1/16** | 200 bước × 16 ÷ (20 răng × 2 mm) = **80 bước/mm** |
| Nguồn tổng | **Mean Well 12 V 6 A** (72 W) | MKS nhận 12–24 V |
| Bút vẽ tranh | **UM-100** (bút chính), Sakura; giấy **Ivory 250 g/m²** (từ 11/11/2026) | giấy thường: nét ~0,55 mm (mực loang, đo 03/11/2026). Giấy Ivory, 8000 mm/min (tờ hiệu chỉnh 12/11/2026): Sakura **0,45–0,5** mặt láng, **0,5–0,55** mặt nhám (phần mềm dùng 0,50); UB-155 **0,35–0,4** (dùng 0,38, đã dừng làm bút thường); UM-100 **~0,4** (dùng 0,40). **Marvy 0,2 đen (05/12, [P12](../worklogs/P12-hieu-chinh-but-marvy-02-05-12.md)):** giấy Ivory mặt bóng, nét đơn đo **0,45–0,46 mm**, gạch đặc **0,50–0,60 mm** *(một tờ, chưa tách ảnh hưởng giấy bóng với lực tì; tờ được sinh với ô Bút vẽ `0,40` — chủ dự án nhớ `0,2`, chưa xác nhận; không đổi `spec.PENS`)* . **Chưa đo nét thật:** Pentel 0,2, Marvy 0,2 vàng, vài bút ~0,3, một bút vàng 0,4; ghi chú cũ "không mua 0,2" không còn áp dụng |
| Bút viết chữ | **bút bi 0,5** | nét bi thường mảnh hơn cỡ bi ⚠ cần đo |
| Thêm được | ESP32-S3 (kit) | chưa có webcam |

## 3. Cấu hình FluidNC đang dùng

Tệp cấu hình trên mạch: `ConfigNCKH-16.yaml`. Sửa được ngay trên giao diện: Cài đặt → Cấu hình máy → Áp dụng (chỉ trong RAM) → Lưu vào mạch (sao lưu bản cũ về `data/config_backups/` trước).

| Thông số | Giá trị | Ghi chú |
|---|---|---|
| Bước / mm X, Y, Z (`$100 $101 $102`) | 80 / 80 / 100 | thước 100 mm vẽ ra đúng 100 mm ✅ |
| Hành trình (`$130 $131 $132`) | 285 / 318 / 5 mm | |
| Tốc độ tối đa X, Y (`$110 $111`) | 6000 mm/min; Z 3000 | |
| Gia tốc X / Y | **2700 mm/s²** (chốt 22/11/2026, chủ dự án: đỡ rung lắc, chậm hơn không đáng kể) | 600 → 2000 (03/11) → 3000 (12/11) → thử 2800 (18/11) → **2700** |
| `junction_deviation_mm` | **0,02** (chốt 22/11/2026) | 0,05 → 0,03 (17/11) → thử 0,01 (18/11) → **0,02**. Nhỏ → qua góc nhọn phải giảm tốc mạnh (vì vậy zigzag quay đầu bằng nửa vòng tròn). Phần mềm ước tính thời gian theo 2700 / 0,02 (`gcode.py` `EST_*`, `config.js`) |
| `planner_blocks` | 16 | hàng đợi chuyển động |
| `arc_tolerance_mm` | 0,002 | |
| Servo Z | `gpio.32`, 50 Hz, xung 1350–1950 µs | Z 0–5 mm ↔ ~54° ⚠ suy luận |
| Công tắc hành trình | X `gpio.36`, Y `gpio.35`, mức `:high` (giữ = kích) | ✅ không đảo nhãn |
| `must_home` | true | khởi động lên Alarm (mục 5) |
| Chân có thể còn trống | `gpio.34` (đầu Z-limit, chỉ đọc), `gpio.22` (đầu probe), `gpio.33` | ⚠ dò lại sơ đồ mạch trước khi nối |
| Wi-Fi của mạch (bản `esp32-wifi`) | có thể tự phát mạng "FluidNC" (192.168.0.1) | ⚠ ai vào WebUI là **vượt qua mọi khóa của phần mềm**. Kiểm `$WiFi/Mode`, tắt hoặc đặt mật khẩu mạnh trước demo. Chủ dự án đã đặt mạch vào Wi-Fi có sẵn, không được thì tự phát điểm phát dự phòng, và đã vào được `fluidnc.local` lẫn IP điểm phát (27/11/2026); chi tiết, rủi ro, việc phải kiểm: [07](07_MANG_KET_NOI_TRIEN_KHAI.md) mục 11 |

## 4. Thông số phần mềm dùng cho máy này

| Thông số | Giá trị | Trong phần mềm |
|---|---|---|
| Bút lên / giữa / xuống (điều khiển tay) | **Z5 / Z3 / Z0** (Giữa từ 17/11/2026 đổi 1,5 → 3; nút gửi `G90 G0 Z…`) (từ 09/11/2026: nút Bút lên, Home tự nâng, hủy tác vụ nâng bút, jog dùng Z5 cho chắc) | Cài đặt → Cấu hình máy, mục App; mặc định ở `services/profile.py`, `frontend/js/core/config.js` |
| Z nhấc khi **sinh G-code** | **Z3** (chỉnh 3 / 2 / 1,5 theo bản vẽ) | cùng mục App, ô "Z nhấc khi sinh G-code"; tab Tạo bản vẽ lấy làm mặc định cho ô Z |
| Tốc độ nâng bút / hạ bút | 3000 / **2000** mm/min (hạ chậm hơn, đỡ nảy) | tab Tạo bản vẽ; `spec.py` |
| Chờ sau nâng / sau hạ | **0 s** / 0 s (từ 13/11/2026, [08](08_QUYET_DINH_THIET_KE.md) C10; trước 0,02 và 0,05) | tab Tạo bản vẽ; `spec.py` |
| Tốc độ vẽ / di chuyển | **8000** / 8000 mm/min (từ 12/11/2026) | tab Tạo bản vẽ |
| Nét cong trong G-code | cung **G2/G3** (từ 13/11/2026, [08](08_QUYET_DINH_THIET_KE.md) D12) | `drawing/arcs.py`, công tắc `USE_ARCS` ở `drawing/gcode.py` |
| Bề rộng nét thật ÷ số trong ô "Bút vẽ" | **1,0** (từ 11/11/2026 ô đó ghi thẳng nét đo trên giấy của từng bút; trước là 1,1 và 1,375) | `LINE_WIDTH_RATIO` trong `styles.py`; số từng bút ở `index.html` ô `draw-pen-width` + `spec.PENS` |
| Gốc giấy | góc trên trái O(0,0), Y hướng xuống; A6 ⊂ A5 ⊂ A4 cùng neo ở O | `layout.py` |
| Hướng trục X / Y | ✅ **đúng** (chủ dự án xác nhận 05/11/2026) với `VIEW.flipX = flipY = false`, `invert_y = false` | `core/config.js`, `gcode.to_machine` |

## 5. Hành vi firmware đã xác nhận trên máy thật ✅

| # | Hành vi | Phần mềm xử lý thế nào |
|---|---|---|
| F1 | Khởi động lên **Alarm** (do `must_home`), G-code bị chặn (error:9). Gửi `$X` → Idle → **mọi G-code chạy được kể cả chưa Home** | giao diện cảnh báo khi chạy tệp mà chưa Home |
| F2 | Gửi `g0 x1000` (vượt hành trình): firmware trả `ok` **trước**, `ALARM:2` **sau** | máy chủ coi Alarm đến sau là lỗi của tác vụ |
| F3 | Đang chạy tệp gửi `!` → Hold (~100 ms), `~` chạy tiếp được | nút Tạm dừng / Tiếp tục |
| F4 | Đang jog gửi `!` → **hủy jog ngay**, về Idle, `~` không chạy tiếp | nút Hủy jog riêng |
| F5 | Reset khi đang chạy → `ALARM:3`. Reset khi Hold → Idle (không alarm) hoặc `ALARM:3` tùy thời điểm. Reset khi Alarm chưa Home → `ALARM:14` | dừng gấp xử lý cả ba |
| F6 | Chạm công tắc (`ALARM:1`): **phải Reset trước rồi mới `$X`** được | `_unlock_alarm` |
| F7 | Rút cáp khi đang chạy: máy chạy nốt bộ đệm (vài giây) rồi dừng. Cắm lại báo `PermissionError(13)`, nối lại là được, không cần reset mạch | tác vụ báo `failed`, khóa lại về chỉ đọc, ghi điểm dừng |
| F8 | Báo cáo trạng thái có đủ `MPos, WPos, WCO, Bf, F, Pn`; dòng `[MSG:Homed:XY]` sau khi Home xong | đoán Home, đèn công tắc |
| F9 | Chế độ chỉ đọc: `$$ $E $A $Limits $SS $G` đọc được; `$X`, `? ! ~` gửi được | danh sách lệnh chỉ đọc theo `$CMD` thật |
| F10 | Sửa cấu hình qua USB: `$Config/Filename`, `$CD` (**chỉ in** YAML đang chạy, không ghi gì), `$/axes/x/max_rate_mm_per_min[=v]` (ghi vào RAM), `$LocalFS/List`, `$CD=/localfs/<tệp>` (ghi YAML đang chạy ra tệp, = nút "Lưu vào mạch" nhưng không sao lưu). Mục không có ô trên giao diện (vd `$/axes/x/motor0/pulloff_mm=1.5`, `$/axes/x/homing/cycle=2`, `$/axes/x/homing/settle_ms=100`; đường dẫn = vị trí trong tệp YAML, chữ thường) đổi bằng terminal rồi bấm "Lưu vào mạch" (từ 11/11/2026 nút luôn bấm được sau khi đọc cấu hình). `$10` (= `$Report/Status`) không nằm trong YAML: lưu ngay vào bộ nhớ riêng (NVS) khi gõ. Bộ nhớ trống ~60 KB. Tắt bật nguồn giá trị vẫn còn. `$CD=` viết lại tệp dạng chuẩn (mất chú thích `#`) nhưng máy chạy bình thường | Cài đặt → Cấu hình máy |
| F11 | Dừng êm: chờ Idle → `$J=G90 G21 Z… F…` → xác nhận Z. Dừng gấp: Hold → Reset → Idle → nâng bút. Không alarm | [04_TAB_DIEU_KHIEN.md](04_TAB_DIEU_KHIEN.md) mục 6 |
| F12 | Gửi từng dòng chờ `ok`: 1500 dòng ở F3000 không nhảy Run / Idle | cách gửi hiện tại là đủ |
| F13 | (13/11/2026) Gửi từng dòng chờ `ok` qua USB 115200 đạt **~125 dòng/giây** (124–130, mọi độ dài đoạn); hàng đợi chuyển động **15 khối**; `G4` bắt máy chạy hết hàng đợi rồi mới chờ | ước tính thời gian tính giới hạn này (`EST_LINES_PER_S`, `EST_DWELL_FLUSH_S`); nét cong ghi bằng G2/G3 |
| F14 | (13/11/2026) **G2/G3 chạy đúng và đủ tốc** (vòng R10 ở 8000: 5,7 s, hàng đợi đầy) | `drawing/arcs.py` |
| F15 | (13/11/2026) Tốc độ báo trong `FS:` (biểu đồ Tốc độ thật) **cao hơn thật tới 1,41 lần** tùy hướng chạy (máy CoreXY: vòng G2 thật ~7 900 mm/phút, biểu đồ 10 000–11 300; đường ngang G0 10 000 báo 14 142) | đọc tốc độ thật bằng quãng đường ÷ thời gian, không đọc số trên biểu đồ ([P00](../worklogs/P00-viec-can-lam.md) mục 4.3: sửa biểu đồ) |
| F16 | (13/11/2026) Servo sau Home: bấm Home bút nhảy lên Z5, Home xong có lúc **tụt về chỗ cũ** hoặc giật rồi đứng ở Z5 | không ảnh hưởng nhiều (chủ dự án). 17/11: nghi do xung điều khiển trong firmware, không do mã; nút bút đổi sang `G90 G0 Z…` để so với `$J=` ([11](11_THU_NGHIEM.md) B2); tụt thì xem Terminal có `pen re-lift not sent`. **18/11: chốt, thôi.** Bấm nút bút liên tục (đổi Lên / Giữa / Xuống nhanh) thì có lúc servo **nhảy xung và giật về vị trí 1250** (chủ dự án ghi "1250 ms"; dải xung cấu hình là 1350–1950 µs, tôi chưa kiểm số này); dùng bình thường không ảnh hưởng. Coi là giới hạn xung của firmware, không sửa mã. **11/12/2026: tìm ra nguyên nhân (đọc mã, chưa thử):** cấu hình máy có `stepping: idle_ms: 250` và trục Z (servo) `idle_disable: true` (bản sao lưu `data/config_backups/20261211-153826_ConfigFinal.yaml`). FluidNC tắt động cơ sau 250 ms đứng yên; với servo, `RcServo::set_disable(true)` ghi xung **0** (`src/Motors/RcServo.cpp:47-55`, nhánh `main` `d694c1b`) → servo mất xung, thả lỏng (bút tụt vì servo chỉ nâng); lệnh chạy kế tiếp bật lại xung → servo **giật** về chỗ. Chạy cả tệp thì máy không đứng yên 250 ms nên không giật; jog lẻ, Home, bấm nút bút thì có. Cách sửa (chủ dự án ghi xuống mạch): `$/axes/z/idle_disable=false` rồi **Lưu vào mạch**; X / Y giữ nguyên |

## 6. Kết quả thử máy

| Ngày | Thử | Kết quả |
|---|---|---|
| 29/10/2026 | thử tay không động cơ | các hành vi F1–F11 |
| 03/11/2026 | **mất bước**: G0 liên tục 6000 mm/min ~20 phút, gia tốc 2000 / 3000, Vref 1,4 V | dấu + vẽ lại trùng khít ✅. Driver ~50 °C, động cơ ấm nhẹ |
| 03/11/2026 | tốc độ vẽ 6000 mm/min | đường thẳng vẫn đậm, đủ nét (ảnh chụp xa) ⚠ chưa đo bề rộng theo tốc độ |
| 03/11/2026 | chờ hạ bút 0,05 s | đầu nét không hụt ✅ |
| 03/11/2026 | **bề rộng nét** Sakura 0,4 | **~0,55 mm**: dải cách 0,5 mm đặc hẳn, 0,6 mm gần đặc, 0,8 mm còn thấy sợi. Đo ở tốc độ vẽ cũ 3000 ⏳ đo lại ở 5000 |
| 03/11/2026 | vệt kéo khi di chuyển xa | vệt mảnh cong từ góc giấy, đuôi + chấm mực cuối nét, chưa rõ nguyên nhân ⏳ bài 7.5. Đường chéo trên tờ mất bước là do bấm Home khi bút chưa nâng (đã sửa: Home tự nâng bút) |
| 03/11/2026 | ảnh Phong cảnh | lỗ trắng ở khối trái (xem trước cũng có, nhiều khả năng do ảnh); giọt mực lồi ở mép dưới khối (đã đổi quay đầu sang nửa vòng tròn ⏳ chụp lại) |
| 05/11/2026 | hướng trục X / Y | ✅ đúng |
| 11/11/2026 | ảnh con mèo (preset Chân dung), Pigma 0,4, giấy thường: tối đa 8000, gia tốc 3000, junction 0,05, Z3, SpreadCycle | chạy êm, không thấy mất bước. Nền lộ ranh giới các mức đậm nhạt; đọng mực cuối nét (nghi bút + giấy, thử lại bằng Ivory + Uniball 150) |
| 12/11/2026 | tờ hiệu chỉnh A6 (UB-155, UM-100, Sakura), nhấc bút, 7.2 / 7.3 / 7.4 ở 7000–10000, thang xám A6 các kiểu, ảnh thật | vẽ **8000** ổn, đoạn dài lên được **10000**; gia tốc **3000** ổn (không tăng: sợ gãy ngòi); Z nhấc **3** đẹp (2,5 / 2 gần như không khác, dễ không nhấc khỏi giấy); chờ **0,02 s** chưa thấy lỗi. Thời gian thật = 1,7–1,9 × ước tính cũ; buffer tụt về 0 ở mỗi lần nhấc bút. ⚠ Servo: bật mạch xong phải bấm Bút lên một lần, không thì lệnh đầu tiên làm bút tụt về giữa; sau Home thỉnh thoảng tụt (~1250 µs) → phần mềm tự nhích Z xuống 0,5 rồi lên lại sau mỗi lần Home (`machine._relift_pen_after_home`) ⏳ kiểm trên máy |
| 13/11/2026 | tờ nhấc bút (chờ 0 / 0,02 × Z3 × hạ 2000), tờ 7.6 đoạn ngắn / cung G2 ở 8000, Sakura 0,5, Ivory | **chờ 0 dùng được** (nét đủ, hàng đợi đầy suốt; chờ 0,02 hàng đợi tụt về 0 mỗi lần nhấc), cả tờ thật 17 s. 7.6: đoạn 1 / 0,5 / 0,25 / 0,1 mm mất 6,0 / 11,6 / 23,3 / 60,7 s (~125 dòng/giây), **G2 5,7 s**; trên giấy 5 vòng như nhau. Thật ÷ ước tính cũ = 3,46 (tờ 7.6) → sửa ước tính (nay 110,9 s so với thật 111 s). Servo sau Home: xem F16 |

## 7. Còn phải thử ⏳

Gộp về một danh sách ở [P00-thu-nghiem.md](../worklogs/P00-thu-nghiem.md) nhóm B (còn: laptop yếu; tiếng "khực" góc trái hết với 2700 / 0,02 từ 22/11; bản vẽ có G2/G3 và servo F16 đã xong 18/11; mất bước, junction 0,03, DIP3 SpreadCycle, Home, Z, Tiếp tục đã xong 17/11). `G4 P` tính bằng giây: không còn quan trọng vì chờ mặc định 0, không có `G4`.

## 8. Ghi chú điện tử cho người nối dây

- Thêm ESP32 thì dùng **hạ áp 5 V riêng** cho mạch logic: servo giật dòng có thể làm ESP32 khởi động lại.
- Muốn chạy nhanh hơn: tăng dần Vref (1,4 → 1,57 V ≈ 1,2 A RMS) kèm bài thử mất bước, có tản nhiệt TMC2209, đo nhiệt.
- Nguồn 24 V cho mô-men tốt hơn ở tốc độ cao (MKS nhận 12–24 V, XL4005 nhận tới ~32 V) ⚠ kiểm các thiết bị 12 V khác.
- Chân `gpio.34–39` chỉ đọc vào, không có điện trở kéo lên bên trong → cần kéo lên ngoài.
- Dừng khẩn cấp thật = **nút cắt nguồn 12 V**, không qua phần mềm (FluidNC không hỗ trợ nút E-Stop trực tiếp).

### 8.1 Chân UART phụ (EXP2) và cách nối ESP32-S3

Đo trên bo MKS ngày 28/11/2026 bằng đồng hồ vạn năng (chi tiết + cách đo: [phiếu P01](../worklogs/P01-esp32-s3-cau-noi-27-11.md) mục 2.1a):

| Chân EXP2 | Vị trí trên bo | Dùng làm gì |
|---|---|---|
| **IO19** | góc trên phải | **RX của MKS** (ESP gửi vào) — đo 3,1 V khi ESP chạy; để hở 0,13 V (28/11) |
| **IO23** | giữa hàng dưới, cạnh nút RESET | **TX của MKS** (MKS gửi ra) — không trở kéo |
| **GND** | góc trên trái | GND chung |
| RESET | chân 8 của EXP2 | không đụng |

- Dây nối: ESP **GPIO17 (TX) → IO19**, ESP **GPIO18 (RX) ← IO23**, GND chung. Chân 17 / 18 chọn tùy ý, đổi được trong mã ESP (`MKS_TX_PIN`, `MKS_RX_PIN`).
- UART1 mặc định của lõi ESP32-S3 2.0.17 là RX 15 / TX 16 (`HardwareSerial.h:146-159`); 17 / 18 là mặc định của S2 — chỉ là mặc định, không bắt buộc. (Đính chính 29/11: trước đó ghi nhầm 17 / 18 là mặc định của S3; nguồn `worklogs/P01-esp32-s3-cau-noi-27-11.md:97`.)
- **IO18 của MKS không dùng**; trùng số với GPIO18 của ESP chỉ là tình cờ (hai chip khác nhau).
- Cấu hình FluidNC: `uart1` + `uart_channel1` trong `config.yaml` (không sửa firmware); đã nạp 29/11. Đo 28/11 chưa xác nhận TX; **29/11 chạy thật qua ESP nên TX hoạt động**.
- Nguồn ESP: Mini560 5 V từ nguồn máy; dùng dây GND riêng, ngắn nối thẳng từ `OUT-` Mini560 sang ESP32-S3 (không đi vòng qua dây MKS dễ gây `brownout` và nhiễu UART1) và vẫn giữ dây GND cặp tín hiệu TX/RX sang MKS.
