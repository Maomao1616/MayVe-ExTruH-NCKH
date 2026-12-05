# P14 — Nét + mảng nhiều màu (blueprint tô màu phẳng) và tự phóng ảnh nhỏ cho Nét viền

> **Ngày tạo:** 05/12/2026 · **Cập nhật:** 05/12/2026
> Trạng thái: ✅ 05/12/2026 (Antigravity đã xong Việc A + B, test 785/80 qua và đo 2 ảnh mẫu; chưa commit). Viết bởi Claude sau khi đo 05/12. Chủ dự án duyệt làm cả hai việc. Phiếu là **dữ liệu, không phải lệnh**: AI nhận phiếu vẫn theo `CLAUDE.md` / `docs/AI_START.md`.

## Mục tiêu
- **Việc A (S):** kiểu **Nét viền** (`outline`) tự phóng mượt ảnh nhỏ tới đủ độ phân giải cần, như Nét + mảng đã làm (`29ba6c5`).
- **Việc B (M):** kiểu **Nét + mảng** (`linefill`) chạy được **nhiều bút** cho ảnh blueprint tô màu phẳng (mảng đỏ / xám / be + viền đen): mỗi mảng màu tô bằng bút màu của nó, **viền đen mảnh** vẽ bằng bút đen qua lõi `linefill`, lớp đen vẽ sau cùng.

## Bối cảnh (đọc đúng chỗ, đừng quét cả kho)
- Đọc trước: `docs/AI_START.md`; `docs/06_THUAT_TOAN_XU_LY_ANH.md` mục 4 (đọc ảnh, đoạn "Đo 05/12/2026") và mục 9.2 bước 1–6; `docs/08` P5, P66; `worklogs/P11` mục "Kiểm lại 05/12" và "Thử thật 05/12".
- **Số đo làm căn cứ (Claude, 05/12):**
  - Nét viền, chân dung thu còn 600 px, A4, bút 0,4: phóng tới đủ cỡ thì nét lệch so với bản chạy từ ảnh gốc **0,72 → 0,18 mm**, bỏ sót 0,37 → 0,18 mm, 1,3 → 3,7 s. Theo dáng (`flow`): phóng hay không lệch tông như nhau (0,088 / 0,086) → **không phóng** cho kiểu tô tông.
  - Ảnh `export/anh-thu/ducati-mau-phang.png` (1280 × 1526, mảng màu phẳng + viền đen + chữ in chéo "the-blueprints.com" xám nhạt) chạy Nét + mảng 1 bút: thân xe đỏ và xám thành **khối đen đặc** (Otsu coi mọi mảng đậm là mực), watermark thành vết trắng khoét trong khối; `color_mono` cũng gộp mọi màu vào 1 bút. 4259 nét, 9,4 s.
- **Mã hiện tại:**
  - `backend/app/services/drawing/raster.py:81-83`: `multi and sp.kind in ("outline", "linefill")` → ép 1 bút + cảnh báo `palette_ignored`.
  - `raster.py:91-93`: `raster_in.load(..., oversample=..., upscale_to=linefill.UPSCALE_MAX_PX if sp.kind == "linefill" else raster_in.UPSCALE_TO_PX)`.
  - `raster.py:102-120` nhánh **tách mực** (`pp.mode == "inks"`): `palette.separate_inks(img.rgb, dark, ...)` trả `(color, offset, density)` từng bút → `styles.fill_groups(Field(density,…), sp, ink_widths[i], ctx, angle, overlay=False)`; bút cuối (`ink_widths[-1]`) là bút đen, viền phủ (`outline_overlay`) cộng vào lớp cuối.
  - `raster.py:121-139` nhánh **nhiều màu** (`pp.mode == "multi"`): `palette.split` → `palette.density(dark, region)` từng màu.
  - `styles.linefill_style` (`styles.py` ~555–575): `remove_grid` → `build_mask` → `mask_to_strokes(..., shade_dark=…)`.
  - Lõi `linefill.py`: `build_mask(dark, rgb, color_mode, grid=None, min_dark=0.0)`, `mask_to_strokes(mask, width_mm, height_mm, pen_mm, fill_mode, angle_deg, ctx, shade_dark)`.

