# P12 — Đo hiệu chỉnh bút Marvy Uchida 0.2 & Thang tông (05/12/2026)

> **Ngày tạo:** 05/12/2026 · **Cập nhật:** 05/12/2026
> Kết quả đo trực tiếp từ ảnh chụp bài thử thật ngày 05/12/2026 cho bút kim **Marvy Uchida đen đầu 0.2** (tờ hiệu chỉnh bút A6 + tờ Thang tông A6 trên cùng một ảnh).

## 1. Mục tiêu
- Đo bề rộng nét thật và khoảng cách gạch đạt độ phủ đặc cho bút **Marvy Uchida đen đầu 0.2** trên giấy vẽ hiện tại.
- Kiểm tra tỷ lệ bước/mm giữa hai trục X / Y và hướng trục trên tờ hiệu chỉnh bút.
- Kiểm tra đường cong tông (`crosshatch` + bật **Chất lượng tối đa** `unlimited=True`, tắt CLAHE / auto-levels / khử nhiễu, thông số khác mặc định) để quyết định có cần sửa `styles.TONE_CURVES` hay điều chỉnh cách dùng.

## 2. Bối cảnh
- Ảnh đo: `media_1796477401299_38bdd950.jpg` (`768 × 1024 px`).
- Bên trái ảnh: tờ hiệu chỉnh bút **A6** (trên cùng có 1 cụm `F` + thước nháp bị móc vệt nhẹ; cụm chuẩn ngay dưới gồm chữ `F`, thước `80 mm` và 8 dải gạch ngang).
- Góc dưới phải ảnh: tờ **Thang tông A6** (xoay 180°, có đủ 3 ô mốc đen `10 mm` và 16 ô xám `20 mm`, đo bằng `tools/doc_thang_tong.py --paper a6 --crop 400,500,768,1024 --kind crosshatch`).

## 3. Kết quả đo tờ hiệu chỉnh bút (A6)

> **Đối chiếu độc lập (Claude, 05/12, ảnh gốc `1920 × 2560`, tự tương quan cột trung bình từng dải):** chu kỳ sọc dải 5 / 6 / 7 / 8 = `5 / 7 / 9 / 11 px` (tỷ lệ khớp hệ số `1,5 / 2,0 / 2,5 / 3,0`); bước dải ≈ `100 px` ≈ `11,3 mm` → ≈ `8,8 px/mm` → bước dải 6–8 ≈ `0,8 / 1,0 / 1,25 mm`. Tức tờ được sinh với `pen_width_mm = 0,40`, **không phải 0,20**. Chủ dự án nhớ là "tạo nét 0.2": **chưa xác nhận** đã nhập gì ở ô "Bút vẽ" khi sinh tờ. Độ phân giải ảnh thô (`~±1 px`), số 5 / 7 / 9 / 11 chỉ chắc tới ±0,1 mm.

### 3.1 Hình học, tỷ lệ trục & cỡ đầu vào
- **Hướng trục:** chữ `F` đúng chiều (không lật gương, không xoay nhầm X/Y).
- **Vệt kéo bút:** cụm `F` + thước đầu tiên ở trên cùng có móc chéo ở các vạch chia (dấu hiệu bút chạm sớm / Z nhấc chưa đủ ở lượt chạy nháp); cụm `F` + thước thứ hai ngay dưới sạch nét, không kéo vệt.
- **Tỷ lệ trục X / Y:** thước `80 mm` đo được `282 px` → **`3,525 px/mm`**; tổng chiều cao 8 dải (chuẩn A6 = `90,5 mm`) đo được `319 px` → **`3,525 px/mm`**. Tỷ lệ **X : Y = 1,000 : 1,000** (bước/mm X–Y khớp chuẩn).
- **Cỡ bút đã nhập khi sinh tờ hiệu chỉnh:** đo chu kỳ dòng dưới-pixel trên các dải thưa (`B6 = 0,800 mm ÷ 2,0 = 0,400 mm`; `B7 = 0,998 mm ÷ 2,5 = 0,399 mm`; `B8 = 1,214 mm ÷ 3,0 = 0,405 mm`) → tờ được sinh với **`pen_width_mm = 0,40 mm`** (8 dải: `0,32 / 0,40 / 0,45 / 0,50 / 0,60 / 0,80 / 1,00 / 1,20 mm`).

### 3.2 Bề rộng nét đơn & độ đậm 8 dải
- **Bề rộng nét đơn thật (đo quang học tích phân hấp thụ ánh sáng):** đường thước 2 cho **`0,464 mm`**, đường ngang đơn phía trên cho **`0,452 mm`** → nét đơn thật trên giấy là **`0,45–0,46 mm`** (gấp ~2,3 lần số `0,2` ghi trên thân bút do mực nước bút kim loang nhẹ dưới lực ép đầu vẽ).
- **Độ đậm 8 dải gạch song song** (chuẩn hóa theo nền giấy ngay bên cạnh từng dải; mốc đen lấy tại Dải 1 với phản xạ `0,015`, `L* = 14,1`):

| Dải | Hệ số | Bước dòng (mm) | Mực (tuyến tính) | Đậm mắt (`L*`) | Độ sọc (`stripe_std`) | Nhận xét |
|---|---|---|---|---|---|---|
| 1 | ×0,8 | 0,32 | 1,000 | 1,000 | 0,58 | Đặc kịt, chồng nét nặng |
| 2 | ×1,0 | 0,40 | 0,999 | 0,989 | 0,91 | Đặc kịt |
| 3 | ×1,125 | 0,45 | 0,999 | 0,985 | 0,55 | Đặc kịt |
| 4 | ×1,25 | 0,50 | 0,996 | 0,968 | 0,50 | Đặc mịn |
| 5 | ×1,5 | 0,60 | 0,992 | 0,940 | 1,00 | Dải thưa nhất vẫn gần kín hoàn toàn (mới lờ mờ sọc rất mảnh) |
| 6 | ×2,0 | 0,80 | 0,879 | 0,706 | 6,69 | Bắt đầu lộ khe trắng rõ |
| 7 | ×2,5 | 1,00 | 0,785 | 0,554 | 13,56 | Xám vừa (≈ 2 × 0,50 mm) |
| 8 | ×3,0 | 1,20 | 0,548 | 0,420 | 11,41 | Xám nhạt, khe trắng rộng |

