# P00 — Việc cần làm và tình trạng (sổ làm việc)

> **Ngày tạo:** 29/11/2026 (chuyển từ docs/12) · **Cập nhật:** 10/12/2026
> Phiếu gốc, số 0 = mở đầu tiên mỗi phiên. **Chuyển từ `docs/12` ngày 29/11/2026** theo yêu cầu chủ dự án: docs giữ kiến thức, dữ liệu, quyết định cuối; phiếu giữ **việc cần làm và lịch sử làm**. Bài thử trên giấy / máy: [P00-thu-nghiem.md](P00-thu-nghiem.md). Quyết định nền (đã chốt, không làm): [docs/08](../docs/08_QUYET_DINH_THIET_KE.md) mục 7. Lý do từng quyết định: [08](../docs/08_QUYET_DINH_THIET_KE.md). Ý tưởng để dành: [09](../docs/09_HUONG_PHAT_TRIEN.md).
> Cỡ việc: **S** vài giờ · **M** nửa đến một ngày · **L** nhiều ngày. Cập nhật 29/11/2026.
> **Quy ước:** việc xong thì tick ✅ + ngày ở đây, rồi chép **kiến thức / số đo / quyết định** sang `docs/` đúng chỗ (xem [README](README.md)). Mục 3 chỉ giữ từ khóa + hằng đã chốt (lịch sử chi tiết nằm ở Git).

