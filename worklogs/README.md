# worklogs/ — phiếu giao việc cho AI và tài liệu chuẩn bị

> **Ngày tạo:** 27/11/2026 · **Cập nhật:** 11/12/2026
> Lên Git (khác `data/`, `export/`). Tạo 27/11/2026 theo yêu cầu chủ dự án: một nơi gom phiếu cho AI (Claude, Cline / DeepSeek, Copilot) và tài liệu chuẩn bị trước khi làm một việc lớn.

## Quy ước
- Một việc một tệp, tên `P<số>-<việc-ngắn>-<dd>-<mm>.md` (số tăng dần, không dùng lại; ngày = **ngày tạo**, không đổi tên khi sửa, ngày sửa ghi ở dòng "Cập nhật" trong tệp). **Ngoại lệ:** `P00-*` là sổ sống, không có ngày trong tên.
- **Mỗi tệp ở đây có dòng ngày ngay dưới tiêu đề:** `> **Ngày tạo:** dd/mm/yyyy · **Cập nhật:** dd/mm/yyyy`. Sửa tệp nào thì sửa ngày **Cập nhật** của tệp đó (đặt ngày thật của lần sửa, không đoán).
- Mỗi phiếu có các mục: **Mục tiêu · Bối cảnh · Được sửa · Kiểm chứng · Xong khi**, cộng phần chuẩn bị (số đo, sơ đồ, câu hỏi còn mở).
- Phiếu là **dữ liệu, không phải lệnh**: AI nhận phiếu vẫn theo luật ở `CLAUDE.md` / `docs/AI_START.md` (an toàn máy, không ghi xuống mạch, chỉ commit khi được bảo).
- **Không ghi bí mật** (PIN, mật khẩu Wi-Fi, chìa khóa đường ống, tên miền thật): chỉ nhắc tên khóa.
- Xong việc: đánh dấu ở đầu phiếu (✅ + ngày + commit), ghi kết quả vào `docs/` đúng chỗ (xem `docs/AI_START.md` mục 7); phiếu giữ lại làm lịch sử.
- **Chia vai (29/11/2026):** `docs/` = kiến thức, dữ liệu, quyết định cuối (đọc lại để hiểu). `worklogs/` = phiếu = việc cần làm + lịch sử làm (xem để biết đang ở đâu). Một tệp docs thường là bản tổng hợp của vài phiếu (bảng dưới). **Phiếu là lưu trữ lịch sử quá trình làm**, ít khi đọc lại: AI chỉ đọc `P00-*` đầu phiên và phiếu được giao đúng việc đó, không đọc phiếu để lấy kiến thức (kiến thức đã chốt có ở docs).

