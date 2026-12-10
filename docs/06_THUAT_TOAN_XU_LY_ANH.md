# 06 — Thuật toán xử lý ảnh: từ ảnh chụp đến nét bút

> Dành cho người đọc (chủ dự án, người viết báo cáo, người không học lập trình). Đọc từ trên xuống: mỗi mục dựa vào mục trước.
> Con số lấy từ mã, cập nhật 22/11/2026; bảng **hằng đã chốt** ở mục 19. Lịch sử từng lần đổi số: Git và [08](08_QUYET_DINH_THIET_KE.md). Mã nằm ở `backend/app/services/drawing/`.
> Muốn biết nút bấm ở đâu: [05_TAB_TAO_BAN_VE.md](05_TAB_TAO_BAN_VE.md). Muốn biết cách thử trên giấy: [11_THU_NGHIEM.md](11_THU_NGHIEM.md).

**Mục lục**
1. Bài toán: máy vẽ chỉ kẻ được đường, không tô được màu xám
2. Cách tư duy để ra dây chuyền
3. Bức tranh tổng thể (sơ đồ)
4. Bước 1 — Đọc ảnh, cắt, thu nhỏ (`raster_in.py`)
5. Bước 2 — Ảnh xám thành bản đồ độ đậm (`tone.py`)
6. Bước 3 — Chia thành đúng N mức sáng tối (`styles.level_plan`)
7. Bước 4 — Mỗi mức thành một mặt nạ đen/trắng (`hatch.threshold_mask`)
8. Bước 5 — Mặt nạ thành nét: gạch chéo, sóng biến thiên, xoắn ốc, theo dáng (`hatch.py`, `styles.py`, `flow.py`)
9. Kiểu Viền: ảnh thành đường nét một lượt (`edges.py`, `trace.py`)
10. Nhiều màu (`palette.py`)
11. Tối ưu nét bằng vpype (`optimize.py`)
12. Đặt lên giấy và ra G-code (`layout.py`, `gcode.py`)
13. Máy biết "cách nhau bao nhiêu" bằng cách nào
14. Kiểm tra thuật toán mà không cần in: bộ mô phỏng mực
15. Thư viện đã dùng: mỗi cái làm gì
16. Thư viện và cách làm đã cân nhắc nhưng KHÔNG dùng, vì sao
17. Còn có thể thêm
18. Giới hạn đã biết
19. Bảng hằng đã chốt
20. So với DrawingBotV3

---

## 1. Bài toán: máy vẽ chỉ kẻ được đường, không tô được màu xám

Máy in phun phun được mực đậm nhạt khác nhau. Máy vẽ thì không. Nó chỉ làm được **một việc**: hạ một cây bút xuống giấy rồi kéo đi, để lại một **đường mực rộng cố định** (bút Sakura 0,4 ra nét rộng khoảng 0,45–0,5 mm trên giấy Ivory).

Vậy muốn có vùng "xám nhạt", "xám vừa", "gần đen" thì làm sao? Cách duy nhất: **kẻ nhiều đường song song, đường càng sát nhau thì vùng đó càng đậm.** Đứng xa 40–50 cm, mắt không thấy từng đường mà thấy một mảng xám. Đây là cách các họa sĩ khắc đồng, vẽ ký họa bằng bút kim vẫn làm (gọi là *hatching*, gạch nét).

```
Thưa (xám nhạt)      Vừa (xám)          Dày (gần đen)
─────────────        ─────────────      ═════════════
                     ─────────────      ═════════════
─────────────        ─────────────      ═════════════
                     ─────────────      ═════════════
─────────────        ─────────────      ═════════════
```

Một cách khác hẳn là **vẽ theo đường viền** (như tranh tô màu), không cần sáng tối: chỉ cần biết đâu là đường trong ảnh. Dự án có cả hai: **kiểu tô** (gạch chéo, sóng, xoắn ốc, theo dáng) và **kiểu viền**.

Từ đó ra ba câu hỏi lớn, cũng là ba phần chính của tài liệu:
1. Ảnh có hàng trăm mức xám, máy chỉ kẻ được vài mật độ: **chia thành mấy mức, chia ở đâu?** (mục 6)
2. Mỗi mức phải kẻ các đường **cách nhau bao nhiêu mm** để ra đúng độ đậm? (mục 6, 13)
3. Làm sao biến một vùng trên ảnh thành **các đường bút liền, ít nhấc bút**? (mục 7, 8, 9)

---

## 2. Cách tư duy để ra dây chuyền

Không có thuật toán nào nghĩ ra một lần là đúng. Dây chuyền của dự án được dựng theo bốn bước lặp lại.

### 2.1 Bắt đầu từ giới hạn vật lý, không bắt đầu từ thư viện
| Giới hạn thật | Hệ quả cho thuật toán |
|---|---|
| Bút ra nét rộng cố định ~0,5 mm | Độ đậm = **mật độ nét**. Mọi khoảng cách phải tính bằng **mm thật**, theo bề rộng nét thật |
| Mỗi lần nhấc + hạ bút tốn thêm ~0,025 s ngoài chuyển động (đo 13/11/2026, chờ 0) | Ưu tiên **nét dài liền** (zigzag nối đầu đuôi), nối qua khe trắng ngắn, bỏ mẩu quá ngắn |
| Ở góc nhọn máy phải giảm tốc gần về 0 (`junction_deviation` 0,02 mm), bút đứng lâu thì mực loang thành giọt | Chỗ quay đầu dùng **nửa vòng tròn**, không dùng hai góc vuông |
| G-code gửi từng dòng, tối đa 500 000 dòng | Giới hạn số điểm (sóng tự giãn bước), đơn giản hóa nét |
| Máy chủ yếu: thiết kế ban đầu cho MiniPC i5-6100T (12 GB, không GPU; tạm bỏ 26/11, laptop là máy chính), vừa điều khiển máy vừa xử lý ảnh | Thu nhỏ ảnh **trước** khi lọc; độ phân giải chỉ đủ cho bút; chạy ở tiến trình riêng ưu tiên thấp |
| Chi tiết nhỏ hơn khoảng cách nét thì bút không vẽ nổi | Bỏ đốm và khe nhỏ hơn khoảng cách nét ngay trên ảnh |

### 2.2 Chia thành trạm, mỗi trạm một việc
Với máy tính, **ảnh chỉ là một bảng số** (mỗi ô một điểm ảnh, 0 = đen, 255 = trắng). Hầu hết hàm xử lý ảnh **nhận một bảng số và trả lại một bảng số cùng cỡ**. Vì vào và ra cùng "dạng", ta nối hàm này sau hàm kia như các trạm trên dây chuyền. Mỗi trạm làm đúng một việc nên dễ thử, dễ thay.

### 2.3 Gọi đúng tên vấn đề, rồi tìm công cụ chuẩn cho tên đó
| Vấn đề nhìn thấy | Tên chuẩn (tiếng Anh, để tra) | Công cụ chuẩn |
|---|---|---|
| Vùng xám phải thành các đường | *hatching, halftoning* | đường quét song song + ngưỡng |
| Nét đen dày ra hai đường song song | cần *centerline* (đường giữa) | *skeletonize* |
| Hai mảng khác màu không có viền | *region boundary* | *Canny edge detection* |
| Đỏ cạnh xanh cùng độ sáng mất viền | xét *màu*, không chỉ sáng tối | hệ màu *Lab* |
| Nét bị đứt từng khúc | *gap closing* | *KD-tree* tìm điểm gần nhất |
| Râu nhỏ ở góc nét dày | *spur pruning* | đi dọc nhánh từ đầu mút |
| Bút nhấc nhiều, đi vòng xa | *path optimization, TSP* | vpype `linesort --two-opt` |

### 2.4 Đo, so, chỉnh
1. Thử trên ảnh mẫu, nhìn kết quả.
2. So sánh có số bằng **bộ mô phỏng mực** (mục 14): sai số tông, tổng chiều dài nét, thời gian ước tính.
3. Chỉ chốt khi **in thật trên giấy**, vì màn hình không cho biết mực loang, giấy thấm.

Ví dụ thật: ý "chia 5 mức đều nhau" nghe hợp lý nhưng mô phỏng cho sai số **tệ nhất** (0,147). Cách hiện tại (mục 6) cho 0,071 và nét ngắn hơn 45 %.

---

## 3. Bức tranh tổng thể

```
                         ┌──────────────────── Trình duyệt ────────────────────┐
Ảnh gốc (JPG/PNG/WEBP) ─►│ cắt vùng, thu nhỏ về đúng cỡ cần (lib/imageprep.js) │─► gửi lên máy chủ
                         └─────────────────────────────────────────────────────┘
Máy chủ (tiến trình con ưu tiên thấp, isolated.py):
 (1) raster_in  đọc ảnh, xoay theo EXIF, cắt, thu nhỏ        → ảnh xám (+ ảnh màu nếu cần)
 (2) tone       tự cân sáng, mức đen/trắng, gamma, CLAHE     → BẢN ĐỒ ĐỘ ĐẬM 0..1
 (3) styles     chọn kiểu:
      ├─ TÔ (zigzag / sóng / xoắn ốc)
      │    level_plan  chia N mức, mỗi mức một khoảng cách nét
      │    threshold_mask  mỗi mức → mặt nạ đen/trắng đã làm sạch
      │    scan_runs / spiral_runs  đường quét cắt theo mặt nạ
      │    serpentine  nối thành nét liền, quay đầu nửa vòng tròn
      ├─ VIỀN (outline)
      │    edges  nét mực + ranh giới mảng + nối khe + cắt râu → đường mảnh 1 điểm ảnh
      │    trace  đường mảnh → đồ thị → nét liền, làm mượt, bớt điểm
      └─ (tùy chọn) thêm lớp viền lên kiểu tô
 (3b) palette   nhiều màu: chia 2–4 màu, mỗi màu tô riêng một lớp
 (4) optimize   vpype nối nét sát nhau, bớt điểm, bỏ nét ngắn, sắp thứ tự
Sau đó (máy chủ, nhẹ):
 (5) layout     đặt lên tờ giấy (lề, tỷ lệ, xoay, lật)
 (6) gcode      G0 tới đầu nét → hạ bút → G1 qua từng điểm → nhấc bút
```

Tệp điều phối cả dây chuyền: `raster.py` (hàm `build_raster`). SVG đi đường riêng ngắn hơn: `svg_in.py` (vpype đọc SVG thành nét) rồi nhập vào bước (4).

---

## 4. Bước 1 — Đọc ảnh, cắt, thu nhỏ (`raster_in.py`)

**Thứ tự đã chốt:** xoay theo EXIF → cắt → thu nhỏ → (sau đó mới) lọc sắc độ và tạo nét.

Vì sao thu nhỏ **trước** khi lọc: chi phí mọi phép lọc tỷ lệ với số điểm ảnh. Ảnh điện thoại 4000×3000 = 12 triệu điểm. Nếu lọc trước, máy làm việc gấp 10–20 lần mà kết quả gần như không khác, vì bút không vẽ nổi chi tiết nhỏ hơn bề rộng nét.

### 4.1 Cỡ ảnh làm việc
```
cạnh dài (điểm ảnh) = cạnh dài khung vẽ (mm) ÷ bề rộng bút (mm) × 2,0     (kẹp 400 … 4000)
```
Ví dụ khung A4 trong lề (287 mm), bút 0,4: 287 ÷ 0,4 × 2,0 ≈ **1435 điểm ảnh** → mỗi điểm ảnh ≈ **0,20 mm** (trước 03/12/2026 là × 1,3 ≈ 933 điểm ảnh, 0,31 mm/điểm ảnh).

- Hệ số 2,0 (`OVERSAMPLE`) = "mỗi bề rộng bút có 2,0 điểm ảnh": giữ nét mảnh của bút 0,4 đỡ mất chi tiết (agent đo trên `export/anh-thu/phong-canh.jpg`, A4, bút 0,4, `refine_passes=0`, 650×488 → 1000×750: `crosshatch` sai tông 0,2032 → 0,1895, `flow` 0,0759 → 0,0720, `outline` 563 → 737 nét, thời gian tạo +0,15…1,0 s).
- Ảnh gốc nhỏ hơn cỡ cần: chỉ phóng nhẹ (bicubic) tới tối đa 720 điểm (`UPSCALE_TO_PX`). Phóng nhiều hơn không thêm chi tiết.
- **Đo 05/12/2026 (ảnh thu nhỏ còn 600 px, A4, bút 0,4, so với chạy từ ảnh gốc):** kiểu **Theo dáng** (`flow`) phóng tới đủ cỡ hay giữ 720 cho lệch tông như nhau (ô 2 mm: 0,088 / 0,086 ảnh Ducati màu; 0,104 / 0,103 chân dung) → **không cần phóng**. Kiểu **Nét viền** (`outline`, rút xương như Nét + mảng): phóng tới đủ cỡ thì nét lệch so với bản chuẩn **0,72 → 0,18 mm**, bỏ sót 0,37 → 0,18 mm, chậm hơn 1,3 → 3,7 s → **đã sửa** (05/12, [P14](../worklogs/P14-net-mang-nhieu-mau-va-phong-anh-net-vien-05-12.md): Nét viền và Nét + mảng cùng phóng ảnh nhỏ tới đủ cỡ làm việc, trần `UPSCALE_MAX_PX = 4000`, ngoại lệ P5). Nét + mảng ở mục 9.2.
- Độ phân giải chỉ ảnh hưởng **thời gian xử lý**. Thời gian **vẽ** do tổng chiều dài nét và số lần nhấc bút quyết định.

### 4.2 Các bước nhỏ
| Việc | Hàm thư viện | Vì sao |
|---|---|---|
| Mở ảnh, chặn ảnh > 60 triệu điểm | `PIL.Image.open`, `Image.MAX_IMAGE_PIXELS` | chống "bom giải nén" làm tràn RAM |
| Giải mã JPEG nhỏ ngay từ đầu | `Image.draft` | ảnh 12 MP chỉ giải mã ở cỡ cần, rẻ RAM |
| Xoay theo hướng chụp | `ImageOps.exif_transpose` | ảnh điện thoại thường lưu nằm ngang kèm cờ xoay |
| Nền trong suốt thành trắng | `Image.alpha_composite` | PNG sticker có nền trong suốt |
| Cắt vùng (tỷ lệ 0..1 của ảnh gốc) | `Image.crop` | người dùng kéo vùng cắt trên web |
| Thu nhỏ | `Image.resize` với `BOX` (thu nhiều), `LANCZOS` (thu vừa), `BICUBIC` (phóng) | mỗi cách hợp một trường hợp: `BOX` lấy trung bình vùng, không gây nhiễu |
| Ra ảnh xám (và ảnh màu nếu cần viền / nhiều màu) | `convert("L")`, `convert("RGB")` | |

