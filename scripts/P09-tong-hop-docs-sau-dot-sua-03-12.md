# P09 — Tổng hợp docs sau đợt sửa thuật toán / giao diện / ESP (03/12/2026)

> **Ngày tạo:** 03/12/2026 · **Cập nhật:** 03/12/2026
> Trạng thái: ✅ 03/12/2026 xong phần tài liệu (chưa commit). Người nhận: Cline / DeepSeek (thực hiện bởi Antigravity theo lệnh chủ dự án). Người duyệt: chủ dự án. **Phiếu chỉ sửa tài liệu (`docs/`, `scripts/`), không sửa mã, không chạm `esp/`, `backend/`, `frontend/`.**

## Prompt để giao (dán nguyên khối này cho AI nhận việc)

> **Written for:** Cline / DeepSeek, người nhận việc rà và tổng hợp tài liệu dự án ExtruXY (không phải lập trình viên cuối; chủ dự án là sinh viên điện tử).
>
> Đọc theo thứ tự: `CLAUDE.md`, `docs/AI_START.md`, `scripts/README.md`, `scripts/P00-viec-can-lam.md` (mục 0–1), rồi phiếu này. **Đừng quét cả kho.** Việc của bạn: làm cho `docs/` khớp **mã hiện tại** sau đợt sửa 03/12/2026 (mục 2), không viết lại cả tệp, không tạo tệp docs mới, không xóa gì ở phiếu. Mỗi mục kiến thức ghi **một chỗ**, kèm `tệp:dòng` của mã làm bằng chứng; con số nào bạn không kiểm được bằng mã thì ghi "chưa kiểm chứng".
>
> Luật cứng: không sửa mã; không `git commit`, không `git push`; không mở / in `data/pin.txt`, `data/mang.txt`, `data/esp_key.txt`, `esp/bi_mat.h`; không ghi tên miền thật, mã đường ống thật, PIN vào tệp nào; sửa `.md` bằng công cụ Edit/Write (không `sed`, không heredoc). Mâu thuẫn giữa docs và mã thì **mã thắng**; ghi chỗ mâu thuẫn vào báo cáo. Báo cáo cuối theo mẫu: **Đã làm · Kiểm chứng · Thấy thêm · Chưa thử · Việc tiếp**.

## 1. Mục tiêu (một câu)
Mọi thay đổi và điều tìm ra trong ngày 03/12/2026 (và các điều tìm ra 30/11 chưa vào docs) nằm **đúng một chỗ** trong `docs/`, khớp mã, có bằng chứng `tệp:dòng`; `P00` phản ánh việc còn lại.

## 2. Bối cảnh: danh sách việc cần tổng hợp

Mã đã đổi (cây làm việc chưa commit, 76 test frontend + 763 test backend qua ngày 03/12). Agent trước đã cập nhật một phần `docs/01, 05, 06, 08` và `P00`; việc của bạn là **soát lại cho đủ, không trùng, không mâu thuẫn**, rồi bổ sung phần còn thiếu ở bảng dưới.

