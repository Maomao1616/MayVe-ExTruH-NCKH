# 05 — Tab Tạo bản vẽ: nút bấm, luồng dữ liệu và mã phía sau

> Dành cho người đọc. Phần 1–3 dùng hằng ngày. Phần 4–8 giải thích mã đứng sau, tăng dần độ sâu.
> Thuật toán ảnh → nét chi tiết từng bước: [06_THUAT_TOAN_XU_LY_ANH.md](06_THUAT_TOAN_XU_LY_ANH.md).

**Mục lục**
1. Tab này làm gì, không làm gì
2. Các nút và ô
3. Bộ thông số dựng sẵn (preset) và chọn kiểu nét
4. Luồng dữ liệu: từ chọn tệp tới bản thảo
5. Ba nhóm việc: nặng, nhẹ, rất nhẹ
6. Tham số: khai báo một chỗ
7. Hợp đồng API
8. Bản thảo trên đĩa
9. Tệp mã liên quan

---

## 1. Tab này làm gì, không làm gì

| Làm | Không làm |
|---|---|
| Nạp ảnh (PNG / JPG / WEBP) hoặc SVG → tạo nét → đặt lên giấy A6 / A5 / A4 → ra G-code → lưu **bản thảo** | **Không bao giờ gọi máy vẽ.** Muốn vẽ phải sang tab Điều khiển, nhìn khung vẽ rồi bấm Chạy |

Hai tab chỉ nối với nhau qua **bản thảo trên đĩa** (G-code + ảnh minh họa + thông tin). Không có đường tắt nào khác.

---

## 2. Các nút và ô