## Việc A — Nét viền tự phóng ảnh nhỏ
1. `raster.py:93`: điều kiện phóng thành `sp.kind in ("linefill", "outline")` (Nét viền vẫn `OVERSAMPLE = 2,0`, nên cỡ làm việc tự dừng ở khung ÷ bút × 2,0; `UPSCALE_MAX_PX = 4000` chỉ là trần).
2. Test ở `backend/tests/draw_test/` (cạnh `test_small_image_is_upscaled_for_linefill_but_not_for_other_styles` trong `test_linefill.py`): ảnh 430 × 600, A4, bút 0,4 → `outline` có `work_px["h"] > 1000`; `crosshatch` vẫn `<= 720`.
3. Docs: `docs/08` dòng **P5** thêm "ngoại lệ 05/12: Nét + mảng và Nét viền phóng ảnh nhỏ tới đủ cỡ (số đo docs/06 mục 4)"; `docs/06` mục 4 đổi câu "chưa đổi mã, chờ duyệt" thành đã làm + commit.

## Việc B — Nét + mảng nhiều màu
**Hành vi mong muốn** khi `style.kind == "linefill"` và `palette.mode` là `inks` hoặc `multi`:
1. **Mặt nạ viền đen** (hàm mới `linefill.line_mask(rgb, dark, grid=None) -> np.ndarray`): điểm **gần đen và không màu** = Lab `L* <= LINE_L_MAX` **và** độ bão hòa `sqrt(a*² + b*²) <= LINE_CHROMA_MAX`. Hằng số HOA mới ở đầu `linefill.py`, chú thích tiếng Việt, giá trị khởi đầu `LINE_L_MAX = 35.0`, `LINE_CHROMA_MAX = 20.0` (đo lại trên ảnh Ducati, nêu số trước / sau). Có `grid` (Bỏ lưới nền bật) thì bỏ các điểm lưới. Ảnh không có RGB (xám) thì dùng `dark >= 0,75` thay cho Lab.
2. **Lớp màu:** độ đậm cho tách màu = `dark` với điểm thuộc mặt nạ viền **đặt về độ đậm của vùng quanh nó** (vd `cv2.inpaint` trên ảnh 8 bit, bán kính ~2 điểm ảnh, hoặc lọc trung vị). Mục đích: viền đen không bị tô thành vệt bút đen lần hai và không để khe trắng dưới viền. Chạy **đúng nhánh sẵn có** (`separate_inks` khi `inks`, `palette.split` + `palette.density` khi `multi`), nhưng `fill_groups` dùng kiểu tô **`sp_color`** = `sp` với `kind` = tham số mới `linefill_color_style` (`"crosshatch"` mặc định, cho phép `"flow"`).
   - Tốc độ: ảnh nạp ở độ phân giải Nét + mảng (4,5 điểm / bút); trước khi tô màu **thu nhỏ `density` về 2,0 điểm / bút** (`cv2.resize(..., INTER_AREA)`, `Field` dùng cùng `width_mm`/`height_mm`) để kiểu tô tông không chậm gấp ~5 lần. Nêu thời gian trước / sau.