### 2.1 Đã đổi trong mã (đối chiếu docs có đủ chưa)
| Thay đổi | Mã | Docs cần có |
|---|---|---|
| `MAX_LINES` 200 000 → 500 000; `machine.py` dùng chung `MAX_LINES` (trước là số cứng) | `backend/app/services/job.py:19`, `backend/app/api/machine.py` | `docs/06` (giới hạn), `docs/05` mục 7 (API) |
| Kho bản thảo mặc định 500 → 1024 MB (máy chủ dự án đã đặt riêng ở `data/draw_settings.json`) | `backend/app/services/drawing/drafts.py` (`DEFAULTS`) | `docs/05` |
| `OVERSAMPLE` 1,3 → **2,0** (0,31 → 0,20 mm/điểm ảnh, bút 0,4); đồng bộ hai nơi + sinh lại số chuẩn | `raster_in.py:19`, `frontend/js/lib/imageprep.js:6`, `frontend/tests/fixtures/side_cases.json` | `docs/06` mục 3 (dòng ~130–134), bảng hằng số (dòng ~713), `docs/08` P5; **số đo trước/sau** do agent trước chạy (phong-canh.jpg: sai tông đan chéo 0,2032 → 0,1895, flow 0,0759 → 0,0720; outline 563 → 737 nét): ghi kèm nhãn "agent đo, `refine_passes=0`" |
| Xem trước nhiều màu dùng `multiply` (canvas + `preview.svg` bản thảo; chỉ bật khi có giấy và ≥ 2 lớp) | `frontend/js/views/drawing/canvas.js` (dòng ~210, ~286), `drafts.py` (`preview_svg`, màu bút lấy từ tên lớp) | `docs/05` |
| Preset Ảnh 2D (`flat2d`) đổi `crosshatch` → `flow` (+ lớp viền) | `frontend/js/views/drawing/presets.js` | `docs/05`, `docs/08` |
| Bộ bút mới: `rybk`, `custom` (2–4 màu trong 12 màu, tự xếp nhạt → đậm), tham số `ink_c1..ink_c4` | `palette.py` (`INK_COLORS`, `resolve_inks`), `spec.py`, `raster.py`, `index.html`, `params.js`, `vi.json`, `en.json` | `docs/05` mục 7, `docs/06` mục 10.1, `docs/08` P44 |
| Dán ảnh Ctrl+V ở tab Tạo bản vẽ; nút **Gợi ý theo ảnh** (JS thuần, offline: đo sáng, tương phản, tông da, màu rực → đề xuất preset + bản màu) | `frontend/js/views/drawing.js`, `frontend/js/lib/suggest.js` (mới), `tonepreview.js`, `drawing.css`, `index.html`, `frontend/tests/suggest.test.mjs` (mới) | `docs/05`, `docs/03`/`AI_CODEMAP.md` (tệp mới: chạy `python tools/export_context.py --map`) |
| Sửa lỗi canvas 0×0 làm `drawImage` lỗi khi F5 ở tab Tạo bản vẽ; nhãn "Nét bút 1–4" đổi theo màu của bộ bút (agent báo; **tự kiểm lại trước khi ghi**) | `frontend/js/views/preview.js` (~159-160, ~362-375), `frontend/js/views/drawing/params.js` (~294-301) | `docs/05` (mục lỗi / nhãn) |
| ESP: byte rác từ MKS → `?` trước khi đóng khung JSON (tránh `Invalid UTF-8`, mã 1007); commit `093f00b`, **chưa biên dịch** | `esp/esp.ino:253-255` | `docs/07` mục 13.6 (đã ghi 30/11; kiểm đủ chưa), `esp/README.md` |