| Nút / ô | Làm gì |
|---|---|
| **Chọn tệp / dán ảnh (`Ctrl+V`)** | **ảnh**: chọn tệp, kéo thả, hoặc dán ảnh trực tiếp từ clipboard (`Ctrl+V`); chỉ hiện ảnh (cắt và chỉnh sáng / tối chạy ngay trong trình duyệt, máy chủ chưa làm gì); canvas trống cho tới khi bấm **Tạo nét**. **SVG**: nhẹ nên tạo nét ngay. Chọn tệp khác thì xóa nét của tệp trước |
| **Gửi ảnh** (khách) | thay cho Tạo nét khi chưa đăng nhập: gửi ảnh + thông số cho chủ máy (xem [07](07_MANG_KET_NOI_TRIEN_KHAI.md) mục 6.4). Quản lý mở ảnh khách ở hộp thư "Ảnh khách gửi" |
| **Tạo nét** | (chỉ ảnh) chạy xử lý ở máy chủ, nền, có thanh tiến trình. Sau lần đầu nút đổi tên thành **Tạo lại nét**. Khách (không đăng nhập) không bấm được |
| **Hủy** (cạnh thanh tiến trình) | dừng việc tạo nét đang chạy |
| **Bộ thông số dựng sẵn** & **Gợi ý theo ảnh** | Chân dung / Phong cảnh / Hình vẽ 2D / Bản vẽ kỹ thuật / Chất lượng tối đa: điền sẵn tiền xử lý + kiểu nét rồi tạo lại nét. Nút **Gợi ý theo ảnh** (`lib/suggest.js`) phân tích nhanh ảnh đang nạp ngay trong trình duyệt (không cần mạng / mô hình AI) để đề xuất preset, chỉnh sáng và tùy chọn tách màu phù hợp rồi bấm **Áp dụng** khi đồng ý. Sửa tay ô nào thì về "Tùy chỉnh" |
| **Tạo lại nét** | chạy lại sau khi đổi thông số tạo nét (tiền xử lý, kiểu nét, bút, màu) |
| Ô **Sửa sai tông (lượt)** | 0 = tắt, **1 mặc định**, tối đa 3 (tham số `style.refine_passes`): tô xong dựng lại ảnh mực, thiếu thì thêm nét, thừa thì bớt, tô lại; đúng tông hơn, nhiều mực và thời gian hơn 4–8 %. Không áp cho Theo dáng ảnh và Nét viền ([06](06_THUAT_TOAN_XU_LY_ANH.md) 8.13) |
| Ảnh gốc → **✂ Cắt ảnh** | kéo vùng, co giãn góc / cạnh, khóa tỷ lệ (tự do / theo khung giấy / 1:1 / 4:3 / 3:4 / 16:9). Áp dụng: chưa tạo nét thì chỉ nhớ vùng cắt (gửi lúc bấm Tạo nét); đã tạo nét thì tạo lại như tệp mới. Đổi bộ thông số dựng sẵn cũng vậy |
| **Chủ thể** (cạnh Cắt ảnh) | chọn người / vật bằng 4 cách: **elip**, **chữ nhật** (kéo thả như khung cắt), **Tự động** (máy tự tách, ~1 s) hoặc **Vẽ tay** (giữ chuột kéo quanh chủ thể, nhiều nét; "Tô bớt" để loại chỗ thừa; "Hoàn tác nét"). Thanh "Nền ngoài vùng còn" 0–100 % (mặc định 50, kéo về 0 là bỏ hẳn nền): ngoài vùng bản vẽ nhạt đi. Áp dụng thì tạo lại nét. Ảnh khách gửi mang theo vùng **elip / chữ nhật / Tự động** (vẽ tay không gửi: quá nặng, giới hạn 8 KB) ([06](06_THUAT_TOAN_XU_LY_ANH.md) mục 8.11) |
| Hộp **Xem ảnh sau chỉnh sáng** | xem ngay ảnh sau mức đen / trắng / gamma / tương phản / đảo (chạy trong trình duyệt, không có CLAHE / khử nhiễu / làm nét) |
| Khung vẽ trên giấy | kéo = dời; 8 tay nắm = co giãn; hít vào lề và tâm; phím mũi tên dời (Shift = 10 mm); nút − / + hoặc Ctrl / Shift + cuộn = thu phóng; nhấp đúp = đặt lại |
| Xoay 90° / Xem toàn bộ | xoay khung; về toàn cảnh |
| **So sánh** | ô chọn **Tắt / Bản đã giữ \| hiện tại / Ảnh \| nét hiện tại**; chia khung làm hai bằng thanh kéo được (nút tròn giữa thanh). *Bản đã giữ*: bấm **Giữ bản này**, đổi thông số, **Tạo lại nét**, rồi so hai lần tạo nét khác nhau (kèm số nét và độ dài nét m của hai bên); chỉ nhớ khi trang còn mở, đổi ảnh thì bỏ. *Ảnh*: bên trái là ảnh đã cắt (và đã chỉnh sáng nếu ô "Xem ảnh sau chỉnh sáng" bật). Chỉ xem, không đổi bản vẽ (`canvas.js`, `drawing.js` mục "So sánh hai bản nét") |
| Khổ giấy, lề, rộng / cao, căn giữa, lật, đảo thứ tự | bố trí; đổi là G-code tự tính lại sau 0,4 s. Khổ "Cả vùng máy" = hành trình máy, mặc định 285 × 318 mm (lề chỉnh ở ô Lề an toàn, mặc định 5) |
| Tốc độ vẽ / di chuyển / nâng bút / **hạ bút**, Z bút, thời gian chờ | tham số G-code (mặc định 8000 / 8000 / 3000 / 2000 mm/min, Z3 / Z0 (ô Z nhấc lấy mặc định từ Cài đặt → "Z nhấc khi sinh G-code", không phải Z bút lên của điều khiển), chờ 0 s; nét cong ghi bằng G2/G3) |
| **Lưu bản thảo** | ghi G-code + ảnh minh họa + thông tin vào thư mục bản thảo |
| **Chuyển sang Điều khiển** | cần tích "Tôi đã kiểm tra…". Tự lưu bản thảo (không tạo trùng) rồi nạp vào tab Điều khiển. **Không tự chạy** |
| Danh sách bản thảo | ☰ kéo đổi thứ tự (trong cùng nhóm ghim / không ghim), ✎ đổi tên tại chỗ, Mở xem, Nạp (theo lớp màu), Ghim, Xóa (bấm hai lần) |
| **Thang tông** (ở **Cài đặt → Tờ thử / hiệu chỉnh**, nút "Mở ảnh thang tông ở tab Tạo bản vẽ") | nạp ảnh 16 ô xám 0 → 90 % + 3 ô mốc đen + chữ F; chọn bút / kiểu tô / preset ở tab này rồi vẽ, để thử preset và đo tông ([11_THU_NGHIEM.md](11_THU_NGHIEM.md) mục 2, 2b) |