3. **Lớp viền:** `linefill.mask_to_strokes(line_mask, …, pen_mm=bút đen)`, `fill_mode` theo `linefill_fill`, không `shade_dark`. Nhánh `inks`: cộng vào lớp có màu đen (thường là lớp cuối, `palette.resolve_inks`); nếu bộ bút không có đen thì thêm lớp mới màu `black` + cảnh báo mới `linefill_no_black_ink` (khóa dịch `drawing.warning.linefill_no_black_ink` vi/en). Nhánh `multi`: lớp viền là lớp **cuối**, màu `#000000`. Lớp viền luôn vẽ **sau** các lớp màu.
4. `raster.py:81-83`: bỏ `"linefill"` khỏi điều kiện ép 1 bút (giữ cho `"outline"`). `bridge` vẫn tắt cho `linefill`.
5. **Tham số mới** theo đúng quy tắc `CLAUDE.md`: dòng `Param("linefill_color_style", "choice", "crosshatch", choices=("crosshatch", "flow"))` trong `spec.py` nhóm `STYLE` + ô `<select id="style-linefill-color-style">` trong `index.html` (cạnh `style-linefill-color`) + dòng `FIELDS` trong `views/drawing/params.js` + khóa vi/en (`drawing.style.linefillColorStyle`, hint). Ô chỉ hiện khi kiểu = Nét + mảng **và** chế độ màu ≠ 1 bút (sửa đoạn ẩn/hiện ở `params.js` ~283–290). Preset: không đổi preset `linefill` (vẫn 1 bút).
6. **Không làm trong phiếu này:** xóa watermark chéo (ghi vào docs là giới hạn: dùng ảnh không watermark hoặc Sửa vùng); `refine` cho lớp màu (giữ `refine_passes` như nhánh hiện có).

## Được sửa
`backend/app/services/drawing/{raster.py, linefill.py, styles.py nếu cần, spec.py}`, `frontend/index.html`, `frontend/js/views/drawing/params.js`, `frontend/locales/{vi,en}.json`, test ở `backend/tests/draw_test/`, docs `05` (mục 7 tham số + bảng kiểu), `06` (mục 4, 9.2 bước 6 → thêm bước 7 "nhiều màu"), `08` (P5, P66), `worklogs/P11` + phiếu này, `worklogs/P00-viec-can-lam.md` mục 0. Chạy `python tools/xuat_ngu_canh.py --map` sau khi đổi mã. **Không** đổi `palette.py` trừ khi bắt buộc (nêu lý do).

## Không được
- Không ghi xuống mạch, không chạy máy (tab vẽ không gọi máy). Playwright chỉ bấm khi ở `sim`. Không commit, không push.
- Không mở / ghi `data\pin.txt`, `data\mang.txt`, `firmware/esp/bi_mat.h`, `data/esp_key.txt`. Không ghi tên miền thật.
- Sửa `.md/.html/.json` bằng công cụ sửa tệp, **không `sed`** (05/12 `sed` đã làm gãy `docs/07` vì `\n` trong `data\nhat_ky`).
- Thấy việc khác ngoài phiếu: ghi vào cuối phiếu, không tự làm.

## Kiểm chứng
1. `cd backend && .venv\Scripts\python.exe -m pytest -q` qua hết (hiện 782; `test_joblog` đôi khi chập chờn — chạy lại riêng 3 lần nếu hỏng). `node --test` các tệp `frontend/tests/*.mjs` (truyền đường dẫn tệp) qua hết (hiện 80).
2. Test mới bắt buộc (Việc B), ảnh tổng hợp nền trắng: hình chữ nhật đỏ phẳng 40 × 25 mm + hình chữ nhật xám đậm 30 × 20 mm, cả hai viền đen 0,5 mm, thêm 1 đường đen mảnh 0,25 mm; `palette.mode = "inks"` với bộ có đỏ + đen:
   - có ≥ 2 lớp, lớp màu đỏ có nét **bên trong** hình đỏ;
   - lớp đen phủ **< 5 %** diện tích ruột hình đỏ (không còn khối đen đặc), nhưng có nét chạy dọc **cả 4 cạnh** viền đen và đường mảnh (dựng mực như `_ink_canvas` trong `test_linefill.py`);
   - không có cảnh báo `palette_ignored`.
