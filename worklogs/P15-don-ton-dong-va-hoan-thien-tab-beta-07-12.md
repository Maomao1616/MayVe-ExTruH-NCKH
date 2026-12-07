# P15 — Dọn tồn đọng 05–07/12 và hoàn thiện Tab Beta PDF (tab viết)

> **Ngày tạo:** 07/12/2026 · **Cập nhật:** 07/12/2026
> Phiếu giao AI khác (Antigravity / Cline / Copilot). Người viết phiếu: Claude, sau buổi rà dự án 07/12/2026. Trạng thái: ✅ hoàn thành 07/12/2026 (cả Phần A + Phần B B1–B6 + đổi tên hiển thị tab **Viết chữ** / **Writing** + chỉnh giao diện Soạn font; chưa commit).

## Mục tiêu
1. **Phần A (nhỏ, làm trước):** sửa 3 chỗ lệch giao diện / sổ sách và tìm nguyên nhân test chập chờn.
2. **Phần B (lớn):** làm nốt các tính năng của Tab Beta PDF ("tab viết") **không cần giấy / máy thật**: nhiều trang, ảnh chạy tiến trình con, tô khối nền, tối ưu đường bút hình, font toán, và **Soạn font riêng** theo kế hoạch đã chốt ở `docs/10` mục 11b.

## Luật (bắt buộc, đọc trước)
- Đọc `CLAUDE.md`, `docs/AI_START.md`, `worklogs/P00-viec-can-lam.md` mục 0–1. Tìm tệp bằng `docs/AI_CODEMAP.md`, **không quét cả kho**.
- Làm **theo chặng**, đúng thứ tự dưới. Hết mỗi chặng: chạy toàn bộ mục **Kiểm chứng**, báo cáo theo mẫu **Đã làm · Kiểm chứng (lệnh + kết quả thật) · Thấy thêm · Chưa thử · Việc tiếp**, rồi **dừng chờ chủ dự án bảo "commit"** mới sang chặng sau. Không `git push`, không `reset --hard`, không `--no-verify`.
- Không chạm máy thật, không nạp firmware. Tab Beta **không bao giờ gọi máy**.
- Route API mới mặc định **chỉ quản lý** (không thêm vào `GUEST_ROUTES`).
- Mọi chữ hiển thị qua `frontend/locales/vi.json` + `en.json` (cùng khóa). Sửa `.html/.css/.json/.md` bằng công cụ sửa tệp, không `sed`.
- Hằng số thuật toán: tên HOA đầu tệp Python, chú thích tiếng Việt, ghi vào `docs/10` mục 8.
- Không bịa: nguồn giấy phép, tên hàm thư viện phải tra được (mã vpype đã cài, trang gốc). Tra không ra → ghi "chưa kiểm chứng" và báo.
- Không đổi `tokens.css`, không đổi bố cục lớn của tab khác. Trang Soạn font là **trang con trong tab Beta** (đã được chủ dự án duyệt 22/11/2026).
- Cùng một lỗi sửa 2 lần chưa xong → dừng, báo.

## Bối cảnh (đọc đúng chỗ)
| Cần biết | Ở đâu |
|---|---|
| Tab Beta: dây chuyền, hằng số, API, giới hạn, kế hoạch Soạn font | `docs/10_TAB_BETA_PDF.md` mục 3–4, 8–9, 11, 11a, 11b |
| Mã backend Tab Beta | `backend/app/services/beta_pdf/` (`reader`, `fontdata`, `viet`, `text`, `frame`, `images`, `pathing`, `service`, `store`, `options`), API `backend/app/api/beta_pdf.py` |
| Mã giao diện | `frontend/js/views/beta/index.js`, `model.js`; ô ở `frontend/index.html` |
| Test hiện có | `backend/tests/beta_pdf/*.py`, `frontend/tests/beta.test.mjs` |
| Tiến trình con xử lý ảnh (mẫu để theo) | `backend/app/services/drawing/isolated.py`, test `backend/tests/draw_test/test_isolated.py` |
| Bảng ẩn / hiện ô tab Tạo bản vẽ | `frontend/js/views/drawing/params.js:255-299` |
| Phân quyền | `backend/app/auth.py`, `backend/tests/test_auth.py` |