Bảng số liệu đầu tab: kích thước, số nét, số lần nhấc bút, độ dài vẽ / di chuyển, thời gian ước tính (có gia tốc, thời gian nhấc bút và giới hạn ~125 dòng/giây; [06](06_THUAT_TOAN_XU_LY_ANH.md) mục 12), có nằm trong vùng máy không. Rê chuột vào dòng trạng thái để xem thời gian xử lý từng bước.

---

**Điện thoại (≤ 760 px, 26/11/2026):** khối nạp ảnh lên đầu; "Tiền xử lý ảnh" và "Thông số vẽ" đóng sẵn (mở bằng mũi tên). "Thông tin bản vẽ" chỉ hiện 4 dòng: **nguồn, G-code, thời gian ước tính, số lần nhấc bút**; các dòng còn lại ẩn sau nút Mở rộng / Thu gọn (mọi cỡ màn; dòng "Trong vùng làm việc? = Không" luôn tự hiện). Canvas trống không còn dòng chữ "Chưa có bản vẽ…".

## 3. Bộ thông số dựng sẵn (preset) và chọn kiểu nét

**Tên hiển thị** (đổi 22/11/2026; mã và khóa API giữ nguyên; các tài liệu khác còn dùng tên cũ):

| Khóa (`style.kind` / preset) | Tên trên giao diện | Tên cũ trong tài liệu |
|---|---|---|
| `crosshatch` | Đan chéo (cross-hatching) | Gạch chéo |
| `flow` | Đường dòng theo trường hướng (flow field) | Theo dáng ảnh |
| `wave_am` | Sóng điều biên (tông liên tục) | Sóng biến thiên |
| `spiral` | Xoắn ốc Archimedes điều biên (một nét) | Xoắn ốc |
| `outline` | Đường bao (dò biên + trích nét) | Nét viền |
| `style.unlimited` | Chất lượng tối đa (không giới hạn thời gian) | Bỏ giới hạn |
| `portrait` · `landscape` · `flat2d` · `schematic` · `detail` | Chân dung · Phong cảnh · Hình vẽ 2D · Bản vẽ kỹ thuật · Chất lượng tối đa (rất chậm) | … · Ảnh 2D · Schematic · Siêu chi tiết |

| Preset | Kiểu | Thông số đặc biệt | Hợp với |
|---|---|---|---|
| Chân dung | Sóng điều biên, góc 135°, không viền | mức đen 20, tương phản 1,5, CLAHE, làm nét 1,5, phủ đều vùng sáng | ảnh người chụp thật |
| Phong cảnh | Sóng điều biên, góc 30°, không viền | mức đen 15, tương phản 1,4, làm nét 1,5, không CLAHE | trời mây, nhà, cảnh đêm |
| Hình vẽ 2D | Đường dòng + lớp đường bao (đổi từ Đan chéo 03/12/2026) | khử nhiễu, đen 40 / trắng 250, tương phản 1,5, CLAHE, làm nét 1,5 | hoạt hình, truyện tranh, sticker |
| Bản vẽ kỹ thuật | Đường bao, FDoG, chi tiết Nhiều | đen 60 / trắng 200 (cắt nền xám) | sơ đồ mạch, bản vẽ scan |
| Chất lượng tối đa | Đan chéo + ô Chất lượng tối đa + sửa sai 2 lượt | 8 mức, giữ nét nhỏ, tạo nét tới 30 phút | ảnh cần chi tiết nhất (A4 2D: 11,5 → 20,2 phút) |
| Nét + mảng (`linefill`) | Nét + mảng (1 bút, đồng tâm), đơn sắc | bật sẵn **Bỏ lưới nền** (`linefill_degrid`, `presets.js`, 05/12) | bản vẽ kỹ thuật, blueprint, sơ đồ có mảng đặc |