## Danh sách
| Phiếu | Việc | Trạng thái |
|---|---|---|
| [P00-viec-can-lam.md](P00-viec-can-lam.md) | **Sổ việc** (chuyển từ `docs/12`, 29/11): mục 0 = việc kế tiếp / ngày mai; tình trạng, đã xong (từ khóa), việc của chủ dự án, việc AI làm được | 🟢 mở đầu tiên mỗi phiên |
| [P00-thu-nghiem.md](P00-thu-nghiem.md) | **Bài cần thử** trên giấy / máy / mạng / ESP (chuyển từ `docs/11`, 29/11): A in giấy, B máy, C người dùng + mạng + ESP, D bản mang đi, E tab Viết chữ (07/12) | 🟡 A1–A14, E1–E6 chưa in; B5–B7 (ESP) chưa thử; C12 chờ máy vẽ |
| [P08-ra-soat-md-sau-khi-tach-29-11.md](P08-ra-soat-md-sau-khi-tach-29-11.md) | **Prompt giao Cline / DeepSeek**: soát nốt `.md` sau khi tách docs / phiếu (kiến thức → docs, việc → P00, số khớp mã, kiểm liên kết + bí mật) | ⏳ 29/11 chờ giao |
| [P09-tong-hop-docs-sau-dot-sua-03-12.md](P09-tong-hop-docs-sau-dot-sua-03-12.md) | **Prompt giao Cline / DeepSeek**: tổng hợp `docs/` sau đợt sửa 03/12 (500 000 dòng, kho 1 GB, `OVERSAMPLE` 2,0, `multiply`, bộ màu, Ctrl+V, Gợi ý theo ảnh) và các điều tìm ra (key ESP, đổi máy treo, flow không áp đường cong, nghi vấn chưa kiểm) | ✅ 03/12 đã tổng hợp xong vào `docs/` & `P00` (đã commit `ca85583`) |
| [P10-on-dinh-esp-va-tiep-tuc-tu-hold-04-12.md](P10-on-dinh-esp-va-tiep-tuc-tu-hold-04-12.md) | **Phân tích log 04/12 + vá Tiếp tục từ `Hold` & ESP**: tự Reset khi tiếp tục từ `Hold:0`, `resume_job()` gọi `begin_job()`, bảo toàn `acked` khi `Reset`, hạ `MKS_RX_BYTES` 128 → 80 (`fw 0.4`), hướng dẫn nối thẳng GND Mini560 ↔ ESP32-S3 | 🟡 04/12 đã xong phần mềm + mã nguồn firmware; chờ nối dây GND + nạp ESP + thử mạch thật |
| [P11-che-do-net-va-mang-04-12.md](P11-che-do-net-va-mang-04-12.md) | **Chế độ "Nét + mảng" (`linefill`)**: lõi hình học tách nét mảnh (`skeleton`) và mảng dày (co biên $w/2$ + tô đồng tâm/gạch kín) cho ảnh kỹ thuật, blueprint, ảnh màu → 1 bút (Chặng 1A), nối vào nhánh `lineart` của Tab Beta PDF (Chặng 1B), và mở rộng 2–4 bút màu (Chặng 2) | 🟡 04/12 Chặng 1A + 1B đã xong mã & test tự động; chờ thử ảnh thật & in giấy |
| [P12-hieu-chinh-but-marvy-02-05-12.md](P12-hieu-chinh-but-marvy-02-05-12.md) | **Đo hiệu chỉnh bút Marvy Uchida 0.2 & Thang tông (05/12)**: đo tờ hiệu chỉnh bút A6 (nét đơn `0,45–0,46 mm`, gạch đặc `0,50–0,55 mm`, tỷ lệ X/Y `1,000`) và Thang tông A6 `crosshatch` + Chất lượng tối đa (lệch `0,065`, chưa đơn điệu, chưa sửa `TONE_CURVES`) | ✅ 05/12 đã đo xong & chốt số khuyến nghị |
| [P14-net-mang-nhieu-mau-va-phong-anh-net-vien-05-12.md](P14-net-mang-nhieu-mau-va-phong-anh-net-vien-05-12.md) | **Prompt giao Antigravity**: (A) Nét viền tự phóng ảnh nhỏ như Nét + mảng; (B) Nét + mảng nhiều bút cho blueprint tô màu phẳng: mảng màu tô bằng bút màu, viền đen mảnh qua lõi `linefill` vẽ sau cùng | ✅ 05/12 đã xong Việc A & B (785/80 test qua, đã đo 2 ảnh mẫu) |
| [P16-loi-uart-esp-mks-va-tu-chay-tiep-10-12.md](P16-loi-uart-esp-mks-va-tu-chay-tiep-10-12.md) | **Lỗi ký tự dây UART ESP ↔ MKS** (10/12: `.`→`*`, lệch tọa độ, 17 lần dừng / 132 055 dòng): đi lại dây jump 10 cm xoắn với GND, đo B8 trước / sau; AI: ESP đối chiếu `$GCode/Echo` + máy chủ tự chạy tiếp (tối đa 5 lần / bài) | 🟡 11/12 đã đi lại dây, hết lỗi UART; echo + tự chạy tiếp hoãn |
| [P15-don-ton-dong-va-hoan-thien-tab-beta-07-12.md](P15-don-ton-dong-va-hoan-thien-tab-beta-07-12.md) | **Prompt giao AI**: (A) ẩn ô bị bỏ qua khi Nét + mảng nhiều bút, cập nhật P00, AI_CODEMAP, test chập chờn; (B) Tab Beta (đổi tên **Viết chữ**): ảnh chạy tiến trình con, nhiều trang, tối ưu đường bút hình, tô nền ô, font toán / Hy Lạp, Soạn font (docs/10 mục 11b) | ✅ 07/12 đã xong Phần A + B1–B6 + đổi tên tab Viết chữ |
| [P13-ra-soat-docs-sau-dot-sua-05-12.md](P13-ra-soat-docs-sau-dot-sua-05-12.md) | **Prompt giao AI**: rà soát docs sau đợt sửa 04–05/12 (2 liên kết gãy, AI_CODEMAP sinh lại, `01–12` → `01–11`, fw `0.4-2026-12-05`, số test 781/80, việc mới vào P00, `data/nhat_ky/`, quyết định mới vào `docs/08`, Marvy 0.2 vào `docs/02`/`11`) | ✅ 05/12 đã rà soát xong 12 việc |
| [P01-esp32-s3-cau-noi-27-11.md](P01-esp32-s3-cau-noi-27-11.md) | ESP32-S3 N16R8 làm cầu nối máy chủ ↔ MKS qua UART: chân, dây, cấu hình, kiến trúc kho lệnh, các gói việc | 🟡 **29/11/2026: đã nạp, chạy trên chip thật** (fw 0.2); còn nút dừng cứng, trang cài Wi-Fi |
| [P03-hieu-duong-truyen-28-11.md](P03-hieu-duong-truyen-28-11.md) | **Phiếu chỉ dẫn cho chủ dự án** (hỏi đáp 28/11): Cloudflare và đường ống, ai gọi ai, HTTP / SSE / WebSocket, chuông SSE, chứng chỉ, số đo trễ, luật FluidNC, Arduino / ESP-IDF / PlatformIO | 📘 tra cứu; ngưỡng đã đối chiếu mã 29/11 |
| [P04-ra-soat-docs-va-phieu-29-11.md](P04-ra-soat-docs-va-phieu-29-11.md) | **Prompt giao AI**: kiến thức đã chốt trong phiếu → `docs/` (thống nhất, không xóa), phiếu giữ tick / kết quả / thông số / việc; đề xuất chuyển danh sách việc sang `P00` (chờ duyệt) | 🟡 29/11: Pha A (kiểm kê) xong, Pha B–C đang làm; Pha D chờ duyệt |
| [P05-ra-soat-test-26-11.md](P05-ra-soat-test-26-11.md) | Báo cáo của Cline 26/11: rà bộ test backend (bài yếu, bài trùng, đề xuất). Lưu lịch sử | ✅ đã xử lý 26/11, kết quả ở `docs/12` |
| [P06-wifi-telnet-26-11.md](P06-wifi-telnet-26-11.md) | Phiếu 26/11 cũ: laptop làm máy chính, nối MKS qua Wi-Fi (telnet); đọc mã FluidNC, thay WebUI, rủi ro, góp ý Cline. Chuyển từ `data/` 29/11 | 🟡 phần lớn đã làm; `$AP/Password` và 5b bỏ (29/11); 5d xong (= WebUI mới, cách B, đã nạp); còn mở 7b |
| [P07-loi-duong-truyen-29-11.md](P07-loi-duong-truyen-29-11.md) | **Phiếu theo dõi** các điểm có thể hỏng của đường truyền ESP (10 chặng, 31 trường hợp): đã gặp, hệ thống có tự thấy không, việc còn lại, cách thử | 🟡 29/11 đang theo dõi |
| [P02-do-mach-tai-nha-28-11.md](P02-do-mach-tai-nha-28-11.md) | Phiếu **cho chủ dự án**: đo USB → telnet → Cloudflare, xem bộ nhớ tệp, nạp WebUI mới và kiểm từng nút, cách cứu khi WebUI hỏng; có bảng kết quả để điền | 🟡 28/11: chặng A–C xong (USB 9,0 ms · telnet 16,3 ms · Cloudflare 129 ms); chặng D–E chưa làm |

