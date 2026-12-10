# 11 — Thử nghiệm và hiệu chỉnh trên giấy

> Dành cho người vận hành máy (không cần lập trình). Mục tiêu: chốt con số mặc định **bằng bản in thật** — màn hình không cho biết mực loang, giấy thấm, bút khô.
> **Cách dùng:** chọn bài ở phiếu [P00-thu-nghiem](../worklogs/P00-thu-nghiem.md) → chép **mẫu ở mục 8**, điền số, gửi kèm ảnh. Không phải sửa mã; AI đọc ảnh và số rồi chỉnh.
> ✅ đã chốt · ⏳ chưa làm. Kết quả thử máy: [02](02_PHAN_CUNG_MAY.md) mục 6. Việc cần làm: [P00](../worklogs/P00-viec-can-lam.md). Rà 04/12/2026.

## 0. Nguyên tắc
- **Mọi quyết định về độ đậm phải nhìn tờ giấy.** Khung xem trước chỉ kiểm hình học (đủ nét, đúng chỗ, không vượt khổ).
- Mỗi lần **đổi một thông số**. Cùng giấy, bút, tốc độ. Ghi ở góc tờ (bút, kiểu, khổ, ngày) rồi chụp.
- Ô "Bút vẽ" ghi thẳng **bề rộng nét đo trên giấy**; bút chưa có trong danh sách thì chọn **Tùy chọn** và gõ số đo.
- Bút đỏ chỉ dùng đo bề rộng nét, loang, đọng mực; **không dùng đánh giá độ đậm** (đỏ trông nhạt hơn đen).

### Đổi gì thì phải đo lại gì
Hằng số thuật toán (`FLOW_*`, `HATCH_*`, `AM_*`, `REFINE_*`) **không** đổi theo bút hay giấy; chỉ đổi khi một bài dưới đây bảo.

| Bạn đổi | Làm lại | Ghi kết quả vào | Không đụng |
|---|---|---|---|
| **Bút** (loại, cỡ) | tờ hiệu chỉnh bút (mục 1) + tờ tông A4 | ô **Bút vẽ**; `spec.PENS` | `LINE_WIDTH_RATIO` (giữ 1,0) |
| **Giấy** (bóng ↔ nhám, hãng) | mục 1 + A4 | bảng bút / giấy ở [02](02_PHAN_CUNG_MAY.md); `TONE_CURVES` nếu A4 lệch | hằng thuật toán |
| **Tốc độ vẽ** | bài 7.4 (mục 6) | `draw_feed` | `LINE_WIDTH_RATIO`, `MAX_COVERAGE` |
| **Z nhấc / chờ / hạ bút** | bài 7.1 (mục 6) | `spec.py` (`pen_up_z`, chờ, hạ) | hằng tô |
| **Gia tốc / junction** | bài 7.3 (mục 6) | cấu hình máy → Lưu vào mạch | hằng tô |
| **Kiểu ảnh đặc thù** (chữ, sơ đồ, đen trắng gắt) | chỉnh gamma / tương phản trên giao diện; chưa vừa mới báo AI | ô tương ứng trên tab Tạo bản vẽ | hằng tô |
| **Sửa sai tông** (số lượt) | A5 | ô **Sửa sai tông** | `TONE_CURVES` |

## Danh sách cần thử
**Đã chuyển sang phiếu [worklogs/P00-thu-nghiem.md](../worklogs/P00-thu-nghiem.md)** (29/11/2026): bài A1–A9 (in giấy), B (máy), C (người dùng, mạng, ESP), D (bản mang đi). Tệp này chỉ giữ **kiến thức và dữ liệu**: nguyên tắc, cách đo, thang tông, bảng công cụ và số mô phỏng. Việc cần làm: [worklogs/P00-viec-can-lam.md](../worklogs/P00-viec-can-lam.md).

## 1. Bề rộng nét thật: tờ mẫu hiệu chỉnh bút
Tờ có chữ F (kiểm hướng X / Y), thước 100 mm (kiểm tỷ lệ) và **8 dải gạch** cách nhau 0,8 / 1 / 1,125 / 1,25 / 1,5 / 2 / 2,5 / 3 **lần cỡ bút** (nhân số, không phải mm) — Cài đặt → **Tờ thử / hiệu chỉnh** → "Tạo tờ hiệu chỉnh bút" (A5 hoặc A6).