Preset chỉ là dữ liệu (`frontend/js/views/drawing/presets.js`): mỗi preset ghi đè vài ô của bộ chung `BASE`.

**6 kiểu nét** (`spec.UI_STYLES`; kiểu ẩn trong mã: zigzag, sóng thường, đan 3 hướng). Thuật toán và hằng số: [06](06_THUAT_TOAN_XU_LY_ANH.md) mục 8–9.

| Kiểu nét | Mật độ nét / nhấc bút | Đặc điểm |
|---|---|---|
| **Đan chéo** (mặc định) | vừa | vùng nhạt 1 hướng 45°, vùng đậm thêm hướng 135°; có đường cong tông đo trên giấy; tùy chọn "Thêm lớp viền" (FDoG) |
| **Đường dòng** | nhiều | nét uốn theo khối của ảnh; không có vòng sửa sai |
| **Sóng điều biên** | ít nhất | tông chuyển liền; vùng rất đậm thêm lớp gạch thẳng; "Phủ đều đường ở vùng sáng" cho da mặt |
| **Xoắn ốc** | ít nét | **một** xoắn, bước 5,5 × bút, biên độ theo độ đậm (mèo A4: 83 nét / 14,8 phút) |
| **Đường bao** | ít | nét mực ≤ 4 mm → một đường giữa; nối khe 3 mm; giữ nét ≥ 2,5 mm (lớp viền phủ kiểu tô: 6 mm) |
| **Nét + mảng** (`linefill`, 04/12/2026) | theo chi tiết bản vẽ | xử lý ở `× 4,5` bề rộng bút; nét mảnh → một đường giữa sắc góc (`0,025 mm`), mảng dày → co biên `−w/2` + tô đặc (vòng đồng tâm `concentric` hoặc gạch kín `hatch`); hỗ trợ đơn sắc, blueprint đảo màu, ảnh màu → 1 bút đen (`color_mono`), **và nhiều màu (`2–4 màu` / `Tách mực`, 05/12/2026 P14)**: tách viền đen vẽ lớp cuối, tô mảng màu bằng `Kiểu tô mảng màu` (`linefill_color_style`: Đan chéo / Đường dòng). Có preset cùng tên `linefill`. **05/12:** nét dày 1,3–2,5 × bút vẽ nhiều đường song song; nét mảnh làm mượt giữ góc nhọn; ô **Bỏ lưới nền** (preset bật) và **Tô khối vùng xám** (gạch thưa theo độ xám), chi tiết [06](06_THUAT_TOAN_XU_LY_ANH.md) mục 9.2 |
| ô **Chất lượng tối đa** | ~2 × | cho Đan chéo · Đường dòng · Sóng: 8 mức, sửa sai ≥ 2, giữ nét nhỏ, tạo nét tới 30 phút |

**Nhiều màu:** *2–4 màu* (k-means chia vùng màu) hoặc **Tách mực theo bộ bút** (đen + đỏ + xanh navy `kdn`, vàng + đỏ + xanh dương + đen `rybk`, `cmyk`, hoặc tự chọn 2–4 trong 12 màu `custom` tự xếp nhạt → đậm; mỗi bút một lớp với độ đậm riêng như in offset; ô **Độ nổi màu** 0–1 bớt đen lấn ở chỗ tối; ô **Nét bút 1–4** khi các bút khác bề rộng; [06](06_THUAT_TOAN_XU_LY_ANH.md) mục 10.1). Xem trước nhiều màu dùng hòa trộn `multiply` trên canvas (khi có tờ giấy sáng) và `mix-blend-mode:multiply` trong `preview.svg` để hiện gần đúng màu pha. Mỗi lớp một tệp G-code, tên có mã màu (vd `draw-2-3231a7.gcode`); vẽ nhạt trước, đen sau cùng, đổi bút giữa các tệp. Kiểu Đường bao luôn chạy 1 bút (`palette_ignored` nếu chọn đa màu). Từ 05/12/2026 ([P14](../worklogs/P14-net-mang-nhieu-mau-va-phong-anh-net-vien-05-12.md)), kiểu **Nét + mảng** chạy được nhiều bút: mảng màu tô bằng Đan chéo hoặc Đường dòng (`linefill_color_style`), viền đen vẽ sau cùng (tự thêm lớp đen + cảnh báo `linefill_no_black_ink` nếu bộ bút không có màu đen).