**Kích thước thật (mm):** ảnh đã cắt được đặt gọn trong khung vẽ, giữ tỷ lệ. Từ đó biết mỗi điểm ảnh bao nhiêu mm. Đây là gốc của mọi phép tính "cách nhau bao nhiêu mm" ở sau.

Trình duyệt làm trước một phần (`frontend/js/lib/imageprep.js`): thu nhỏ ảnh về đúng cỡ trên trước khi gửi, nên ảnh 3600×4800 gửi lên chỉ còn ~650×866. Công thức trùng với Python và có test đối chiếu. Máy chủ vẫn tự làm lại được nếu trình duyệt không làm.

---

## 5. Bước 2 — Ảnh xám thành bản đồ độ đậm (`tone.py`)

**Đầu vào:** ảnh xám, mỗi điểm 0 (đen) … 255 (trắng).
**Đầu ra:** *bản đồ độ đậm*, mỗi điểm một số thực **0 … 1**, với **1 = cần nhiều mực nhất**. Đảo chiều so với ảnh xám vì ta quan tâm "mực", không quan tâm "ánh sáng".

| # | Bước | Công thức / hàm | Ô trên giao diện |
|---|---|---|---|
| 1 | Khử nhiễu hạt (tùy chọn, chậm) | `cv2.fastNlMeansDenoising(h=7)` | Khử nhiễu |
| 2 | Tự cân sáng | lấy điểm sáng ở phần trăm 1 và 99 (`np.percentile`), kéo giãn ra 0..255. Ảnh gần một màu (chênh < 16) thì bỏ qua để khỏi khuếch đại nhiễu | Tự cân sáng |
| 3 | Mức đen / trắng | `x = (ảnh − đen) / (trắng − đen)`, kẹp 0..1 | Mức đen, Mức trắng |
| 4 | Gamma | `x = x^(1/gamma)`. Gamma > 1 làm sáng vùng giữa | Gamma |
| 4b | Tương phản (14/11/2026) | `x = (x − 0,5) × tương phản + 0,5`, kẹp 0..1. > 1: sáng sáng thêm, tối tối thêm (vùng gần trắng thành giấy trắng, chủ thể nổi); 1 = bỏ qua | Tương phản |
| 5 | Cân bằng sáng cục bộ (tùy chọn) | `cv2.createCLAHE(clipLimit=2, tileGridSize=8×8)`: cân bằng từng ô nhỏ, chỗ tối sáng lên mà chỗ sáng không cháy | CLAHE |
| 5b | Làm nét cục bộ (18/11/2026, tùy chọn, mặc định 0) | unsharp mask: `x = x + hệ số × (x − Gauss(x, 1,5 mm))`, kẹp 0..1 (`tone.SHARPEN_SIGMA_MM`). Ranh sáng / tối rõ hơn mà **không thêm nét**: ảnh bưu điện A4, hệ số 1,5: 314 → 328 nét, vòm, cột, vòng đồng hồ nổi hơn; so với lớp viền (nguệch ngoạc) và tương phản 1,8 (mất tông giữa). Quá 2,5 sinh viền giả. Khung xem trước ở trình duyệt chưa có bước này | Làm nét |
| 6 | Đảo thành độ đậm | `độ đậm = 1 − x` (ô Đảo sáng tối thì đảo lại lần nữa) | Đảo sáng/tối |

Ví dụ: một điểm xám 191 trong ảnh đã cân sáng, gamma 1 → x = 191/255 = 0,75 → **độ đậm 0,25** (xám nhạt).

Kết quả vẫn là **số liên tục**, chưa chia mức. Việc chia mức nằm ở bước sau.

---

## 6. Bước 3 — Chia thành đúng N mức sáng tối (`styles.level_plan`)

Đây là trả lời câu hỏi "tách ảnh xám nhiều bậc thành đúng 5 mức thế nào".

### 6.1 Công thức độ phủ
Kẻ các nét rộng `w` cách nhau `s` (tính từ tâm nét này tới tâm nét kia). Trên mỗi đoạn dài `s` có `w` là mực, phần còn lại là giấy:
```
độ phủ = w ÷ s          ⇔         s = w ÷ độ phủ
```
Với `w` = 0,55 mm: cách 1,1 mm phủ 50 %; cách 0,61 mm phủ 90 %; cách 2,44 mm phủ 22,5 %.

`w` là bề rộng nét **đo thật trên giấy**, ghi sẵn trong ô "Bút vẽ" (`LINE_WIDTH_RATIO = 1,0`): UB-155 **0,38** · UM-100 **0,40** · Sakura **0,50** (đo 12/11/2026, Ivory mặt bóng, 8000 mm/phút; [11](11_THU_NGHIEM.md) mục 1). Các ví dụ và bảng trong mục này tính với w = 0,55 mm (số đo đầu tiên, 03/11/2026) cho dễ theo dõi; với Sakura 0,50 thì 4 mức cách 2,22 / 1,11 / 0,74 / 0,56 mm.

### 6.2 Chia mức
"N mức" gồm cả **mức 0 = giấy trắng (không vẽ)**. Với N = 5 thì có 4 mức có mực. Độ phủ mục tiêu **tăng đều** từ 0 tới 90 % (`MAX_COVERAGE = 0.9`). Không lên 100 % vì nét quá sát sẽ nhòe thành một mảng ướt, giấy quăn.

```
độ phủ bậc k = 0,9 × k ÷ (N − 1)          k = 0, 1, …, N−1
ranh giới giữa bậc k−1 và k = trung bình hai độ phủ đó
khoảng cách nét bậc k = w ÷ độ phủ bậc k
```

**Bảng cho N = 5, bút 0,4 (w = 0,55 mm):**

| Bậc | Độ phủ mục tiêu | Khoảng cách nét | Điểm ảnh có độ đậm trong khoảng này thì nhận bậc |
|---|---|---|---|
| 0 | 0 % | không vẽ | dưới 0,1125 |
| 1 | 22,5 % | 2,44 mm | 0,1125 … 0,3375 |
| 2 | 45 % | 1,22 mm | 0,3375 … 0,5625 |
| 3 | 67,5 % | 0,81 mm | 0,5625 … 0,7875 |
| 4 | 90 % | 0,61 mm | từ 0,7875 trở lên |

Vì sao ranh giới nằm **giữa** hai độ phủ: mỗi điểm ảnh nhận bậc có độ phủ **gần độ đậm của nó nhất**. Ví dụ điểm có độ đậm 0,30: gần 22,5 % (lệch 0,075) hơn 45 % (lệch 0,15), nên nhận bậc 1.

**Ô "Khoảng cách nét" trên giao diện:** để trống thì khoảng tham chiếu = 2 × w = 1,1 mm. Gõ số khác (vd 1,3) thì **mọi** khoảng cách trong bảng nhân cùng tỷ lệ (1,3 ÷ 1,1), tức cả bức vẽ nhạt hơn đều. Hàm nhận tham số `scale` cho việc này.

### 6.3 Vì sao chọn cách này (đã so bằng mô phỏng, mục 14)
| Cách | Sai số tông | Tổng chiều dài nét |
|---|---|---|
| Cũ: chồng 3–4 lớp gạch xoay góc, cách 0,8 mm | 0,174 | 4211 mm |
| Thử: 5 ngưỡng chia đều 0,2 / 0,4 / … | 0,147 (tệ nhất) | |
| **Hiện tại: mỗi bậc một dải, một lượt, khoảng cách riêng** | **0,071** | **2331 mm (−45 %)** |

Mỗi chỗ trên giấy **chỉ bị gạch một lượt**, nên ít nét hơn hẳn mà tông lại đúng hơn.

---

## 7. Bước 4 — Mỗi mức thành một mặt nạ đen/trắng (`hatch.threshold_mask`)

*Mặt nạ* = một bảng cùng cỡ ảnh, mỗi ô chỉ có **Có** (vẽ) hoặc **Không**. Đây chính là "ảnh bin" (nhị phân) đã được làm đẹp.

### 7.1 Tạo mặt nạ "đậm ≥ ngưỡng t" (chạy một lần cho mỗi ranh giới)
| # | Bước | Hàm | Con số (bút 0,4, điểm ảnh 0,31 mm) | Để làm gì |
|---|---|---|---|---|
| 1 | Làm mờ nhẹ | `cv2.GaussianBlur`, σ = 0,35 × 1,1 mm | σ ≈ 1,25 điểm ảnh | ranh giới vùng không lổn nhổn từng điểm |
| 2 | So ngưỡng | `độ đậm ≥ t` (numpy) | | ra bảng Có/Không |
| 3 | Đóng (giãn rồi co) | `cv2.morphologyEx(MORPH_CLOSE)`, nhân hình elip | elip ~5 điểm ≈ 1,5 mm | **bịt khe hẹp** hơn khoảng cách nét (bút không chui vào được) |
| 4 | Mở (co rồi giãn) | `cv2.morphologyEx(MORPH_OPEN)`, cùng nhân | | **xóa đốm nhỏ** hơn khoảng cách nét (bút không vẽ nổi) |

Hình minh họa phép "mở" xóa đốm:
```
trước        co lại        giãn lại (= sau)
· · ■ · ·    · · · · ·     · · · · ·      đốm 1 ô biến mất
■ ■ ■ ■ ■    · ■ ■ ■ ·     ■ ■ ■ ■ ■      mảng lớn giữ nguyên hình
■ ■ ■ ■ ■    · ■ ■ ■ ·     ■ ■ ■ ■ ■
```

Mọi ngưỡng dùng **cùng một cỡ làm mờ** (theo khoảng tham chiếu 1,1 mm), nên các mặt nạ lồng nhau gọn: chỗ đậm ≥ 0,79 thì cũng nằm trong chỗ đậm ≥ 0,56.

### 7.2 Lấy riêng từng dải
```
dải bậc k = (đậm ≥ ranh giới dưới) VÀ KHÔNG (đậm ≥ ranh giới trên)
dải bậc cao nhất = (đậm ≥ ranh giới dưới)
```
Các dải **không chồng nhau**. Hàm `styles._passes` trả lần lượt (mặt nạ dải, góc gạch, khoảng cách nét).

---

## 8. Bước 5 — Mặt nạ thành nét: gạch chéo, sóng biến thiên, xoắn ốc, theo dáng

**Trạng thái các kiểu tô (14/11/2026)**

| Kiểu (tên mã) | Trạng thái | Dùng ở | Mục |
|---|---|---|---|
| Gạch chéo (`crosshatch`) | hiện, mặc định | chọn tay, preset Siêu chi tiết | 8.8 |
| Sóng biến thiên (`wave_am`) | hiện | preset Chân dung, Phong cảnh (từ 18/11/2026: không CLAHE, tương phản 1,4, mức đen 15) | 8.9 |
| Theo dáng ảnh (`flow`) | hiện | preset Ảnh 2D (kèm lớp viền, từ 03/12/2026) | 8.10 |
| Xoắn ốc (`spiral`) | hiện | chọn tay | 8.4 |
| Nét viền (`outline`) | hiện | preset Schematic; làm lớp viền | 9 |
| zigzag | ẩn, còn dùng làm nền của gạch chéo và lớp đậm của sóng | — | 8.1, 8.2 |
| sóng thường (`wave`), đan 3 hướng (`crosshatch3`) | ẩn (tờ tông còn dùng) | — | 8.3 |
| lai đan chéo + theo dáng | đã xóa 17/11/2026 ([08](08_QUYET_DINH_THIET_KE.md) P28) | — | — |

### 8.1 Đường quét song song (`hatch.scan_runs`), nền của zigzag và sóng
Ý tưởng: kẻ các đường thẳng song song cách nhau `s` mm phủ cả ảnh, rồi **chỉ giữ phần đường nằm trong vùng Có của mặt nạ**.

1. **Xoay hệ trục** theo góc gạch (mặc định 45°): `d = (cos a, sin a)` là hướng dọc đường, `n = (−sin a, cos a)` là hướng vuông góc. Điểm (x, y) có tọa độ mới `u = (x, y)·d` (dọc đường) và `v = (x, y)·n` (đường thứ mấy).
2. **Đặt các đường** ở `v = vmin + i × s`. Khoảng cách `s` được áp ở đây, **bằng mm**.
3. **Lấy mẫu dọc mỗi đường** mỗi 0,7 điểm ảnh (~0,22 mm). Đổi mỗi mẫu về (x, y) mm rồi về ô ảnh, tra mặt nạ (`_lookup`). Làm cả lô cùng lúc bằng numpy (tối đa 2 triệu mẫu một lượt để giới hạn RAM).
4. **Tìm đoạn Có liên tiếp** (`_runs`) bằng mẹo hiệu số: đệm 0 hai đầu, `np.diff` ra +1 ở đầu đoạn, −1 ở cuối đoạn.
   ```
   mẫu:   0 0 1 1 1 1 0 0 1 1 0
   diff:    0 +1 0 0 0 −1 0 +1 0 −1
   →  đoạn 1: mẫu 2…5        đoạn 2: mẫu 8…9
   ```
5. **Bỏ đoạn ngắn hơn 0,3 mm** (`MIN_RUN_MM`): bút không vẽ nổi. Kiểu gạch / đan chéo bỏ đoạn ngắn hơn **5 mm** (`styles.HATCH_MIN_RUN_MM`): mẩu ngắn thành chấm lẻ ở mép mảng.

Kết quả: mỗi đường một danh sách đoạn `(u đầu, u cuối)`.

### 8.2 Nối thành zigzag (`hatch.serpentine`)
Nếu mỗi đoạn là một nét riêng, bút phải nhấc hạ hàng nghìn lần. Nên nối như đi cày ruộng:
- Đường chẵn đi trái sang phải, đường lẻ đi phải sang trái.
- Với mỗi đoạn trên đường mới, tìm đoạn của đường trước có **điểm cuối gần điểm đầu đoạn này nhất**, trong giới hạn `max(2,5 × s, 0,8 mm)` (vd s = 1,22 → 3,05 mm). Có thì **nối vào cùng một nét**. Xa hơn thì tách nét mới, vì đường nối sẽ cắt ngang vùng trắng.
- **Chỗ quay đầu là nửa vòng tròn** bán kính `s/2`, 7 điểm (`TURN_POINTS`), khi hai đầu gần thẳng hàng (lệch ≤ 0,7 × bán kính) và hai đoạn đủ dài. Ngược lại thì nối bằng một đoạn chéo ngắn.