| Xem gì | Kết luận |
|---|---|
| Thước đúng 100 mm? | ✅ đúng. Sai thì kiểm `steps_per_mm` trước |
| Dải **sát nhất còn đặc mà chưa ướt / quăn** | khoảng cách ≈ **bề rộng nét thật** |
| Dải trông **xám vừa** (đứng 40–50 cm) | ≈ 2 × bề rộng nét (phủ 50 %) |

✅ Chốt 12/11/2026 (Ivory 250 g/m², 8000 mm/phút, mặt bóng): **UB-155 0,38 · UM-100 0,40 · Sakura 0,50** (mặt nhám 0,55: chọn Tùy chọn); `LINE_WIDTH_RATIO = 1,0`. Phần mềm suy mọi khoảng cách nét từ số này ([06](06_THUAT_TOAN_XU_LY_ANH.md) mục 6). **Đo thử 05/12/2026 ([P12](../worklogs/P12-hieu-chinh-but-marvy-02-05-12.md)):** **Marvy 0,2 đen**, giấy Ivory mặt bóng, nét đơn đo **0,45–0,46 mm**, gạch đặc **0,50–0,60 mm** *(một tờ, chưa tách ảnh hưởng giấy bóng với lực tì; tờ được sinh với ô Bút vẽ `0,40`, chủ dự án nhớ `0,2` — chưa xác nhận; không đổi `spec.PENS`)*. Bề rộng nét phụ thuộc **tốc độ, bút, giấy**: đổi một trong ba thì đo lại.

## 2. Thang tông (đo độ đậm mắt thấy)
Làm **một lần cho mỗi bút + giấy + kiểu tô**; kết quả dùng để uốn đường cong tông ([06](06_THUAT_TOAN_XU_LY_ANH.md) mục 8.12).

1. Cài đặt → **Tờ thử / hiệu chỉnh** → khối **Thang tông** → chọn khổ (A6 gọn nhất) → **"Mở ảnh thang tông ở tab Tạo bản vẽ"** (tự chuyển tab, nạp ảnh 16 ô xám + 3 ô mốc đen + chữ F). Ô vẽ ra đã qua đường cong tông của kiểu tô nên đo đúng cái mắt thấy khi vẽ thật.
2. Chọn **bút + kiểu tô**; để đo: **tắt CLAHE / khử nhiễu, gamma 1, tương phản 1, mức đen 0 / trắng 255, Số mức 5**. Tạo nét → Lưu bản thảo → vẽ.
3. Chụp bằng điện thoại: **thẳng góc**, sáng đều (cửa sổ hoặc đèn trần, tránh chiếu một phía), **không flash**, giấy phẳng, thấy đủ 3 ô đen và chữ F; giấy bóng thì nghiêng nhẹ tránh phản chiếu, không chỉnh sáng / lọc. Gửi ảnh gốc; nhiều tờ một ảnh vẫn đo được nếu tờ nào cũng thấy đủ 3 ô mốc. Mốc **10 mm**, chữ F nét **6 mm** ([08](08_QUYET_DINH_THIET_KE.md) P37).
4. 16 ô đọc từ trái sang phải, trên xuống dưới — độ phủ: 0 (giấy) · 5 · 10 · 15 · 20 · 25 · 30 · 35 · 40 · 45 · 50 · 55 · 60 · 70 · 80 · 90 %. Ô nào bết mực / ướt giấy thì ghi.

AI đọc ảnh bằng `tools/doc_thang_tong.py` ra bảng *độ phủ → độ đậm nhìn thấy*. Với 5 mức, 16 ô gộp thành **5 bậc trên giấy** (giấy trắng + 4 mật độ 22 / 45 / 68 / 90 %); hai ô kề ra cùng mật độ là đúng thiết kế.

| Thấy gì trên tờ | Sửa trong `frontend/js/views/drawing/presets.js` hoặc `styles.py` |
|---|---|
| Hai mật độ kề nhau trông như nhau | giảm `style-levels` 1 bậc |
| Bậc đậm nhất bết mực, giấy ướt | giảm `MAX_COVERAGE` (0,9) hoặc tăng `style-spacing` |
| Cả tờ quá đậm / quá nhạt | `image-gamma` ±0,1–0,2 (không dưới 0,8) |
| Vùng nhạt lộ từng sợi | giảm `style-spacing` (trống = 2 × nét thật) |
| Tông giữa lệch | gửi ảnh, AI cập nhật bảng ở `styles.TONE_CURVES` |