---

## 4. Luồng dữ liệu: từ chọn tệp tới bản thảo

```
[Trình duyệt: views/drawing.js]
 acceptFile            kiểm đuôi tệp, cỡ (ảnh ≤ 40 MB, SVG ≤ 20 MB)
 startImport           lib/imageprep.js thu nhỏ ảnh về đúng cỡ cần (theo khung và bút)
                       params.importOptions(): gom các ô thành JSON
                       POST /api/draw/import  (multipart: file + options)  → nhận mã tác vụ
 poll                  GET /api/draw/tasks/{id} mỗi 0,35 s → thanh tiến trình
        │
[Máy chủ]
 api/draw.py           nhận tệp, kiểm vai trò, giao cho tasks.py
 tasks.py              MỘT luồng worker; yêu cầu mới hủy yêu cầu cũ (máy yếu)
 isolated.py           chạy raster.build_raster trong TIẾN TRÌNH CON ưu tiên thấp
                       (hủy = kết thúc hẳn tiến trình; quá 600 s hoặc quá 4 GB RAM thì dừng)
 raster.build_raster   đọc → sắc độ → tạo nét → vpype tối ưu        (06_THUAT_TOAN_XU_LY_ANH.md)
 store.TASKS           giữ nét trong RAM (3 bản gần nhất) để đổi bố trí không phải làm lại
        │
[Trình duyệt]
 finishImport          GET /api/draw/tasks/{id}/preview: nét RÚT GỌN (≤ 100 000 điểm), tọa độ gốc
 canvas.js             vẽ nét lên tờ giấy; kéo / co giãn / xoay ngay trên trình duyệt
                       bằng lib/paper.js (bản JS của layout.py, không gọi mạng)
 scheduleGcode         sau 0,4 s yên: POST /api/draw/gcode → bố trí + G-code + số liệu (chưa lưu)
 saveDraft             POST /api/draw/drafts → lưu bản thảo lên đĩa
 sendToControl         lưu bản thảo → draftstore.loadIntoControl → jobstore.setFile → sang tab Điều khiển
```

**Kéo khung lệch quá 12 %** so với cỡ lúc tạo nét thì giao diện tự tạo lại nét sau 0,8 s (`scheduleRetrace`). Lý do: khoảng cách nét tính bằng mm thật. Nếu chỉ phóng hình học, nét sẽ thưa ra hoặc dày đặc lại so với bề rộng bút. Đổi dưới 12 % thì chỉ phóng hình học. SVG không bị ảnh hưởng.

**Gõ dở một ô số** (vd gõ "4" trên đường tới "4000"): giao diện bỏ qua giá trị ngoài khoảng đang gõ dở, không báo lỗi chớp nháy (`onParamChange`).

---

## 5. Ba nhóm việc: nặng, nhẹ, rất nhẹ

| Nhóm | Việc | Chạy ở | Khi nào chạy lại |
|---|---|---|---|
| **Nặng** | ảnh → nét (đọc, sắc độ, tô / viền, chia màu, vpype) | tiến trình con trên máy chủ | đổi ảnh, vùng cắt, tiền xử lý, kiểu nét, bút, số màu, hoặc kéo khung lệch > 12 % |
| **Nhẹ** | bố trí + G-code + số liệu | máy chủ (vài trăm ms) | đổi giấy, lề, vị trí, xoay, lật, tốc độ, Z |
| **Rất nhẹ** | kéo / co giãn khung, xem trước độ sáng, thu nhỏ ảnh trước khi gửi | trình duyệt | mỗi lần kéo |

