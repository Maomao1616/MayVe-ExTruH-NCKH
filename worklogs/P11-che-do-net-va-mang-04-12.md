# P11 — Chế độ "Nét + mảng" (`linefill`) cho ảnh kỹ thuật, blueprint và Tab Beta PDF (04/12/2026)

> **Ngày tạo:** 04/12/2026 · **Cập nhật:** 05/12/2026
> Trạng thái: 🟡 **Chặng 1A + 1B đã viết mã và test tự động xong** (đã commit `b47daa6`, `a2f1388`, bổ sung 05/12 `c98c8de`); **Chặng 2 (nhiều màu)** đã tách sang thực hiện tại [P14](P14-net-mang-nhieu-mau-va-phong-anh-net-vien-05-12.md) (05/12); chờ chủ dự án chạy thử bằng ảnh thật / in giấy chốt hệ số tô.

## Mục tiêu
1. Xây dựng một **lõi hình học dùng chung** (`backend/app/services/drawing/linefill.py`) cho bản vẽ nét đen-trắng / line-art / sơ đồ / logo / bản vẽ kỹ thuật theo **bề rộng vật lý của đầu bút** (chuẩn `0,4 mm`, tự co giãn theo ô "Bút vẽ"):
   - **Nét mảnh** ($\le$ bề rộng bút): lấy đường giữa (*centerline / skeleton*) để bút đi một lượt gọn.
   - **Mảng đen rộng** ($>$ bề rộng bút): giữ đường bao **đã co vào trong nửa bề rộng bút ($-w/2$)** để mực không tràn lấp khe trắng/lỗ chữ, rồi **tô đặc kín** bên trong bằng vòng đồng tâm hoặc gạch song song kín.
   - **Chỗ chuyển tiếp mảnh ↔ rộng:** nét mảnh cắm khít tới đúng biên mảng dày, không hở khe và không tô đè gây bết mực.
2. Tích hợp thành **kiểu vẽ mới "Nét + mảng" (`linefill`)** ở Tab Tạo bản vẽ (kèm preset gợi ý *"Bản vẽ nét + mảng"*):
   - **Chặng 1:** 1 bút — hỗ trợ ảnh đơn sắc / đen-trắng, blueprint nền tối nét sáng (đảo màu), và **ảnh màu → 1 bút đen** (tách nét theo màu nền thay vì mất nét khi chỉ đổi xám).
   - **Chặng 2:** mở rộng **ảnh màu → 2–4 bút** (dùng chung `linefill` cho từng lớp màu tách ra ở độ phân giải đầy đủ).
3. **Tận dụng thẳng lõi `linefill` cho Tab Beta PDF** (`backend/app/services/beta_pdf/images.py`): thay đường `text.skeleton_strokes` hiện tại của nhánh ảnh `lineart` (sơ đồ khối, mạch điện, logo, công thức dạng ảnh trong báo cáo PDF) bằng lõi `linefill` để các khối/mũi tên đen trong sơ đồ không bị rỗng ruột; giữ nguyên font chữ viết tay nét đơn (`single`) cho văn bản 12–16 pt (mục Soạn font ở `docs/10` mục 11b để sau khi in thử giấy).

---

## Bối cảnh & phân tích vấn đề hiện tại

### 1. Vì sao kiểu `Nét viền` (`outline`) + preset `schematic` hiện tại chưa vẽ được như ảnh chiếc xe
Đối chiếu trực tiếp từ ảnh xem trước chiếc xe (04/12/2026) và mã nguồn hiện có:

| Hiện tượng trên ảnh xem trước | Nguyên nhân trong mã ExtruXY | Cách `linefill` khắc phục |
|---|---|---|
| Bánh xe, hốc gió, viền đậm bị **rỗng ruột** thành 2 đường song song | `edges.outline_mask` (`edges.py:261-287`) chỉ chạy `top-hat` (`INK_MAX_MM = 4,0`) + `FDoG/Canny` + `blob_rings` — chỉ trích viền/xương, không có bước tô mảng đặc | Phân loại mảng rộng hơn bút sang vùng đặc `S` rồi co biên $w/2$ + tô kín |
| Góc sắc bị **bo tròn**, vành mâm bánh và chữ bị méo | `trace.to_strokes` (`trace.py:14-18`) làm mượt mạnh (`SMOOTH_MM = 0,8 mm`) + `SIMPLIFY_PX = 0,6` | Dùng đường lược giản bảo toàn góc (`approxPolyDP` sai số nhỏ `~0,04 mm`), bỏ/giảm tối đa làm mượt Gauss |
| Nét ngắn, dấu chấm, chữ nhỏ bị **xóa mất** hoặc **nối nhầm** qua khe bánh | `styles.outline` (`styles.py:539-551`) lọc nét ngắn hơn `max(2,5 mm, 3 × bút)`; `edges.GAP_MM = 3,0 mm` nối bắc cầu khe gần | Hạ ngưỡng lọc nét ngắn về `~0,4–0,5 mm`; **tắt `optimize.bridge`** (không kẻ nối băng qua khoảng trắng) |
| **Độ phân giải xử lý quá thô** để phân biệt độ dày nét | `raster_in.py:19` đặt `OVERSAMPLE = 2,0` → với bút `0,4 mm`, mỗi điểm ảnh rộng `0,2 mm` (chỉ 2 pixel cho cả bề rộng nét bút) | Chế độ `linefill` dùng hệ số riêng **`4–5 px / bề rộng bút`** (tối đa `MAX_SIDE_PX = 4000`) → `0,08–0,10 mm/px` |
| Không bù nửa bề rộng bút khi tô khối | Chưa có bước co biên `-w/2` bằng hình học đa giác (`shapely`) | Co biên vào trong `w/2` trước khi sinh nét vòng/tô → mực chạm đúng mép ảnh gốc, **giữ mở khe trắng và lỗ chữ** |

### 2. Khảo sát tham khảo (`drawscape-labs` & thuật toán xử lý ảnh)
- **`github.com/drawscape-labs`** (`toolkit`, `drawscape-factorio`, `logo`): là bộ công cụ sinh **SVG vector** từ dữ liệu có cấu trúc (JSON thực thể game, logo) rồi tối ưu đường bằng **`vpype`**; **không** có thuật toán chuyển ảnh raster sang nét+mảng. Ảnh blueprint sân bay của Drawscape vẽ bằng file vector (SVG/CAD/GIS + font nét đơn), tương ứng với đường **nhập SVG** và **Tab Beta PDF** của ExtruXY. Kết luận: file vector sạch (SVG/PDF) vẫn luôn đi thẳng không raster hóa; chỉ ảnh PNG/JPG mới qua `linefill`.
- **Cơ sở thuật toán đã chọn cho chạy CPU / offline hoàn toàn:**
  - *Tạo mặt nạ nhị phân:* Otsu (ảnh đều sáng) / ngưỡng tay; ảnh màu → 1 bút bằng khoảng cách màu CIE Lab $\Delta E$ so với màu nền ước lượng ở mép ảnh (giữ nguyên nét màu sáng/trung bình không bị chìm khi đổi xám).
  - *Phân loại độ dày cục bộ:* `Distance Transform` (`cv2.DIST_L2`) + *Morphological Opening* với đĩa tròn bán kính $r \approx 0,65\text{–}0,75 \times w$.
  - *Bù nét bút & tô kín:* `shapely` polygonization + `buffer(-w/2)` + vòng đồng tâm (*concentric inset*, giống cơ chế offset pocket của CAD/CAM) hoặc gạch song song kín cắt đúng biên.
  - *Tối ưu đường chạy:* tái dùng `vpype` (`optimize.py`) với dung sai nhỏ hơn và tắt `bridge`. *(Nâng cấp nút giao chữ X/T bậc cao như PolyVector Fields để sau nếu test/in thật cho thấy skeleton cục bộ bị lệch ngã tư đáng kể.)*

---

## Thiết kế kỹ thuật chi tiết

### 1. Tầng lõi dùng chung: `backend/app/services/drawing/linefill.py`
Tách hoàn toàn khỏi giao diện và khỏi `raster.py` để cả **Tab Tạo bản vẽ** lẫn **Tab Beta PDF** gọi trực tiếp:

1. **Đầu vào hàm lõi `mask_to_strokes(...)`:**
   - Mặt nạ mực `M: np.ndarray[bool]` (True = mực cần vẽ), kích thước thật `(width_mm, height_mm)`, bề rộng bút `pen_mm`, kiểu tô mảng `fill_mode` (`"concentric"` | `"hatch"`), góc tô `angle_deg` (khi dùng `"hatch"`).
2. **Bước A — Tách mảng dày `S`:**
   - Tính `px_mm = min(width_mm / w, height_mm / h)`.
   - Chạy *Morphological Opening* trên `M` bằng nhân elip bán kính `r_px = (OPEN_RADIUS_PEN * pen_mm) / px_mm` với `OPEN_RADIUS_PEN ≈ 0,65–0,70` (đường kính tối thiểu `~1,3–1,4 × pen_mm` mới tách thành mảng đặc, tránh phân mảnh nét bút đơn).
   - Loại bỏ đốm nhiễu nhỏ hơn diện tích tối thiểu (`~0,15 × pen_mm²`).
3. **Bước B — Tạo nét tô mảng dày `S` có bù $w/2$ (`fill_solid_mask`):**
   - Chuyển mặt nạ `S` sang `shapely.Polygon / MultiPolygon` theo lưới mm (gồm cả các lỗ thủng bên trong như lỗ chữ `o`, `a`, `e`, nan bánh xe — dùng `cv2.findContours(..., RETR_CCOMP)` hoặc phân cấp `RETR_TREE` để giữ đúng polygon có lỗ).
   - Co biên vào trong nửa bề rộng bút: `core = poly.buffer(-0.5 * pen_mm, join_style="mitre")` (kèm `simplify(0.02)` nhẹ để bỏ bậc pixel).
   - **Kiểu mặc định `"concentric"` (vòng đồng tâm):**
     - Xuất biên ngoài + biên lỗ của `core` (nét viền sắc nét cho mảng dày).
     - Lặp `cur = cur.buffer(-step)` với `step = CONCENTRIC_STEP_PEN * pen_mm` (`CONCENTRIC_STEP_PEN ≈ 0,80`, tức chồng mép ~20% để không hở giấy trắng giữa các vòng) cho tới khi `cur.is_empty`.
     - Sắp xếp từng cụm vùng theo thứ tự *từ trong ra ngoài* hoặc *ngoài vào trong* liên tiếp để hạn chế nhấc bút.
   - **Kiểu `"hatch"` (viền co + gạch song song kín):**
     - Xuất biên `core`, sau đó quét các đường song song bước `step = HATCH_STEP_PEN * pen_mm` (`≈ 0,80`), **cắt đúng theo biên `core`** (`hatch.scan_runs` trên vùng `core` hoặc cắt hình học `shapely`), không dùng bước làm mờ `blur()` của kiểu tô sắc độ.
4. **Bước C — Nét mảnh `T` cắm khít vào mảng dày:**
   - Tính `skel = skeletonize(M)` trên **toàn bộ mặt nạ gốc `M`** (hoặc `M` đã làm sạch góc nhỏ).
   - Tính mặt nạ lõi `core_mask` (phần mảng `S` đã ăn mòn vào trong `~0,45 × pen_mm`).
   - Giữ `thin_skel = skel & (~core_mask)` và cắt nhánh râu cụt ngắn (`edges.prune_spurs`, ngưỡng nhỏ theo `pen_mm`).
   - Nhờ cắt bằng `core_mask` (co vào `0,45 × w` thay vì `S` đầy đủ), các nhánh nét mảnh đâm vào viền đậm vẫn giữ đoạn nối chạy xuyên qua vùng vỏ `w/2` và **chạm khít vào đường biên vòng đồng tâm đầu tiên**, không bị đứt hở khe.