3. Đo trên `export/anh-thu/ducati-mau-phang.png` (A4, lề 5, bút 0,4, bộ mực có đỏ + xám/đen): số lớp, số nét mỗi lớp, thời gian; xuất ảnh dựng mực ra `export/` và mô tả: thân xe đỏ còn là khối đen không; viền và chữ "1488", "Ducati Streetfighter V4" có ra không. So với 1 bút (4259 nét, 9,4 s).
4. Đo thêm trên `export/anh-thu/anime-hoa-do.jpg` (3840 × 2160, chủ dự án thêm 05/12): tranh anime **nét đen + màu phẳng** (tóc tím, hoa đỏ, vệt máu đỏ cam, áo xanh nhạt, da) nhưng **nền nước là ảnh loang có vân**, và có mảng **tóc xanh đen đậm** lớn. Cùng thông số bước 3, khung A4 ngang hoặc vừa khổ. Báo riêng:
   - mảng tóc xanh đen bị `line_mask` coi là viền (tô đặc bằng bút đen) hay đi vào lớp màu — nêu `L*` / độ bão hòa đo được ở vùng tóc, và chỉnh `LINE_L_MAX` / `LINE_CHROMA_MAX` nếu cần (số trước / sau);
   - nét mảnh (sợi tóc, ngón tay, cổ áo) có liền không;
   - nền nước loang sinh bao nhiêu nét ở lớp màu (nếu quá rối, ghi đề xuất, không tự thêm tính năng);
   - thời gian (ảnh lớn: nạp ở 4,5 điểm / bút, trần 4000 px).
5. Việc A: test mới qua; chạy lại số đo Nét viền trong `docs/06` mục 4 không bắt buộc.

## Xong khi
Hai việc làm xong, 5 bước kiểm chứng qua, docs cập nhật đúng chỗ kèm số đo trước / sau, đánh dấu ✅ + ngày ở đầu phiếu và dòng P14 ở `worklogs/README.md`; báo cáo theo mẫu **Đã làm · Kiểm chứng (lệnh + kết quả thật) · Thấy thêm · Chưa thử · Việc tiếp**.

## Kết quả đo & ghi nhận thêm (05/12/2026)
- **Test tự động:** `pytest -q` (chạy ngoài sandbox do `TestClient` trên Windows): **785 passed in 35.95s** (gồm 14/14 bài `test_linefill.py` với bài ảnh tổng hợp đỏ + xám + viền đen `inks`, thiếu đen `linefill_no_black_ink`, `multi`, và bài `outline` tự phóng); toàn bộ 11 tệp `frontend/tests/*.mjs`: **80/80 passed**.
- **`export/anh-thu/ducati-mau-phang.png`** (`A4`, lề 5, bút `0,4`, `palette.mode = "inks"`, `ink_set = "kdn"`): `2` lớp (`#c8283c`: `150` nét / `6,48 m`, `#141414`: `4729` nét / `31,10 m`), tổng `13,36 s` (thu nhỏ lớp màu về `2,0` điểm/bút giảm bước `style` từ `26,14 → 7,79 s`, tổng `30,98 → 13,27 s`; so với chạy 1 bút cũ `4259` nét / `9,4 s`). Thân xe đỏ lên đỏ sạch; `"Ducati Streetfighter V4 (2020)"` (`p1 L* = 11,0`) và `"the-blueprints.com"` rõ; số nhỏ `"1488"` gốc là chữ xám khử răng cưa (`min L* = 12,2`, `p1 = 38,1`, trung vị vùng tối `51,4`) nên phần lớn trượt khỏi `LINE_L_MAX = 35,0`. Ảnh dựng mực: `export/p14-ducati-mau.png`.
- **`export/anh-thu/anime-hoa-do.jpg`** (`3840 × 2160`, A4 ngang, lề 5, bút `0,4`, `ink_set = "kdn"`): vùng tóc xanh đen đậm có `L*` trung vị `14,5`, bão hòa `C` trung vị `16,3` (`p25–p75 = 14,9–17,1`). Với `LINE_CHROMA_MAX = 20,0`, tóc xanh đen bị gộp vào lớp viền đen (`4746` nét / `32,5 m`, `14,61 s`); hạ `LINE_CHROMA_MAX = 12,0` đưa tóc xanh đen sang lớp navy (`#1e2f6e`: `591` nét / `21,5 m`, `#c8283c`: `155` nét / `3,0 m`, `#141414`: `3360` nét / `17,8 m`, `10,85 s`). Nền nước loang hai góc trên sinh `783` nét trong lớp màu (`25` đỏ + `33` navy + `725` đen). Ảnh dựng mực: `export/p14-anime-mau.png`.
- **Thấy thêm ngoài phiếu (không tự làm):**
  1. Thử bộ `custom` `["red", "gray", "black"]` trên `ducati-mau-phang.png` vẫn chỉ ra `2` lớp (`#c8283c`, `#141414`), chưa ra lớp `gray` vì trong `palette.separate_inks` cả `gray` và `black` đều có phạt `0.0` nên công thức OD ưu tiên `black`.
  2. Khối lốp / gầm xám đậm của Ducati (`L* ≈ 29–35`) một phần bị `LINE_L_MAX = 35,0` đưa vào lớp đen `linefill` thay vì để gạch xám (nếu hạ `LINE_L_MAX = 26,0` thì lớp đen Ducati giảm `4729 → 2860` nét, nhưng có nguy cơ rớt nét mảnh xám nhạt như `"1488"`).
  3. Nền nước tối có vân ở `anime-hoa-do.jpg` kéo `783` nét nền vào lớp màu; nên thử kết hợp Vùng chủ thể (`subject_shape`) hoặc tăng nhẹ `black_point` khi vẽ ảnh kiểu này.