✅ Đã đo 13/11/2026 (Sakura 0,5, mặt bóng; bảng ở 06 mục 8.12): vùng giữa trông nhạt hơn độ phủ → đường cong tông 75 % cho Gạch chéo. Chưa đo cho Theo dáng ảnh và UB-155.

**Tờ tông in 19/11/2026 (UM-100, 4 phần; đo bằng chỉ tay 3 mốc, ±0,05):** Đan chéo thường đúng thiết kế (0,15 → 0,9 tăng đều, 0–0,1 để trắng) → **không chỉnh đường cong** · Đan chéo bỏ giới hạn lổn nhổn, viền gạch đứt ở mép ô · Theo dáng bỏ giới hạn: ô 0,05–0,35 cùng độ đậm → **đã sửa** (`FLOW_UNLIMITED` 8 × nét), chưa in lại · Xoắn ốc: ảnh xoay, số đo lệch → **không dùng số**, `TONE_CURVES["spiral"]` cũ hết ý nghĩa với bản mới.

**Cần in lại:** tờ tông cho 3 bản mới (bài A7) và các ảnh mẫu (A1–A5).

## 3. Từng kiểu tô: soi chỗ nào
Tên hằng và giá trị đang dùng: [06](06_THUAT_TOAN_XU_LY_ANH.md) mục 19 (một nguồn).

| Kiểu | Soi trên giấy | Chỉnh ở đâu |
|---|---|---|
| Gạch chéo | râu ở mép mảng; má / nền sáng trống quá; móc chữ U ở mảng sáng hẹp (còn, đã thử bỏ không được, [08](08_QUYET_DINH_THIET_KE.md) P28) | `HATCH_WHITE` · `HATCH_THIN_SPACINGS` · `HATCH_MIN_RUN_MM` (`styles.py`) |
| Theo dáng ảnh | vùng tối vụn hay đặc; nét chạy theo lông | `FLOW_TEST_RATIO` · `FLOW_MIN_LEN_SEPS` · `FLOW_MAX_COVER` · `FLOW_MAX_SEP_LINES` (`flow.py`) |
| Sóng biến thiên | vệt trắng ở da; rung ở sóng dày; ô 90 % đen chưa | ô "Phủ đều đường ở vùng sáng" · `AM_DARK_LAYER` · `AM_SPACING_LINES` |
| Xoắn ốc | tâm xoắn bết mực; vệt nối ngang vùng sáng | `SPIRAL_BRIDGE_PITCHES` (`hatch.py`) |
| Nét viền | liền, thừa vụn, nét dày ra **một** đường | ô Chi tiết viền; mục 4 |

## 4. Nét viền: ảnh thử và hằng số
Thử 3 loại ảnh: (a) hình vẽ / sticker có viền đen, (b) mảng màu phẳng không viền, (c) ảnh chụp thật.

| Hằng số | Ý nghĩa | Khi nào đổi |
|---|---|---|
| `INK_MAX_MM` (`edges.py`) | nét mực dày tới chừng này → một đường giữa | viền hoạt hình rất dày vẫn ra hai đường → tăng |
| `GAP_MM` | khe hở được nối | còn đứt → tăng; nối nhầm hai nét → giảm |
| `SPUR_MM` (3 mức) | râu ngắn hơn chừng này bị cắt | còn râu ở góc chữ → tăng; mất chân linh kiện ngắn → giảm |
| `FDOG_ALONG_MM` | làm mượt **dọc** hướng nét (FDoG) | nét đứt → tăng; góc gắt bị tròn → giảm (0 = XDoG thường) |
| `SMOOTH_MM` (`trace.py`) | làm mượt đường theo chiều dài | còn run → tăng |
| `OUTLINE_MIN_LEN_MM` · `OUTLINE_ONLY_MIN_LEN_MM` (`styles.py`) | bỏ nét viền ngắn hơn (lớp viền phủ kiểu tô · kiểu Nét viền riêng) | còn gạch vụn → tăng; mất chi tiết nhỏ → giảm |