5. **Bước D — Dò vector bảo toàn góc sắc:**
   - Chuyển `thin_skel` thành danh sách nét bằng `trace.paths(thin_skel)`.
   - **Không** chạy làm mượt Gauss nặng (`0,8 mm`) như kiểu phác họa ảnh chụp: chỉ `cv2.approxPolyDP` với `epsilon ≈ 0,04 mm` (giữ đúng cạnh thẳng, góc vuông CAD/xe) rồi lọc nét ngắn `< max(0,35 mm, pen_mm)`.
6. **Hàm dựng mặt nạ `build_mask(...)` (tiền xử lý riêng cho `linefill`):**
   - `input_mode = "mono"` (mặc định, đen-trắng / đơn sắc): chuẩn hóa đen/trắng + `invert` (nếu là blueprint nền tối nét trắng) + ngưỡng Otsu (hoặc ngưỡng tay `threshold`).
   - `input_mode = "color_mono"` (**ảnh màu → 1 bút đen**): ước lượng màu nền chiếm đa số ở vành mép ảnh, chuyển ảnh sang CIE Lab và lấy mọi pixel có khoảng cách màu $\Delta E > \text{color\_tol}$ thành mực đen. Nhờ vậy các đường màu vàng/xanh lá/đỏ nhạt trên nền trắng (sơ đồ, bản đồ, đồ thị) không bị mờ hoặc mất khi đổi sang xám.

---

### 2. Chặng thực hiện và các tệp dự kiến sửa

#### Chặng 1A — Lõi `linefill` & Tab Tạo bản vẽ (✅ đã làm 04/12/2026)

**Lõi mã nguồn (`backend/app/services/drawing/linefill.py`):**
- **Hằng số đầu tệp:** `OVERSAMPLE_LINEFILL = 4.5` · `OPEN_RADIUS_PEN = 0.78` · `INSET_PEN = 0.5` · `CONCENTRIC_STEP_PEN = 0.80` · `HATCH_STEP_PEN = 0.80` · `CORE_ERODE_PEN = 0.42` · `APPROX_EPS_MM = 0.025` · `MIN_STROKE_MM = 0.15` · `MIN_SOLID_AREA_PEN2 = 0.25` · `COLOR_DELTA_E = 18.0` · `SPUR_PEN = 0.45` · `OTSU_MIN_THR = 64` · `OTSU_MAX_THR = 192` · `MAX_CONCENTRIC_RINGS = 200`.
- **Chuỗi hàm xử lý chính:**
  1. `build_mask(dark, rgb, color_mode)`: Otsu có chặn `[64, 192]` trên `dark` (đã qua `tone.darkness` / `invert`); với `"color_mono"` lấy median CIE Lab vùng viền làm màu nền rồi OR thêm các điểm ảnh có $\Delta E \ge 18,0$.
  2. `_mask_to_geometry(mask, px_x, px_y)`: trích biên bằng `cv2.findContours(..., RETR_CCOMP)` giữ cả lỗ thủng bên trong → `shapely` `Polygon` hợp lệ theo mm (`unary_union`).
  3. `fill_solid_geometry(geom, pen_mm, fill_mode, angle_deg)` (+ `_hatch_geometry`): co biên vào trong `0,5 * pen_mm` (`join_style="mitre"`), xuất vòng bao co ngoài/lỗ rồi tô bên trong bằng vòng đồng tâm lặp `-0,80 * pen_mm` hoặc gạch song song cắt đúng hình học theo góc `angle_deg` (đảo chiều serpentine từng hàng).
  4. `mask_to_strokes(mask, width_mm, height_mm, pen_mm, ...)`: tách mảng dày `S` bằng Morphological Opening đĩa bán kính `0,78 * pen_mm` → gọi `fill_solid_geometry`; đồng thời chạy `skeletonize(mask)` trên toàn mặt nạ gốc rồi cắt bỏ lõi `erode(S, 0,42 * pen_mm)` + tỉa râu `edges.prune_spurs(..., radius=distanceTransform(mask))` để bảo vệ nhánh chữ nhỏ → dò nét mảnh qua `_trace_thin_skeleton` (`approxPolyDP` `0,025 mm`, không làm mượt Gauss nặng).