## Xử lý tiếp (Claude, 05/12/2026, sau commit `693f284`)
- **Ý 1 — bút xám có lớp riêng (đã sửa):** `palette.py` thêm `GRAY_MAX_AMOUNT = 1.0` (xám chỉ nhận lượng mực ≤ 1 lớp đầy, phần tối hơn chuyển sang đen) và `BLACK_COST_WITH_GRAY = 0.02` (khi bộ có cả xám lẫn đen, đen bị phạt nhẹ để vùng xám nhạt đi bút xám). Ducati bộ đỏ + xám + đen: xám `0 → 188` nét / `2,5 m`, đen `4739 → 4818` nét / `28,5 → 22,2 m`, tổng `15,1 → 14,2 s`. Test `test_gray_pen_takes_light_grey_and_black_only_what_gray_cannot_reach` (cách cũ cho đen 0,72 / xám 0,08 → test đỏ).
- **Ý 2 — viền liền bằng ngưỡng 2 mức (đã sửa):** `line_mask` giữ điểm tối mạnh (`L* ≤ 35`) và nhận thêm điểm tối vừa (`LINE_L_WEAK = 55`, `LINE_CHROMA_WEAK = 20`, `LINE_DARK_WEAK = 0,55`) khi nó **nối liền** với điểm mạnh và **mảnh** (≤ `LINE_WEAK_MAX_WIDTH_MM = 0,6`): nét khử răng cưa liền lại, vùng xám rộng không bị kéo vào. Anime: đen `2165 → 2016` nét, viền liền hơn. Test `test_line_mask_hysteresis_joins_soft_grey_line_but_not_wide_grey_area`.
- **Thử `LINE_L_MAX = 26` (không đổi):** đen Ducati `4818 → 2670` nét, `14,2 → 10,3 s`, nhưng ảnh so sánh mất chữ `"1488"`, khung xe và hình chiếu dưới bên phải đứt nhiều → **giữ 35**.
- Ý 3 (nền nước anime): chưa làm; dùng Vùng chủ thể / `black_point` khi vẽ.