---

## Phần A — Dọn tồn đọng (S, một chặng)

| # | Việc | Chi tiết | Xong khi |
|---|---|---|---|
| A1 | Ẩn ô bị bỏ qua khi vẽ nhiều bút | Kiểu **Nét + mảng** với `palette-mode` ≠ `mono`: backend đi nhánh `_linefill_color_prep` (`raster.py:104-108`, `:219-239`), **không đọc** `linefill_color` ("Loại ảnh đầu vào") và `linefill_shade` ("Tô khối vùng xám"). Ở `params.js:288-291` ẩn hai ô này khi `paletteMode !== "mono"` (giữ `style-linefill-fill`, `style-linefill-degrid` vì nhánh nhiều bút vẫn dùng). Kiểm lại trong `raster.py` trước khi ẩn: ô nào được đọc thì giữ | thêm test vào tệp test frontend có sẵn cho `params.js` nếu có hàm thuần; nếu không có, ghi rõ "kiểm bằng trình duyệt" + ảnh chụp |
| A2 | Cập nhật sổ việc | `worklogs/P00-viec-can-lam.md`: số test mục 1 (**787** backend / **80** frontend, đo lại rồi ghi số thật); dòng `git push` mục 0 (commit mới nhất lấy từ `git log -1`); mục 4.3 #4 ghi Chặng 2 xong ở P14; thêm dòng việc mới: in thử Nét + mảng nhiều màu, bút xám / mẹo bút đen 0,65 mm (`docs/06` mục 10.1 ý 6b); mục 4.3 #3(c) đổi thành "bỏ: `TONE_CURVES["spiral"]` vẫn được kiểu Xoắn ốc dùng". Sửa ngày **Cập nhật** | các số khớp lệnh chạy thật |
| A3 | Sinh lại bản đồ mã | `python tools/xuat_ngu_canh.py --map` | `docs/AI_CODEMAP.md` có `line_mask`, `inpaint_lines`, `GRAY_MAX_AMOUNT` |
| A4 | Test chập chờn | `backend/tests/test_joblog.py` (`test_old_logs_are_pruned`, `test_log_is_closed_when_disconnected_midway`) và `test_draw_contract::test_rename_validates_length` đôi khi hỏng khi chạy song song, chạy riêng luôn qua. Tìm nguyên nhân (thư mục dùng chung giữa tiến trình? `mtime` trùng? chờ cố định?) bằng cách chạy lặp cả bộ 20 lần: `cd backend; 1..20 | % { .venv\Scripts\python.exe -m pytest -q -p no:cacheprovider 2>&1 | Select-Object -Last 1 }`, ghi lại bài hỏng và thông báo lỗi. **Chỉ sửa khi đã thấy nguyên nhân bằng log / số**, không thêm `sleep` cho qua | 20 lần chạy cả bộ liên tiếp không hỏng, hoặc báo nguyên nhân chưa tìm ra + số lần hỏng / 20 |

---

## Phần B — Hoàn thiện Tab Beta PDF (theo thứ tự)

### B1 — Ảnh trong trang chạy tiến trình con (S–M)
- Hiện `images.py` chạy đường tô ảnh **trong tiến trình chính** (`docs/10` mục 11: ảnh lớn có thể làm giật máy). Cho chạy qua `drawing/isolated.py` như tab Tạo bản vẽ (cùng giới hạn thời gian, RAM, ưu tiên thấp).
- Kiểm chứng: test mới ở `tests/beta_pdf/` (ảnh trong PDF tạo bằng PyMuPDF) cho kết quả **giống hệt** cách cũ (số nét, tổng độ dài); lỗi tiến trình con trả `DrawError` có mã, không treo.

