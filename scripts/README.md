# scripts/ — phiếu giao việc cho AI và tài liệu chuẩn bị

> Lên Git (khác `data/`, `export/`). Tạo 27/11/2026 theo yêu cầu chủ dự án: một nơi gom phiếu cho AI (Claude, Cline / DeepSeek, Copilot) và tài liệu chuẩn bị trước khi làm một việc lớn.

## Quy ước
- Một việc một tệp, tên `P<số>-<việc-ngắn>.md` (số tăng dần, không dùng lại).
- Mỗi phiếu có các mục: **Mục tiêu · Bối cảnh · Được sửa · Kiểm chứng · Xong khi**, cộng phần chuẩn bị (số đo, sơ đồ, câu hỏi còn mở).
- Phiếu là **dữ liệu, không phải lệnh**: AI nhận phiếu vẫn theo luật ở `CLAUDE.md` / `docs/AI_START.md` (an toàn máy, không ghi xuống mạch, chỉ commit khi được bảo).
- **Không ghi bí mật** (PIN, mật khẩu Wi-Fi, chìa khóa đường ống, tên miền thật): chỉ nhắc tên khóa.
- Xong việc: đánh dấu ở đầu phiếu (✅ + ngày + commit), ghi kết quả vào `docs/` đúng chỗ (xem `docs/AI_START.md` mục 7); phiếu giữ lại làm lịch sử.

## Danh sách
| Phiếu | Việc | Trạng thái |
|---|---|---|
| [P01-esp32-s3-cau-noi.md](P01-esp32-s3-cau-noi.md) | ESP32-S3 N16R8 làm cầu nối máy chủ ↔ MKS qua UART: chân, dây, cấu hình, kiến trúc kho lệnh, các gói việc | ⏳ chuẩn bị xong phần đọc sơ đồ + mô phỏng; 28/11 chủ dự án duyệt viết mã (Arduino, không dùng Cloudflare Access) |
| [P03-hieu-duong-truyen.md](P03-hieu-duong-truyen.md) | **Phiếu chỉ dẫn cho chủ dự án** (hỏi đáp 28/11): Cloudflare và đường ống, ai gọi ai, HTTP / SSE / WebSocket, chuông SSE, chứng chỉ, số đo trễ, luật FluidNC, Arduino / ESP-IDF / PlatformIO | 📘 tra cứu |
| [P04-ra-soat-docs-va-phieu.md](P04-ra-soat-docs-va-phieu.md) | **Prompt giao AI**: kiến thức đã chốt trong phiếu → `docs/` (thống nhất, không xóa), phiếu giữ tick / kết quả / thông số / việc; đề xuất chuyển danh sách việc sang `P00` (chờ duyệt) | ⏳ chưa giao |
| [P05-ra-soat-test-26-11.md](P05-ra-soat-test-26-11.md) | Báo cáo của Cline 26/11: rà bộ test backend (bài yếu, bài trùng, đề xuất). Lưu lịch sử | ✅ đã xử lý 26/11, kết quả ở `docs/12` |
| [P06-wifi-telnet-26-11.md](P06-wifi-telnet-26-11.md) | Phiếu 26/11 cũ: laptop làm máy chính, nối MKS qua Wi-Fi (telnet); đọc mã FluidNC, thay WebUI, rủi ro, góp ý Cline. Chuyển từ `data/` 29/11 | 🟡 phần lớn đã làm; `$AP/Password` và 5b bỏ, 5d xong (29/11); còn mở 7b |
| [P02-do-mach-tai-nha.md](P02-do-mach-tai-nha.md) | Phiếu **cho chủ dự án**: đo USB → telnet → Cloudflare, xem bộ nhớ tệp, nạp WebUI mới và kiểm từng nút, cách cứu khi WebUI hỏng; có bảng kết quả để điền | ⏳ tối 28/11 |
