# P08 — Rà soát các tệp .md sau khi tách "docs = kiến thức" / "scripts = phiếu"

> **Ngày tạo:** 29/11/2026 · **Cập nhật:** 29/11/2026
> Trạng thái: ⏳ chưa giao (29/11/2026). Người nhận: Cline / DeepSeek. Người duyệt: chủ dự án. Thay cho "Pha D + E" của [P04](P04-ra-soat-docs-va-phieu-29-11.md) (Pha D đã làm xong, không làm lại).

## 1. Mục tiêu (một câu)
Soát nốt các tệp `.md` còn lại để **docs chỉ còn kiến thức, dữ liệu, quyết định cuối** và **phiếu giữ việc cần làm, lịch sử, thông số** (không xóa gì ở phiếu), và mọi số trong docs khớp mã.

## 2. Bối cảnh (đọc theo thứ tự, đừng quét cả kho)
1. [README.md](README.md) (quy ước, bảng "Phiếu → tệp docs tổng hợp") và `docs/AI_START.md` mục 7.
2. [P00-viec-can-lam.md](P00-viec-can-lam.md) mục 0–1 và [P00-thu-nghiem.md](P00-thu-nghiem.md): đây là nơi **mới** của `docs/12` và danh sách bài thử của `docs/11` (đã tách 29/11, **không tách lại**).
3. `docs/08_QUYET_DINH_THIET_KE.md` mục 7 (quyết định nền, không làm).
- Phiếu là **lưu trữ lịch sử** (cái đã chốt đã có ở docs): **đừng đọc** `P05-…-26-11`, `P06-…-26-11`; với `P01`, `P02`, `P03`, `P07` chỉ dò theo việc 1 bên dưới, không đọc cả tệp. Tên phiếu có ngày tạo; `P00-*` không có ngày trong tên (sổ sống); tệp mới tạo theo `P<số>-<việc>-<dd>-<mm>.md`. P04 chỉ đọc phụ lục D.
- Điều đã quyết, **không mở lại**: ô PIN gọn; không mua thẻ SD; ESP tối đa 3 mạng khai trong mã + 3 ô lưu qua trang cài Wi-Fi (= 6); mã ESP ở `esp/`; thuật toán vẽ đóng băng; P06: bỏ đổi `$AP/Password` và mật khẩu telnet.

## 3. Được sửa / không được sửa
| Được sửa | Không được sửa |
|---|---|
| `docs/01`–`docs/11` (chỉ `.md`), `scripts/P00-*`, `P01`, `P02`, `P03`, `P07`, `README.md` gốc | mã, test, `esp/esp.ino`, `launcher/`, `webui/`, `frontend/`, `backend/` |
| `CLAUDE.md`, `.clinerules/` **chỉ** để khớp với `docs/AI_START.md` | `P05`, `P06`, `docs/AI_CODEMAP.md` (tự sinh) |
| | `docs/08` mã số cũ (P1–P63): chỉ thêm dòng mới, không đổi dòng cũ |

## 4. Việc (làm tuần tự; xong mỗi việc ghi một dòng kết quả)
| # | Việc | Làm thế nào | Xong khi |
|---|---|---|---|
| 1 | **Kiến thức đã chốt trong phiếu có ở docs chưa** | với `P01`, `P02`, `P03`, `P07`: **dò nhanh** (mục "Trạng thái" / "Đã làm" và `grep` các từ khóa chân, số đo, giới hạn), không đọc cả tệp; đối chiếu bảng "Phiếu → docs" ở README; thiếu thì chép **một dòng** sang đúng chỗ docs, kèm nguồn `tệp:dòng`. **Không xóa ở phiếu** | bảng "đã chép / đã có sẵn" 4 phiếu |
| 2 | **Số trong docs khớp mã** | đối chiếu: số bài test (backend 761, frontend 72: chạy lại để lấy số thật), số dòng `esp/esp.ino` (hơn 580, tài liệu cũ còn ghi "396 dòng"), số bài `test_esp_link.py` (17), phiên bản firmware (`0.3-…`), giới hạn Wi-Fi 3 + 3, tên tệp `launcher/` (có `tunnel.ps1`, `giam_sat.ps1`). Sai thì **sửa docs theo mã**, ghi `tệp:dòng` đã đối chiếu | bảng "sai → đúng" |
| 3 | **Việc cần làm còn nằm trong docs** | tìm trong `docs/01`–`11` các dòng là danh sách việc (⏳, "chưa làm", "việc:", "TODO", "cần thử"). Dòng là **việc** → chép sang `P00-viec-can-lam.md` mục 4 (hoặc `P00-thu-nghiem.md` nếu là bài thử), rồi trong docs đổi thành một câu trỏ tới phiếu. Dòng là **kế hoạch dài hạn / ý tưởng** (`docs/09`, `docs/10` mục 11b) → giữ nguyên. **Không chắc thì không chuyển**, ghi vào báo cáo | bảng "dòng → chuyển / giữ / hỏi" |
| 4 | **P00 mục 3 "Đã xong" còn thiếu** | thêm (từ khóa + link, mỗi dòng ≤ 2 câu) các việc 29/11: giám sát cloudflared (`launcher/giam_sat.ps1`), cổng cài Wi-Fi ESP, nhật ký sự kiện ESP, tách P00, quyết định `docs/08` P60–P63. Nguồn: `scripts/P07` mục 3, `esp/README.md`, `docs/08` | đủ 5 dòng |
| 5 | **Kiểm chéo** (bắt buộc cuối) | (a) liên kết `.md` tương đối trong `README.md`, `docs/`, `scripts/` đều trỏ tới tệp có thật (viết đoạn Python tạm, không lưu vào repo); (b) quét `docs/`, `scripts/`, `README.md` tìm tên miền thật, PIN, mật khẩu, tên đường ống: không được có (dùng `plotter.tenmien.com`); (c) `cd backend && python -m pytest tests/test_docs_tools.py` qua; (d) `git diff --stat` chỉ có tệp `.md` | báo kết quả từng lệnh |

## 5. Kiểm chứng (nộp kèm báo cáo)
- Dán **kết quả thật** của (a)–(d) ở việc 5, không tóm tắt.
- Mỗi sửa số ở việc 2: ghi nguồn mã (`tệp:dòng`) đã đọc. Chưa đối chiếu được thì ghi "chưa kiểm chứng", không đoán.
- Báo cáo theo mẫu: **Đã làm · Kiểm chứng · Thấy thêm · Chưa thử · Việc tiếp**.

## 6. Xong khi
- 5 việc có kết quả; việc 3 có bảng quyết định cho từng dòng.
- Không có liên kết gãy; không có bí mật / tên miền thật; `git diff --stat` chỉ `.md`.
- Mỗi tệp trong `scripts/` có dòng `> **Ngày tạo:** … · **Cập nhật:** …` dưới tiêu đề: tệp nào bạn sửa thì đặt **Cập nhật** = ngày thật của lần sửa; tệp mới thì thêm dòng này.
- Không commit, không push. Một lỗi sửa 2 lần chưa xong thì dừng và báo.