## 0. Việc kế tiếp (đọc trước)
| Khi nào | Việc | Ai | Chi tiết ở |
|---|---|---|---|
| **Kế tiếp (10/12): lỗi dây UART ESP ↔ MKS** | đặt dây jump 10 cm → chạy B8 trước / sau khi đi lại dây (xoắn TX / RX với GND) → gõ `$GCode/Echo`; sau đó AI làm ESP đối chiếu echo + máy chủ tự chạy tiếp (tối đa 5 lần / bài) | chủ dự án → AI | [P16](P16-loi-uart-esp-mks-va-tu-chay-tiep-10-12.md) |
| **Kế tiếp (in thử + đo bút 03/12)** | In thử vùng nhỏ trên giấy (`OVERSAMPLE = 2,0`, preset `flat2d → flow`, bộ màu `RYBK` / tự chọn, `Gợi ý theo ảnh`); đo bề rộng nét thật cho bút mới (Pentel 0,2, bút ~0,3, vàng 0,4; **Marvy 0,2 đã đo 05/12: ~0,45 mm trên mặt bóng**, còn thử mặt nhám / lực tì nhẹ, [P12](P12-hieu-chinh-but-marvy-02-05-12.md)) → cập nhật `docs/02` | chủ dự án | [P00-thu-nghiem](P00-thu-nghiem.md) mục A, [02](../docs/02_PHAN_CUNG_MAY.md) mục 2 |
| **(2) Kỹ thuật còn mở (ESP 04–05/12 & 502)** | (1) đi thêm dây **GND trực tiếp từ `OUT-` Mini560 → ESP32-S3** (giữ dây GND cặp tín hiệu TX/RX sang MKS) + lắp tụ **470–1000 µF ở nguồn 5 V ESP** *(suy luận, chưa đo)* để trị `brownout` + lỗi UART1; (2) nạp `firmware/esp/esp.ino` **`fw 0.4-2026-12-05`** *(đã biên dịch 05/12: RAM 15,2 %, flash 14,2 %; chưa nạp)* + mở `pio device monitor` khi thử để bắt `panic`; (3) thử bấm **▶ Tiếp tục** thẳng từ `Hold` sau đợt sửa P10; (4) job hỏng thì gửi `data/job_logs/<id>.json` (nay có `error.gcode`); (5) sau khi nạp ESP gửi CSV bản vẽ nét ngắn dày để quyết giữ `MKS_RX_BYTES` 80 hay trả 128; (6) tách nguồn `HTTP 502` khi Tải cấu hình qua ESP (bấm 3 lần liên tiếp + thử `localhost:8000`) | chủ dự án + AI | [P10](P10-on-dinh-esp-va-tiep-tuc-tu-hold-04-12.md), [docs/07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 13.6, [P07](P07-loi-duong-truyen-29-11.md) mục 5 |
| Còn mở (đường truyền ESP) | nút dừng cứng (J11 IO34); bài C12 tiếp tục sau tự dừng (cần máy vẽ); nguyên nhân rớt Wi-Fi nhà; báo lỗi chặng 1 lên web; gửi `log` có xác nhận; chết nhanh 5 lần liền của giám sát cloudflared; thêm gốc Google Trust Services nếu Cloudflare đổi CA | xem cột bên | [P07](P07-loi-duong-truyen-29-11.md) mục 4, [P01](P01-esp32-s3-cau-noi-27-11.md) |
| Còn mở (in giấy, máy) | A1–A14 (A10–A14: Nét + mảng, nhiều màu, bút xám), E1–E6 (tab Viết chữ, P15), B4–B7 (ESP `fw 0.4`) — thêm 07/12/2026 | chủ dự án | [P00-thu-nghiem](P00-thu-nghiem.md) mục A, E, B |
| Còn mở (cải tiến thuật toán, 04–05/12) | **Chế độ "Nét + mảng" (`linefill`)**: đã thử xem trước 2 ảnh blueprint thật 05/12 (Lamborghini, Ducati: "khá ok" sau khi bật **Bỏ lưới nền** + hạ tương phản / mức trắng) và đã xong **nhiều bút** (`P14`, đo `ducati-mau-phang.png`, `anime-hoa-do.jpg`); còn **in giấy** một vùng nhỏ (xem nét song song viền dày, tách màu có bết không) và thử **Tô khối vùng xám** | chủ dự án | [P11](P11-che-do-net-va-mang-04-12.md), [P14](P14-net-mang-nhieu-mau-va-phong-anh-net-vien-05-12.md) |
| Còn mở (in thử Nét + mảng nhiều màu, 05–07/12) | In thử **Nét + mảng nhiều màu** trên giấy; thử **bút xám** hoặc mẹo dùng **bút đen khai bề rộng ~0,65 mm** thay bút xám *(chưa đo)* | chủ dự án | [docs/06](../docs/06_THUAT_TOAN_XU_LY_ANH.md) mục 10.1 ý 6b, [P14](P14-net-mang-nhieu-mau-va-phong-anh-net-vien-05-12.md) |
| Chờ lệnh chủ dự án | `git push` (mọi thay đổi tới 07/12 đã commit tới `51f6e77`; P15 chờ "commit") | chủ dự án | — |

## 1. Tình trạng chung

| Khối | Tính năng | Đã kiểm ngoài máy giả |
|---|---|---|
| Điều khiển, an toàn, hủy | ~95 % | ~70 % |
| Tạo bản vẽ (ảnh, SVG, bản thảo, hàng đợi) | ~95 % | ~60 % (thuật toán đã xem bản thảo, chưa in hết) |
| Cài đặt, cấu hình máy | ~90 % | ~70 % |
| Phân quyền, bản mang đi | ~85 % | ~60 % |
| Kết nối: USB ✅ · Wi-Fi telnet ✅ · Cloudflare ✅ · ESP32-S3 🟡 chạy thật 29/11 | USB, Cloudflare, telnet ~95 % · ESP32-S3 ~85 % | Telnet đo 28/11 (16 ms); **ESP32-S3 29/11**: tệp 1348 dòng hết 100 % qua Wi-Fi nhà, hàng đợi máy đầy suốt bài; mất máy chủ → tự dừng ✅; 4G điện thoại rớt ~1 lần/phút; Wi-Fi nhà thỉnh thoảng rớt (đang ghi log hai đầu) (`firmware/esp/README.md`) |

Test tự động (chạy lại 07/12/2026 sau P15): máy chủ **804 bài qua hết** (`cd backend && .venv\Scripts\python.exe -m pytest`, gồm 14 bài `test_linefill.py`, `beta_pdf` **74 bài** gồm `test_p15_features.py`, và ESP `test_esp_link.py` **19 bài**), giao diện **87 bài** (`node --test` với từng tệp `frontend/tests/*.mjs`, gồm `fonteditor.test.mjs`, `imageprep.test.mjs` và `suggest.test.mjs`). Chạy lặp 20 lần ngày 07/12 (P15 A4) đã tìm và sửa 2 lỗi đua luồng trên Windows trong `test_joblog.py` (`test_old_logs_are_pruned` 1/20 → **0/20** do `WinError 32` khi `_prune` xóa CSV luồng tóm tắt đang đọc; `test_log_is_closed_when_disconnected_midway` 1/20 → **0/20** do `list_logs()` trả rỗng trong lúc ghi đè JSON); `test_draw_contract::test_rename_validates_length` **0/20** hỏng; ghi nhận thêm chập chờn khi chạy song song ở `test_esp_link::test_device_drop_fails_job` (1/20) và `test_telnet_link::test_connection_drop_mid_job_stops_job_and_locks` (1/20 ở lượt sau). Độ phủ `pytest --cov=app`: **93 %** (26/11/2026), `machine.py` 94 % sau `tests/test_stop_paths.py`. Đã rà test bằng Cline ([`worklogs/P05-ra-soat-test-26-11.md`](P05-ra-soat-test-26-11.md), 26/11): siết 16 bài chỉ kiểm mã 200 / 400 thành kiểm mã lỗi và nội dung, xóa 1 bài trùng; giữ `test_arcs::test_default_delays_are_zero_so_no_g4` vì nó bảo vệ giá trị MẶC ĐỊNH của thời gian chờ bút. Chỗ chưa phủ: `serial_link.py` (cổng USB thật). Còn thiếu chủ yếu: **in thật** các bản mới (Chất lượng tối đa, Xoắn ốc mới, Nét + mảng, tách mực RYBK / tự chọn, `OVERSAMPLE 2,0`, tab Viết chữ: font tự soạn và tô nền) và **thử trên máy chủ mới** (cloud / Linux, chưa có).

## 2. Bản đồ việc

```
 ĐÃ XONG (mục 3)                 LÀM TIẾP, THEO THỨ TỰ (mục 4.2)                              CUỐI
 ───────────────                 ───────────────────────────────                              ─────
 máy + G-code chuẩn ──┐
 thuật toán (đóng băng)┼─► 1. IN THỬ (P00-thu-nghiem mục A) → chốt hằng; đo máy chủ mới (11 mục 9) ─┐
 tách mực, tab Beta ──┘   (Soạn font: kế hoạch ở 10 mục 11b, chưa làm)            │
                                  2. NỐI MẠNG: Cloudflare ✅ → Wi-Fi telnet ◄─────────┘
 an toàn / phân quyền ─────────► 3. ESP32-S3 CẦU NỐI + NÚT CỨNG (YAML + dây) ──► 4. CAM, CẢM BIẾN BÚT
```

## 3. Đã xong (chỉ từ khóa và link; lý do ở 08, số ở 06)

| Nhóm | Đã chốt |
|---|---|
| **Máy và G-code** | vẽ / di chuyển **8000**, gia tốc **2700**, junction **0,02**, servo **5,3 V** (22/11/2026); Z nhấc **3**, hạ **2000**, chờ **0**; nút bút `G90 G0 Z…`: Lên **Z5** · Giữa **Z3** · Xuống **Z0**; nét cong **G2/G3**; **115200 baud**, gửi từng dòng chờ `ok`; `$10=3` cho biểu đồ hàng đợi → [02](../docs/02_PHAN_CUNG_MAY.md) mục 4–5 |
| **Máy đã thử xong** | mất bước 7000–10000 ổn · tốc độ tối đa **10000** · TMC2209 **SpreadCycle** · Home, Z, đèn X / Y đúng · tiếp tục từ điểm dừng đúng · G2/G3 trên bản vẽ thật · tab Điều khiển mượt · tiếng "khực" hết với 2700 / 0,02 → [02](../docs/02_PHAN_CUNG_MAY.md) mục 6 |
| **Bút, giấy** | ô "Bút vẽ" = **nét đo trên giấy**: UB-155 **0,38** · UM-100 **0,40** · Sakura **0,50** · bút bi 0,5; giấy Ivory 250 g/m² mặt bóng → [11](../docs/11_THU_NGHIEM.md) mục 1 |
| **An toàn, phân quyền** | máy mặc định chỉ đọc; khóa chuyển động tự khóa sau 15 phút; Home tự nâng bút; hủy 3 chế độ; tiếp tục từ điểm dừng; PIN quản lý đổi được; khách xem + **Gửi ảnh** (tự xóa 5 ngày, ≤ 6 ảnh / giờ); SSE cho trạng thái → [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 6, [08](../docs/08_QUYET_DINH_THIET_KE.md) A6 · C9 · D4 · O2 |
| **Tạo bản vẽ** | nạp ảnh (chọn / kéo thả / dán `Ctrl+V`) → cắt / chỉnh tông / **Gợi ý theo ảnh** (`lib/suggest.js`) → **Tạo nét**; **vùng chủ thể** elip / chữ nhật / **Tự động** / **Vẽ tay**; SVG; bản thảo (mặc định 1 GB, G-code tối đa 500 000 dòng) + hàng đợi; 2–4 màu và **tách mực theo bộ bút** (`kdn`, `rybk`, `cmyk`, `custom` tự chọn 2–4 trong 12 màu, ô Độ nổi màu, nhãn động `Nét bút 1–4`, xem trước `multiply` khi có giấy + `preview.svg`); zoom khung vẽ; Tờ thử; Biểu đồ số liệu chạy máy → [05](../docs/05_TAB_TAO_BAN_VE.md) |
| **Kiểu nét, preset** | 5 kiểu: Đan chéo (mặc định) · Đường dòng (preset Ảnh 2D từ 03/12/2026) · Sóng điều biên · Xoắn ốc (viết lại 22/11) · Đường bao; `OVERSAMPLE = 2,0`; ô **Chất lượng tối đa** cho 3 kiểu tô; vòng **sửa sai tông** 1 lượt; 5 preset → tên trên giao diện [05](../docs/05_TAB_TAO_BAN_VE.md) mục 3, hằng số [06](../docs/06_THUAT_TOAN_XU_LY_ANH.md) mục 19, lý do [08](../docs/08_QUYET_DINH_THIET_KE.md) P5 · P6 · P14 · P40–P42 |
| **Tab Viết chữ (Beta PDF)** | đọc chữ thật trong PDF, viết lại bằng chữ viết tay nối nét (`script`) hoặc **Chữ tay VMU tự soạn** (`mine` qua trang con Soạn font), dấu tiếng Việt tự ghép, ký hiệu Hy Lạp/toán nét đơn, khung bảng từ vector + tùy chọn tô nền 45°, hình vẽ nét lấy đường giữa, ảnh chụp qua tiến trình con, tối ưu đường bút riêng cho hình, **Tạo tất cả trang** (tối đa 50 trang/lượt) → [10](../docs/10_TAB_BETA_PDF.md) |
| **Giao diện** | vàng an toàn `#ffd400`; WCAG (viền ô nhập ≥ 3:1, chữ ≥ 12 px); hai khung giấy ngà + nét đen; âm báo xong / lỗi; **lung linh nhẹ** (24/11); icon SVG 49 nút; tọa độ kiểu DRO → [08](../docs/08_QUYET_DINH_THIET_KE.md) P32 · P33 · P45 · P48 |
| **Điện thoại, dọn tab Điều khiển (P51, 26/11)** | thanh tab đáy, khối thu gọn, Terminal luôn mở trên máy tính, Hủy tác vụ luôn hiện, số lăn tọa độ; **bỏ nút đổi tốc độ** (backend không nhận `feed_*`); `Cache-Control: no-cache` cho tệp giao diện → [08](../docs/08_QUYET_DINH_THIET_KE.md) P51, [03](../docs/03_CAU_TRUC_PHAN_MEM.md) mục 6.2 |
| **SSE đẩy ngay (27/11)** | `machine.py` gọi hàm đánh thức mỗi khi có trạng thái / nhật ký mới; `api/events.py` chờ tín hiệu thay vì ngủ 0,1 s (gom tối đa ~50 lần/giây, `MIN_GAP_S`); máy giả 32 ms → 1,3 ms; `test_events.py` +2 bài (đã kiểm ngược) → [08](../docs/08_QUYET_DINH_THIET_KE.md) A6 |
| **Triển khai, mạng** | bản mang đi Windows + `Cap nhat.bat`; launcher ưu tiên `backend\.venv` rồi `Python\`; demo không cần Internet; **Cloudflare Tunnel + tên miền chạy thật**; nút QR; launcher chép `cloudflared.exe` sang thư mục tạm + báo hộp thoại khi đường ống sập; **Wi-Fi telnet** (`links/telnet_link.py`, 26/11, **chưa nối mạch thật**) → [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 9–11 |
| **Dọn telnet (27/11)** | `TelnetFilter` lọc đủ chuỗi điều khiển, ghi lỗi / quá hạn báo mất kết nối ngay, ô baud chỉ kiểm khi USB; `test_telnet_link.py` 23 bài → [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 11.3–11.4 |
| **Đọc sơ đồ MKS (27/11)** | UART phụ = **EXP2 IO23 (TX) / IO19 (RX) / GND**, nút Tạm dừng = **J11 IO34**, nguồn ESP32-S3 = Mini560 5 V; **đo 28/11**: IO23 không trở kéo (0,6 MΩ), RESET 5,5 kΩ, GND thông, 3V3 = 3,3 V — **chưa xác nhận TX**, còn khai `uart1` rồi đo lại → [P01](P01-esp32-s3-cau-noi-27-11.md) mục 2.1a |
| **ESP32-S3 chạy thật (29/11)** | fw 0.2 nạp qua PlatformIO, chạy trên chip thật: vẽ hết tệp 1348 dòng qua Wi-Fi nhà (hàng đợi lệnh đầy suốt bài); mất máy chủ → ESP tự dừng ✅; hai lõi, TLS xác minh chứng chỉ, tối đa 3 Wi-Fi, chỉ hỏi `?` khi được dùng; máy chủ tự gửi `abort` khi ESP nối lại lúc rảnh. `test_esp_link.py` **15 bài** → [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 13.5, [08](../docs/08_QUYET_DINH_THIET_KE.md) P55–P61, `firmware/esp/README.md` |
| **ESP32-S3 fw 0.3–0.4 (29/11–04/12)** | nhật ký sự kiện ESP gửi lên máy chủ (`data\server-loi.txt`, tìm `ESP event`); cổng cài Wi-Fi bằng điện thoại (`PORTAL_PASS`, `http://192.168.4.1`, 3 ô NVS + 3 mạng trong `bi_mat.h` = 6 mạng); phát hiện dây ESP ↔ MKS im (`MKS silent`); **đã thử thật**: lưu mạng qua trang, ESP tự khởi động lại và nối lại; **04/12 (`fw 0.4`)**: lọc byte rác + `MKS_RX_BYTES = 80` + `jobDone = 0` khi Reset + bấm Tiếp tục từ `Hold` (`test_esp_link.py` **19 bài**) → [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 13.5–13.6, [08](../docs/08_QUYET_DINH_THIET_KE.md) P62, [P10](P10-on-dinh-esp-va-tiep-tuc-tu-hold-04-12.md), `firmware/esp/README.md` |
| **Giám sát cloudflared (29/11)** | `launcher/giam_sat.ps1` + `tunnel.ps1`: mỗi 30 s kiểm, chết thì tự bật lại, log `data\tunnel-giam-sat.txt`; `start.ps1` giữ log lần trước (`*.truoc.txt`); **đã thử thật** (chủ dự án tự kết thúc cloudflared, ~5 s sau thì tự bật lại); backend sập vẫn không tự dậy → [08](../docs/08_QUYET_DINH_THIET_KE.md) P63, [P07](P07-loi-duong-truyen-29-11.md) mục 3 |
| **Ngưỡng chờ mạng và tự gắn lại (29/11)** | `SERVER_LOST_MS` 6 s, `LINK_SILENT_S` 8 s, `RECONNECT_GRACE_S` 25 s; máy chủ tự gửi `abort` khi ESP nối lại; `test_esp_link.py` **19 bài** (04/12) → [08](../docs/08_QUYET_DINH_THIET_KE.md) P60–P61, [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) bảng tham số thời gian |
| **Tách docs / phiếu (29/11)** | docs = kiến thức, dữ liệu, quyết định cuối; `worklogs/` (tên cũ `scripts/`) = phiếu (việc cần làm + lịch sử); `docs/12` → `P00-viec-can-lam`, danh sách thử của `docs/11` → `P00-thu-nghiem`; tên phiếu có ngày tạo; luật ở `AI_START.md` mục 7 → [README](README.md) |
| **Đo đạc, công cụ** | `do_thoi_gian.py`, `mo_phong_muc.py` / `do_muc_that.py`, `xem_thu_kieu_ve.py`, `doc_thang_tong.py`, `doc_log_chay.py`, `tao_gcode_thu.py`; 27/11 **mô hình trễ** `mo_phong_gui_lenh.py`; 27/11 **đo máy chủ** = máy đang code (i5-9400F 6 luồng 15,9 GB, khớp số 22/11 ±6 %, RAM đỉnh thêm ≤ 55 MB); 28/11 **`do_duong_truyen.py`** (7 bài test); 28/11 **Bộ nhớ mạch (flash)** trong Cài đặt (`test_board_files.py` 23 bài) → [11](../docs/11_THU_NGHIEM.md) mục 9.1–9.2, [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 11.2 |
| **Khách thấy nút Xem trước (28/11)** | khách: **có** nút Xem trước (chỉ vẽ đường chạy trong trình duyệt), **không** có ▶ Chạy / Lưu vào bản thảo; quản lý giữ nguyên (ẩn nút Xem trước) → [08](../docs/08_QUYET_DINH_THIET_KE.md) C9, [04](../docs/04_TAB_DIEU_KHIEN.md) mục 2 |
| **Test đường dừng an toàn (26/11)** | `tests/test_stop_paths.py` 39 bài (máy giả viết tay); `pytest` 6 tiến trình ~34 s; `machine.py` phủ 94 % → mục 1 |
| **Tài liệu (27/11)** | "Triển khai" + "Mạng và tên miền" + phiếu Wi-Fi gộp thành [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md); đánh lại số 01–12; P52 ở [08](../docs/08_QUYET_DINH_THIET_KE.md); chi tiết ngày tháng: [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 16 |

## 4. Việc tiếp

### 4.1 Đã chốt (không hỏi lại)
Đã chuyển sang [docs/08](../docs/08_QUYET_DINH_THIET_KE.md) **mục 7 "Quyết định nền"** (29/11/2026). Không chép lại ở đây để khỏi lệch.

### 4.2 Việc của chủ dự án (cần tay, giấy, mạch thật)
Thứ tự theo ích lợi.

| # | Việc | Cỡ | Kiểm chứng | Cần hỏi / lưu ý |
|---|---|---|---|---|
| 1 | **In giấy** bài A1–A14 và E1–E6 ([P00-thu-nghiem](P00-thu-nghiem.md) mục A, E; đã gợi ý gộp 13 → 12 tờ, theo bút) | L | ảnh từng tờ + mẫu ở mục 8; AI chỉnh hằng số theo số đo | chặn việc chốt hằng thuật toán |
| 2 | **Kiểm mạch + nạp WebUI mới** theo [phiếu P02](P02-do-mach-tai-nha-28-11.md): **chặng A USB → B telnet → C Cloudflare → D bộ nhớ flash → E WebUI mới** | S | bảng kết quả ở cuối P02; gửi số, **không gửi tên miền / mật khẩu / PIN** | làm khi mạch **không lắp bút** |
| 3 | **Thử giao diện trên điện thoại thật** | S | thanh tab đáy (vùng an toàn iPhone), bàn phím ảo, ô xám sau khi chạm, nút Hủy tác vụ, Terminal ([08](../docs/08_QUYET_DINH_THIET_KE.md) P51) | khởi động lại phần mềm, tải lại cứng |
| 4 | **Đặt PIN** trước khi đưa địa chỉ cho ai (`data\pin.txt`, dòng `admin=`; bài C1); cân nhắc Cloudflare Access | S | vào bằng điện thoại phải ra vai trò khách | — |
| 5 | **Tab Beta**: in thử một trang báo cáo (bảng, khung, tiêu đề 18–20, chữ 14–16, bút bi 0,5 và thử 0,38–0,40) | M | ảnh trang in | máy mới phải cài `pymupdf` vào Python mà launcher dùng; sau đó **Soạn font** ([10](../docs/10_TAB_BETA_PDF.md) mục 11b, chưa làm) |
| 6 | ~~Mua ESP32-S3 N16R8~~ ✅ **đã mua và chạy thật 29/11** (fw 0.2); đọc sơ đồ + đo chân xong 27–28/11. Còn: nút dừng cứng, trang cài Wi-Fi | S | [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 13 | — |
| 7 | **Máy thứ hai / bản mang đi**: chưa thử `PYTHONPATH` cho tiến trình con xử lý ảnh, Git "dubious ownership" trên ổ ngoài, máy mượn đủ Python 3.12 x64 | S | [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 10 | — |
| 8 | **Webcam** (**M**, [08](../docs/08_QUYET_DINH_THIET_KE.md) P49): cam cố định trên khung trước; cam trên bút để cuối. Cảm biến (INA260, ADXL345) tạm hoãn; **không đo nhiệt** (P50) | M | [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 13.4 | máy chủ ở xa: chưa chốt ESP32-CAM hay webcam + máy nhỏ |

### 4.3 Việc AI làm được ngay, không cần mạch thật (xin chủ dự án bảo mới làm)
| # | Việc | Cỡ | Kiểm chứng | Cần hỏi trước? |
|---|---|---|---|---|
| 1 | **WebUI cách B**: ✅ mã nguồn ở `firmware/mks-webui/` (fork nhánh `revamp`), ✅ đóng gói được; ✅ 28/11 **bản thảo** giao diện (một tệp `firmware/mks-webui/www/css/zz-extruxy.css`: màu theo web mình, ẩn spindle / flood / mist / trục A; 122 999 byte nén), xem trước bằng mạch giả. Còn: duyệt bản thảo, xem các tab FluidNC / Preferences / Setup và màn hình điện thoại, ẩn macro rỗng, **giữ mọi `id`** | M | ảnh chụp xem trước; cỡ tệp ≤ chỗ trống trên mạch; số `id` và hàm không đổi so với gốc | **có**: duyệt bản thảo, tên tệp thành phẩm ở gốc repo |
| 2 | Mã **ESP32-S3** + kiểu kết nối `esp` ở backend: gói việc 5–8 trong [phiếu P01](P01-esp32-s3-cau-noi-27-11.md) | L | mạch giả có trễ trước, mạch thật sau | 🟡 **28/11 mã viết xong**: máy chủ `links/esp_link.py` + `api/device.py` + chọn "Máy thật (qua ESP32-S3)" ở Cài đặt (11 test với ESP giả); ESP `firmware/esp/esp.ino` + `firmware/esp/build.ps1`. **Biên dịch được** 28/11 (`pio run -d firmware/esp`, RAM 14,4 %, flash 13,4 %). **29/11 nạp, chạy trên chip thật** (fw 0.2: hai lõi, ngưỡng nới, tối đa 3 Wi-Fi, chỉ hỏi `?` khi được dùng, TLS xác minh chứng chỉ; máy chủ tự gắn lại khi ESP nối lại lúc rảnh); **04/12 (`fw 0.4`, [P10](P10-on-dinh-esp-va-tiep-tuc-tu-hold-04-12.md))**: Tiếp tục thẳng từ `Hold` (`test_esp_link.py` **19 bài**), chờ nạp mạch thật. **Còn:** tìm nguyên nhân rớt trên Wi-Fi nhà; nút cứng; tùy chọn ngủ sâu khi mất máy chủ > 30 s (chưa làm vì mất log RAM + kho lệnh). Cloudflare Access không dùng |
| 3 | **Sửa / dọn tồn đọng kỹ thuật (03/12, chưa làm / chưa kiểm)**: (a) ✅ `raster.py:107-108` viền phủ tách mực đã đổi dùng đúng bề rộng bút lớp cuối (+ test `test_palette.py`); (b) kiểm lưới `OCC_PX_MM = 0,1 mm` của `flow` với bút `0,2 mm` (`flow.py:41,91`: bán kính `0,154 mm` → `1` ô = `0,10 mm`, hụt ~35 %, chưa thử thực tế); (c) bỏ: `TONE_CURVES["spiral"]` vẫn được kiểu Xoắn ốc dùng (`styles.py:75`, `TONE_CURVE_STYLES`); (d) chờ chủ dự án duyệt dòng "Quyền" vào `AI-Lab\Rules\01-luat-thep.md` (ngoài repo) | S | pytest + in thử bút 0,2 | hỏi chủ dự án trước khi sửa mã |
| 4 | **Chế độ "Nét + mảng" (`linefill`) + tận dụng cho Tab Beta PDF** ([phiếu P11](P11-che-do-net-va-mang-04-12.md)): lõi `drawing/linefill.py` (`OVERSAMPLE_LINEFILL = 4,5`, tách mảng bằng Morphological Opening, co biên $-w/2$ bằng `shapely` + tô đồng tâm/gạch kín, skeleton cắm khít vào biên mảng, hỗ trợ đơn sắc/đảo màu blueprint/ảnh màu → 1 bút) + nối vào nhánh `lineart` của `beta_pdf/images.py` | M–L | `test_linefill.py` + `beta_pdf` + in thử giấy | ✅ **04/12 Chặng 1A + 1B xong**; ✅ **05/12 Chặng 2 (tách 2–4 bút màu) xong ở [P14](P14-net-mang-nhieu-mau-va-phong-anh-net-vien-05-12.md)**; còn: in thử giấy |


### 4.4 Cần chủ dự án cung cấp
Ảnh và số sau mỗi buổi thử; router mini hoặc 4G cho demo không mạng; máy hiện sóng / logic analyzer nếu có; **ảnh dây điện thật từ nguồn Mean Well tới MKS và nhánh XL4005** (chọn chỗ đặt cảm biến dòng); linh kiện IoT ([08](../docs/08_QUYET_DINH_THIET_KE.md) P50): webcam, ESP32 + INA260 + hạ áp 5 V + cầu chì.

## 5. Không làm
Đã chuyển sang [docs/08](../docs/08_QUYET_DINH_THIET_KE.md) **mục 7.2 "Không làm"** (29/11/2026).