Vì sao nửa vòng tròn: ở góc vuông FluidNC phải giảm tốc gần về 0 (còn vài mm/s). Bút đứng lâu ở mép vùng, mực loang thành giọt (thấy rõ trên ảnh thử 03/11). Nửa vòng 7 điểm có mỗi chỗ rẽ ~30°, máy giữ được khoảng 24 mm/s.
```
cũ (góc vuông):  ──────┐        mới (nửa vòng):  ──────╮
                       │                                 )
                 ──────┘                          ──────╯
```

### 8.3 Sóng (`styles.wave`)
Vẫn là đường quét và nối như trên, nhưng mỗi đoạn thẳng được thay bằng đường sin (`hatch.sine_shape`):
```
v' = v + biên độ × sin(2π × u ÷ bước sóng)
biên độ  = 0,18 × s   (tối đa 0,5 × s để hai sóng kề không chạm)
bước sóng = lớn nhất trong { 6 × biên độ ; 6 × cỡ bút ; mức cần để không vượt 100 000 điểm }
mỗi bước sóng lấy 5 điểm
```
Ví dụ s = 1,22 mm: biên độ 0,22 mm, bước sóng = max(1,32; 2,4; …) = 2,4 mm.
Pha sóng tính theo `u` (không theo từng đoạn) nên các sóng kề nhau song song. Ảnh quá đậm thì bước sóng tự dài ra, sóng thưa hơn, nhưng G-code luôn hợp lệ.
Biên độ 0,18 (cũ 0,35) chọn bằng mô phỏng: sai số 0,123 → 0,090.

### 8.4 Xoắn ốc (`styles.spiral_groups` → `hatch.spiral_am_strokes`)
**Một xoắn ốc duy nhất** từ tâm ảnh ra ngoài, bước cố định **5,5 × bút** (`SPIRAL_PITCH_LINES`, bút 0,4: 2,2 mm). Không chia mức: cả bức là một đường xoắn, chỗ đậm thì đường **uốn cao** (sóng dọc đường, dài ra nên phủ nhiều mực), chỗ nhạt thì gần thẳng.

```
bán kính  r = bước × θ ÷ 2π               (θ tăng 2π thì r tăng đúng một bước)
độ cao    v = biên độ × sin(2π × L ÷ λ)
          biên độ = 0,45 × bước  (SPIRAL_AMPLITUDE, tối đa để vòng kề gần chạm)
          λ = 2 × bút             (SPIRAL_WAVE_LINES, cố định để các đoạn cùng pha)
```
- Dưới **0,9 ×** độ phủ của một đường thẳng thì **nhấc bút** (`SPIRAL_WHITE`); khe ngắn hơn **4 bước** thì vẽ liền (`SPIRAL_BRIDGE_PITCHES`); mẩu ngắn hơn **3 bước** thì bỏ (`SPIRAL_MIN_RUN_PITCHES`).
- Viết lại 22/11/2026: bản cũ (mỗi mức một xoắn đồng tâm) chỉ ra các vòng tròn, không nhận ra hình. Ảnh mèo: 701 nét / 8,7 phút → **83 nét / 14,8 phút / 26,6 m**. Bước 3,2 × cho cả ảnh một màu xám đều nên chọn 5,5.
- Không có vòng sửa sai, không dùng đường cong tông. `hatch.spiral_runs` (bản cũ) chỉ còn vẽ ô xoắn ốc trên tờ tông. **Chưa in giấy.**

### 8.5 Thêm lớp viền lên kiểu tô
Bật "Thêm lớp viền" thì sau khi tô xong, phần mềm chạy thêm kiểu Viền (mục 9) và vẽ lớp viền **sau cùng** để nét rõ.

### 8.6 Thêm kiểu tô mới
Một hàm có dòng `@FILLERS.register("tên")` trong `styles.py` + thêm tên vào `spec.py` (`kind`) + `GROUPERS` nếu muốn vẽ lần lượt từng mức. Không phải sửa chỗ khác (`registry.py`).

### 8.7 Chuyển mức mềm (`soft_levels`, mặc định bật)
**Vấn đề:** chia N mức thì giữa hai mức có một đường ranh giới: một bên gạch thưa, một bên gạch dày, và mọi dòng gạch quay đầu thẳng hàng trên ranh giới đó (máy chậm lại ở chỗ quay đầu, mực đậm hơn) nên lộ thành **đường viền mảng**. Đây đúng là vệt mảng thấy trên tranh con mèo 11/11.

**Cách làm (ordered dithering theo dòng):** dòng gạch thứ i dùng ngưỡng lệch `δ[i mod 8]`, 8 giá trị trải đều trong ±0,9 × nửa bước độ phủ, xếp theo thứ tự đảo bit (0, 4, 2, 6, 1, 5, 3, 7) để hai dòng kề nhau luôn lệch xa nhau (`hatch.dither_offsets`). Mỗi dải có 8 mặt nạ, dòng i tra mặt nạ i mod 8.
Ở chỗ giáp ranh, tỷ lệ dòng của mức nhạt còn lại giảm dần từ 1 về 0, tỷ lệ dòng của mức đậm tăng dần từ 0 lên 1: độ phủ nội suy **tuyến tính** giữa hai mức thay vì nhảy bậc. Phía giáp giấy trắng chỉ lệch một nửa (`SOFT_WHITE`) để vùng gần trắng không có dòng lẻ tẻ.

**Nối nét:** các dòng kết thúc so le nên `serpentine` (chỉ nối dòng kề nhau) vỡ thành từng đoạn (thử: 15 → 171 nét). Kiểu mềm dùng `hatch.join_rows`: nối sang dòng cách 1–8 dòng nếu hai đầu lệch ≤ max(2,5 × s, 0,8 mm) và vòng quay đầu cao ≤ 2 mm (`SOFT_TURN_MM`). Vòng quay đầu cắt bớt hai đầu dòng để đỉnh vòng nằm giữa hai đầu cũ (`_trim_turn`), không lòi ra ngoài.

**Đo (mô phỏng):** dải chuyển liền sai tông 0,082 → 0,051, bậc lớn nhất 0,099 → 0,049; ảnh mèo A5 nhấc bút 496 → 648, 5,7 → 6,3 phút. Tắt ô "Chuyển mức mềm" để quay về cách cũ.

### 8.8 Gạch chéo chồng lớp (`crosshatch`)
Độ phủ mong muốn T tách thành hai lớp a (góc gạch) và b (góc + 90°) sao cho `1 − (1 − a)(1 − b) = T` (`styles.cross_split`): T ≤ 0,45 chỉ lớp a (= T); trên đó a tăng nửa phần, b gánh phần còn lại. T = 0,9: a ≈ b ≈ 0,68, tức mỗi hướng cách ~0,65 mm thay vì một hướng cách 0,49 mm (ít ướt giấy). Mỗi lớp là một lượt zigzag đủ mức (mềm nếu bật); vẽ hết lớp a rồi mới lớp b (mực lớp dưới có thời gian khô). Tốn hơn zigzag ~20 % chiều dài ở ảnh nhiều mảng đậm.

**Bỏ giới hạn (`style.unlimited`; trên giao diện là ô "Chất lượng tối đa"):** một ô duy nhất, chỉ mở cho **Gạch chéo · Theo dáng · Sóng biến thiên** (`UNLIMITED_KINDS`; Xoắn ốc và Nét viền không có ô này). Bật thì:

| Chỗ | Đổi gì | Hằng |
|---|---|---|
| Chung | 8 mức (thường 5); sửa sai ≥ 2 lượt (thường 1); đơn giản hóa ≤ 0,02 mm (thường 0,05); chỉ bỏ nét < 0,2 mm (thường 0,5); tạo nét tối đa **1 800 s** | `UNLIMITED_LEVELS` · `UNLIMITED_REFINE` · `raster.UNLIMITED_SIMPLIFY_MM` · `UNLIMITED_MIN_LENGTH_MM` · `isolated.DETAIL_TIMEOUT_S` |
| Gạch chéo | bỏ bộ lọc bớt râu (giữ mẩu từ **1,0 mm**, không mở mặt nạ, chỉ trắng dưới 0,02); khoảng cách nét tham chiếu **1,4 × bút** (thường 2 ×); nối dòng **chỉ bằng vòng quay đầu** (`join_rows(strict_turn=True)`, hai đầu lệch ≤ 1 × khoảng cách): mẩu quá ngắn để quay thì nhấc bút, **không kẻ thẳng nối hai dòng** (10/12/2026, [08](08_QUYET_DINH_THIET_KE.md) P68) | `DETAIL_CROSS_MIN_RUN_MM` · `DETAIL_THIN_SPACINGS` · `DETAIL_WHITE` · `UNLIMITED_SPACING_PEN` · `hatch.STRICT_REACH_SPACINGS` |
| Theo dáng | nới hết giới hạn của `flow.py`: đường thưa nhất **8 × nét** (thường 4,5), tensor **2 mm**, grad **0,6 mm**, bán kính cong tối thiểu **1 mm**, bước 0,25 mm, giữ đường ≥ 0,6 × khoảng cách, dài ≤ 80 mm, lưới gieo 1 mm, phủ tới 0,95, trắng 0,02 | `FLOW_UNLIMITED` (dict trong `styles.py`, `flow.py` trả lại hằng số sau khi vẽ) |
| Sóng | đường cách **3,4 ×** nét (thường 4), biên độ **0,50**, bước sóng **2,5 ×**, bỏ mẩu **1,0 ×**, trắng **1,0 ×** | `WAVE_UNLIMITED` |

Đo (xem trước A4, bút 0,4): 2D gạch chéo 497 nét / 11,5 phút / 57,9 m → **977 / 20,2 / 74,1 m** (cách 2,0 × bút: 780 nét / 16,0 phút; 0,9 × bút: 24,5 phút nhưng nền đen kịt, mất tầng tông); mèo theo dáng 709 / 7,4 / 23,9 → **849 / 9,2 / 27,8 m**; phong cảnh sóng 418 / 25,2 / 50,4 → **1 041 / 29,3 / 56,0 m** (nhà gỗ, cây, phản chiếu hiện ra).

Hai kiểu cũ `crosshatch_detail`, `flow_detail` đã gộp vào ô này; bản thảo cũ vẫn mở được (`DETAIL_ALIASES`).

**Bớt râu, trắng hẳn ([08](08_QUYET_DINH_THIET_KE.md) P27)**, áp cho mọi kiểu gạch (`styles._passes(clean=True)`): mặt nạ mỗi mức mở bằng nhân 1,5 × khoảng cách nét (`HATCH_THIN_SPACINGS`) nên dải đậm hẹp (song cửa, sợi tóc) không gạch thành răng cưa; mẩu gạch < 5 mm bỏ; độ phủ dưới 0,2 (`HATCH_WHITE`) để trắng hẳn, mép giáp trắng không so le; dòng chỉ nối bằng vòng quay đầu (`join_rows(turn_only=True)`), không kẻ chéo sang dòng khác. Ảnh chân dung A4 bút 0,4: 1120 → 867 nét, 19,4 → 16,2 phút.

### 8.9 Sóng biến thiên (`wave_am`): tông liền, không chia mức
Các đường sóng **song song**, cách nhau `s0 = 4 × nét thật` (bút 0,4: 1,76 mm), bước sóng **cố định** `λ = 2 × nét thật`, cùng pha nên không cắt nhau. Chỉ **biên độ** đổi theo độ đậm:
- Đường sóng `v = A·sin(2πu/λ)` dài gấp `F(k)` lần đường thẳng, `k = 2πA/λ` (bảng `hatch._F_TAB`). Nét rộng w cách s0 phủ `w·F/s0`; muốn độ phủ c: `F = c·s0/w` → tra ngược ra k → A. Biên độ tối đa 0,45 × s0 cho độ phủ ~0,9.
- **Vùng sáng:** sáng hơn mức một lưới đường thẳng phủ được (w/s0 = 25 %) thì bớt đường: còn 1/2, rồi 1/4; mỗi đường xuất hiện ở ngưỡng lệch so le ±35 % nên không thành ranh giới. Dưới độ phủ **0,10** (`AM_WHITE` 1,6) để trắng. Ô tích **"Phủ đều đường ở vùng sáng"** (`style.am_fill`, bật ở Chân dung): mọi lưới có mặt cùng lúc từ 0,10, vì vùng đều tông (da mặt) mà bớt đường thì có đường mất trọn → vệt trắng 3,2 mm cách ~13 mm ([08](08_QUYET_DINH_THIET_KE.md) P29); đổi lại da đậm hơn ảnh một chút.
- **Vùng rất đậm** (`AM_DARK_LAYER`): sóng chỉ phủ `min(c, 0,45 + (c − 0,45) × 0,78)` (sườn sóng đè nhau); thêm một lượt gạch **vuông góc** bù `1 − (1 − c) ÷ (1 − sóng)`. Ô 90 %: 0,78 → 0,89. Giá: ảnh tối nhấc bút nhiều hơn (79 → 267 lần, 8,9 → 11 phút).
- Chỉ nối hai đường khi thật sự quay đầu và hai đầu lệch ≤ s0 (thường ở mép ảnh); bỏ đoạn ngắn hơn 3 × s0. Bước sóng đổi theo độ đậm đã thử: các đường lệch pha cắt nhau thành lưới rối, bỏ.

Đo (`mo_phong_muc`, 22/11/2026): sai tông 0,049, bậc 0,019; có sửa sai 1 lượt 0,019 (số 14/11 là 0,027 / 0,012, đo bằng bộ dựng mực cũ và trước các đổi 18–22/11, chỉ so tương đối). Ảnh mèo A5: 105 nét, 5,4 phút nhưng **16 000 dòng G-code** (nhiều đoạn 0,2 mm).

