# P00 — Bài thử trên giấy, máy và mạng (danh sách cần thử)

> **Ngày tạo:** 29/11/2026 (chuyển từ docs/11) · **Cập nhật:** 05/12/2026
> Phiếu gốc, đi cùng [P00-viec-can-lam.md](P00-viec-can-lam.md). **Chuyển từ `docs/11` ngày 29/11/2026**: danh sách bài cần thử là việc làm nên ở đây; **cách đo, thang tông, bảng công cụ, số mô phỏng** vẫn ở [docs/11](../docs/11_THU_NGHIEM.md) (kiến thức, dữ liệu).
> ✅ đã chốt · ⏳ chưa làm · 🧪 mới thử một phần. Mẫu gửi kết quả: [docs/11](../docs/11_THU_NGHIEM.md) mục 8. Kết quả thử máy: [docs/02](../docs/02_PHAN_CUNG_MAY.md) mục 6.
> **Cách dùng:** làm từ trên xuống → chép mẫu, điền số, gửi kèm ảnh. Không phải sửa mã; AI đọc ảnh và số rồi chỉnh. Xong bài nào thì tick ở đây, số chốt chép sang `docs/02` hoặc `docs/06`.

## Chuẩn bị và danh sách

**Chuẩn bị (một lần):** (1) tắt phần mềm, mở lại, trình duyệt **Ctrl+F5**; (2) tab Tạo bản vẽ, khối G-code: vẽ / di chuyển **8000**, Z nâng 3 / hạ 0, hạ bút 2000, chờ **0**; (3) Terminal gõ `$10` phải ra `$10=3` (không thì gõ `$10=3`); (4) Cài đặt → Cấu hình máy: gia tốc X / Y **2700**, `junction_deviation` **0,02** (chốt 22/11/2026) → Áp dụng → **Lưu vào mạch** (bạn bấm; phần mềm đã ước tính theo 2700 / 0,02); (5) bật nguồn, nối, **mở khóa chuyển động**; (6) chọn lại preset sau khi mở. Giấy Ivory mặt bóng, bút **Sakura 0,5** trừ khi ghi khác.

### A. In giấy (chỉ còn các bài này; kết quả cũ đã chốt thì bỏ, tra Git)
**Gộp để tiết kiệm giấy và đổi bút (đề xuất 27/11/2026; chủ dự án bỏ bớt nếu muốn):** làm lẻ từng bài thì 13 tờ → gộp còn **12 tờ**:
- **A1 và A5 dùng chung một ảnh** (cùng ảnh mèo): một tờ Đường dòng + Chất lượng tối đa, một tờ Xoắn ốc → so hai kiểu trên cùng chủ thể.
- **A8 làm chung với A4:** ảnh chân dung có nền rối, khoanh elip, nền còn 50 %, **không** tích Chất lượng tối đa — một tờ trả lời cả hai câu hỏi.
- **A7 là 3 tờ A6**, chụp **cả 3 tờ trong một ảnh** (mỗi tờ thấy đủ 3 ô mốc đen).
- **Thứ tự theo bút:** Đợt 1 (UM-100): A3 (ưu tiên số 1), A4 + A8, A1 + A5, A2, A6 · Đợt 2 (UM-100, tờ nhỏ): A7 · Đợt 3 (đổi bút, một lần): A9.
Tổng quát: bút **UM-100**, giấy Ivory 250 g/m² mặt bóng, A4; ghi ở góc tờ (kiểu, preset, ngày) rồi chụp thẳng góc, đủ sáng, không flash.
| # | Bài | Chọn gì | Nhìn và ghi |
|---|---|---|---|
| A1 | **Mèo** | kiểu **Đường dòng** + tích **Chất lượng tối đa** | mắt, mũi có hiện không (bản 19/11 mất mặt); mực có bết không |
| A2 | **Phong cảnh** | preset **Phong cảnh**, một tờ có và một tờ không tích **Chất lượng tối đa** | nhà gỗ, cây, mây có hiện không; trời có đậm kịt không |
| A3 | **Hình vẽ 2D** | preset **Hình vẽ 2D** (tương phản 1,5 + cân bằng sáng + làm nét), ảnh nhân vật; thử **cả hai** kiểu **Đan chéo** và **Đường dòng** (mỗi kiểu một tờ) | **mắt, mũi, môi** rõ chưa (ưu tiên số 1; chỗ khác chưa hoàn hảo cũng được); nền có vệt "cuộn len" không |
| A4 | **Chân dung ảnh thật** | preset **Chân dung**, **không** tích Chất lượng tối đa (chủ dự án 22/11: bỏ giới hạn trông chia mảng, kém mịn hơn) | mắt, mũi, môi rõ và mịn chưa |
| A5 | **Xoắn ốc mới** | một ảnh bất kỳ, kiểu **Xoắn ốc** | nhận ra hình không (bản cũ chỉ ra vòng tròn); mực bết ở chỗ đậm không |
| A6 | **Bản vẽ kỹ thuật** | preset **Bản vẽ kỹ thuật**, ảnh sơ đồ hoặc đen trắng | nét gạch mảnh, vạch chia, chữ có giữ không |
| A7 | **Tờ tông 3 bản mới** 🧪 05/12 | **Thang tông** ([docs/11](../docs/11_THU_NGHIEM.md) mục 2): Đan chéo + Chất lượng tối đa · Đường dòng + Chất lượng tối đa · Xoắn ốc; A6 mỗi tờ, thấy đủ 3 ô mốc đen | 5 bậc cách đều chưa; ô 0,05–0,35 của đường dòng đã tách tông chưa. Gửi ảnh gốc, AI đo bằng `tools/doc_thang_tong.py`. **05/12 (Marvy 0.2):** nét đơn thật `0,45 mm`, gạch đặc `0,50–0,55 mm`; thang tông `Đan chéo` + Chất lượng tối đa chưa đơn điệu (ô 15 bết `1,091`), chưa sửa `TONE_CURVES` — xem [P12](P12-hieu-chinh-but-marvy-02-05-12.md) |
| A8 | **Vùng chủ thể** | ảnh có nền rối, khoanh elip, nền còn 50 % | nền thưa đủ để chủ thể nổi; mép vùng không lộ vòng |
| A9 | **Tách mực 3 bút** (22/11) | ảnh có màu rõ (bông hoa đỏ, tóc tối): Palette = **Tách mực theo bộ bút**, bộ **Đen + đỏ + navy**, kiểu **Đường dòng** hoặc **Sóng điều biên**, A5; bút đỏ UB-155, xanh UM-100 (thay navy), đen Micron — hoặc bộ mới UM-151 đen 0,28 + prussian blue 0,38 (nhập nét đo vào ô "Nét bút 1–3"); vẽ đỏ → xanh → đen, đổi bút giữa các tệp G-code | màu có ra đúng không (hoa đỏ, tóc xanh đậm); ba lớp có khớp nhau không; bút khác bề rộng nét có làm lớp nào đậm lệch |

