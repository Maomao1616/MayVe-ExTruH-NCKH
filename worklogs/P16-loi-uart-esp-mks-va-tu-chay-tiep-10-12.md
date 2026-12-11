# P16 — Lỗi ký tự trên dây UART ESP ↔ MKS: đi lại dây, đo, và tự chạy tiếp bằng echo

> **Ngày tạo:** 10/12/2026 · **Cập nhật:** 11/12/2026
> Trạng thái: 🟡 11/12 đi lại dây xong, **hết lỗi UART** (0 / ~45 500 dòng); phần AI (echo + tự chạy tiếp) hoãn. Phân tích log chi tiết: [P10](P10-on-dinh-esp-va-tiep-tuc-tu-hold-04-12.md) mục "Phân tích log buổi chạy 10/12/2026".

## Mục tiêu
1. Bớt lỗi ký tự trên dây UART ESP32-S3 → MKS (gốc: phần cứng).
2. Lỗi còn sót thì **phát hiện trước khi máy chạy dòng hỏng** và **tự chạy tiếp, không cần người bấm** (chủ dự án yêu cầu 10/12/2026).

## Bối cảnh (đã biết, 10/12/2026)
- Buổi chiều 10/12: 26 job qua ESP, **132 055 dòng**, **17 lần dừng** vì MKS từ chối dòng (`error:1` ×10, `error:2` ×3, `error:33` ×2, `error:36` ×2) ≈ 1 lỗi / 7 800 dòng. Dòng máy chủ gửi đều đúng cú pháp.
- Chủ dự án thấy `.` thành `*` (0x2E → 0x2A, lật **1 bit**), ký tự lạ `E`, `@`, `???`, và **3 lần lệch tọa độ không báo lỗi**. Tranh in có một đường thẳng dọc lạc giữa áo (nghi do dòng di chuyển bị mất, suy luận).
- Kết luận (suy luận, chưa đo dây): hỏng trên **dây UART** (115200 8N1, không có kiểm tra), **không** do mạng (TLS / TCP loại gói hỏng). Hold lúc 17:18, 17:30, 17:33 là ESP mất WebSocket (đúng thiết kế, `SERVER_LOST_MS` 6 s). cloudflared ổn.
- Dây hiện tại: dây jump dài, vòng qua mạch MKS, cạnh hộp bạc (nghi Mini560) và cụm driver; GND đi 2 đường (Mini560 `OUT-` và EXP2 chân 9). EXP2 chỉ có **một** chân GND.
- Đọc mã FluidNC (`main`, `d694c1b`, chưa đối chiếu bản trên mạch): không có tổng kiểm dòng; chẵn lẻ 8E1 có cấu hình nhưng `src/` không xử lý lỗi chẵn lẻ → **không dùng**; có `$GCode/Echo` (MKS in `[echo: <dòng>]` trước khi chạy dòng) → dùng để đối chiếu. Mã sửa lỗi kiểu Hamming không dùng được (MKS chạy FluidNC gốc).
- Công cụ đo đã có: `python tools/tao_gcode_thu.py --uart` → `export/test-gcode/uart-1-dung-yen.gcode` (20 000 dòng) và `uart-2-chay-nhe.gcode` (10 000 dòng); bài **B8** ở [P00-thu-nghiem](P00-thu-nghiem.md).

## Việc của chủ dự án (theo thứ tự)
| # | Việc | Ghi lại / gửi |
|---|---|---|
| 1 | Đặt dây jump cái–cái **10 cm** | — |
| 2 | **Trước khi đổi dây:** chạy B8 với dây cũ (không lắp bút / bút nâng, đầu bút xa mép) | mỗi tệp: số lần `error:`, số dòng lúc lỗi, **WPos cuối bài** (phải `X142.5 Y159`); `data\job_logs\<id>.json` |
| 3 | Gõ `$GCode/Echo` ở Terminal (chỉ đọc) | ra `=Off` hay báo lỗi (quyết định làm được việc AI-2 hay không) |
| 4 | **Tắt nguồn**, đi lại dây: TX (GPIO17 → EXP2 chân 1), RX (GPIO18 ← EXP2 chân 6), GND (→ EXP2 chân 9) **xoắn chung 3 dây** ~1 vòng / 2 cm, ngắn nhất, xa hộp bạc và cụm driver / dây động cơ; giữ dây GND sang Mini560; kiểm từng đầu cắm không lỏng | ảnh hộp điện sau khi đi dây |
| 5 | **Sau khi đổi dây:** chạy lại B8 | số như bước 2 → so trước / sau |
| 6 | Bảo AI: commit phần firmware `fw 0.5-2026-12-10` đang dở (của AI khác) rồi bắt đầu việc AI-1 | — |

Nếu sau bước 5 vẫn nhiều lỗi (suy luận, chưa đo): hàn điện trở 100–220 Ω nối tiếp ở GPIO17 của ESP; hoặc hạ 115200 → 57600 baud (đổi cả `uart1` của MKS và `MKS_BAUD` của ESP).