### 8.10 Theo dáng ảnh (`flow`, `flow.py`)
Nét **uốn dọc theo dáng ảnh** (má, lông, tóc) thay vì góc cố định; độ đậm liền (ô Số mức và Chuyển mức mềm bị ẩn).
1. **Trường hướng:** làm mờ σ = 1 mm → Sobel → tensor cấu trúc làm mờ σ = 4 mm; hướng nét = vuông góc hướng đổi độ đậm mạnh nhất (dọc đường cùng độ đậm); độ rõ hướng dưới 0,35 thì trộn dần về ô "Góc" (mặc định 45°) để chỗ phẳng không quằn quại.
2. **Khoảng cách** = bề rộng nét ÷ độ phủ mong muốn, giới hạn 1,1 × đến 4,5 × nét (`FLOW_MAX_SEP_LINES`); độ phủ dưới 0,08 để trắng (`FLOW_WHITE`).
3. **Đặt đường đều nhau (Jobard–Lefer):** gieo ở chỗ đậm nhất, đi hai phía bước 0,3 mm; dừng khi ra vùng trắng, cách đường khác dưới **0,7 ×** khoảng cách (`FLOW_TEST_RATIO`), cong gắt hơn bán kính 1,5 mm, hoặc dài quá 250 mm. Xong một đường thì gieo hai bên, cách đúng khoảng tính **ở chỗ gieo** (tính ở đường cũ thì lan từ đậm sang nhạt bị dày); bỏ đường ngắn hơn 3 × khoảng cách; vùng tách rời gieo bằng lưới 2 mm, đậm trước.
4. **Kiểm "quá gần"** bằng ảnh đánh dấu ô 0,1 mm, hỏi một ô **tròn** quanh điểm (ô vuông làm đường chéo 45° không dày lên được). **Không áp đường cong tông** ([08](08_QUYET_DINH_THIET_KE.md) P30). Sau đó qua tối ưu + nối nét gần như mọi kiểu tô.

**Bỏ giới hạn:** dùng bảng `FLOW_UNLIMITED` (mục 8.8): đường thưa nhất 8 × nét (3 × làm mọi tông sáng hơn 0,33 như nhau, mặt mèo thành giấy trắng), tensor 2 mm, grad 0,6 mm, bán kính cong 1,0 mm để hướng bám mắt, mũi, sợi lông.

Đo (`mo_phong_muc`, 22/11/2026): sai tông 0,028, sai mắt 0,091, 52 nét (số 14/11: 0,053 / 0,043, bộ dựng mực cũ). In thật A4 13/11: ra hình, nhiều "hồn", hơi "nghệ thuật"; A6 độ phân giải thấp gần như không ra hình. Việc còn lại (nối đầu các đường kề nhau, tờ tông riêng): [09](09_HUONG_PHAT_TRIEN.md) mục 0.

### 8.11 Vùng chủ thể
Sau khi có bản đồ độ đậm, `tone.apply_subject` nhân độ đậm với `ngoài + (1 − ngoài) × trọng số`: trọng số 1 trong vùng, 0 ngoài vùng, chuyển mờ ±8 % bán kính (`SUBJECT_FEATHER`). Elip: khoảng cách chuẩn hóa tới tâm; chữ nhật: khoảng cách Chebyshev. Vùng tính theo ảnh **gốc**, backend đổi sang tọa độ phần đã cắt (`crop_*`). Áp cho mọi kiểu (nền nhạt hơn thì cả viền ở nền cũng ít hơn). Giao diện và lý do: [08](08_QUYET_DINH_THIET_KE.md) P31.

**Tự động và Vẽ tay (22/11/2026)**, cùng công thức nhạt nền, chỉ khác cách có `trọng số`:

| Hình | Cách tính trọng số | Hằng số (`tone.py`) |
|---|---|---|
| `auto` (Tự động) | GrabCut của OpenCV trên bản thu nhỏ (cạnh dài 320 px), khởi tạo bằng khung chừa lề 4 %, 5 vòng; bỏ đốm / lấp lỗ nhỏ; làm mịn mép; nếu chủ thể < 5 % hoặc > 92 % ảnh coi như thất bại, giữ nguyên và cảnh báo `subject_auto_failed`. Cố định hạt ngẫu nhiên nên lặp lại cùng kết quả. Cần ảnh màu nên `raster.py` đọc ảnh màu khi chọn `auto` | `AUTO_SUBJECT_SIDE` 320 · `_MARGIN` 0,04 · `_ITERS` 5 · `_FEATHER` 0,012 · `_MIN` 0,05 · `_MAX` 0,92 |
| `free` (Vẽ tay) | giao diện gửi các **đa giác** (x, y 0..1 của ảnh gốc) trong tham số `subject_poly` (JSON `{add, sub}`); backend tô `add` rồi tô `sub` đè lên, đổi sang tọa độ phần đã cắt, làm mịn mép. Mặt nạ rỗng hoặc JSON hỏng: giữ nguyên và cảnh báo `subject_free_invalid` | `SUBJECT_FREE_MAX_SHAPES` 60 · `_MAX_POINTS` 800 · `_FEATHER` 0,01 · `_MIN_SHARE` 0,0005; giao diện bớt một nét xuống 400 điểm (`lib/subject.js`) |

Đo trên ảnh mẫu (A5, bút 0,4, Sóng biến thiên, nền còn 25 %): chân dung 13,0 → 9,1 m, ảnh Reze 9,8 → 6,0 m, ảnh mèo 15,3 → 7,4 m; GrabCut 0,5–1,5 s mỗi ảnh trên máy phát triển (**chưa đo trên MiniPC**). Tự động ôm đúng người ở chân dung, mèo, nhân vật 2D; ảnh Reze mất một chút tóc ở góc (nên dùng Vẽ tay / Tô thêm); ảnh phong cảnh không có chủ thể rõ nên không hợp.

### 8.12 Đường cong tông
Tờ tông ([11](11_THU_NGHIEM.md) mục 2) in bằng Sakura 0,5 trên mặt bóng Ivory, chụp điện thoại, đọc bằng `tools/doc_thang_tong.py` (tìm 3 ô mốc đen, nắn phối cảnh, bù ánh sáng, đọc 60 % giữa ô, độ đậm theo CIE L*: 0 = giấy, 1 = ô mốc). Độ đậm mắt thấy:

| Độ phủ | 10 % | 20 % | 30 % | 40 % | 50 % | 60 % | 70 % | 80 % | 90 % |
|---|---|---|---|---|---|---|---|---|---|
| đan chéo | 0,09 | 0,13 | 0,21 | 0,26 | 0,39 | 0,45 | 0,63 | 0,79 | 0,93 |
| đan 3 hướng | 0,08 | 0,12 | 0,19 | 0,25 | 0,38 | 0,54 | 0,67 | 0,79 | 0,96 |
| xoắn ốc | 0,09 | 0,17 | 0,27 | 0,38 | 0,56 | 0,71 | 0,81 | 0,82 | 0,93 |
| sóng biến thiên | 0,06 | 0,14 | 0,16 | 0,24 | 0,30 | 0,33 | 0,45 | 0,55 | 0,71 |

Đọc: vùng trung bình trông nhạt hơn độ phủ; xoắn ốc đậm nhanh, chạm trần từ 70 %; sóng chỉ 0,71 ở 90 % (mục 8.9). Bảng đo trọn từ đầu tới cuối nên đã gồm cả mực đọng ở chỗ quay đầu, không cần sửa ô Bút vẽ.

**Áp dụng** (`styles.tone_cover`, chỉ áp cho gạch chéo — `styles.py:282, 344`; bảng `spiral` ở `styles.py:75, 78` là di tích chỉ còn dùng ở mô phỏng cũ `mo_phong_muc.py`, hàm `spiral_groups()` mới ở `styles.py:243-253` không gọi `tone_cover()`): độ đậm ảnh d → độ đậm mắt thấy mong muốn `d × V(0,9) ÷ 0,9` → tra ngược bảng ra độ phủ → trộn 75 % với d (`TONE_CURVE_STRENGTH`). Đổi trường độ đậm trước khi chia mức nên chuyển mức mềm vẫn giữ. Ví dụ gạch chéo, 5 mức 23 / 45 / 68 / 90 % → ~32 / 61 / 74 / 90 %. `mo_phong_muc`: sai mắt 0,037 → 0,033; ô đậm đều 0,14 → 0,07 (áp đủ 0,05 nhưng dải chuyển liền đậm quá, nên chọn 0,75).


### 8.13 Vòng sửa sai (`refine.py`)
**Một câu:** tô xong thì dựng lại ảnh mực, so với độ đậm định vẽ, chỗ thiếu mực thì thêm nét, chỗ thừa thì bớt, rồi tô lại. Giống chỉnh vòi nước tắm: thử, thấy nguội thì vặn nóng thêm, thử lại.

```
 ảnh mục tiêu ──► tô nét ──► dựng ảnh mực ──► làm mờ 2 mm ──► so với độ đậm định vẽ
      ▲                      (nét rộng đúng bút)                │ bản đồ sai số (thiếu / thừa mực)
      └────────── trừ 0,8 × sai số khỏi mục tiêu ◄─────────────┘     lặp 1–3 lượt, giữ lượt nhỏ sai nhất
```
1. Dựng ảnh mực: mỗi nét một dải rộng đúng bề rộng bút; hai nét chồng nhau chỉ tính một lần (mực không dày thêm).
2. Làm mờ cỡ 2 mm (mắt nhìn từ xa) rồi trừ ảnh định vẽ = bản đồ sai số (âm = thiếu mực).
3. Trừ 0,8 × sai số khỏi **ảnh mục tiêu** rồi tô lại bằng chính kiểu tô đó; sai số cộng dồn qua các lượt nên nhỏ dần.
4. Chỗ độ phủ gốc < 0,15 là giấy trắng chủ ý (kiểu tô để trắng): **không** thêm nét ở đó. Giữ lượt có sai số nhỏ nhất; không tốt hơn 3 % thì dừng.

Chỉ cần kiểu tô là hàm "ảnh mục tiêu → nét" nên dùng chung được: Gạch chéo, Sóng biến thiên (và các kiểu ẩn `zigzag`, `wave`, `crosshatch3`, `REFINE_KINDS` ở `styles.py:557`). **Không áp** cho Theo dáng ảnh (nét dừng theo khoảng cách nên đổi mục tiêu gần như không đổi mực; 3 lượt cũng vậy mà mỗi lượt 3–7 s), Xoắn ốc (bỏ từ 22/11) và Nét viền. Ô "Sửa sai tông (lượt)": 0 = tắt, mặc định **1**, tối đa 3.

**Phát hiện khi đo (ảnh thật, A4, bút 0,5):** các kiểu tô vẽ ra **ít** mực hơn định vẽ, thiếu 5–8 % độ phủ, mọi mức đậm, một chiều (ban đầu tưởng thừa: do bộ dựng mực sai, xem dưới). 1 lượt sửa gần hết:

| Ảnh · kiểu | Sai số 0 → 1 → 2 lượt | Chiều dài nét | Số lần nhấc bút | Thời gian vẽ ước tính |
|---|---|---|---|---|
| Chân dung A · Gạch chéo | 0,052 → 0,023 → 0,019 | 112,7 → 119,4 m (+6 %) | 1021 → 1076 (+5 %) | 22,1 → 23,3 phút (+5 %) |
| Chân dung B · Sóng biến thiên | 0,068 → 0,040 → 0,036 | 63,8 → 67,8 m (+6 %) | 212 → 211 (0 %) | 23,6 → 24,5 phút (+4 %) |
| Hoạt hình · Gạch chéo | 0,077 → 0,032 → 0,022 | 22,1 → 25,2 m (+14 %) | 441 → 462 (+5 %) | 6,0 → 6,5 phút (+8 %) |
| Hoạt hình · Xoắn ốc | 0,040 → 0,030 → 0,028 | 53,5 → 53,9 m (0 %) | (chưa đo) | (chưa đo) |

Đọc: sai số tính theo độ phủ (0–1) sau khi làm mờ 2 mm, đo bằng `tools/do_muc_that.py`. Tạo nét chậm thêm dưới 1 s mỗi lượt (Gạch chéo, Sóng). Cái giá là **mực và thời gian vẽ nhiều hơn 4–8 %** để đúng tông. **Chưa so trên giấy** ([11](11_THU_NGHIEM.md) A5); muốn giữ như cũ thì để ô = 0.

**Còn lại:** sai số không về 0 vì các mức là bậc rời (5 mức: 0,225 / 0,45 / 0,675 / 0,9); vùng sáng (độ phủ 0,1–0,3) vẫn thiếu 0,04–0,05 vì nằm dưới ngưỡng trắng của kiểu tô; chỉ đo **độ phủ**, không đo vẻ đẹp.

**Dựng ảnh mực đúng** ([08](08_QUYET_DINH_THIET_KE.md) P34): `cv2.polylines` vẽ nét dày hơn yêu cầu (thừa 14–25 %) nên `refine.ink_cover` đo bề rộng thật vẽ ra rồi bù. Kiểm chéo bằng diện tích hợp nét của shapely: 0,97–1,00 × (bộ dựng cũ 1,06–1,13 ×). Số `mo_phong_muc` trước 17/11 chỉ so tương đối.

---

## 9. Kiểu Viền: ảnh thành đường nét một lượt (`edges.py`, `trace.py`)

Kiểu này **không dùng mức sáng tối**. Nó tìm "đâu là đường trong ảnh" rồi cho bút đi đúng đường đó, **một lượt**.

### 9.1 Ba lớp đường, gộp lại
| Lớp | Tìm gì | Cách làm | Hàm |
|---|---|---|---|
| A. Nét mực | nét đậm hẹp ≤ 4 mm: viền hoạt hình, chữ, chấm mắt | *top-hat* trên độ đậm: giữ phần "nhô lên" hẹp hơn 4 mm so với nền, bỏ mảng to. Thêm vạch **sáng** mảnh ≤ 1,2 mm trên nền tối (thanh giường, dây sáng) | `cv2.morphologyEx(MORPH_TOPHAT)`, `connectedComponentsWithStats` (bỏ cục nhỏ) |
| B. Ranh giới mảng | hai vùng khác sáng tối **hoặc khác màu** mà không có nét đen | ảnh màu: làm phẳng vùng cùng màu (`pyrMeanShiftFiltering`, bán kính 7 điểm, khoảng màu 22) → làm mịn giữ mép (`bilateralFilter` hai lần) → `Canny`. Chạy thêm Canny trên hai kênh màu **a** (xanh lá–đỏ) và **b** (xanh dương–vàng) của hệ màu Lab | `cv2.Canny`, `cv2.cvtColor(RGB2LAB)` |
| C. Chấm đậm | mắt, nút: làm mảnh thì gần như mất | chấm có bán kính ≥ 2 điểm mà đường giữa ngắn hơn 5 × bán kính → vẽ **vòng viền** quanh chấm | `distanceTransform`, `findContours` |

Lớp B bỏ phần nằm sát nét mực (Canny cho hai mép của một nét mực, mà lớp A đã có đường giữa), và bỏ mẩu cạnh ngắn hơn 1,5 / 2,5 / 4 mm (theo mức chi tiết) để mất nhiễu lông, vân gỗ.