## 4. Kết quả đo Thang tông A6 (`crosshatch`, Chất lượng tối đa)
- **Độ tin cậy phép đo:** điểm khớp 3 ô mốc = `0,07`, sai lệch góc = `0,37 mm`, độ phân giải `3,4 px/mm`, giấy không đều sau bù sáng `2,2 %`, ô mốc đen phản xạ `0,048` (`L* = 26,2`).

| Ô | Phủ/xám | Mực | Đậm (`L*`) | Đường cong muốn | Lệch | Ghi chú |
|---|---|---|---|---|---|---|
| 0 | 0,00 | 0,059 | 0,030 | 0,000 | +0,030 | Giấy nền |
| 1 | 0,05 | 0,071 | 0,036 | 0,052 | -0,016 | |
| 2 | 0,10 | 0,101 | 0,052 | 0,103 | -0,051 | |
| 3 | 0,15 | 0,319 | 0,179 | 0,155 | +0,024 | |
| 4 | 0,20 | 0,420 | 0,246 | 0,207 | +0,039 | |
| 5 | 0,25 | 0,497 | 0,302 | 0,259 | +0,043 | |
| 6 | 0,30 | 0,457 | 0,273 | 0,310 | -0,037 | Tụt nhẹ so với ô 5 |
| 7 | 0,35 | 0,457 | 0,272 | 0,362 | -0,090 | Tụt so với ô 5 |
| 8 | 0,40 | 0,581 | 0,370 | 0,414 | -0,044 | |
| 9 | 0,45 | 0,570 | 0,361 | 0,466 | -0,105 | Tụt nhẹ so với ô 8 |
| 10 | 0,50 | 0,717 | 0,500 | 0,517 | -0,017 | |
| 11 | 0,55 | 0,629 | 0,412 | 0,569 | -0,157 | Tụt mạnh nhất |
| 12 | 0,60 | 0,855 | 0,675 | 0,621 | +0,054 | |
| 13 | 0,70 | 0,839 | 0,651 | 0,724 | -0,073 | |
| 14 | 0,80 | 0,884 | 0,721 | 0,828 | -0,107 | |
| 15 | 0,90 | 1,021 | 1,091 | 0,931 | +0,160 | Đặc hơn cả ô mốc đen (bết mực) |

- **Tổng kết thang tông:** lệch trung bình so với đường cong là **`0,065`**; tăng dần đơn điệu = **KHÔNG** (tụt ở ô 6–7, ô 9, ô 11, ô 13; vọt bết ở ô 15).

## 5. Kết luận & khuyến nghị thông số
1. **Ô "Bút vẽ" cho Marvy Uchida 0.2 trên giấy này:**
   - **Kiểu tô mảng & tông (`Đan chéo`, `Đường dòng`, `Sóng`, `Xoắn ốc`):** nhập **`0,50 mm`** (hoặc **`0,55 mm`** nếu vùng tối còn hơi bết), vì Dải 4–5 (`0,50–0,60 mm`) đã đặc kín còn Dải 7 (`1,00 mm`) mới ra xám vừa ≈ `2 × 0,50 mm`. **Không** nhập `0,20` hoặc `0,40` vì sẽ dày nét / bết tối.
   - **Kiểu vẽ nét (`Nét + mảng linefill`, bản vẽ kỹ thuật):** nhập **`0,45 mm`** theo bề rộng nét đơn thật (`0,452–0,464 mm`).
2. **Đường cong tông (`styles.TONE_CURVES`):**
   - **Chưa sửa** `TONE_CURVES` từ tờ đo này vì:
     1. Bật **Chất lượng tối đa** (`unlimited=True`) trên **Đan chéo (`crosshatch`)** tạo viền đen dày quanh mép từng ô trong khi ruột ô thưa không đều (đặc biệt ô 11 tụt còn `0,412` dù ô 10 là `0,500`) — trùng với ghi nhận cũ 19/11 trong [docs/11](../docs/11_THU_NGHIEM.md) mục 2.
     2. Ô 15 (`0,90`) bết vượt mốc đen (`1,091`) do nét thật `0,50–0,55 mm` dày hơn mức khai báo / loang mực khi đan 2 chiều.
   - Với **Đan chéo**, nên **tắt Chất lượng tối đa** khi vẽ ảnh tông mịn; nếu muốn chốt đường cong riêng cho Marvy 0.2, cần in lại 1 tờ Thang tông A6 với **`pen_width_mm = 0,50 mm` và tắt Chất lượng tối đa**.

## 6. Việc tiếp theo
- [ ] In thử lại **Thang tông A6** với Marvy Uchida 0.2 ở mức **`0,50 mm`**, **tắt Chất lượng tối đa** (cho Đan chéo) hoặc thử kiểu `Đường dòng` / `Xoắn ốc` để kiểm tra lại độ tăng dần đơn điệu.
- [ ] Khi đổi sang cây **Pentel 0.2**, in 1 tờ hiệu chỉnh bút A6 (nhập đoán `0,45` hoặc `0,50 mm`) để chốt riêng cây Pentel rồi ghi bổ sung vào mục thử nghiệm / `docs/02` hoặc `docs/11`.