### B. Máy (còn 1 bài; các bài khác đã xong, ghi ở [02](../docs/02_PHAN_CUNG_MAY.md) F16)
| # | Bài | Làm | Nhìn và ghi |
|---|---|---|---|
| B3 | **Tạo nét chậm** (laptop yếu, máy chủ mới) | chạy `tools/do_thoi_gian.py` ([docs/11](../docs/11_THU_NGHIEM.md) mục 9.2) trên máy đó | gửi 2 tệp kết quả; giao diện còn khựng thì F12 → Performance → Record 5 giây, chụp màn hình |

### C. Người dùng, mạng
**Cách vào giao diện từ điện thoại khi laptop đã có Wi-Fi:** [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 7, khối "Vào giao diện từ điện thoại" (5 bước: nối Wi-Fi **trước**, bấm icon, mở đúng địa chỉ, tường lửa Mạng riêng tư).

| # | Bài | Làm | Nhìn và ghi |
|---|---|---|---|
| C1 | **PIN + khách** | `data\pin.txt` dòng `admin=…` bằng PIN khó đoán (chỉ PIN đăng nhập, không cần `unlock=`); vào bằng điện thoại | ra giao diện **khách** (chỉ xem, được Gửi ảnh); đổi PIN trên giao diện, đăng nhập lại bằng điện thoại |
| C2 | **Luồng khách gửi ảnh** | điện thoại (chưa đăng nhập) → tab Tạo bản vẽ → chọn ảnh, cắt, khổ → **Gửi ảnh**; laptop (đăng nhập) → hộp "Ảnh khách gửi" → **Mở** → **Tạo nét** | cắt bằng ngón tay được không; cảnh báo quá 6 ảnh / giờ; ảnh tự xóa sau 5 ngày |
| C3 | **Tờ thử trên giao diện** | Cài đặt → Tờ thử → tạo tờ nhấc bút, nạp ở Điều khiển, chạy, chọn hàng đẹp → **Dùng** | tab Tạo bản vẽ có đổi Z nhấc / chờ / tốc độ hạ |
| C4 | **Khóa Wi-Fi của mạch MKS** | trước khi cho người khác vào mạng: đổi `$AP/Password` (mật khẩu mặc định của firmware công khai) hoặc tắt Wi-Fi của mạch ([07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 11.5) | nối lại bằng mật khẩu cũ phải không vào được |
| C5 | **Âm báo xong / lỗi** | chạy một bản vẽ ngắn (hoặc máy giả), chuyển sang tab khác | 3 nốt lên khi xong; tiêu đề tab nhấp nháy; tắt được ở Cài đặt → Hoạt động; lỗi thì 2 nốt trầm |
| C6 | **Nối mạch qua Wi-Fi (chỉ xem)** | chặng B của [P02](P02-do-mach-tai-nha-28-11.md) bước 3: Cài đặt → Kết nối → Wi-Fi, địa chỉ `fluidnc.local` hoặc IP điểm phát; **chưa** mở khóa chuyển động; chạy `$I`, `$G` | nối được; trạng thái và tọa độ cập nhật; nút chạy vẫn khóa; rút điểm phát thì phần mềm báo mất sóng sau ~3 s |
| C7 | **Đo đường truyền USB so với Wi-Fi** | chặng A bước 2 + chặng B bước 3 của [P02](P02-do-mach-tai-nha-28-11.md): `tools/do_duong_truyen.py --port COM5` rồi `--host <IP mạch>` (500 lần `$G` và `?` mỗi đường, chỉ đọc; công cụ ở [docs/11](../docs/11_THU_NGHIEM.md) mục 9.1); thêm tệp 7.6 (bút nâng) mỗi đường | số dòng/giây, thời gian đi–về (trung vị / 95 % / lớn nhất); mốc USB ~125 dòng/giây ([02](../docs/02_PHAN_CUNG_MAY.md) F13) |
| C8 | **Độ trễ Cloudflare lúc khác và qua 4G** | chặng C bước 4 của [P02](P02-do-mach-tai-nha-28-11.md): `--url <tên miền>` (50 lần `/api/status` trên một kết nối giữ mở, lần đầu tính riêng), lúc khác trong ngày, laptop nối 4G điện thoại | trung vị và số lần vọt trên 1 s; **mốc để so: [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 4** (đo 27/11) |
| C9 | **Nút dừng cứng** (khi đã nối dây, sau ESP32-S3) | nút `feed_hold_pin` / `cycle_start_pin` khi máy chạy máy giả hoặc không có bút; rút mạng giữa bản vẽ | nút phải dừng / chạy tiếp được **dù mất mạng**; bút ở đâu khi dừng |
| C10 | **ESP: tắt máy chủ giữa bài** ✅ 29/11 | đang vẽ qua ESP32-S3, tắt backend | ESP tự `!` (tạm dừng) sau `SERVER_LOST_MS` = 6 s, đèn tím. Chi tiết: `firmware/esp/README.md` mục "Thử lần đầu" |
| C11 | **ESP: ngắt Wi-Fi giữa bài** 🧪 29/11 | đang vẽ, ngắt mạng của ESP (29/11 16:08:32) | ESP log `Connection lost` → `server lost` → feed hold (đèn tím); máy chủ báo `ESP32-S3 disconnected` ngay (đang chạy). Nối lại bị `HTTP 502` (tới Cloudflare nhưng không tới phần mềm). **Chưa thử: rút Wi-Fi của ESP** |
| C12 | **ESP: Tiếp tục sau khi tự dừng** ⏳ | sau C10/C11, bấm Tiếp tục; kiểm máy vẽ tiếp đúng chỗ | **Chưa có máy vẽ để kiểm**. Nghi vấn: ESP giữ kho cũ nên có thể chạy nốt kho trong khi web đã hủy tác vụ. Đã sửa 29/11: máy chủ tự gửi `abort` khi ESP nối lại lúc rảnh; vẫn nên **Reset + nâng bút** sau khi mất mạng giữa nét |

### D. Bản mang đi, máy chủ mới
Máy sạch không cài gì (Visual C++ của OpenCV), điện thoại thật (giao diện P51: thanh tab đáy, ô xám sau khi chạm, nút Hủy tác vụ, Terminal), Cloudflare: [07](../docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 15. Thời gian xử lý ảnh / RAM trên máy chủ mới: [docs/11](../docs/11_THU_NGHIEM.md) mục 9.

**Gửi lại (một lần cuối buổi):** ảnh từng tờ (thẳng góc, đủ sáng, không flash; tờ tông thấy đủ 3 ô mốc đen) + bảng: bài · kiểu / preset · khổ · thời gian thật / ước tính · nhận xét. Bài máy: ảnh chụp màn hình Biểu đồ + tải CSV từ Biểu đồ (hoặc nén `data\job_logs`). Có `error` ở Terminal thì chụp lại.