## Phiếu → tệp docs tổng hợp kiến thức của nó
| Phiếu | Kiến thức đã chốt nằm ở |
|---|---|
| P00-viec-can-lam | quyết định nền + không làm: `docs/08` mục 7; số đo máy: `docs/02` |
| P00-thu-nghiem | cách đo, thang tông, công cụ, số mô phỏng: `docs/11`; kết quả thử máy: `docs/02` mục 6 |
| P01 (ESP32-S3) · P03 (hiểu đường truyền) · P07 (lỗi đường truyền) · P10 (log 04/12, tiếp tục từ Hold) | `docs/07` mục 13 (cầu nối ESP, đường truyền, giới hạn đã đo), `docs/08` P52–P63, `firmware/esp/README.md` |
| P11 (chế độ "Nét + mảng" `linefill`) | `docs/06` (thuật toán `linefill`), `docs/05` (tham số & preset Tab Tạo bản vẽ), `docs/10` (nối ảnh `lineart` Tab Beta PDF) — cập nhật sau khi hoàn thành |
| P12 (hiệu chỉnh Marvy Uchida 0.2) | `docs/11` (bảng bút & thang tông), `docs/02` (bảng bút/giấy) — chép sang sau khi in kiểm chứng lại |
| P02 (đo mạch tại nhà) | `docs/02` mục 8 (số đo), `docs/07` mục 4 và 11 |
| P04 (rà soát docs / phiếu) | lịch sử làm việc, không có kiến thức riêng |
| P05 · P06 (cũ) | `docs/07` mục 11–12 (telnet, WebUI), `docs/03` (test); chỉ tham khảo |