### 2.2 Điều tìm ra khi trả lời chủ dự án (chưa chắc đã vào docs; kiểm từng dòng)
1. **Cơ chế key ESP.** ESP gửi tin `hello` đầu tiên chứa `key` (`esp/esp.ino:304`); máy chủ so bằng `secrets.compare_digest` với dòng đầu `data/esp_key.txt` (≥ 16 ký tự), sai / thiếu / không có `hello` trong 5 s thì đóng WebSocket mã 4401; thiếu tệp key thì từ chối mọi ESP; key không lưu trong bộ nhớ phiên (`backend/app/api/device.py` quanh dòng 34–66). **Máy chủ không đưa key cho ESP**; hai bên phải trùng. ESP tin máy chủ bằng chứng chỉ TLS (`chung_chi.h`), là lớp riêng. Ghi ở `docs/07` mục 13.
2. **Đổi máy treo** (máy bạn thay PC nhà): cách A (dùng lại đường ống: chuyển `data/cloudflared/<UUID>.json` + `data/mang.txt` + `esp_key.txt` đúng key trong `bi_mat.h`; ESP **không cần nạp lại**; PC nhà phải tắt cloudflared vì hai máy cùng một đường ống thì Cloudflare chia yêu cầu) và cách B (đường ống mới, ví dụ `plotter2`: phải đổi tên miền / key trong `bi_mat.h`, biên dịch và nạp lại ESP; chưa kiểm `chung_chi.h` còn đúng với tên miền mới). Bảng hai cách ở `docs/07`. Không ghi tên miền thật: dùng `plotter.tenmien.com`.
3. **Màu đèn ESP khi không có máy chủ.** Tím (`heldForLoss`) chỉ khi đang `busy` và 6 s không nhận khung (`esp.ino:607`); rảnh mà chưa nối được thì đèn cam và thử nối WebSocket lại mỗi 2 s (`esp.ino:459`); mất Wi-Fi thì quét 3 s/lần, quá 60 s phát Wi-Fi cài đặt (`esp.ino:49`). Máy chủ đóng nếu không có `hello` trong `HELLO_TIMEOUT_S` 5 s. **ESP không tự ngắt vì bắt tay lâu.** Ý "ngủ khi mất máy chủ > 30 s" đã bàn, **chưa làm** (ngủ sâu = khởi động lại, mất nhật ký RAM, kho lệnh): ghi vào `P00` mục việc tùy chọn.
4. **Đường cong tông chỉ áp cho đan chéo.** Flow không áp (`tone_cover` trả nguyên nếu kiểu không có bảng, `styles.py:85-96`; khớp `docs/08` P30). **Xoắn ốc cũng không áp:** `spiral_groups` không gọi `_toned` / `tone_cover` (`styles.py:243-253`), `REFINE_KINDS` ghi rõ xoắn ốc "không theo đường cong tông" (`styles.py:557`); khóa `"spiral"` trong `TONE_CURVE_STYLES` / `TONE_CURVES` (`styles.py:70-78`) là **di tích** chưa dùng. **Sửa mâu thuẫn (đã đảo chiều sau kiểm 03/12):** `docs/06` dòng ~322 ("xoắn ốc không dùng đường cong tông") **đúng**; dòng ~402 (áp cho "gạch chéo và xoắn ốc") và `docs/08` P21 (nhắc xoắn ốc có bảng) **cần sửa** theo mã. Việc dọn khóa di tích ở `styles.py:70-78` là việc mã, không làm ở phiếu này, ghi vào `P00`.
5. **Khoảng cách nét của flow co theo bề rộng bút:** `sep = spacing_scale × line_w ÷ độ phủ` (`flow.py:77`); `FLOW_MIN_SEP_LINES` 1,1 (`flow.py:29`); ô ảnh "đường đã vẽ" `OCC_PX_MM` 0,1 mm (`flow.py:41`). Vệt trắng vùng tóc đen **không do bề rộng bút khác nhau** (đã thử cả bốn bút 0,4, vẫn còn) mà do vùng sáng thật của ảnh (`FLOW_WHITE` 0,08, `flow.py:31`: dưới độ phủ này để giấy trắng). Nghi vấn "lưới 0,1 mm quá thô cho bút 0,2": đọc mã cho thấy bán kính kiểm 0,7 × 1,1 × 0,2 = 0,154 mm, đổi ra ô là `max(1, int(0,154 / 0,1))` = 1 ô = 0,10 mm, hụt khoảng 35 % (`flow.py:41,91`). Đây là **suy luận từ mã, chưa đo trên bút 0,2**: ghi ở mục việc chưa chốt của `P00`, không ghi như sự thật.
6. **Tách mực mỗi lớp tính độ đậm riêng:** `dark` chung → `separate_inks` chia thành bản đồ từng bút `dark × phần mực` (`palette.py:196`) → mỗi lớp chạy `fill_groups` với bề rộng bút của lớp đó (`raster.py:94-98`). **Lỗi trong mã (đọc xác nhận 03/12, chưa sửa, chưa có test):** `raster.py:73-75` hạ `rp.pen_width_mm` về bút **mảnh nhất**; `raster.py:106` lại đưa số đó vào `styles.outline(...)` thay vì `ink_widths[-1]` (bút cuối, thường là bút đen). Bút màu 0,2 + bút đen 0,4 thì viền bị tính theo 0,2. Không ảnh hưởng ca CMYK 0,2 / 0,4 / 0,4 / 0,2 (bút đen = bút mảnh nhất). Ghi vào `docs/06` mục 10.1 như "giới hạn đã biết" và vào `P00` thành việc mã (đổi một dòng + test), **không sửa mã trong phiếu này**. Phí phạt bút màu (`palette.py:167,176`) làm tím / xanh lá ít xuất hiện; "Độ nổi màu" giảm phí đó. Ghi giới hạn: ảnh thật (chân dung) ít bão hòa → bộ tách mực dồn về bút đen, chỉ môi / má có hồng; bộ màu hợp anime / tranh 2D, chân dung thật nên dùng một màu (đen) hoặc đen + hồng. Số trên là quan sát trên màn hình, **chưa in giấy**.
7. **Bút mới của chủ dự án (03/12):** Pentel 0,2, Marvy 0,2 (có vàng), vài bút ~0,3, một bút vàng 0,4. Nét đo thật trên giấy **chưa đo**; ô tab vẽ nhập theo danh nghĩa. Cập nhật `docs/02` hoặc `docs/05` chỗ liệt kê bút (kèm "chưa đo"). Luật cũ "không mua 0,2" của ghi chú hồ sơ bút đã lỗi thời.
8. **Giao diện thanh trạng thái:** "Đang kiểm tra backend…" là trạng thái tạm lúc trang mới mở; `/api/health` trả `{"ok":true,…}` khi backend sống. Chỉ cần thêm một dòng vào mục lỗi thường gặp nếu `docs/05` / `docs/07` có chỗ đó.