## 5. Preset với ảnh thật
Vẽ mỗi preset bằng một ảnh đúng loại (A5), ghi thời gian thật / ước tính, số lần nhấc bút, nhận xét.

| Preset | Ảnh thử |
|---|---|
| Chân dung | ảnh người thật, mặt đủ sáng |
| Ảnh 2D | hoạt hình, truyện tranh, hình vẽ, ảnh chụp màn hình |
| Phong cảnh | trời mây + nhà, cảnh đêm có đèn, hoàng hôn |
| Schematic | sơ đồ mạch, bản vẽ scan nền xám, mạch in đơn giản |

Ảnh đêm vốn tối nên tốn mực và thời gian: thử tăng gamma (1,3–1,5) và bật khử nhiễu. Ảnh nhỏ (< ~1000 px) ra nét thô: dùng ảnh gốc, hoặc **Cắt ảnh** sát chủ thể.

## 6. Bài thử máy (sau khi chốt nét)
Mục đích: vẽ nhanh hơn mà nét không xấu, máy không mất bước. **Mỗi bài một tờ giấy mới.**
- **Thông số máy** (gia tốc, `junction_deviation`, tốc độ tối đa): Cài đặt → Cấu hình máy → **Áp dụng** (chỉ RAM; chốt rồi mới **Lưu vào mạch**). Firmware tự chặn mọi lệnh ở `max_rate_mm_per_min`: muốn thử 10000 thì nâng tốc độ tối đa X, Y trước.
- **Thông số G-code** (chờ, tốc độ vẽ / di chuyển / bút): tab Tạo bản vẽ; **Z bút**: Cài đặt → Cấu hình máy, mục App.
- **Tạo tờ thử:** Cài đặt → **Tờ thử / hiệu chỉnh** (thành bản thảo trong Hàng đợi): tờ hiệu chỉnh bút, **tờ nhấc bút** (chờ 0 / 0,02 × Z3 × hạ 2000 = 2 hàng; hàng k có k chấm ở đầu; "Dùng hàng N" ghi vào Z G-code / chờ / tốc độ hạ), **7.2** (tốc độ thử mặc định 8000), **7.5**. Bài 7.1 chính là tờ nhấc bút; 7.3, 7.4, 7.6 đã xong nên bỏ nút, tạo bằng `python tools/tao_gcode_thu.py` (ghi vào `export\test-gcode\`, không lên Git). Ô **"Tốc độ hạ bút"** (mặc định 2000): hạ chậm, nhấc nhanh (bút hạ bằng trọng lực); thử 600–1500 nếu bút còn nảy hoặc loang đầu nét.

| # | Bài | Cách làm | Nhìn gì | Tình trạng |
|---|---|---|---|---|
| 7.1 | Chi phí nhấc bút | 100 gạch 2 mm; thời gian thật ÷ 100 = một chu kỳ; đổi chờ, Z nhấc | kéo vệt, hụt đầu nét, bút nảy | ✅ chờ **0**, Z**3**, hạ **2000** |
| 7.2 | Mất bước | vẽ dấu + ở góc → chạy nhanh nhiều lần → vẽ lại dấu +; **7.2b**: mỗi tốc độ một cặp dấu, 10 vòng G1 (~1,3 m) giữa hai lần vẽ | hai dấu trùng khít = không mất bước | ✅ 6000 (03/11); 7000–10000 đạt (17/11) |
| 7.3 | Gia tốc + góc | răng cưa bước 2 mm, mỗi tốc độ một hàng; đổi gia tốc / junction rồi chạy lại | gợn sóng sau góc; giọt mực ở góc | ✅ gia tốc **2700**, junction **0,02** (22/11/2026, đỡ rung lắc, giữ linh kiện) |
| 7.4 | Tốc độ vẽ từng bút | dải đường thẳng 7000 / 8000 / 9000 / 10000, chụp cận đo bề rộng nét | tốc độ cao nhất mà nét chưa nhạt / đứt | ✅ **8000** (10000 được ở đoạn dài) |
| 7.5 | Vệt kéo khi đi xa | hai chấm cách 240 mm, G0 qua lại 5 lần, mỗi lần một mức chờ; đổi Z 3 / 4 / 5; giấy phẳng | vệt mảnh nối hai chấm = bút chưa rời giấy | bỏ 17/11 (không cần) |
| 7.6 | Đoạn ngắn và cung G2 | 5 vòng tròn R10 chồng 12 lần: G1 đoạn 1 / 0,5 / 0,25 / 0,1 mm rồi G2; mở Biểu đồ xem hàng đợi từng vòng | tốc độ thật tụt không; hàng đợi cạn (chấm đỏ) | ✅ 13/11: G1 6,0 / 11,6 / 23,3 / 60,7 s, **G2 5,7 s** → dùng G2/G3 (08 D12) |

**Đọc bộ đệm khi chờ 0:** chờ 0,02 thì mỗi lần nhấc có `G4` nên hàng đợi tụt về 0; chờ 0 không có `G4` thì hàng đợi phải **không tụt** tại chỗ nhấc (✅ 13/11: đầy suốt; mặc định 0). Cần đã gõ `$10=3`.

## 7. Ghi kết quả
Kết quả chốt ghi ở [02](02_PHAN_CUNG_MAY.md) mục 6 (máy) và sửa số mặc định trong mã (cột "Chỉnh ở đâu"); đánh dấu xong ở [P00-thu-nghiem](../worklogs/P00-thu-nghiem.md). Bảng ghi từng buổi (03/11 → 13/11) nằm ở 02 mục 6, không lặp ở đây.

## 8. Mẫu gửi kết quả
Chép khối dưới, điền sau dấu `:`, bỏ trống chỗ không đo được. Gửi kèm **ảnh cả tờ** (chụp thẳng, đủ sáng) và **ảnh cận** nếu bài cần. Đặt thước kẻ cạnh chỗ chụp cận để đọc bề rộng nét.
```
Ngày / Bút / Giấy (loại, mặt bóng-nhám):
Bài (mã ở phiếu P00-thu-nghiem):
Có đổi gì so với mặc định (Z, chờ, tốc độ, gia tốc):
Kiểu tô / preset / khổ:
Thời gian thật / ước tính / số lần nhấc bút:
Nhận xét bằng mắt (đậm nhạt, râu, loang, đọng mực ở chỗ quay đầu):
Máy: kêu lạ / rung / nóng tay (động cơ X Y, driver) / mất bước (lệch mm, hướng):
Terminal có `error` không:
```
Bài tông (A5): thêm *bút · giấy · tốc độ · kiểu gạch · ô nào bắt đầu bết mực*. Bài bề rộng nét (mục 1, 7.4): thêm *dải sát nhất còn đặc (mm)*, *bề rộng nét đo ảnh cận ở từng tốc độ*, *tốc độ nào bắt đầu nhạt / đứt*.

## 9. Đo trên máy tính (không cần in giấy)

> Dùng khi cần biết **máy tính nào chậm ở bước nào** — nhất là lúc quyết định có phải viết lại phần tô nét hay không.
> Số đo ở đây **không nói gì về độ đẹp trên giấy**; muốn chốt tông thì vẫn phải in (mục A).

### 9.1 Bộ công cụ đo có sẵn
Chạy bằng Python của phần mềm: `cd backend` rồi `.\.venv\Scripts\python.exe ..\tools\<tên>.py`. Kết quả ghi vào `export\` (không lên Git).

| Công cụ | Đo gì | Cần gì | Trạng thái |
|---|---|---|---|
| `mo_phong_muc.py` | sai tông, chiều dài nét, thời gian từng kiểu tô trên ảnh thử tổng hợp | không | ✅ số ở 9.3 |
| `do_muc_that.py` | như trên, trên **ảnh thật** (Gạch chéo, Sóng: so 0–3 lượt sửa sai; Theo dáng, Xoắn ốc: lượt 0) | một ảnh | ✅ |
| `do_thoi_gian.py` | giây từng bước, RAM đỉnh, thông tin máy (9.2) | không (tùy chọn một ảnh) | ✅ |
| `doc_thang_tong.py` | đọc ảnh chụp **tờ Thang tông** ra 16 ô độ đậm (mục 2) | ảnh chụp tờ tông | ⏳ chưa có ảnh tờ mới |
| `doc_log_chay.py` | đọc `data/job_logs/<id>.csv`: hàng đợi cạn, tốc độ thật | CSV (cần `$10=3`) | ⏳ chưa có CSV |
| `xem_thu_kieu_ve.py` | vẽ thử một ảnh nhiều kiểu ra PNG + số nét | một ảnh | ✅ |
| `tao_gcode_thu.py` | sinh G-code các bài thử máy (mục 6); `--uart` (10/12/2026): 2 tệp thử dây UART ESP ↔ MKS, bút nâng, G91 đi rồi về (20 000 dòng đứng yên + 10 000 dòng chạy nhẹ 1–2,5 mm ở 3000 mm/phút), cuối bài WPos phải về đúng giữa vùng vẽ | không | ✅ |
| `mo_phong_gui_lenh.py` | **mô hình** gửi G-code qua mạng có trễ: gửi từng dòng / đếm ký tự / kho trên ESP32-S3 ([07](07_MANG_KET_NOI_TRIEN_KHAI.md) mục 13.1) | không | ✅ 27/11 |
| `do_duong_truyen.py` | **đo thật** đường truyền bằng lệnh đọc `$G` và `?`: `--port COM5` (USB, tắt phần mềm trước) / `--host <IP>` (telnet) / `--sim` / `--url <tên miền>` (chặng Cloudflare). In giữa / 95 % / lâu nhất (ms), lần/giây, số lần hỏng | không | ✅ 28/11 (máy giả; **chưa đo mạch**) |
| `xuat_ngu_canh.py`, `kiem_tra_vpype.py` | xuất mã cho AI / dò phiên bản gói khi lỗi cài đặt | không | ✅ |


### 9.2 Đo thời gian + RAM đỉnh: `tools/do_thoi_gian.py` (mới 22/11/2026)
```powershell
cd backend
.\.venv\Scripts\python.exe ..\tools\do_thoi_gian.py --label laptop        # ảnh thử tổng hợp, khổ A5, 5 kiểu
.\.venv\Scripts\python.exe ..\tools\do_thoi_gian.py --image ..\data\anh.jpg --paper a4 --label may-moi
.\.venv\Scripts\python.exe ..\tools\do_thoi_gian.py --styles crosshatch,flow --refine 0
```
- In bảng ra màn hình và ghi **2 tệp** vào `export\` (không lên Git): `do-thoi-gian-<tên máy>-<ngày>.md` (đọc bằng mắt) và `.json` (đưa cho AI); `--styles` chọn kiểu, `--refine 0` tắt vòng sửa sai.
- Đo: giây **từng bước** (đọc ảnh · chỉnh tông · tô nét · tối ưu nét), giây **sinh G-code**, số nét, chiều dài nét, số dòng G-code, **RAM đỉnh** (tăng so với RAM nền), thông tin máy (CPU, số luồng, RAM, hệ điều hành, Python và các gói). **Tạo nét** = tổng từ lúc bấm nút tới lúc có nét (cột **Tô** thường chiếm gần hết); **Vẽ ước tính** là thời gian máy vẽ, không phải thời gian tính.
- Lúc dùng thật, bước ảnh → nét chạy ở **tiến trình con** (`isolated.py`) nên cộng thêm thời gian khởi động (đo riêng, ~0,35 s trên laptop). Công cụ **nạp sẵn `vpype`** trước khi đo (~0,7 s lần đầu) nên kiểu đầu bảng không bị đội thời gian; hai máy đo cùng cách thì so được.

**Số đo 22/11/2026** trên PC đang code ở nhà (Intel i5-9400F, 6 luồng, 15,9 GB, tên máy DESKTOP-JMHBARS; cũng là máy sẽ treo làm máy chủ); ảnh thử 1000 × 1400, A5, bút 0,5, sửa sai 1 lượt. **Đo lại 27/11/2026 cùng máy** (`--label laptop-chinh`, tệp `export/do-thoi-gian-DESKTOP-JMHBARS-20261127-2117.*`): lệch ≤ 6 % so với bảng dưới (Đan chéo 0,85 s · Đường dòng 2,44 s · Sóng 0,54 s · Xoắn ốc 0,14 s · Nét viền 0,35 s; khởi động tiến trình con 0,39 s; RAM đỉnh thêm tối đa 54 MB). Số 22/11 vì vậy **đúng là của máy chủ hiện tại**:

| Kiểu | Tạo nét | Đọc | Tông | Tô | Tối ưu | G-code | Số nét | Dài | Dòng G-code | RAM đỉnh thêm |
|---|---|---|---|---|---|---|---|---|---|---|
| Gạch chéo (`crosshatch`) | 0,83 s | 0,04 | 0,00 | 0,33 | 0,46 | 0,16 s | 396 | 39,2 m | 3 859 | +24 MB |
| Theo dáng (`flow`) | 2,31 s | 0,02 | 0,00 | 1,84 | 0,44 | 0,39 s | 201 | 23,9 m | 6 519 | +24 MB |
| Sóng biến thiên (`wave_am`) | 0,49 s | 0,02 | 0,00 | 0,32 | 0,15 | 1,43 s | 173 | 34,6 m | 24 651 | +44 MB |
| Xoắn ốc (`spiral`) | 0,12 s | 0,02 | 0,00 | 0,05 | 0,05 | 0,96 s | 47 | 25,3 m | 16 108 | +55 MB |
| Nét viền (`outline`) | 0,34 s | 0,02 | 0,00 | 0,31 | 0,01 | 0,00 s | 9 | 0,5 m | 91 | +55 MB |

Đọc: **Theo dáng là kiểu tạo nét chậm nhất** (1,84 s ở bước tô). Ở **Sóng / Xoắn ốc**, *sinh G-code* tốn hơn cả *tạo nét* vì hai kiểu này ra rất nhiều dòng (16 000–25 000 dòng). RAM đỉnh cộng dồn qua các kiểu nên số ở dòng dưới là **cận trên** của kiểu đó; chạy lại cùng máy thì số dao động khoảng ±10 %.

### 9.3 Số mô phỏng 22/11/2026 (mốc để so lần sau)
`mo_phong_muc.py` ("sai số" = lệch độ phủ trung bình, nhỏ là đúng tông):

| Kiểu | Sai số | Sai mắt | Bậc | Dài (mm) | Số nét | Phút |
|---|---|---|---|---|---|---|
| Gạch chéo mềm | 0,030 | 0,077 | 0,041 | 3 050 | 111 | 1,07 |
| Theo dáng | 0,028 | 0,091 | 0,085 | 2 388 | 52 | 0,69 |
| Sóng biến thiên | 0,049 | 0,120 | 0,019 | 2 482 | 34 | 0,64 |
| Xoắn ốc | 0,060 | 0,060 | 0,052 | 2 341 | 10 | 0,51 |

`do_muc_that.py` (ảnh mẫu `skimage` retina / chelsea, A4, bút 0,5), sai số trước → sau 1 lượt sửa sai: Gạch chéo 0,068 → 0,043 / 0,136 → 0,063; Sóng biến thiên 0,047 → 0,034 / 0,056 → 0,028. Theo dáng 0,057, Xoắn ốc 0,100 (không sửa sai).

Số trong [06](06_THUAT_TOAN_XU_LY_ANH.md) ghi 14–17/11 lệch nhiều so với bảng này (vd Sóng biến thiên 0,027 → 0,049) vì bộ dựng mực và mã đã đổi 17–22/11. Đã kiểm: mã commit và mã đang sửa ra **cùng số**, nên không phải lỗi mới; 06 đã ghi số mới. Trong `mo_phong_muc`, dòng "+ sửa sai" nhắm độ phủ đã qua đường cong tông nên có thể **tăng** sai số so với ảnh gốc; muốn thấy vòng sửa sai có ích thì đọc `do_muc_that`.

### 9.4 Gửi lại số sau khi đo
1. Chạy đúng một lệnh ở 9.2 trên **laptop** và trên **máy chủ mới** nếu có (cùng ảnh, cùng `--paper`).
2. Gửi **2 tệp** của mỗi máy (`export\do-thoi-gian-*.md` và `.json`) — trong đó đã có CPU, RAM, thời gian từng bước, RAM đỉnh.
3. Nếu định thử lại một kiểu tô: chạy thêm `mo_phong_muc.py` trước và sau khi sửa, gửi **cả hai bảng** (nêu số trước / sau).