| Tệp | Thay đổi đã làm (04/12/2026) |
|---|---|
| `backend/app/services/drawing/linefill.py` | Tệp lõi hình học `Nét + mảng` dùng chung (chi tiết ở trên). |
| `backend/app/services/drawing/styles.py`, `spec.py` | Thêm kiểu `linefill` vào `STYLES`, `UI_STYLES`, đăng ký `@FILLERS.register("linefill")`, thêm tham số `linefill_fill` (`concentric`/`hatch`) và `linefill_color` (`mono`/`color_mono`); `fill_groups` không phủ `outline_overlay` lên `linefill`. |
| `backend/app/services/drawing/raster_in.py`, `raster.py` | Hỗ trợ `oversample=linefill.OVERSAMPLE_LINEFILL` (`4,5`), truyền RGB khi `color_mono`, tắt `optimize.bridge`, giữ dung sai `simplify <= 0,02 mm`, `merge <= 0,05 mm`, `min_length <= 0,15 mm` (chống nối/nuốt chữ nhỏ), cảnh báo `palette_ignored` ở Chặng 1. |
| `frontend/index.html`, `params.js`, `presets.js`, `locales/{vi,en}.json`, `lib/imageprep.js`, `lib/suggest.js`, `views/drawing.js` | Thêm preset & kiểu vẽ **"Nét + mảng"**, 2 ô chọn *Cách tô mảng đặc* + *Loại ảnh đầu vào* kèm tooltip song ngữ; `prepareForUpload` truyền `OVERSAMPLE_LINEFILL = 4,5`; nâng cấp **Gợi ý theo ảnh** (`suggest.js`) nhận diện thêm `linefill` (đen–trắng), `linefillColor` (ảnh màu nền trắng → 1 bút), và `blueprint` (nền xanh/tối nét sáng → tự bật `Đảo ngược sáng/tối` + tự tính `Độ tối vùng đen` cắt vân nền). |
| `backend/tests/draw_test/test_linefill.py` | 7 test kiểm nét đơn mảnh, vuông đặc + lỗ trắng không tràn $w/2$, gạch kín, nét mảnh chạm biên mảng đặc không hở, chữ nhỏ `~2,5 mm` giữ gạch giữa & dấu chấm, `color_mono`, và `build_raster` (thường + blueprint `invert` + cảnh báo đa màu). |

#### Chặng 1B — Tận dụng cho Tab Beta PDF (✅ đã làm nhánh `lineart` 04/12/2026)
| Tệp | Thay đổi đã làm |
|---|---|
| `backend/app/services/beta_pdf/images.py` | Ở nhánh `kind == "lineart"`, kết xuất ở `skeleton_dpi` (làm mịn `LINEART_BLUR_MM` + hạ ngưỡng `BLUR_THRESHOLD_DROP`), rồi gọi `linefill.mask_to_strokes(..., fill_mode="concentric")` thay cho `text.skeleton_strokes` để sơ đồ/mạch điện/logo có khối đặc được tô kín hoàn toàn. |
| `backend/tests/beta_pdf/test_layout_pieces.py` | Thêm `test_beta_lineart_fills_solid_block_via_linefill` kiểm tra khối vuông đặc `6 × 6 mm` ra nhiều vòng tô kín thay vì rỗng ruột. |
| `backend/app/services/beta_pdf/options.py` *(mở rộng sau)* | Giữ nguyên tham số cũ ở API; phần tái dùng `fill_solid_geometry` cho chữ tiêu đề lớn/đậm (`mixed`/`skeleton`) và khối tô đặc vector ở `frame.py`/`reader.py` để làm tiếp khi cần. |

#### Chặng 2 — Mở rộng ảnh màu → 2–4 bút (giai đoạn sau Chặng 1)
| Tệp | Thay đổi dự kiến |
|---|---|
| `backend/app/services/drawing/raster.py` | Mở khóa `multi` cho `sp.kind == "linefill"` (hiện dòng 77–79 chặn `palette` khi `kind == "outline"`). |
| `backend/app/services/drawing/palette.py` | Thêm hàm tách 2–4 mặt nạ màu ở **độ phân giải đầy đủ** cho `linefill` (tránh bước thu nhỏ k-means làm mất nét chữ/đường mảnh 1–2 px của bản đồ màu), bỏ vùng nền trắng, rồi chạy `linefill.mask_to_strokes` độc lập cho từng lớp bút để xuất 2–4 tệp G-code riêng theo màu bút. |