**Mức chi tiết** (ô "Chi tiết viền", bảng `DETAIL`):
| Mức | Canny thấp / cao | Ngưỡng nét mực | Cạnh ngắn nhất | Cắt râu tối đa | Hợp với |
|---|---|---|---|---|---|
| Ít (`low`) | 30 / 80 | 0,22 | 4 mm | 2,4 mm | ảnh chụp nhiều kết cấu |
| Vừa (`medium`) | 18 / 50 | 0,16 | 2,5 mm | 1,6 mm | hình 2D, sticker |
| Nhiều (`high`) | 10 / 30 | 0,11 | 1,5 mm | 1,0 mm | hình vẽ nét nhạt |

**FDoG (XDoG có làm mượt dọc nét; `edges.xdog_edges` / `fdog_response`)** thay Canny cho lớp ranh giới mảng khi tích "Dùng FDoG" ở kiểu Nét viền, và luôn dùng cho lớp viền phủ lên kiểu tô. XDoG: ảnh xám làm mờ σ và 1,6σ, lấy `mờ(σ) − 0,98 × mờ(1,6σ)`; vùng phẳng ra ~0, phía tối của cạnh ra âm, âm hơn ngưỡng (3 / 2 / 1 mức xám cho Ít / Vừa / Nhiều) là viền. Vì so với vùng xung quanh nên ảnh tối, ngược sáng vẫn ra nét (σ 0,7 mm; 0,35 mất viền đầu). **FDoG** lấy hiệu **ngang** nét (dọc gradient) rồi trung bình Gauss **dọc** hướng nét (σ 4 mm, `FDOG_ALONG_MM`; trường hướng từ tensor mịn 1,5 mm): đoạn đứt do nhiễu được nối lại, nét lẻ không cùng hướng nhạt đi (ảnh chân dung A4: 145 → 130 nét, viền mắt khép). Khối đậm dày hơn 2 mm (`XDOG_RIM_MM`, tròng mắt) chỉ lấy **vành**, không thì làm mảnh ra một chấm rồi mất khung mắt. Hạn chế: chỉ nhìn độ sáng nên bỏ sót ranh giới hai màu cùng độ sáng (Canny có thêm kênh màu Lab bắt được); ảnh 2D / Schematic giữ Canny.

**Làm mượt nét viền (`trace.smooth`):** lấy mẫu lại mỗi 0,5 điểm ảnh, làm mượt Gauss dọc chiều dài σ = **0,8 mm** (`SMOOTH_MM`); nét hở giữ hai đầu, vòng kín σ ≤ 5 % chu vi (chấm mắt không co). Bỏ nét ngắn hơn **6 mm** khi viền phủ lên kiểu tô (`OUTLINE_MIN_LEN_MM`), **2,5 mm** ở kiểu Nét viền riêng (`OUTLINE_ONLY_MIN_LEN_MM`).

### 9.2 Làm mảnh: lấy đường giữa (`skimage.morphology.skeletonize`)
Bào mòn nét từ hai mép vào, mỗi lượt một lớp điểm ảnh, đến khi chỉ còn **1 điểm ảnh** mà không làm đứt nét. Kết quả là **đường giữa** (skeleton).
```
nét dày 5 điểm:     sau khi làm mảnh:
■■■■■■■■■■          ··········
■■■■■■■■■■          ··········
■■■■■■■■■■    →     ■■■■■■■■■■     ← bút đi đúng đường này, một lượt
■■■■■■■■■■          ··········
■■■■■■■■■■          ··········
```
Vì sao không dò đường bao (`findContours`, potrace): dò bao cho **hai đường** ở hai mép nét, bút sẽ vẽ hai lần và nét dày gấp đôi.

### 9.3 Sửa lỗi sau khi làm mảnh
1. **Nối khe hở** (`bridge`): mỗi đầu mút ước lượng hướng đi ra (trung bình các điểm nét trong bán kính 5 điểm ảnh). Nhìn thẳng ra phía trước trong góc 55°, gặp điểm nét khác trong **≤ 3,0 mm** (`GAP_MM`) thì kẻ đoạn nối. Tìm điểm gần nhanh bằng **KD-tree** (`scipy.spatial.cKDTree`: cây chia không gian, tra "điểm nào gần đây nhất" mà không phải so với mọi điểm).
2. **Cắt râu** (`prune_spurs`): làm mảnh nét dày luôn đẻ ra nhánh cụt ngắn ở góc (đỉnh chữ A, đáy chữ V). Cách nhận ra: đếm **số lần chuyển từ trắng sang đen khi đi một vòng 8 ô quanh một điểm** (`_crossing_number`):
   ```
   1 = đầu mút        2 = giữa nét (kể cả bậc thang)        ≥ 3 = ngã ba
   ```
   Từ mỗi đầu mút đi dọc nét. Gặp ngã ba trước khi đi quá giới hạn thì đoạn vừa đi là râu và bị xóa. Giới hạn = min(mức theo chi tiết, 1,6 × bán kính nét lớn nhất dọc nhánh + 2 điểm). Nhờ vậy nét mảnh (mạch in, chữ nhỏ, dấu ơ ư) không bị cắt nhầm, vì nhánh ngắn của nét mảnh là nét thật. Đoạn rời không có ngã ba thì giữ nguyên.

### 9.4 Dò thành nét liền (`trace.py`)
| # | Bước | Cách làm |
|---|---|---|
| 1 | Đồ thị | mỗi điểm đường giữa là một nút, nối với điểm lân cận 8 hướng |
| 2 | Đi nét | bắt đầu từ các đầu mút (sau đó tới các vòng kín). Tại ngã rẽ chọn hướng **thẳng nhất** (tích vô hướng với hướng đang đi lớn nhất). Nhánh còn lại thành nét mới, bắt đầu từ chính điểm rẽ nên không hở |
| 3 | Khép vòng | hai đầu một nét cách nhau ≤ 2 điểm ảnh thì nối lại (chữ o, số 0, hình tròn không hở) |
| 4 | Làm mượt | Gauss dọc chiều dài σ 0,8 mm (xem trên): bỏ bậc thang của lưới điểm ảnh |
| 5 | Bớt điểm | `cv2.approxPolyDP` (thuật toán Douglas–Peucker, dung sai 0,6 điểm ảnh ≈ 0,18 mm): bỏ điểm thừa trên đoạn gần thẳng |
| 6 | Đổi sang mm | `(điểm + 0,5) × mm mỗi điểm ảnh`; bỏ nét ngắn (6 mm / 2,5 mm, xem trên) |

### 9.2 Kiểu Nét + mảng (`linefill.py`, 04/12/2026)
Dùng cho bản vẽ kỹ thuật, sơ đồ, logo, blueprint có cả nét mảnh và mảng đen đặc (thay cho `outline` vốn chỉ vẽ viền/xương nên mảng dày bị rỗng ruột; chi tiết quá trình làm ở [P11](../worklogs/P11-che-do-net-va-mang-04-12.md)):
1. **Độ phân giải riêng:** `OVERSAMPLE_LINEFILL = 4,5` điểm ảnh trên mỗi bề rộng bút (cả trình duyệt `imageprep.js` lẫn backend `raster_in.py`; trần `MAX_SIDE_PX = 4000`). **Ảnh nhỏ được phóng (05/12/2026):** kiểu khác chỉ phóng tới `UPSCALE_TO_PX = 720`; Nét + mảng phóng bicubic tới đủ 4,5 điểm ảnh / bút, cạnh dài tối đa `linefill.UPSCALE_MAX_PX = 4000` (`raster_in.load(upscale_to=…)`). Đo blueprint Ducati 857 × 1200 px, A4, bút 0,4: không phóng (~4 px/mm) chữ méo ("primary" ra "pnmary", "rotated" ra "cotated"); phóng tự động lên 2250 × 3150 thì chữ đúng, 11,5 s thay vì 6,9 s. Phóng không thêm chi tiết, chỉ cho rút xương mượt; ảnh gốc to vẫn tốt hơn.
2. **Dựng mặt nạ (`build_mask`):** Otsu có chặn `[64, 192]` trên `dark` (kèm nút **Đảo ngược sáng/tối** cho blueprint nền xanh/đen); chế độ `color_mono` (ảnh màu → 1 bút đen) ước lượng median màu nền CIE Lab ở viền ảnh và lấy thêm điểm khác nền $\Delta E \ge 18,0$.
3. **Tách & tô mảng dày (`fill_solid_geometry`):** Morphological Opening đĩa bán kính `OPEN_RADIUS_PEN = 1,25 × bút` (05/12, trước `0,78`) giữ vùng dày hơn ~2,5× bút; dựng đa giác `shapely` giữ nguyên lỗ thủng (`RETR_CCOMP`), **co biên vào trong `0,5 × bút`** (`INSET_PEN`) để mực không tràn lấp khe trắng, rồi tô đặc bằng **vòng đồng tâm** (`CONCENTRIC_STEP_PEN = 0,80`) hoặc **gạch song song kín** (`HATCH_STEP_PEN = 0,80`).
4. **Nét mảnh cắm khít biên mảng (`mask_to_strokes`):** rút xương `skeletonize` trên mặt nạ gốc rồi cắt bỏ lõi mảng dày đã ăn mòn `CORE_ERODE_PEN = 0,42 × bút`, tỉa râu `SPUR_PEN = 0,45` (kèm `radius` từ `distanceTransform` để bảo vệ nhánh chữ nhỏ), dò vector `approxPolyDP` `APPROX_EPS_MM = 0,025 mm`, giữ nét ngắn tới `MIN_STROKE_MM = 0,15 mm`, tắt `bridge` và siết `merge_tolerance_mm <= 0,05 mm` (chống nối nhầm chữ sát nhau). **Chưa in giấy thật** để chốt bước vòng đồng tâm.
5. **Bổ sung 05/12/2026 (blueprint, [P11](../worklogs/P11-che-do-net-va-mang-04-12.md) mục "Thử thật 05/12"):**
   - **Nét đôi giữ độ đậm (`_trace_thin_skeleton`, luôn bật):** nét dày `STRAND_MIN_PEN = 1,3` tới `2,5 × bút` vẽ nhiều đường song song (`offset_curve`) cách nhau ≤ `STRAND_STEP_PEN = 0,8 × bút`, phủ đúng bề dày gốc. Đo ảnh giả: viền 0,80 mm ra **0,89 mm** (trước 0,44 mm, chỉ một đường giữa).
   - **Làm mượt nét mảnh (`_smooth_px`, luôn bật):** `approxPolyDP` `SMOOTH_DP_PX = 0,7` điểm ảnh rồi Chaikin `SMOOTH_PASSES = 2`, giữ góc gấp > `SHARP_DEG = 50°`. Vòng tròn mảnh R 10 mm: lệch bán kính RMS **44 → 33 µm**.
   - **Bỏ lưới nền (`remove_grid`, ô `linefill_degrid`, preset Nét + mảng bật):** top-hat nhân vuông `GRID_MAX_WIDTH_MM = 0,6 mm` (chỉ đường mảnh nổi lên khỏi nền xám), rồi lấy đường ngang/dọc liền ≥ `GRID_MIN_LEN_MM = 20 mm` **hoặc** cột/hàng có điểm nhô ≥ `GRID_PROJ_FRAC = 50 %` chiều cao/ngang ảnh (bắt cả lưới bị nét hình cắt vụn); điểm đậm ≥ `GRID_MAX_DARK = 0,90` giữ lại; điểm lưới thay bằng độ xám **nền** (không xóa trắng). Ảnh giả lưới đậm 0,35–0,8: phần lưới có mực **100 % → 0 %**, 396 → 60 nét.
   - **Tô khối vùng xám (`shade_strokes`, ô `linefill_shade`, mặc định tắt):** khi bật, ngưỡng mực nâng lên `SHADE_INK_MIN = 0,55`; vùng xám từ `SHADE_MIN = 0,12` (bỏ viền mỏng quanh nét bằng opening `SHADE_OPEN_PEN = 1,5 × bút`, bỏ vùng < `SHADE_MIN_AREA_MM2 = 4 mm²`) gạch 45° với độ phủ làm tròn về `SHADE_LEVELS = 0,15 / 0,3 / 0,45 / 0,6`. Ô xám 0,35: độ phủ mực **25 %** (tắt tô khối: 100 %, Otsu coi là mảng đặc).
   - Chưa thử trên ảnh blueprint thật, chưa in giấy.
6. **Nhiều màu (Chặng 2, 05/12/2026, [P14](../worklogs/P14-net-mang-nhieu-mau-va-phong-anh-net-vien-05-12.md)):** khi `style.kind == "linefill"` và `palette.mode` là `inks` hoặc `multi`:
   - **Tách viền đen (`line_mask`):** điểm có độ sáng CIE `L* <= LINE_L_MAX` (`35,0`) **và** độ bão hòa Lab $\sqrt{a^{*2}+b^{*2}} \le \text{LINE\_CHROMA\_MAX}$ (`12,0`; hạ từ `20,0 → 12,0` sau đo `anime-hoa-do.jpg` vì vùng tóc xanh đen có `L* ≈ 14,5`, `C ≈ 14,9–17,1` — giữ ở lớp màu xanh navy thay vì tô đen đặc; ảnh xám không RGB dùng `dark >= LINE_DARK_GRAY_MIN = 0,75`); trừ điểm lưới nếu bật `linefill_degrid`. **Ngưỡng 2 mức (05/12, Claude):** thêm điểm xám đậm `L* <= LINE_L_WEAK = 55`, bão hòa `<= LINE_CHROMA_WEAK = 20` (ảnh xám: `dark >= LINE_DARK_WEAK = 0,55`) nếu **mảnh** (bỏ phần sống sót qua opening đĩa đường kính `LINE_WEAK_MAX_WIDTH_MM = 0,6 mm`) **và liền** với điểm đen thật (thành phần liên thông 8 hướng chứa điểm đen). Viền mảnh bị làm mờ mép thôi đứt quãng; mảng xám đậm rộng (lốp, bóng) không bị kéo vào viền. Anime: lớp đen 2165 → 2016 nét (ít đoạn vụn hơn), viền cánh tay / trán liền rõ (so ảnh); Ducati không đổi đáng kể. Đã thử hạ `LINE_L_MAX` 35 → 26 để lốp / gầm xám đậm sang lớp màu: đen Ducati 4818 → 2670 nét, 14,2 → 10,3 s, nhưng mất chữ "1488" và đứt khung xe → **giữ 35**.
   - **Lấp viền & tô lớp màu (`inpaint_lines`):** lấp điểm viền đen bằng `cv2.inpaint` (`LINE_INPAINT_RADIUS_PX = 2`, TELEA) trên cả `dark` và `rgb` để không tô đen đè và không hở khe trắng dưới viền; thu nhỏ về `OVERSAMPLE = 2,0` điểm/bút (`INTER_AREA`) rồi chạy đúng nhánh tách màu (`separate_inks` hoặc `palette.split`) với kiểu tô `linefill_color_style` (`crosshatch` mặc định hoặc `flow`). Thu nhỏ 2,0 giúp Ducati nhanh hơn ở bước tô (`style`: `26,14 → 7,79 s`; tổng `30,98 → 13,27 s`).
   - **Vẽ viền ở lớp cuối:** `mask_to_strokes` trên mặt nạ viền ở `4,5` điểm/bút (không `shade_dark`), cộng vào lớp bút đen ở nhánh `inks` (tạo thêm lớp đen + cảnh báo `linefill_no_black_ink` nếu bộ không có đen) hoặc thêm lớp cuối `#000000` ở nhánh `multi`. `bridge` giữ tắt.
   - **Giới hạn:** không tự xóa watermark chéo trên ảnh nền (dùng ảnh sạch hoặc Vùng chủ thể / Sửa vùng); nền có vân tối loang (như nền nước `anime-hoa-do.jpg`) vẫn sinh nét ở lớp màu khi dùng `separate_inks`.