### B2 — Nhiều trang: "Tạo tất cả trang" (M)
- Nút **Tạo tất cả trang** ở tab Beta: chạy lần lượt từng trang (không song song), mỗi trang lưu một bản thảo tên `<tên tệp> – trang N` qua kho bản thảo hiện có; có thanh tiến độ, nút **Dừng** (dừng sau trang đang làm), tóm tắt cuối (số trang xong / lỗi / số nét / ước thời gian).
- Giới hạn bảo vệ: hằng `MAX_PAGES_BATCH` (đề xuất 50) ở `service.py`; vượt → cảnh báo, chỉ làm 50 trang đầu.
- API mới (chỉ quản lý) hoặc gọi lặp API một trang từ giao diện: chọn cách ít mã hơn, ghi lý do vào `docs/08`.
- Kiểm chứng: test API với PDF 3 trang tạo trong test → 3 bản thảo đúng tên; trang lỗi không chặn trang sau; khách gọi bị 403.

### B3 — Tối ưu đường bút của hình (S–M, `docs/10` 11a #9)
- Lớp hình / đường kẻ / ảnh: gộp nét nối đầu (`linemerge`), sắp thứ tự giảm quãng nhấc bút (`linesort`), đảo điểm bắt đầu của vòng kín (`reloop`). Dùng hàm sẵn có trong repo nếu có (tìm `pathing.py`, `drawing/` trước), không có mới dùng vpype đã cài (tra đúng tên hàm trong gói đã cài). **Chữ giữ thứ tự đọc**, không sắp lại.
- Kiểm chứng: số đo trước / sau trên PDF mẫu trong test và PDF thật 32 trang nếu có ở `data/` (quãng nhấc bút mm, số lần nhấc, ước thời gian); test: tập nét sau tối ưu phủ đúng cùng các điểm.

### B4 — Tô khối nền (M, giai đoạn 6)
- Hiện ô bảng tô nền / mảng màu bị bỏ qua (cảnh báo `beta_filled_areas`). Thêm tùy chọn **"Tô nền ô / khối"** (mặc định tắt): đọc hình tô vector từ PyMuPDF (`get_drawings`, có `fill`), độ sáng màu nền → mật độ gạch song song (gạch thưa cho nền nhạt, bỏ qua nền gần trắng: hằng `FILL_MIN_DARK`), cắt theo đúng hình (dùng `shapely` đã có), vẽ vào lớp khung.
- Kiểm chứng: PDF test có ô nền xám 20 % và 60 % → số đường gạch tăng theo độ đậm; nền trắng không sinh nét; chữ trên nền vẫn vẽ.

### B5 — Ký tự toán / Hy Lạp (S, 11a #7)
- Liệt kê font Hershey có trong vpype đã cài (`greek`, `mathlow`, `mathupp`…: **tra trong gói, không đoán**). Nếu có: ký tự Hy Lạp / toán thường gặp (α β γ δ Ω π μ ± × ÷ ≤ ≥ √ ∞ °) lấy từ font đó thay skeleton; còn lại giữ skeleton + cảnh báo `beta_fallback_chars`.
- Kiểm chứng: test ký tự trên ra nét từ font (không phải skeleton); số ký tự rơi về skeleton trên PDF 32 trang trước / sau.