---

## Rủi ro & câu hỏi còn mở (cần chủ dự án chốt trước khi viết mã)

### Rủi ro kỹ thuật đã lường trước
1. **Nút giao chữ X / T:** skeleton 8-láng giềng đôi khi tách 1 ngã tư chữ X thành 2 ngã ba lệch 1–2 px. Sẽ kiểm tra trực tiếp trên ảnh mẫu tổng hợp + ảnh xe; chỉ nâng cấp lên trường hướng cục bộ nếu nhìn thấy gãy góc rõ rệt.
2. **Giới hạn vật lý của bút (`0,4 mm`):** khe trắng hoặc chữ có nét sát nhau $< 0,4\text{ mm}$ trên kích thước giấy đã chọn (ví dụ in tờ quá nhỏ ở A6) vẫn có nguy cơ dính mực khi in thật; cần chạy mô phỏng đúng nét `0,4 mm` để kiểm trước.
3. **Hiệu năng `shapely.buffer`:** ảnh nhiều chi tiết/hạt nhỏ có thể sinh hàng nghìn đa giác con → cần lọc đốm nhiễu kích thước dưới diện tích tối thiểu trước khi chuyển sang `shapely` và đo thời gian thực bằng `tools/do_thoi_gian.py`.
4. **Ảnh JPEG chất lượng thấp:** nén JPEG tạo quầng xám quanh nét mảnh; nếu khử nhiễu quá tay sẽ mất nét nhỏ, quá nhẹ sẽ sinh chấm rác. Cần tinh chỉnh bộ lọc theo ảnh thật của bạn.

### 3 điểm cần chủ dự án chốt
1. **Tên & vị trí trên giao diện:** đặt hẳn kiểu mới tên **"Nét + mảng"** (giữ nguyên *"Nét viền"* cũ cho ảnh chụp/phác họa), hay gộp thành 1 nút nâng cấp thay cho preset *Bản vẽ kỹ thuật*?
2. **Phạm vi làm trước:** làm trọn **Chặng 1A + Chặng 1B** (Tab Tạo bản vẽ 1 bút + Tab Beta PDF `lineart`) trước để bạn test ảnh xe + in mẫu, hay làm luôn cả **Chặng 2 (2–4 bút màu)**?
3. **Ảnh mẫu kiểm chứng:** gửi hoặc chỉ đường dẫn tệp ảnh PNG/JPG gốc của **chiếc xe** (và 1–2 bản đồ / PDF mẫu) để AI chạy mô phỏng nét bút `0,4 mm` cho bạn duyệt trước khi in giấy.

---

## Kiểm chứng (04/12/2026)
- **Backend (`cd backend; .\.venv\Scripts\python.exe -m pytest -q`):** **777 passed** (0 fail, 0 skip; gồm 7 bài mới ở `tests/draw_test/test_linefill.py` và 1 bài mới `test_beta_lineart_fills_solid_block_via_linefill` ở `tests/beta_pdf/test_layout_pieces.py`).
- **Frontend (`node --test` trên 11 tệp `frontend/tests/*.mjs`):** **80/80 passed** (gồm test `OVERSAMPLE_LINEFILL` trong `imageprep.test.mjs`, 4 test mới trong `suggest.test.mjs`, và `locales.test.mjs`).
- **Đo ảnh mẫu Aventador (`media_1796392236302_cefaa473.jpg`):** kích thước thật `723 × 1024 px` JPEG (bản xem trước có chữ ký `SAMPLE`, trong đó các dòng 2–6 mục *Engine and Performance* và *Dimensions and Weight* đã bị người bán làm mờ sẵn và chỉ đạt `~0,28 mm/px` trên A4). Với ảnh vector/PNG nét độ phân giải cao (`2000–4000 px`), bộ chỉnh mới bảo toàn đầy đủ gạch chữ & dấu chấm.
- **Chưa làm trên máy / giấy thật:** thử in một vùng nhỏ bằng bút `0,4 mm` để chốt `CONCENTRIC_STEP_PEN` (`0,75–0,85`) và `OPEN_RADIUS_PEN`.