6. **Giới hạn đã thấy 05/12/2026 — ảnh blueprint tô màu phẳng** (vd bản vẽ xe có mảng đỏ / xám / be + viền đen, 1280 × 1526): Nét + mảng một bút coi mọi mảng màu đậm hơn ngưỡng Otsu là mực → thân xe thành **khối đen đặc**, chữ in chéo bảo vệ bản quyền (watermark xám nhạt) thành vết trắng khoét trong khối. `color_mono` cũng gộp mọi màu khác nền vào một bút. → **Đã làm cùng ngày** ở bước 6 (chạy nhiều bút, P14); một bút vẫn như mô tả ở đây. Ô "Loại ảnh đầu vào" (`linefill_color`) chỉ có tác dụng khi vẽ **một bút**: chế độ nhiều bút đi nhánh `_linefill_color_prep` + `line_mask` (`raster.py:104-108`), không đọc ô này. Mặt nạ một bút là có / không (điểm trong mặt nạ tô đặc), nên mẹo khai rộng bề rộng bút để ra xám (mục 10.1 ý 6b) không áp dụng ở đây; muốn vùng màu ra gạch thưa bằng một bút đen thì dùng "Đen–trắng / đơn sắc" + "Tô khối vùng xám" (chưa thử trên ảnh Ducati).

---

## 10. Nhiều màu (`palette.py`)

Chọn "2–4 màu" thì mỗi màu là một lớp riêng, một tệp G-code riêng, vẽ xong thì đổi bút.
1. Đổi ảnh sang hệ màu **Lab** (L = sáng tối; a, b = màu), nhân hai kênh màu × 2,2 để phân biệt màu rõ hơn sáng tối.
2. Thu nhỏ về ~300 điểm, lặp lại các điểm rực màu 4 lần (để đèn màu nhỏ vẫn có cụm riêng).
3. **k-means** (`cv2.kmeans`, cố định hạt ngẫu nhiên nên chạy lại ra cùng kết quả): gom các điểm thành k nhóm màu.
4. Gán mỗi điểm ảnh vào màu gần nhất, lọc trung vị 5 ô (`cv2.medianBlur`) để bỏ đốm lẻ. Màu sáng nhất (L > 80) bị bỏ, coi là giấy.
5. Mỗi màu: độ đậm = độ đậm ảnh + 0,35, chỉ trong vùng màu đó (để màu sáng vẫn có ít nhất một lượt gạch). Mỗi màu gạch một góc khác nhau (lệch 180° ÷ số màu) cho dễ phân biệt.

Đây là phần thử nghiệm: màu chiếm diện tích rất nhỏ vẫn có thể bị gộp.

### 10.1 Tách mực theo bộ bút (`palette.separate_inks`)
Khác k-means (chia **vùng** màu): mỗi bút một lớp với **độ đậm riêng**, trộn trừ màu như in offset. Chọn "Tách mực theo bộ bút" + bộ bút.

| Bộ bút (`palette.INK_SETS`) | Bút, theo thứ tự vẽ (nhạt trước, đen sau cùng) | Góc lệch so với ô Góc |
|---|---|---|
| `kdn` (3 bút) | đỏ `#c8283c` · xanh navy `#1e2f6e` · đen `#141414` | 60° · 120° · 0° |
| `rybk` (4 bút) | vàng `#f0d214` · đỏ `#c8283c` · xanh dương `#1e50c8` · đen `#141414` | 0° · 75° · 15° · 45° |
| `cmyk` (4 bút) | vàng `#f0d214` · hồng `#d2287a` · lam `#008cc8` · đen `#141414` | 0° · 75° · 15° · 45° |
| `custom` (2–4 bút) | chọn trong 12 màu (`INK_COLORS`), `resolve_inks` tự xếp nhạt → đậm (đen cuối) | 2 bút: 0°/90° · 3 bút: 60°/120°/0° · 4 bút: 0°/75°/15°/45° |

1. Mật độ quang học mỗi điểm ảnh `OD = −log10(RGB / 255)` ≈ Σ `a_i × OD bút i`, `a_i ≥ 0`. Giải **đúng** bằng cách thử mọi tập bút con (≤ 15 tập), chọn tập có sai số nhỏ nhất và mọi `a_i ≥ 0`, cộng phạt nhẹ cho bút màu (`0,06` ở 2–3 bút, `0,04` ở 4 bút; bút đen/xám không phạt; `palette.py:167, 176`) để chỗ xám dùng bút đen, không dùng bút màu trộn lại. Trên màn hình (khi có nền giấy sáng) và `preview.svg`, các lớp màu chồng bằng hòa trộn `multiply` để gần đúng màu pha thật trên giấy.
2. Phần mực bút i góp = `a_i × độ tối của bút i`, chuẩn hóa tổng = 1 (`palette.py:187-196`). **Độ đậm bút i = độ đậm ảnh (đã qua mức đen / gamma / tương phản / CLAHE) × phần mực bút i**, nên mọi ô tiền xử lý vẫn tác dụng như ảnh đơn sắc.
3. Mỗi bút chạy `fill_groups` với kiểu tô đã chọn (Đan chéo, Đường dòng, Sóng…) ở góc riêng và bề rộng nét riêng của lớp đó (`raster.py:94-98`); lớp viền phủ (nếu bật) vẽ vào lớp bút cuối cùng với đúng bề rộng nét của bút lớp đó (`raster.py:107-108`, đã sửa 03/12/2026 thay vì dùng `min(ink_widths)`).
4. Kiểm trên điểm màu thuần (test `test_separate_inks_gives_each_pen_its_own_color_of_the_image`): đỏ → bút đỏ ~0,9; xám → bút đen 1,0; tím → đỏ 0,5 + navy 0,5; xanh navy → bút navy ~0,85; giấy trắng → không bút nào. *Giới hạn thực tế (quan sát màn hình, chưa in giấy):* ảnh người thật ít bão hòa nên bị phạt màu đẩy phần lớn về bút đen (chỉ môi / má lên hồng); tách màu hợp tranh 2D / anime / phong cảnh rực hơn là chân dung thật (chân dung nên dùng 1 màu đen hoặc đen + hồng).
5. **Độ nổi màu `ink_boost` (0–1, mặc định 0,5; 22/11/2026).** Bút đen có OD lớn nhất nên lấn ở chỗ tối (ảnh Reze, boost 0: đen chiếm 66 % lượng mực, navy 27 %, đỏ 7 %). Ba hệ số cùng tăng theo boost (`palette.BOOST_*`): màu rực hơn trước khi tách (a, b trong Lab × `1 + 1,2 × boost`); phạt bút màu giảm tới 80 %; trọng số bút đen giảm tới 60 % (chỗ chỉ có đen thì không đổi vì đã chuẩn hóa). Đo trên ảnh Reze: boost 0,5 → đỏ 12 % · navy 53 % · đen 34 %; boost 1 → 20 % · 60 % · 21 %. Xám trung tính vẫn ra bút đen (test `test_ink_boost_gives_colour_pens_more_and_black_less_but_keeps_grey_black`). **Chưa in giấy;** màu xanh lá (mắt) vẫn không có bút nên chỉ ngả sang navy.
6. **Giả định:** màu bút đúng như bảng trên. Bút khác màu thì ảnh ra lệch màu nhưng vẫn vẽ được. **Bề rộng nét riêng từng bút** (`palette.ink_w1..4`, mm, theo thứ tự vẽ; trống = ô Bút vẽ): bút mảnh (vd đen 0,28) tô nhiều nét hơn bút dày (đỏ, navy 0,38) để đủ đậm; độ phân giải xử lý theo bút mảnh nhất. Bộ bút gợi ý: Uni-ball Signo UM-151 đen 0,28 + xanh đen / prussian blue 0,38 + đỏ UB-155 sẵn có.
6b. **Bút xám (05/12/2026):** mực xám và đen cùng hướng (xám = đen loãng), cùng phạt 0 nên gần như mọi điểm xám ra bút đen, lớp xám rỗng (ảnh blueprint Ducati, bộ đỏ + xám + đen: **0 nét xám**, đen 4739 nét / 28,5 m). Sửa (`palette.py`): bút xám phủ tối đa `GRAY_MAX_AMOUNT = 1,0` (100 %), bộ có xám thì bút đen phạt `BLACK_COST_WITH_GRAY = 0,02`; nhận bút đen / xám cho `BOOST_BLACK_CUT` theo tên thay vì "phạt 0". Kết quả: xám 177 nét / 2,4 m, đen 4317 nét / 21,3 m; vành bánh, máy, khung sáng ra gạch xám, lốp tối hơn bút xám vẫn đen. Điểm xám 185: trước đen 0,72 / xám 0,08, nay xám > 0,7 (test `test_gray_pen_takes_light_grey_and_black_only_what_gray_cannot_reach`). Bộ không có xám không đổi. **Chưa in giấy.** Mẹo khi chưa có bút xám (suy luận 05/12, chưa đo): chọn màu "gray" nhưng lắp bút đen và khai bề rộng ô bút đó rộng hơn nét thật để gạch thưa ra. Gạch thưa coi như phủ một phần: xám `#6e6e6e` phủ kín hắt sáng 0,43, bút đen `#141414` cần phủ ≈ 62 % mới bằng → khai ≈ nét thật ÷ 0,62 (bút 0,4 → **≈ 0,65 mm**). Khai 1–1,5 mm thì vùng xám nhạt hơn bút xám thật (hắt sáng ≈ 0,63–0,75). Bộ chỉ có đen vẫn tự ra vùng xám bằng gạch đen thưa; mẹo này chỉ thêm một lớp riêng (góc gạch riêng, đổi bút được).
7. Số đo xem trước (A5, bút 0,4, Đường dòng, ảnh nhân vật cầm bông hoa đỏ): `kdn` 3 lớp (đỏ 1,3 m · navy 5,0 m · đen 8,5 m), 3,6 s; `cmyk` 4 lớp (vàng 0,7 · hồng 1,6 · lam 2,7 · đen 10,0 m), 4,6 s. Bông hoa ra đỏ / hồng, tóc ra navy / đen. **Chưa in giấy.**

---

## 11. Tối ưu nét bằng vpype (`optimize.py`)

vpype là thư viện chuyên cho máy vẽ. Phần mềm gọi một chuỗi lệnh:
| Lệnh | Mặc định | Làm gì |
|---|---|---|
| `linemerge --tolerance` | 0,1 mm | nối hai nét có đầu–đuôi cách nhau ≤ 0,1 mm thành một |
| `linesimplify --tolerance` | 0,05 mm | bỏ điểm thừa |
| `filter --min-length` | 0,5 mm | bỏ nét quá ngắn |
| `linesort --two-opt --passes 50` | bật | sắp thứ tự nét cho quãng bút **nhấc lên di chuyển** ngắn nhất. *2-opt*: thử đảo ngược từng đoạn trong thứ tự, giữ lại nếu quãng đi ngắn hơn |

**Thứ tự vẽ giữa các mức (`group_levels`, mặc định tắt).** `linesort` chỉ biết rút ngắn quãng bay nên trộn mọi mức đậm nhạt lẫn nhau: bút vẽ dở mảng này đã nhảy sang mảng khác, và cú nhảy xa dồn ở cuối (nét lẻ bị bỏ lại). Khi bật, mỗi **mức** là một lớp vpype riêng (vpype sắp xếp từng lớp độc lập) rồi ghép lại **nhạt → đậm, viền cuối** (`raster._optimize`, `styles.fill_groups`). Đo (ảnh nhiều chi tiết, xoắn ốc, 1071 nét): tổng quãng nhấc bút **1344 mm → 3947 mm** (thêm khoảng 2,6 m ≈ 20–30 s ở 6000–8000 mm/min), số nét không đổi; ảnh chuyển sắc: đổi mức **3 lần** (lý tưởng) thay vì 111 lần. Số lần nhấc bút gần như không đổi. In thật 12/11/2026 thấy vẽ lâu hơn rõ nên **mặc định tắt**.

Đo trên laptop (8000 nét): sắp thường 0,85 s → 11,75 m di chuyển; 2-opt 50 lượt 8,5 s → 8,97 m (−24 %); 200 lượt không hơn đáng kể. 2-opt chậm theo bình phương số nét, nên quá 15 000 nét thì chỉ sắp thường.

---

## 12. Đặt lên giấy và ra G-code (`layout.py`, `gcode.py`)

**Bố trí** (`layout.plan`): tờ giấy neo ở góc trên trái máy O(0,0), Y hướng xuống. Trừ lề → khung vẽ (lấp đầy hoặc theo kích thước người dùng) → co giãn giữ tỷ lệ → căn giữa → xoay 0/90/180/270 → lật → đảo thứ tự nét (tùy chọn). Mọi lớp màu dùng **chung một** phép đặt nên khớp nhau. Khung ra ngoài giấy thì báo lỗi, không tự cắt. Trình duyệt có bản JS trùng công thức (`lib/paper.js`) để kéo thả mượt, có test đối chiếu.

**G-code** (`gcode.build_gcode`):
```
G90 G21                  ; tọa độ tuyệt đối, đơn vị mm
G1 Z3 F3000              ; nhấc bút (chờ G4 chỉ ghi khi ô chờ > 0; mặc định 0)
G0 X12.4 Y30.1           ; chạy nhanh tới đầu nét 1
G1 Z0 F2000              ; hạ bút (chậm hơn, đỡ nảy)
G1 X13.0 Y30.6 F8000     ; vẽ qua từng điểm
G1 X25.7 Y31.0           ; đoạn gần thẳng hàng gộp thành một G1
G3 X27.7 Y33.0 I0 J2     ; đoạn cong gộp thành cung (I J = tâm trừ điểm đầu)
…
G1 Z3 F3000              ; nhấc bút, sang nét 2 …
```
`F` chỉ ghi khi đổi. Điểm trùng liền nhau bị bỏ.