### 2.3 Việc của luật chung (ngoài repo, KHÔNG làm trong phiếu này, chỉ ghi nhận)
- Junction `~\.gemini\config\rules` → `D:\OneDrive\AI-Lab\Rules` do chủ dự án tự chạy (agy bị sandbox chặn). Đề xuất thêm một dòng "Quyền" vào `AI-Lab\Rules\01-luat-thep.md` **chờ chủ dự án duyệt**. Không sửa trong repo này.

## 3. Được sửa
`docs/01, 02, 03, 05, 06, 07, 08`, `docs/AI_CODEMAP.md` (chỉ bằng `python tools/export_context.py --map`), `scripts/P00-viec-can-lam.md`, `scripts/README.md` (dòng ngày + bảng). **Không sửa:** mã, `esp/`, `webui/`, `frontend/assets/css/tokens.css`, `data/`.

## 4. Kiểm chứng
| Lệnh | Mong đợi |
|---|---|
| `python tools/export_context.py --map` | `AI_CODEMAP.md` có `suggest.js`, `suggest.test.mjs` |
| `python <script kiểm liên kết>` (như phiếu P08; hoặc `grep -rn "](" docs scripts` rồi đối chiếu tệp đích) | không liên kết gãy |
| `grep -rniE "pin|mật khẩu|\.tech|\.com" docs scripts` (đọc kết quả, che giá trị) | không PIN, không tên miền thật, không mã đường ống |
| `grep -n "1,3" docs/06_THUAT_TOAN_XU_LY_ANH.md` | không còn chỗ nào mô tả `OVERSAMPLE` = 1,3 như hiện tại (chỉ còn trong câu "trước 03/12 là 1,3") |
| `cd backend && python -m pytest -q -n 6` và `node --test frontend/tests/*.mjs` | 763 qua; 76 qua (nếu khác, báo, không sửa mã) |
| Đối chiếu từng `tệp:dòng` đã trích | dòng thật tồn tại, khớp nội dung |

## 5. Xong khi
- Mỗi hàng ở bảng 2.1 và mỗi mục ở 2.2 có đúng **một** chỗ trong `docs/`, không trùng, không mâu thuẫn (đặc biệt `docs/06` dòng ~322 vs ~402).
- Điều chưa kiểm (lưới 0,1 mm cho bút 0,2; viền dùng `rp.pen_width_mm`; in giấy; bộ màu trên giấy thật; biên dịch `esp.ino` bản lọc byte rác) nằm ở `P00` mục "chưa kiểm", không viết như sự thật trong `docs/`.
- `P00` mục 0 cập nhật: việc kế tiếp = chủ dự án in thử vùng nhỏ, đo nét bút 0,2 / 0,3, biên dịch + nạp ESP, tách nguồn lỗi 502 khi Tải cấu hình qua ESP.
- Báo cáo cuối đủ 5 mục, liệt kê mọi chỗ **mã mâu thuẫn docs** và quyết định đã chọn. Không commit; chủ dự án bảo "commit" thì Claude commit từng việc.

## 6. Việc chủ dự án giữ lại (AI không làm)
Biên dịch / nạp ESP, in giấy, đo nét bút, bấm kết nối máy, `git push`, gửi `bi_mat.h` / `esp_key.txt` cho bạn qua kênh riêng.