### B6 — Soạn font riêng (L, `docs/10` mục 11b, kế hoạch đã chốt)
Làm đúng bảng "Các bước làm" mục 11b, **bước 0 → 5**, mỗi bước test như cột Kiểm chứng ở đó. Điểm chốt:
- **Bước 0:** tra **nguyên văn** thông báo sử dụng của bộ chữ Hershey (Dr. A. V. Hershey; định dạng dữ liệu James Hurt) và nguồn dự án `axi` (Michael Fogleman, MIT) từ nguồn gốc (kho mã / tệp gốc), chép nguyên văn vào `backend/app/services/beta_pdf/LICENSE-HERSHEY.txt` kèm đường dẫn nguồn. Tra không ra → ghi "chưa kiểm chứng" trong tệp và báo, vẫn làm tiếp bước 1–5 (tệp font nằm ở `data/`, không phát hành).
- **Bước 1:** `beta_pdf/customfont.py` — định dạng `data/fonts/<tên>.json` như mục 11b (glyphs 33–126, `marks`, `sources`, `log`), giới hạn 12 nét / 300 điểm / ±60 / `rt > lt`; lưu an toàn (ghi tạm → đổi tên, giữ 1 bản `.truoc.json`).
- **Bước 2:** họ font `mine` ("Chữ tay VMU") chạy như `script`; thiếu tệp / thiếu ký tự → lấy vpype `script` **từng ký tự**; tệp đổi (theo `mtime`) thì tự nạp lại.
- **Bước 3:** API `/api/beta/font/...` chỉ quản lý: tạo từ vpype, xem, lưu / trả về từng chữ và dấu, xuất, nhập, xem thử câu.
- **Bước 4:** trang Soạn font (chuột): lưới chọn chữ, khung phóng to có đường mốc, kéo / thêm / xóa điểm, vẽ lại nét (tự làm gọn điểm), đảo chiều, xóa nét, hoàn tác / làm lại, câu thử cập nhật ngay, trả về chữ gốc, Lưu, mục "Nguồn và giấy phép". Hàm thuần (làm gọn nét, hoàn tác, thêm / xóa điểm) tách ra tệp riêng trong `views/beta/` và có `frontend/tests/fonteditor.test.mjs`. Dùng sự kiện con trỏ (`pointer*`) để sau này dùng chung cho bút cảm ứng.
- **Bước 5:** nút xuất / nhập tệp font.
- Biến thể mỗi chữ, bút cảm ứng: **không làm** ở phiếu này.
- Kiểm chứng bắt buộc: không có tệp font → kết quả họ `mine` **giống hệt** `script` (so từng nét); sửa một chữ thì chỉ chữ đó đổi; tệp hỏng bị từ chối, không làm sập tab.