**Gộp cung G2/G3 (`arcs.py`).** Mỗi nét (đã đổi sang tọa độ máy) đi từ đầu tới cuối, tại mỗi điểm tìm đoạn dài nhất (nhân đôi rồi chia đôi số điểm) mà: (a) mọi điểm nằm sát một đường thẳng và không đi lùi → một G1, hoặc (b) mọi điểm **và trung điểm mọi đoạn** nằm sát đường tròn qua điểm đầu, giữa, cuối, quay một chiều → một G2 (cùng kim đồng hồ) / G3. Lấy cái ôm được nhiều điểm hơn. Hằng số: `ARC_TOL_MM` 0,02 (sai lệch tối đa), `ARC_MIN_POINTS` 4, bán kính `ARC_MIN_R_MM` 0,2 – `ARC_MAX_R_MM` 2000, `ARC_MAX_SWEEP_DEG` 300 (không gần trọn vòng: đầu trùng cuối G2 hiểu là cả vòng), `ARC_MIN_PRECISION` 3 (firmware từ chối cung nếu bán kính đầu / cuối lệch > 0,005 mm; đo được ≤ 1,4 µm). Công tắc `USE_ARCS` ở `gcode.py`.

Số dòng G-code giảm 8–23 % ở zigzag, đan chéo, theo dáng (vd mèo A5 đan chéo 7 688 → 6 049); sóng (dạng sin) gần như không khớp cung. Cung chủ yếu ở chỗ quay đầu nửa vòng tròn. Thời gian gần như không đổi vì bản vẽ không bị giới hạn dòng/giây (dưới).

**Ước tính thời gian** (`gcode.path_time` / `move_time`, frontend `lib/gcode.js` tính giống hệt): mỗi đoạn chạy hình thang tăng tốc – đều – giảm tốc với gia tốc `EST_ACCEL_MM_S2` = **2700** mm/s²; qua góc giảm tốc theo công thức junction của Grbl (`EST_JUNCTION_MM` = **0,02**, như máy từ 22/11/2026); mỗi nét dừng ở đầu / cuối; cộng nâng / hạ Z, chờ G4, **0,025 s** mỗi lần nhấc (`EST_LIFT_OVERHEAD_S`), **0,025 s** mỗi lệnh G4 (`EST_DWELL_FLUSH_S`), và một nét không nhanh hơn **số dòng ÷ 125** (`EST_LINES_PER_S`: phần mềm gửi một dòng chờ `ok`). Kiểm: tờ 7.6 ước 110,9 s / thật 111 s; tờ nhấc bút 18,0 / 17 s.

**Gửi từng dòng có làm chậm bản vẽ thật không?** Mô phỏng (hàng đợi 15 khối, gửi 125 dòng/giây; kiểm lại bằng tờ 7.6: 6,0 / 12,0 / 24,1 / 60,3 s so với thật 6,0 / 11,6 / 23,3 / 60,7 s) trên ảnh mẫu A5 mọi kiểu tô: chậm thêm **~0 %**, kể cả khi bỏ cung. Đoạn ngắn (trung vị 0,4–0,9 mm ở zigzag / đan / sóng) đi từng cụm xen nét dài, hàng đợi nạp lại kịp. Nên không làm gửi dồn ([08](08_QUYET_DINH_THIET_KE.md) D10).

Bản vẽ thật ÷ ước tính: A4 mèo theo dáng 0,87, A4 em bé đan chéo 0,94 ([08](08_QUYET_DINH_THIET_KE.md) P19).

**Nối nét gần (`optimize.bridge`).** Sau khi sắp xếp, nếu đầu nét sau cách cuối nét trước ≤ `BRIDGE_PEN` × bề rộng nét (4 ×) và mọi điểm trên đoạn nối có độ đậm ≥ `BRIDGE_MIN_DARK` (0,2; ảnh độ đậm làm mờ 2 × nét) thì nối luôn thay vì nhấc bút. Không dùng cho Viền và nhiều màu. Đo (ảnh mẫu A5, bút 0,5): chân dung gạch chéo 1245 → 438 lần nhấc, 7,6 → 5,0 phút; xoắn ốc 1457 → 261, 7,7 → 3,9; sóng không đổi (khoảng cách giữa nét đã > 2 mm). Mực +3 %. Trước khi nối, 55–80 % lần nhấc bút chỉ bay ≤ 2–3 mm.

---

## 13. Máy biết "cách nhau bao nhiêu" bằng cách nào

**Máy không biết gì về khoảng cách nét.** FluidNC chỉ nhận danh sách tọa độ mm và chạy tới đó. Mọi thứ đã tính xong trong phần mềm:

```
ô "Bút vẽ" Sakura (đo trên giấy)        → bề rộng nét w = 0,50 mm
độ phủ mục tiêu (vd bậc 2 = 45 %)          → s = 0,50 ÷ 0,45 = 1,11 mm
đường quét thứ i                           → v = vmin + i × 1,11 mm  (tọa độ mm trên bản vẽ)
điểm ảnh ↔ mm                              → x_mm = cột × (bề rộng ảnh mm ÷ số cột)
bố trí lên giấy                            → cộng vị trí khung, nhân tỷ lệ
G-code (G21 = mm)                          → G1 X63.41 Y20.55 F8000
FluidNC ($100 = 80 bước/mm)                → 1 mm = 80 bước động cơ (độ phân giải 0,0125 mm)
```
Hai đường kề nhau cách nhau 1,11 mm vì **tọa độ trong G-code cách nhau đúng 1,11 mm**.

Vì khoảng cách gắn với mm thật, **kéo khung to/nhỏ hơn 12 %** so với lúc tạo nét thì giao diện tự tạo lại nét (nếu chỉ phóng hình học, nét sẽ thưa ra hoặc dày đặc so với bút).

**Con số dễ sai nhất là bề rộng nét w**: phụ thuộc bút, giấy, tốc độ vẽ, độ loang. Đổi bút hay giấy thì đo lại (tờ hiệu chỉnh, [11](11_THU_NGHIEM.md) mục 1) và sửa số của bút đó trong ô "Bút vẽ" (`index.html` + `spec.PENS`), hoặc chọn Tùy chọn và gõ số đo; mọi khoảng cách tự cập nhật.

---

## 14. Kiểm tra thuật toán mà không cần in: bộ mô phỏng mực

`tools/mo_phong_muc.py` (chạy: `cd backend` rồi `.venv\Scripts\python.exe ..\tools\mo_phong_muc.py`):
1. Dựng ảnh thử 80 × 50 mm: một dải chuyển liền trắng → đen và một đốm tròn mềm.
2. Chạy từng kiểu tô, **dựng lại ảnh mực** với bề rộng nét thật (`refine.ink_cover`, mục 8.13).
3. Làm mờ cả ảnh mực và ảnh mục tiêu ~2 mm (`GaussianBlur`), giống mắt nhìn từ xa.
4. In: **sai số trung bình** (nhỏ = đúng tông), tổng chiều dài nét, số nét, thời gian ước tính. Ghi ảnh mô phỏng vào `export/ink-sim/`.

Giới hạn: chỉ đo tông ở cỡ ~2 mm, không đo vẻ đẹp hay độ sắc; coi mực không loang thêm khi hai nét chồng nhau. Dùng để **so sánh các thuật toán với nhau**, không đoán được độ đậm tuyệt đối trên giấy. Ảnh thật: `tools/do_muc_that.py`; thời gian và RAM từng bước: `tools/do_thoi_gian.py`; số đo 22/11/2026 ở [11](11_THU_NGHIEM.md) mục 9.

---

## 15. Thư viện đã dùng: mỗi cái làm gì

| Thư viện | Là gì (lời thường) | Dùng cho | Tệp |
|---|---|---|---|
| **NumPy** | làm toán trên cả bảng số một lúc, rất nhanh | mọi phép trên ảnh và tọa độ: so ngưỡng, tra mặt nạ, tìm đoạn | khắp nơi |
| **Pillow (PIL)** | đọc / ghi tệp ảnh | mở ảnh, xoay EXIF, cắt, thu nhỏ | `raster_in.py` |
| **OpenCV** (`opencv-python-headless`) | hộp đồ nghề xử lý ảnh lớn nhất | làm mờ, hình thái học, Canny, mean shift, Lab, k-means, Douglas–Peucker, khoảng cách tới mép | `tone`, `hatch`, `edges`, `trace`, `palette` |
| **scikit-image** | các phép ảnh khoa học | `skeletonize` (làm mảnh), `remove_small_objects` | `edges.py`, `trace.py` |
| **SciPy** | toán khoa học | `cKDTree` (tìm điểm gần nhất khi nối khe) | `edges.py` |
| **vpype** | thư viện chuyên cho máy vẽ | đọc SVG, nối nét, bớt điểm, bỏ nét ngắn, sắp thứ tự (2-opt) | `svg_in.py`, `optimize.py` |
| **Shapely** | hình học vector | rút gọn nét xem nháp gửi cho trình duyệt | `preview.py` |

Các gói khác trong `requirements.txt` (`networkx`, `svgelements`, `pnoise`, `pyphen`…) là phụ thuộc kéo theo của vpype, mã của dự án không gọi trực tiếp.

**Các hàm OpenCV / scikit-image, nghĩa bằng lời thường:**
| Hàm | Nghĩa | Ở bước |
|---|---|---|
| `cv2.cvtColor` | đổi hệ màu (RGB → xám, RGB → Lab) | 5, 9, 10 |
| `cv2.fastNlMeansDenoising` | khử nhiễu hạt (ảnh thiếu sáng) | 5 |
| `cv2.createCLAHE` | cân bằng sáng **từng ô nhỏ** | 5 |
| `cv2.GaussianBlur` | làm mờ đều | 7, 14 |
| `cv2.bilateralFilter` | làm mờ **nhưng giữ mép** | 9 |
| `cv2.pyrMeanShiftFiltering` | làm phẳng vùng cùng màu (da, trời thành mảng đều) | 9 |
| `cv2.Canny` | tìm **cạnh**: nơi độ sáng đổi đột ngột, ra đường mảnh 1 điểm | 9 |
| `cv2.morphologyEx(TOPHAT)` | giữ thứ **hẹp hơn một cỡ** cho trước (nét mực, chấm) | 9 |
| `cv2.morphologyEx(CLOSE / OPEN)` | bịt khe nhỏ / xóa đốm nhỏ trên mặt nạ | 7 |
| `cv2.connectedComponentsWithStats` | đếm và đo từng cục liền nhau | 9 |
| `cv2.distanceTransform` | mỗi điểm cách mép bao xa (biết nét dày bao nhiêu) | 9 |
| `cv2.findContours` | đi vòng theo đường bao một vùng (chỉ dùng cho vòng viền chấm) | 9 |
| `cv2.approxPolyDP` | bỏ điểm thừa mà hình gần như không đổi (Douglas–Peucker) | 9 |
| `cv2.kmeans` | gom điểm thành k nhóm giống nhau | 10 |
| `cv2.medianBlur` | lọc trung vị, bỏ đốm lẻ | 10 |
| `skimage.morphology.skeletonize` | gọt nét dày thành đường giữa 1 điểm | 9 |
| `scipy.spatial.cKDTree` | tra nhanh "điểm nào gần nhất" | 9 |

---

## 16. Thư viện và cách làm đã cân nhắc nhưng KHÔNG dùng, vì sao

| Thứ | Làm được gì | Vì sao không dùng |
|---|---|---|
| **potrace** | vector hóa ảnh đen trắng rất mượt | dò **đường bao** mảng đặc → nét dày thành hai đường song song, bút vẽ hai lần |
| `cv2.findContours` để dò nét | dò đường bao | cùng lý do: nét 1 điểm ảnh ra **hai** đường bao. Dùng dò theo đồ thị (`trace.py`) |
| **sknw** (skeleton → đồ thị) | như `trace.py` | thêm một gói chỉ cho việc tự viết được trong ~80 dòng |
| **numba** (tăng tốc Python) | chạy vòng lặp nhanh | nặng, khó cài trên bản mang đi; numpy đã đủ nhanh |
| **scikit-learn** (k-means) | phân cụm | OpenCV đã có `kmeans`; đỡ ~30 MB |
| Viền kiểu **DoG** (hiệu hai ảnh mờ, bản đầu) | tìm nét nhanh | nét dày ra hai đường, mất viền mảng không có nét đen, đứt nét, ăn mép tối cạnh vạch sáng. Thay bằng top-hat + Canny + skeleton (31/10/2026) |
| **Chồng nhiều lớp gạch xoay góc** (bản đầu) | tô đậm bằng nhiều lớp | tông sai (bậc 2 giống bậc 3), nét dài gấp đôi (mục 6.3) |
| **5 ngưỡng chia đều** | đơn giản | sai số tệ nhất trong các cách thử (0,147) |
| **Sóng điều biến** (biên độ theo độ đậm, một lượt) | đẹp mắt, một lượt | sai số 0,19–0,22, kém xa cách hiện tại |
| **Stipple / TSP art** (chấm điểm, đường đi qua mọi chấm) | tranh chấm đẹp | mỗi chấm một lần nhấc bút → hàng chục nghìn lần nhấc, vẽ hàng giờ |
| Chia ảnh thành ô xử lý song song | nhanh hơn trên máy nhiều nhân | máy chủ yếu (MiniPC cũ 2 nhân) còn phải điều khiển máy; OpenCV đã tự dùng 2 luồng |
| Viết lại tô nét / skeleton bằng JavaScript | đỡ tải máy chủ | không nhanh hơn, thêm lỗi, hai bản phải giữ khớp nhau |
| `vpype-text` (plugin) | viết chữ nét đơn | ngừng phát triển. Tab Beta dùng thẳng font Hershey có sẵn trong vpype và tự ghép dấu tiếng Việt ([10](10_TAB_BETA_PDF.md)) |
| `pdftocairo -svg`, `docx2pdf`, LibreOffice | đổi Word/PDF | chữ có thể mất (SVG), cần Word cài sẵn, thiếu font làm chữ xuống dòng khác. Người dùng tự "Lưu thành PDF" trong Word |
| AI tìm nét / tạo tranh (Informative Drawings, U²-Net Portrait, Depth Anything, đã thử 18/11/2026) | tranh nét sạch hơn | máy chủ không GPU; nét AI làm già mặt, mất kết cấu; độ sâu làm hướng nét không hơn. **Bỏ hẳn** ([08](08_QUYET_DINH_THIET_KE.md) P35) |