## Việc của AI (làm khi chủ dự án báo)
| # | Việc | Tệp | Kiểm chứng |
|---|---|---|---|
| AI-0 | Commit phần `fw 0.5` đang dở (đã được bảo) + phần 10/12 của Claude (`tools/tao_gcode_thu.py --uart`, test, `docs/11`, `P00-thu-nghiem` B8, `P10`, phiếu này) | — | `pytest` toàn bộ; `git status` sạch |
| AI-1 | **ESP phát hiện lệch echo:** nhớ văn bản các dòng đang chờ (vòng tròn `INFLIGHT_MAX`), chuẩn hóa (bỏ khoảng trắng, chữ hoa) rồi so với `[echo: …]`; lệch → gửi `!` ngay, báo máy chủ `{t:"echo_err", n, sent, got}`; không bật echo thì chạy như cũ | `firmware/esp/esp.ino`, `README.md` | biên dịch `pio run -d firmware/esp`; ESP giả trong `test_esp_link.py` |
| AI-2 | **Máy chủ tự chạy tiếp:** nhận `echo_err` khi đang chạy → chờ `Hold:0` → xóa hàng đợi MKS → nâng bút, về đúng chỗ, chạy tiếp từ dòng hỏng (dùng lại đường "Tiếp tục từ Hold" của P10); ghi "tự gửi lại dòng N (lần k)" vào Terminal + nhật ký job | `services/machine.py`, `services/job.py`, `services/joblog.py`, `links/esp_link.py` | test máy giả có echo: lệch 1 lần → tự tiếp, đủ dòng, vị trí đúng |
| AI-3 | **Giới hạn an toàn** (hằng HOA, chú thích): `AUTO_RETRY_MAX = 5` lần / bài; cùng một dòng hỏng 2 lần liền → dừng chờ người; `ALARM`, mất kết nối, người bấm Dừng / Hủy → **không** tự chạy tiếp; `error:N` (không qua echo) → dừng như hiện nay | như AI-2 | test từng trường hợp; `test_stop_paths.py` vẫn qua |
| AI-4 | Giao diện: Terminal / Biểu đồ hiện số lần tự chạy tiếp của bài; chữ qua `locales` vi/en | `frontend/js/views/control.js`, `jobchart.js`, `locales` | `node --test` |
| AI-5 | Tài liệu: `docs/07` mục 13 (echo + tự chạy tiếp), `docs/08` (quyết định mới: tự chạy tiếp khi lệch echo, lý do), `docs/04` (hành vi tab Điều khiển) | docs | — |

**Không làm:** gửi lại riêng một dòng bị `error:N` (MKS đã chạy các dòng sau trong bộ đệm → chạy sai thứ tự, có thể ra nét lạc); bật chẵn lẻ 8E1; sửa firmware MKS.

## Kiểm chứng (cả phiếu)
- `cd backend; .venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` · `node --test (Get-ChildItem frontend/tests/*.mjs).FullName` · `pio run -d firmware/esp` (biên dịch, **không nạp**).
- Trên máy thật (chủ dự án bấm): bật `$GCode/Echo=On`, nạp ESP mới, chạy B8 + một bản vẽ thật; đếm số lần "tự gửi lại", số nét lạc, WPos cuối B8.

## Xong khi
- B8 có số trước / sau khi đi dây.
- Bản vẽ thật qua ESP chạy hết không cần bấm, không nét lạc, nhật ký ghi đủ các lần tự chạy tiếp.
- Docs cập nhật; tick ✅ + ngày ở đầu phiếu và dòng P16 ở `worklogs/README.md`.

## Kết quả 11/12/2026 (sau khi đi lại dây)
- Chủ dự án giữ dây jump **20 cm cũ**, **đã xoắn** TX / RX / GND; đi lại gọn: bó TX / RX / GND đi dọc mép hộp, tách khỏi cụm driver, dây động cơ và mạch hạ áp; servo vẫn lấy GND từ XL4005.
- Log `data/job_logs/20261211-*.json` (qua ESP, fw 0.5): **B8 đứng yên 20 006 / 20 006 dòng xong**, **B8 chạy nhẹ 10 006 / 10 006 xong** (666 s), bản vẽ `anh-dan` 9 507 + 5 941 dòng (người hủy) → **~45 500 dòng, 0 lỗi UART**. Theo tỉ lệ 10/12 (1 / 7 800) lẽ ra có ~6 lỗi; ra 0 lỗi nếu dây không đổi chỉ có xác suất ~0,3 % (Poisson, suy luận) → đi lại dây **có tác dụng rõ**.
- WPos cuối B8: chủ dự án không ghi số, nhìn đầu bút về đúng vị trí đầu bài (không lệch thấy được).
- `ALARM:1` (chạm công tắc hành trình, docs/02 F6) ở `Tờ thử 7.2 mất bước (10000)` sau 2,7 s; lần chạy lại cùng tệp xong. Chủ dự án xác nhận: quên Home nên máy chạy ngược, **chạm công tắc thật**, không phải nhiễu.
- cloudflared: vài `ERR` hủy luồng `/api/events` (trình duyệt), tắt bình thường 15:39; ESP chỉ một lần khởi động `poweron`, không mất WebSocket.
- Hệ quả: AI-1 / AI-2 (echo + tự chạy tiếp) **hạ ưu tiên**; chạy thêm vài bản vẽ dài, còn lỗi mới làm.
- Servo giật khi jog lẻ / Home (không giật khi chạy cả tệp): do Z `idle_disable: true` + `idle_ms: 250` tắt xung servo khi đứng yên — chi tiết và cách sửa ở `docs/02` F16.