Vì sao tách: máy chủ yếu (thiết kế ban đầu cho MiniPC, đã tạm bỏ 26/11) phải vừa điều khiển máy vừa xử lý ảnh. Một lần tạo nét dùng lại được cho nhiều lần đổi vị trí. Tiến trình con ưu tiên thấp nên ảnh nặng không làm giật luồng gửi G-code.

Đo trên laptop (ảnh 1200×1600, A4): zigzag 0,1–0,7 s, sóng 0,4–1,5 s, xoắn ốc 0,4–1,6 s. ⚠ Chưa đo trên máy chủ mới (cloud / Linux).

---

## 6. Tham số: khai báo một chỗ

Mọi tham số vẽ khai báo **một lần** ở `backend/app/services/drawing/spec.py`: tên, kiểu, mặc định, nhỏ nhất, lớn nhất. Máy chủ dùng nó để kiểm đầu vào; trình duyệt lấy qua `GET /api/draw/schema` để đặt giới hạn cho ô.

| Nhóm | Ví dụ tham số |
|---|---|
| `layout` | khổ giấy, lề (5 mm), rộng / cao khung, căn giữa, lật, đảo thứ tự, xoay 0/90/180/270 |
| `gcode` | tốc độ vẽ 8000, di chuyển 8000, nâng bút 3000, hạ bút (trống = như nâng), chờ 0 / 0 s, độ chính xác 3 chữ số (mặc định thật: `spec.py`) |
| `machine` | vùng máy 285 × 318, hành trình Z, tốc độ G0, `invert_y` (tắt) |
| `optimize` | nối nét 0,1 mm, bớt điểm 0,05 mm, bỏ nét < 0,5 mm, sắp xếp, 2-opt 50 lượt, **`group_levels`** (vẽ lần lượt từng mức đậm nhạt; mặc định **tắt** từ 12/11/2026), **`bridge`** (mặc định bật: ảnh tô đơn sắc, nối nét gần ≤ 4 × bề rộng nét trong vùng đậm thay vì nhấc bút) |
| `svg` | sai số chia đường cong 0,1 mm, khung theo nội dung hay theo trang |
| `raster` | bút (`pen_width_mm` = bề rộng nét đo trên giấy; giao diện chọn theo tên bút: UB-155 0,38, UM-100 0,40, Sakura 0,50, bút bi 0,50, hoặc Tùy chọn; đo 12/11/2026), độ phân giải tự tính, vùng cắt, gamma, mức đen / trắng, **làm nét** (unsharp mask, 0 = tắt, tối đa 3; preset Phong cảnh 1,5), tự cân sáng, CLAHE, khử nhiễu |
| `style` | kiểu (`spec.STYLES`; giao diện hiện `spec.UI_STYLES` = 6 kiểu), thêm viền, chi tiết viền, kiểu tô/nguồn màu `linefill` (`linefill_fill`, `linefill_color`, `linefill_degrid` bỏ lưới nền, `linefill_shade` tô khối vùng xám, `linefill_color_style` kiểu tô mảng màu khi đa màu; 05/12/2026; ô `linefill_color` và `linefill_shade` ẩn khi vẽ nhiều bút vì nhánh nhiều bút không đọc, 07/12/2026), **bỏ giới hạn** (`style.unlimited`, 22/11/2026), số mức (**3–8** khi bỏ giới hạn), góc (45°), khoảng cách nét, biên độ sóng, đảo |
| `palette` | đơn sắc / nhiều màu (chia vùng màu, 2–4) / **tách mực theo bộ bút** (`mode = inks`, `ink_set` = `kdn` · `rybk` · `cmyk` · `custom` với `ink_c1..4`), bỏ nền |