---

## 17. Còn có thể thêm

Việc lớn (Soạn font, IoT, tự hiệu chỉnh bằng ArUco) ở [09](09_HUONG_PHAT_TRIEN.md) và [P00](../worklogs/P00-viec-can-lam.md). Thuật toán vẽ ảnh **đã chốt** (6 kiểu gồm `linefill` + Bỏ giới hạn + tách mực), chỉ chỉnh hằng số theo kết quả in. Từ khóa tiếng Anh để tự tra:

| Hướng | Thư viện / cách | Được gì | Từ khóa |
|---|---|---|---|
| Giảm đen khi tách mực | GCR / UCR | bớt mực đen chồng màu | `GCR under color removal` |
| Tỉa râu theo đồ thị | `skan` | phân tích nhánh chính xác hơn | `skan skeleton branch` |
| Tách chữ khỏi nền giấy quét | `skimage.filters.threshold_sauvola` | ngưỡng thích nghi từng vùng | `Sauvola binarization` |
| Xóa đoạn vẽ chồng | plugin `deduplicate` của vpype | bớt nét trùng | `vpype deduplicate` |
| Đo chất lượng | SSIM, OCR `pytesseract` (gói `vie`) | số "giống bản gốc bao nhiêu %" cho báo cáo | `SSIM`, `character error rate` |

Đã thử và bỏ: AI tìm nét (mục 16), kiểu Khối (SLIC), lai nét cong với đan chéo ([08](08_QUYET_DINH_THIET_KE.md) P28, P35).

---

## 18. Giới hạn đã biết

- **Ảnh chụp màu** ở kiểu Viền ra **bản phác** nhận ra được hình, nét hơi đứt, không phải tranh tô màu sạch.
- **Chữ nhỏ** (14 pt, cao ~2 mm) đi qua đường ảnh này bị nát (mỗi điểm ảnh ~0,3 mm). Chữ đi dây chuyền riêng: **tab Beta PDF** ([10](10_TAB_BETA_PDF.md)).
- **Mạch in đơn giản** (vết, pad, chân linh kiện, nét ≥ 1,5 mm) đi được bằng preset Schematic.
- **Ảnh nhỏ** (vài trăm điểm ảnh) ra nét thô khi in lớn: mỗi điểm ảnh rộng hơn nét bút (ảnh 484 px trên A4: ~0,6 mm). Dùng ảnh gốc hoặc Cắt ảnh sát chủ thể.
- Đường cong tông mới đo cho **một bút + một mặt giấy** (Sakura 0,5, mặt bóng); Theo dáng ảnh và UB-155 chưa có bảng riêng.
- **Chữ U** ở mảng sáng hẹp (tóc giáp mặt) còn lại ở kiểu gạch: đã thử bỏ không được mà không làm xấu chỗ khác ([08](08_QUYET_DINH_THIET_KE.md) P28).
- Bề rộng nét phụ thuộc bút, giấy, tốc độ: đổi một trong ba thì đo lại.

---

## 19. Bảng hằng đã chốt (lấy từ mã, 22/11/2026)

Hằng số là chữ HOA ở đầu tệp, có chú thích tiếng Việt. Đổi một dòng là đổi hành vi; thử trước bằng `tools/mo_phong_muc.py` và `tools/xem_thu_kieu_ve.py`, nêu số trước / sau ([11](11_THU_NGHIEM.md) mục 3 nói khi nào đổi cái nào).

| Nhóm | Hằng (tệp) | Giá trị |
|---|---|---|
| Bút, độ phủ | `LINE_WIDTH_RATIO`, `DEFAULT_SPACING_PEN`, `MAX_COVERAGE` (`styles.py`) | 1,0 · 2,0 · 0,9 |
| Đường cong tông | `USE_TONE_CURVE`, `TONE_CURVE_STRENGTH` | bật · 0,75 |
| Chuyển mức mềm | `SOFT_SPREAD`, `SOFT_WHITE`, `SOFT_TURN_MM` (`styles.py`); `DITHER_RANKS`, `TURN_POINTS` (`hatch.py`) | 0,9 · 0,5 · 2,0 mm · 8 · 7 |
| Gạch chéo | `CROSS_START`, `CROSS_SLOPE`, `CROSS_ANGLE` | 0,45 · 0,5 · 90° |
| Bớt râu, trắng hẳn | `HATCH_THIN_SPACINGS`, `HATCH_MIN_RUN_MM`, `HATCH_WHITE` | 1,5 × · 5 mm · 0,2 |
| Bỏ giới hạn | `UNLIMITED_KINDS`, `UNLIMITED_LEVELS`, `UNLIMITED_REFINE`, `UNLIMITED_SPACING_PEN` (`styles.py`); `DETAIL_MIN_RUN_MM` (sóng), `DETAIL_CROSS_MIN_RUN_MM` (gạch chéo), `DETAIL_THIN_SPACINGS`, `DETAIL_WHITE` (`styles.py`); `raster.UNLIMITED_SIMPLIFY_MM`, `UNLIMITED_MIN_LENGTH_MM`; `isolated.DETAIL_TIMEOUT_S` | gạch chéo · theo dáng · sóng · 8 mức · 2 lượt · 1,4 × bút · 0,5 mm (sóng) · **1,0 mm (gạch chéo)** · 0 · 0,02 · 0,02 mm · 0,2 mm · 1 800 s |
| Flow bỏ giới hạn | `FLOW_UNLIMITED` (`styles.py`); các hằng `FLOW_*` (`flow.py`) | bước 0,25 · sep 1,05–**8,0** · phủ **0,95** · trắng **0,02** · test 0,55 · min len 0,6 · dài ≤ 80 mm · tensor 2 · grad 0,6 · bán kính 1,0 · gieo 1 mm |
| Sóng biến thiên | `AM_SPACING_LINES`, `AM_AMPLITUDE`, `AM_WAVE_LINES`, `AM_DITHER`, `AM_WHITE`, `AM_FILL`, `AM_MIN_RUN` | 4,0 · 0,45 · 2,0 · 0,35 · 1,6 (độ phủ 0,10) · tắt (bật ở Chân dung) · 3,0; bỏ giới hạn (`WAVE_UNLIMITED`): 3,4 · 0,50 · 2,5 · 1,0 · 1,0 |
| Sóng: lớp đậm | `AM_DARK_LAYER`, `AM_EFF_KNEE`, `AM_EFF_SLOPE` | bật · 0,45 · 0,78 |
| Xoắn ốc | `SPIRAL_PITCH_LINES`, `SPIRAL_AMPLITUDE`, `SPIRAL_WAVE_LINES`, `SPIRAL_WHITE`, `SPIRAL_MIN_RUN_PITCHES`, `SPIRAL_BRIDGE_PITCHES` (`styles.py`) | 5,5 × bút · 0,45 × bước · 2 × bút · 0,9 × phủ đường thẳng · 3 bước · 4 bước |
| Theo dáng ảnh | `FLOW_STEP_MM`, `FLOW_GRAD_SIGMA_MM`, `FLOW_TENSOR_SIGMA_MM`, `FLOW_COHERENCE_FULL`, `FLOW_MIN_RADIUS_MM` (`flow.py`) | 0,3 · 1,0 · 4,0 · 0,35 · 1,5 |
| | `FLOW_MIN/MAX_SEP_LINES`, `FLOW_MAX_COVER`, `FLOW_WHITE`, `FLOW_TEST_RATIO`, `FLOW_SEED_RATIO` | 1,1 / 4,5 · 0,85 · 0,08 · 0,7 · 0,95 |
| | `FLOW_MIN_LEN_SEPS`, `FLOW_MAX_LEN_MM`, `FLOW_SEED_EVERY`, `FLOW_GRID_SEED_MM` | 3,0 · 250 · 3 · 2,0 |
| Nét viền: nét mực, khe | `INK_MAX_MM`, `LIGHT_MAX_MM`, `GAP_MM`, `GAP_ANGLE`, `SPUR_MM` (`edges.py`) | 4,0 · 1,2 · **3,0** · 55° · 2,4 / 1,6 / 1,0 |
| Nét viền: XDoG / FDoG | `XDOG_SIGMA_MM`, `XDOG_K`, `XDOG_TAU`, `XDOG_THRESHOLD`, `XDOG_RIM_MM` | 0,7 · 1,6 · 0,98 · 3 / 2 / 1 · 2,0 |
| | `FDOG_ALONG_MM`, `FDOG_TENSOR_MM`, `FDOG_GRAD_MM` | 4,0 · 1,5 · 0,5 (`FDOG_ALONG_MM = 0` = XDoG) |
| Dò nét liền | `SMOOTH_MM`, `SIMPLIFY_PX`, `CLOSE_PX`, `CLOSED_SIGMA_FRAC` (`trace.py`); `OUTLINE_MIN_LEN_MM`, `OUTLINE_ONLY_MIN_LEN_MM` (`styles.py`) | 0,8 mm · 0,6 · 2,0 · 0,05 · **6,0** mm (viền phủ kiểu tô) · **2,5** mm (Nét viền riêng) |
| Đọc ảnh | `OVERSAMPLE`, `UPSCALE_TO_PX`, `DRAFT_FACTOR`, `MAX_PIXELS` (`raster_in.py`) | 2,0 · 720 · 0,5 · 60 triệu |
| Vùng chủ thể | `SUBJECT_FEATHER` (`tone.py`); `subject_outside` (`spec.py`); Tự động / Vẽ tay: mục 8.11 | 0,08 · 0,5 |
| Tách mực | `BOOST_CHROMA`, `BOOST_COST_CUT`, `BOOST_BLACK_CUT` (`palette.py`); `ink_boost` (`spec.py`) | 1,2 · 0,8 · 0,6 · 0,5 |
| Tách mực: bút xám (05/12) | `GRAY_MAX_AMOUNT`, `BLACK_COST_WITH_GRAY` (`palette.py`) | 1,0 · 0,02 |
| Nét + mảng nhiều màu: viền 2 mức (05/12) | `LINE_L_WEAK`, `LINE_CHROMA_WEAK`, `LINE_DARK_WEAK`, `LINE_WEAK_MAX_WIDTH_MM` (`linefill.py`) | 55 · 20 · 0,55 · 0,6 mm |
| Sửa sai | `REFINE_GAIN`, `REFINE_SIGMA_MM`, `REFINE_STOP_RATIO`, `REFINE_RAISE_FROM` (`refine.py`); `refine_passes` (`spec.py`) | 0,8 · 2,0 mm · 0,97 · 0,15 · 1 lượt |
| | `REFINE_LINE_PX`, `REFINE_GRID_PX_MM`, `REFINE_MAX_PIXELS` (dựng mực), `REFINE_KINDS` (`styles.py`) | 7 điểm / nét · 4 ô / mm · 16 triệu · gạch chéo, đan 3 hướng, sóng (xoắn ốc bỏ 22/11) |
| Tối ưu nét | `BRIDGE_PEN`, `BRIDGE_MIN_DARK`, `TWO_OPT_MAX_STROKES` (`optimize.py`) | 4,0 × · 0,2 · 15 000 |
| Cung G2/G3 | `ARC_TOL_MM`, `ARC_MIN_POINTS`, `ARC_MIN_R_MM`, `ARC_MAX_R_MM`, `ARC_MAX_SWEEP_DEG`, `USE_ARCS` (`arcs.py`, `gcode.py`) | 0,02 mm · 4 · 0,2 · 2000 · 300° · bật |
| Ước tính thời gian | `EST_ACCEL_MM_S2`, `EST_JUNCTION_MM`, `EST_LIFT_OVERHEAD_S`, `EST_DWELL_FLUSH_S`, `EST_LINES_PER_S` (`gcode.py`) | 2700 · 0,02 · 0,025 s · 0,025 s · 125 |
| G-code mặc định (`spec.py`) | vẽ / di chuyển / bút / chờ nâng / chờ hạ | 8000 / 8000 / 3000 / 0 / 0 |
| Tiền xử lý mặc định | gamma, tương phản, đen, trắng, tự cân sáng, làm nét (`SHARPEN_SIGMA_MM`, `SHARPEN_SIGMA_PX` — `tone.py`), CLAHE, khử nhiễu | 1 · 1 · 0 · 255 · bật · 0 · tắt · tắt; σ làm nét 1,5 mm · 4,0 điểm |
| Bút (`spec.PENS`) | UB-155, UM-100, Sakura (nét đo trên giấy) | 0,38 · 0,40 · 0,50 mm |

## 20. So với DrawingBotV3 bản miễn phí (22/11/2026)

**Nguồn:** tài liệu tổng hợp về DrawingBotV3 và chủ dự án dùng thử. **Chưa đọc mã nguồn của họ**; mã dự án tự viết, chỉ so ý tưởng.

| Việc | DrawingBotV3 bản miễn phí | Dự án này |
|---|---|---|
| Kiểu vẽ | ~8 nhóm: Sketch, Scribble / Spiral, Streamlines, Hatch, Adaptive, LBG, Voronoi / Mosaic, Contours | 6 kiểu (mục 8, 9, gồm `linefill`) + ô Bỏ giới hạn |
| Độ đậm thành nét | khoảng cách theo mức phủ, tẩy sáng ảo, chập sai số | chia mức + mặt nạ + đường quét; đường cong tông đo trên giấy (8.12); vòng sửa sai bằng ảnh mực mô phỏng (8.13) |
| Nhiều bút | 3–5 bút sắc độ hoặc CMYK | tách mực theo bộ bút `kdn`, `rybk`, `cmyk`, hoặc tự chọn 2–4 màu (10.1) |
| Độ phân giải | không nêu hạ cỡ trước lọc | thu nhỏ theo khung ÷ bút × 2,0 trước mọi phép lọc (4.1) |
| Thời gian, nhấc bút | không giới hạn trong bản xuất (chủ dự án thử) | ước thời gian có cộng nhấc bút; nối nét gần; tạo nét tối đa 10 phút (30 phút khi Bỏ giới hạn) |

**Nhận xét của chủ dự án:** màn hình DrawingBotV3 đẹp, nhưng SVG / G-code không hơn mấy, vì không hạ cỡ ảnh, dùng nhiều lớp nhiều đầu bút, không giới hạn thời gian và nhấc bút. Từ đó dự án thêm ô **Bỏ giới hạn** (8.8) và **tách mực** (10.1), giữ kiểu nhanh làm mặc định. Chưa có và chưa cần: tẩy sáng ảo, nguệch ngoạc, chấm Adaptive / LBG / Voronoi. **Chưa so in thật** hai phần mềm bằng cùng ảnh, cùng bút.