## Hướng đi tiếp theo
1. **Thử ảnh nét cao & in giấy (ngắn hạn):** thử trên ảnh PNG/JPG độ phân giải cao (`2000–4000 px`, hoặc xuất PDF sang Tab Beta PDF), in mẫu vùng nhỏ bằng UM-100 `0,40` / Sakura `0,50` để tinh chỉnh `CONCENTRIC_STEP_PEN` nếu vòng tô quá dày hoặc còn khe trắng.
2. ✅ **Đã xong độ phân giải tải lên phía trình duyệt (`imageprep.js` & `drawing.js`, 04/12):** `prepareForUpload` truyền `OVERSAMPLE_LINEFILL = 4,5` khi chọn kiểu `linefill` để không nén ảnh lớn xuống `2,0` trước khi lên backend.
3. **Chặng 2 — Đa màu 2–4 bút (`palette`):** mở khóa `palette` cho `linefill` ở `raster.py` và viết bộ tách 2–4 mặt nạ màu ở **độ phân giải đầy đủ** trong `palette.py` (không thu nhỏ làm mất nét mảnh) rồi chạy `linefill.mask_to_strokes` cho từng màu bút.
4. **Mở rộng Tab Beta PDF (sau khi in thử PDF):** nếu in trang PDF thấy cần tô luôn hình chữ nhật/mũi tên tô đặc dạng vector (`reader.py`) hoặc chữ tiêu đề lớn/đậm (`mixed`/`skeleton`), gọi thẳng `linefill.fill_solid_geometry`; trang *Soạn font* (`docs/10` mục 11b) giữ ở hàng chờ sau khi có kết quả in thử chữ `single`.

## Xong khi
- **Chặng 1 hoàn thành hoàn toàn khi:** *(mã & test tự động ✅ 04/12/2026)* + có kết quả thử trên ảnh chiếc xe / sơ đồ và in thử 1 vùng nhỏ trên giấy chốt hằng số tô (chép kết quả sang `docs/06`, `docs/05`, `docs/10`).
- **Chặng 2 hoàn thành khi:** chế độ *Nét + mảng* hỗ trợ tách 2–4 bút màu ở độ phân giải đầy đủ, xuất từng tệp G-code theo màu bút và có test tương ứng.

## Kiểm lại 05/12/2026 (Claude, đọc diff `b47daa6` + `a2f1388`, chạy thử lõi)
- **Không thấy lỗi.** Tích hợp khớp: `raster.py` tắt nối nét (`bridge`) và viền phủ cho `linefill`, bỏ chia màu kèm cảnh báo `palette_ignored`; `drawing.js` truyền `OVERSAMPLE_LINEFILL` cho `prepareForUpload` (giá trị `undefined` rơi về mặc định 2,0 khi không phải `linefill`); Beta PDF dịch tọa độ `box.x0/y0` đúng như `text.skeleton_strokes` cũ (bản cũ cũng trả tọa độ trang).
- **Chạy thử `mask_to_strokes`, bút 0,4, `OVERSAMPLE` 4,5 (11,25 px/mm), mặt nạ tổng hợp:** vuông đặc 10 mm → đồng tâm 15 nét / gạch 41 nét, **không có mẩu xương thừa ở góc mảng**; khung 0,3 mm + tròn đặc + chữ "ABC 123" → 41 nét, 0,13 s; A4 lưới 10 mm + 12 tròn đặc (3341 × 2362 px) → 874 nét, 16,6 m mực, **1,7 s**. (Lần gọi đầu 4,4 s là thời gian nạp `skimage`/`shapely`.)
- **Chưa thử:** ảnh thật, in giấy; bút 0,2 (cạnh dài chạm trần 4000 px từ khung ~180 mm) chưa đo thời gian.
- Test 05/12: backend `777 passed`, frontend `80 passed`.