**Thêm một ô mới** phải chạm 5 chỗ: dòng `Param(...)` trong `spec.py` → tệp Python dùng nó → ô trong `index.html` → một dòng trong bảng `FIELDS` của `views/drawing/params.js` → khóa chữ trong `vi.json` và `en.json` ([03_CAU_TRUC_PHAN_MEM.md](03_CAU_TRUC_PHAN_MEM.md) mục 6).

---

## 7. Hợp đồng API

Mọi lỗi có dạng `{"error": {"code", "message"}}`. Trình duyệt dịch theo `code` (khóa `drawing.error.<code>`). Tọa độ nét luôn là **mm, gốc trên trái, Y xuống**.

| Route | Việc | Trả về |
|---|---|---|
| `POST /api/customer` (khách) · `GET /api/customer` · `GET /api/customer/{id}/image` · `POST …/seen` · `DELETE …` (quản lý) | ảnh khách gửi, xem [07_MANG_KET_NOI_TRIEN_KHAI.md](07_MANG_KET_NOI_TRIEN_KHAI.md) mục 6.4 | `{item}` / `{items, days}` |
| `POST /api/draw/testsheet` | tờ thử máy thành bản thảo (`kind` = lift / lost / accel / speed / drag, kèm `options`); tờ nhấc bút trả thêm `rows` (hàng N ↔ Z nhấc, chờ, tốc độ hạ) | `{draft, rows?, warnings}` |
| `GET /api/draw/schema` | tham số các nhóm, khổ giấy, bút, kiểu tô, giới hạn (`max_lines = 500 000` ở `job.py:19`, `machine.py:45`; `max_points = 2 000 000` ở `service.py:13`) | `{papers, pens, params, styles, limits}` |
| `POST /api/draw/import` | multipart `file` + `options` JSON; tự nhận SVG / ảnh (`/svg` là bí danh cũ) | `202 {task, state}` |
| `GET /api/draw/tasks/{id}` | trạng thái tác vụ | `{state, step, progress 0..1, message, source?, warnings?, error?}` |
| `POST /api/draw/tasks/{id}/cancel` · `DELETE …` | hủy · bỏ khỏi bộ nhớ | `{ok}` |
| `GET /api/draw/tasks/{id}/preview` | nét rút gọn, tọa độ gốc trước bố trí | `{bounds, layers:[{id, color, strokes}]}` |
| `POST /api/draw/gcode` | bố trí + G-code + số liệu (không lưu) | `{files[], paper, box, warnings}` |
| `POST /api/draw/drafts` | tạo G-code rồi lưu bản thảo; `name` tối đa **80** ký tự, dài hơn là 422 "Dữ liệu gửi lên không hợp lệ" (`api/draw.py:81`); frontend cắt tên tệp còn 60 ở `baseName` (`drawing.js:686`, sửa 03/12/2026; nguyên nhân tên tệp tải / dán dài là suy luận, chưa đối chiếu tên tệp thật của chủ dự án) | `{draft}` |
| `GET /api/draw/drafts` · `/{id}` · `/{id}/gcode/{tệp}` · `/{id}/preview.svg` | danh sách · thông tin · G-code · ảnh minh họa | |
| `PATCH /api/draw/drafts/{id}` | `{name?, pinned?, priority?}` | `{draft}` |
| `POST /api/draw/drafts/reorder` | `{ids: [...]}` thứ tự mới | `{drafts}` |
| `DELETE /api/draw/drafts/{id}` | xóa | `{ok}` |
| `POST /api/draw/drafts/import-gcode` | tệp G-code có sẵn → một bản thảo | `{draft, warnings}` |
| `POST /api/draw/calibration` | tờ mẫu hiệu chỉnh bút thành bản thảo (giao diện không còn nút) | `{draft, warnings}` |
| `GET / PUT /api/draw/settings` | hạn mức bản thảo (số bản, MB) | `{settings, limits, folder}` |

Khóa `options` của `/import`: `svg`, `optimize`, `raster`, `style`, `palette`, `layout`. Với ảnh, `layout` chỉ là **hộp tham chiếu** (khung vẽ thật `width_mm` / `height_mm`, hoặc phần trong lề tờ giấy) để tính khoảng cách nét theo mm.