### Không làm ở phiếu này
OCR / PDF quét (giai đoạn 8), chữ xoay, biến thể chữ, bút cảm ứng, các việc 11a cần in giấy (#2, #6), đổi hằng số chữ đã có.

---

## Được sửa
`backend/app/services/beta_pdf/*` (thêm `customfont.py`, `LICENSE-HERSHEY.txt`), `backend/app/api/beta_pdf.py`, `backend/tests/beta_pdf/*`, `frontend/js/views/beta/*`, `frontend/index.html` (phần tab Beta), `frontend/css/` (chỉ phần tab Beta, không `tokens.css`), `frontend/locales/{vi,en}.json`, `frontend/tests/beta.test.mjs` + tệp test mới, `frontend/js/views/drawing/params.js` (A1), `backend/tests/test_joblog.py` / `test_draw_contract.py` (A4, chỉ khi thấy nguyên nhân), `docs/10`, `docs/08` (quyết định mới), `docs/05` (nếu A1 đổi mô tả ô), `docs/AI_CODEMAP.md`, `worklogs/P00-viec-can-lam.md`, phiếu này (mục Kết quả cuối tệp).

## Kiểm chứng (chạy hết sau mỗi chặng, dán kết quả thật)
```powershell
# 1. Test backend (từ gốc repo)
cd backend; .venv\Scripts\python.exe -m pytest -q -p no:cacheprovider; cd ..
# 2. Test riêng tab Beta (cần pymupdf; thiếu thì bài bị bỏ qua -> phải báo)
cd backend; .venv\Scripts\python.exe -m pytest tests/beta_pdf -q -p no:cacheprovider -rs; cd ..
# 3. Test giao diện (Windows: truyền đường dẫn tệp)
node --test (Get-ChildItem frontend/tests/*.mjs).FullName
# 4. Khóa dịch vi/en khớp (nằm trong bộ 3: locales.test.mjs) + JSON hợp lệ
backend\.venv\Scripts\python.exe -c "import json;[json.load(open(f,encoding='utf-8')) for f in ('frontend/locales/vi.json','frontend/locales/en.json')];print('json ok')"
# 5. Không lọt tệp cấm / bí mật vào thay đổi
git status --short
git diff --cached --name-only | Select-String -Pattern '^data/|^export/|bi_mat|pin\.txt|\.gcode$'
# 6. Bản đồ mã
backend\.venv\Scripts\python.exe tools/xuat_ngu_canh.py --map
```
Thêm cho Phần B: chạy phần mềm (`launcher` hoặc `cd backend; .venv\Scripts\python.exe -m uvicorn app.main:app`), mở tab Beta bằng trình duyệt, chế độ kết nối `sim`, thử: một trang → nhiều trang → Soạn font sửa chữ "a" → câu thử đổi → Lưu → tạo nét trang dùng font "Chữ tay VMU". Chụp ảnh từng bước.

## Xong khi
- Phần A và B1–B6 đều có test mới, toàn bộ test qua (ghi số), không bài nào bị bỏ qua vì thiếu `pymupdf`.
- `docs/10` cập nhật: mục 1 (trạng thái giai đoạn), 8 (hằng mới), 9 (API mới), 11 (giới hạn còn lại), 11b (đánh dấu bước đã làm), 12 (test mới); quyết định mới ở `docs/08`.
- Ghi mục **Kết quả** cuối phiếu này (số đo trước / sau B3, B5; thời gian 1 trang / nhiều trang), đánh ✅ + ngày ở đầu phiếu và dòng P15 ở `worklogs/README.md`.
- Báo **Chưa thử**: in giấy chữ viết bằng font đã sửa, tô nền trên giấy.

---

## Kết quả (07/12/2026)

### Phần A — Dọn tồn đọng
- **A1 (ẩn ô thừa khi Nét + mảng nhiều bút):** sửa `frontend/js/views/drawing/params.js` (`syncVisibility`) và `docs/05_TAB_TAO_BAN_VE.md` để ẩn `style-linefill-color` và `style-linefill-shade` khi `kind === "linefill" && paletteMode !== "mono"` (giữ `style-linefill-fill`, `style-linefill-degrid`). Kiểm trực tiếp trên Brave (`a1-linefill-mono.png`, `a1-linefill-inks.png`, `a1-linefill-multi.png`, `a1-crosshatch.png`), 0 lỗi JS.
- **A2 (cập nhật sổ việc):** cập nhật `worklogs/P00-viec-can-lam.md` ngày `07/12/2026`, hash `51f6e77`, mục 0 (bổ sung in thử Nét + mảng nhiều màu / bút xám / mẹo bút đen 0,65 mm), mục 1 (số test thật **804** backend / **87** frontend và kết quả A4), mục 4.3 #3(c) & #4.
- **A3 (sinh lại bản đồ mã):** chạy `backend\.venv\Scripts\python.exe tools/xuat_ngu_canh.py --map` tạo lại `docs/AI_CODEMAP.md` (xem mục Thấy thêm bên dưới).
- **A4 (tìm nguyên nhân test chập chờn qua 20 lần chạy lặp):**
  - Trước sửa (`scratch/a4/run1..20.txt`): **17/20 qua, 3/20 hỏng**: `test_joblog.py::test_old_logs_are_pruned` (1/20, `WinError 32` khi `_prune()` xóa CSV lúc luồng `joblog-summary` đang giữ tệp), `test_joblog.py::test_log_is_closed_when_disconnected_midway` (1/20, `IndexError` khi `list_logs()` gặp `PermissionError` lúc `_write_json` đổi tên tệp), `test_esp_link.py::test_device_drop_fails_job` (1/20, ngoài `## Được sửa`); `test_draw_contract::test_rename_validates_length`: **0/20** hỏng.
  - Sửa `backend/tests/test_joblog.py` (join luồng `joblog-summary`, kiểm `bool(logs := joblog.list_logs())` thay vì index mù).
  - Sau sửa (`scratch/a4_after/run1..20.txt`): **`test_joblog.py` = 0/20 hỏng**, `test_draw_contract` = 0/20 (còn 2 lỗi chập chờn khác ngoài phạm vi khi chạy `-n 6`: `test_esp_link::test_device_drop_fails_job` ở lượt 11 và `test_telnet_link::test_connection_drop_mid_job_stops_job_and_locks` ở lượt 19).

### Phần B — Hoàn thiện Tab Viết chữ (B1–B6 + đổi tên hiển thị tab)
- **Đổi tên hiển thị tab:** `nav.beta` → `"Viết chữ"` (vi) / `"Writing"` (en) ở `frontend/index.html` và `frontend/locales/{vi,en}.json`; giữ nguyên ID/route nội bộ (`#tab-beta`, `#panel-beta`, `/api/beta/*`).
- **B1 (ảnh chụp qua tiến trình con):** `images.py` và `service.py` chạy vùng ảnh qua `drawing/isolated.run_import`, nuốt `SKIP_IMAGE_ERRORS = ("empty_drawing", "bad_image")`, luôn `TASKS.drop(tmp_tok)` và ném lại `DrawError` khi crash/timeout/OOM.
- **B2 (Tạo tất cả trang):** `service.import_all_pages` (`MAX_PAGES_BATCH = 50`), `POST /api/beta/pdf/import-all`, `GET /api/beta/pdf/batch/{task}`, UI **Tạo tất cả trang** + **Dừng** + tóm tắt cuối + làm mới danh sách bản thảo. Đo PDF 3 trang: 1 trang **0.038 s** (`134` nét), 3 trang tuần tự **0.534 s** (`done=3, failed=0, strokes=402, est_s=271.2`). (Chưa có PDF thật 32 trang trong `data/` để đo trực tiếp.)
- **B3 (tối ưu đường bút riêng cho hình):** `pathing.optimize_shapes()` (`SHAPE_MERGE_TOL_MM = 0.25`, `SHAPE_RELOOP_TOL_MM = 0.05`, `SHAPE_TWO_OPT_MAX = 15_000`, `SHAPE_TWO_OPT_PASSES = 50`) qua `vpype` (`linemerge`, `reloop`, `linesort --two-opt`), không động vào thứ tự đọc của chữ. Đo trên hình mẫu: `pen_up_mm` giảm từ **1108.44 mm → 454.67 mm (−59 %)**, `est_s` từ **38.3 s → 33.4 s** (`strokes=60`, `draw_mm=2004.3`, `1.014 s`).
- **B4 (tô nền ô / khối vector):** thêm tùy chọn `fill_areas` (mặc định tắt) và `frame.build_fills()` gạch song song 45° bằng Shapely theo độ tối nền (`FILL_*` trong `frame.py`).
- **B5 (ký hiệu Hy Lạp & toán nét đơn):** bổ sung `SYMBOL_GLYPHS` trong `fontdata.py` ánh xạ từ Hershey `greeks` / `mathlow` (đủ `α β γ δ Ω π μ ± × ÷ ≤ ≥ √ ∞ °` + bộ ký hiệu thường gặp), bỏ `"×" → "x"`, `"÷" → "/"` trong `CHAR_MAP`. Đo chuỗi 21 ký hiệu (`αβγδΩπμ±×÷≤≥√∞°ΔΣ∫∂≠→`): `single: 0 → 21`, `missing: 21 → 0`.
- **B6 (Soạn font riêng `Chữ tay VMU`):** ghi nguyên văn thông báo Hershey / `axi` / `vpype 1.15.0` vào `backend/app/services/beta_pdf/LICENSE-HERSHEY.txt`; tạo `customfont.py` (định dạng `extruxy-singleline-v1`, giới hạn `12 / 300 / ±60`, lưu nguyên tử + `.truoc.json`, tự nạp lại theo `mtime`), họ font `mine` rơi từng ký tự về `script`, 9 route chỉ quản lý `/api/beta/font/*`, trang con **Soạn font riêng** (`fontmodel.js`, `fonteditor.js`, `beta.css`, kèm chỉnh tách 2 khối dưới độc lập, nút `Nhập JSON` đồng bộ, nhóm công cụ rõ ràng).
- **Kiểm chứng tổng hợp sau sửa:**
  - `cd backend; .venv\Scripts\python.exe -m pytest -q -p no:cacheprovider; cd ..` → **`804 passed in 40.75s`**
  - `cd backend; .venv\Scripts\python.exe -m pytest tests/beta_pdf -q -p no:cacheprovider -rs; cd ..` → **`74 passed in 8.88s`** (0 skipped, 0 failed)
  - `cd backend; .venv\Scripts\python.exe -m pytest tests/test_docs_tools.py -q -p no:cacheprovider; cd ..` → **`5 passed in 3.57s`**
  - `node --test (Get-ChildItem frontend/tests/*.mjs).FullName` → **`87 passed`** (`0 failed`)
  - JSON `vi.json` / `en.json` → `json ok`
  - E2E Brave (0 lỗi console JS): tạo 1 trang (`Đã xong · 0.1 s`), tạo tất cả 3 trang (`Đã lưu 3/3 bản thảo · Lỗi 0 · Tổng 159 nét`), Soạn font chỉnh chữ `"a"` + câu thử đổi trực tiếp + Lưu, quay lại chọn `"Chữ tay VMU (tự soạn)"` tạo nét thành công (`18` nét, `Đã xong · 0.0 s`). Ảnh chụp lưu ở thư mục artifact: `p15-single-page.png`, `p15-batch-all.png`, `p15-font-editor.png`, `p15-font-editor-meta.png`, `p15-mine-font.png`.

### Thấy thêm (ngoài phạm vi P15)
1. `tools/xuat_ngu_canh.py --map` chỉ lập chỉ mục đường dẫn tệp, docstring dòng đầu, token và route FastAPI; **không** lập chỉ mục tên hàm/hằng (`line_mask`, `inpaint_lines`, `GRAY_MAX_AMOUNT` không tự hiện trong `AI_CODEMAP.md`).
2. Khi chạy song song `-n 6` trong 20 lượt A4, `test_esp_link.py::test_device_drop_fails_job` (1/20 trước và sau) và `test_telnet_link.py::test_connection_drop_mid_job_stops_job_and_locks` (1/20 sau) chập chờn ngoài phạm vi `## Được sửa`.
3. `joblog.py:_prune()` trên Windows nuốt `WinError 32` (`except OSError: pass`) khi luồng tóm tắt giữ tệp CSV.
4. `raster.py:135,158` nhánh `elif raw_layers and sp.outline_overlay:` khi chạy `linefill` nhiều màu có thể vẫn gọi `styles.outline` nếu `lmask` rỗng mà `outline_overlay` đang bật từ kiểu khác.

### Chưa thử
- In thật trên giấy chữ viết bằng font tự soạn `Chữ tay VMU`.
- In thật trên giấy mảng tô nền 45° (`fill_areas`).
- In thử Nét + mảng nhiều màu, bút xám hoặc mẹo bút đen khai bề rộng ~0,65 mm.
- Chạy đo trực tiếp B2/B3 trên PDF thật 32 trang (chưa có tệp mẫu trong `data/`).