## Thử thật 05/12 (ảnh blueprint Lamborghini Huracán, A4, chủ dự án: "tạm ok") và ý tưởng tiếp — ✅ 05/12 đã làm cả 4 ý (chủ dự án duyệt), commit `c98c8de`; số đo và hằng số ở [docs/06](../docs/06_THUAT_TOAN_XU_LY_ANH.md) mục 9.2 bước 5
- **Thử ảnh thật 05/12 sau bản `c98c8de` (ảnh blueprint Ducati Streetfighter V4, A4, xem trước, chưa in):** bật **Bỏ lưới nền** với thông số chỉnh ảnh cũ (tương phản 3, mức trắng 225, sắc nét 2) còn sót **chuỗi chấm dọc theo vài đường lưới** (lưới rất nhạt, đứt chấm sau làm nét: không liền 20 mm, không phủ 50 % cột nên `remove_grid` trượt). Hạ tương phản / mức trắng / sắc nét thì chủ dự án đánh giá **"khá ok"**: lưới sạch, nét xe, chữ, mảng tối giữ. Vài cột chấm còn lại giữa các hình nhiều khả năng là **đường tâm gạch chấm của bản vẽ gốc** (suy luận từ ảnh). Cách dùng: ảnh lưới nhạt = Bỏ lưới nền + hạ tương phản (~1,5) + mức trắng (~205–210). Nếu cần mã tự xử lý lưới đứt chấm: nối khe ~2 mm dọc hàng/cột trước khi dò và hạ `GRID_PROJ_FRAC` 0,5 → 0,3 (chưa làm, cần ảnh gốc để đo).
- Khác ý ban đầu: ý 1 dùng top-hat + chiếu cột/hàng (lưới bị nét xe cắt vụn thành đoạn < 20 mm, đường dài không bắt được); điểm lưới thay bằng độ xám nền. Ý 3 bật thì ngưỡng mực nâng lên 0,55 (Otsu tự hạ ngưỡng khi ảnh ít xám, làm vùng xám thành mảng đặc). Ý 2 kéo ngưỡng mảng đặc từ 1,56 lên 2,5 × bút.
- **Thấy trên ảnh xem trước:** đường, chữ, mũi tên kích thước, mảng đặc nhỏ ra đúng. **Lỗi rõ nhất:** lưới ô nền xám nhạt của ảnh gốc bị lấy thành **gạch đứt quãng** chạy ngang dọc khắp tờ (ngưỡng Otsu cắt ngang độ xám của lưới, đoạn nào đậm hơn thì thành nét). Chữ nhỏ hơi răng cưa (rút xương ở 11 px/mm, `APPROX_EPS_MM` 0,025 giữ cả bậc điểm ảnh).
- **Ý 1 — bỏ lưới nền:** tìm đường thẳng dài gần như cả bề ngang / dọc, mảnh, nhạt, cách đều (lọc hình thái bằng nhân đường thẳng dài), bỏ khỏi mặt nạ trước khi rút xương; nét thật của xe giao với lưới không bị cắt vì chỉ bỏ phần nhạt hơn nét. Một ô bật / tắt "Bỏ lưới nền".
- **Ý 2 — giữ độ đậm nét (nét khối):** blueprint có 2–3 cỡ nét (viền ngoài dày, chi tiết mảnh). Hiện nét dày 1–1,56 × bút vẫn đi 1 đường như nét mảnh. Đề xuất: nét dày 1,3–2,5 × bút vẽ **2 đường song song lệch ±¼ bút** (viền đậm lên, không thành mảng tô), dày hơn nữa mới tô đặc như cũ.
- **Ý 3 — tô khối vùng kín (cảm giác 3D):** vùng kín lớn tối vừa (kính, lốp, khe gió) tô **gạch thưa** theo độ xám gốc thay vì bỏ trắng hoặc tô đặc; mặt nạ "xám vừa" = giữa ngưỡng giấy và ngưỡng mực. Đây là bước nối sang kiểu "Khối" của kế hoạch thuật toán.
- **Ý 4 — làm mượt chữ:** nét mảnh ngắn (chữ) làm mượt Chaikin 1–2 lượt nhưng giữ góc nhọn > 60°.