**Thử tay không qua giao diện:** mở `http://127.0.0.1:8000/docs`, gọi `/api/draw/import` với một SVG và `options = {"svg": {"frame": "page"}}`, hỏi `/tasks/{id}` tới khi `done`, rồi gọi `/api/draw/gcode` với `{"task", "machine": {"work_w": 285, "work_h": 318, "z_travel": 5, "rapid_feed": 6000}, "gcode": {"pen_up_z": 3, "pen_down_z": 0}}`.

---

## 8. Bản thảo trên đĩa

```
data/drafts/<yyyymmdd-hhmmss>-<tên>/
    meta.json                   tham số đã dùng, số liệu, ghim, ưu tiên, tên
    draw.gcode                  (đơn sắc)   hoặc   draw-1-181b1b.gcode, draw-2-3231a7.gcode … (nhiều màu)
    preview.svg                 ảnh minh họa
```
- Ảnh gốc **không bao giờ ghi ra đĩa**; chỉ nằm trong RAM lúc xử lý.
- Tên thư mục kiểm bằng biểu thức chính quy, chặn `..`, chỉ ghi trong thư mục đã định. Ghi nguyên tử (ghi tệp tạm rồi đổi tên).
- Vượt hạn mức (số bản hoặc MB, mặc định 50 bản / 1 GB = 1024 MB; chỉnh ở Cài đặt → Bản thảo): xóa bản **cũ nhất không ghim**.
- Mỗi bản vài trăm KB.

---

## 9. Tệp mã liên quan

| Tệp | Vai trò |
|---|---|
| `frontend/js/views/drawing.js` | điều phối tab: nạp tệp, hỏi tiến trình, tạo lại nét, G-code, lưu, chuyển tab |
| `frontend/js/views/drawing/params.js` | các ô ⇄ JSON gửi máy chủ (bảng `FIELDS`), ẩn / hiện ô theo kiểu nét, cập nhật nhãn `Nét bút 1–4` theo màu của bộ bút đang chọn (`params.js:294-301`) |
| `frontend/js/views/drawing/canvas.js` | canvas tờ giấy: lưới, thước mm, lề, nét với độ rộng bút thật, 8 tay nắm, hít lề; hòa trộn `multiply` khi có giấy và ≥ 2 lớp (`canvas.js:210,286`) |
| `frontend/js/views/drawing/crop.js` · `tonepreview.js` · `presets.js` | cắt ảnh · xem trước độ sáng · bộ thông số dựng sẵn (`flat2d` dùng `flow` + viền từ 03/12/2026) |
| `frontend/js/lib/paper.js` · `imageprep.js` · `suggest.js` | bố trí (bản JS của `layout.py`) · thu nhỏ ảnh + công thức độ sáng (khớp `raster_in.py` / `tone.py`) · phân tích ảnh gợi ý thông số offline; có test đối chiếu |
| `frontend/js/views/preview.js` | khung xem trước tab Điều khiển (bỏ qua vẽ khi tab ẩn 0×0 để không lỗi `drawImage` lúc F5 ở tab khác, `preview.js:160,362-375`) |
| `frontend/js/views/drafts.js` · `stores/draftstore.js` | danh sách bản thảo (dùng chung với Hàng đợi ở tab Điều khiển) |
| `backend/app/api/draw.py` | các route `/api/draw/*` (mỏng) |
| `backend/app/services/drawing/` | dây chuyền: `spec` (tham số), `tasks` + `isolated` (chạy nền), `raster_in` → `tone` → `styles` / `hatch` / `edges` / `trace` / `palette` → `optimize` → `layout` → `gcode`; `svg_in` (SVG), `store` (bộ nhớ tạm), `preview` (nét rút gọn), `drafts` (bản thảo), `service` (ghép bố trí + G-code + kiểm bằng `clean_gcode`), `gcode_import`, `calibration` |
