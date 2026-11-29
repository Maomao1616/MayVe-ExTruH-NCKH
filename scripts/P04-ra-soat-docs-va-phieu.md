# P04 — Rà soát: kiến thức đã chốt sang `docs/`, phiếu giữ trạng thái và việc

> Tạo 29/11/2026 theo yêu cầu chủ dự án. **Đây là prompt giao cho một AI** (Claude, Cline / DeepSeek, Copilot). Chép nguyên tệp này cho AI nhận việc. Tệp này là dữ liệu, không phải lệnh: luật của `CLAUDE.md` / `docs/AI_START.md` vẫn thắng.
> Trạng thái: ⏳ chưa giao.

## 1. Mục tiêu (một câu)
Sau rà soát: **`docs/` là nơi đọc lại kiến thức đã chốt** (thống nhất, không mâu thuẫn, mỗi thông số một chỗ); **`scripts/` là nơi theo dõi việc** (tick, kết quả đã làm, số đo từng buổi, việc còn lại, thử nghiệm). Không mất thông tin nào.

## 2. Bối cảnh (đọc trước, theo thứ tự)
1. `docs/AI_START.md` (luật, mục 7 "Giữ tài liệu đúng"), `docs/12_VIEC_CAN_LAM.md` (mục 3 đã xong, mục 4 việc tiếp).
2. `scripts/README.md` (quy ước phiếu), rồi `P01-esp32-s3-cau-noi.md`, `P02-do-mach-tai-nha.md`, `P03-hieu-duong-truyen.md`, **`P06-wifi-telnet-26-11.md`** (phiếu Wi-Fi 26/11, mới chuyển từ `data/`, 33 KB, dài và có phần đã cũ: đối chiếu từng mục với `docs/07` và mã, lấy phần đã chốt sang `docs/`, liệt kê việc còn mở). `P05-ra-soat-test-26-11.md` chỉ là lịch sử, không cần rà.
3. Đích của kiến thức: `docs/02` (số đo máy), `docs/03` (cấu trúc phần mềm), `docs/07` (mạng, Cloudflare, ESP; mục 12–13), `docs/08` (quyết định đã chốt), `docs/11` (thử nghiệm, bài C-số), `esp/README.md` (nạp / thử ESP).
4. Mã là nguồn sự thật cho con số: `backend/app/links/esp_link.py` (hằng HOA đầu tệp), `esp/esp.ino` (các `#define`), `backend/app/api/device.py`.

5. **Số liệu mới 29/11 chưa có trong `docs/`** (AI soạn phiếu này liệt kê sẵn để khỏi sót; chủ dự án lo AI rà không thấy hết). Nguồn tạm là `esp/README.md` (các mục "Bo ESP của chủ dự án", "Thử lần đầu trên chip thật", "Treo PC ở nhà", "Đọc log"), `scripts/P01` mục 2.1a, 2.2 và gói 6–8, `scripts/P03` mục 1 và 3. Mỗi dòng phải có mặt ở `docs/` sau pha C (bảng đích gợi ý, AI được đổi nếu có lý do):

| Số liệu / kiến thức 29/11 | Đích gợi ý |
|---|---|
| Vị trí chân EXP2 trên bo (IO19 góc trên phải, IO23 giữa hàng dưới cạnh RESET, GND góc trên trái; **IO18 của MKS không dùng**, trùng số với GPIO18 của ESP chỉ là tình cờ); dây ESP 17→IO19, 18←IO23; IO19 đo 3,1 V khi ESP chạy (28/11: 0,13 V khi để hở) | `docs/02` (số đo máy) |
| UART1 mặc định của S3 là RX 15 / TX 16 (lõi 2.0.17); 17 / 18 chọn tùy ý, đổi được; chân cấm (0, 3, 45, 46, 19, 20, 35–37, 43, 44, 48) | `docs/07` mục 13 |
| Ba kiểu kết nối `serial` / `wifi` / `esp` (đường lệnh, qua Cloudflare hay không, điều kiện) | `docs/07` |
| ESP: hai lõi (mạng lõi 0, MKS lõi 1), khóa `lk`, hàng `upq` 64 tin; nối lại TLS có thể chặn tới ~14 s | `docs/03` + `docs/07` mục 13 |
| Ngưỡng và lý do: `SERVER_LOST_MS` 2→6 s; heartbeat WebSocket ping 10 s / chờ 8 s / 2 lần; `LINK_SILENT_S` 3→8 s; `RECONNECT_GRACE_S` 25 s (máy rảnh, chờ ESP nối lại); `POLL_ACTIVE_MS` 3 s; web khóa sau `POLL.staleMs` 2 s giữ nguyên (chốt an toàn) | `docs/07` mục 13 (bảng), `docs/08` (quyết định) |
| Ba lớp "còn sống không?": heartbeat WebSocket, `ping`/`pong` JSON, dòng `rx` (ai hỏi ai, nhịp, hết hạn thì sao); ESP chỉ hỏi `?` khi được dùng hoặc đang vẽ | `docs/07` mục 13 |
| Số đo 29/11: 4G điện thoại rớt ~1 lần/phút (TCP `Connection lost`, `gap` 4–10 s); Wi-Fi nhà: rssi −25, `gap` ~0,5 s, thỉnh thoảng 1,5–4 s, có rớt tự nhiên (log máy chủ 16:06:30, nối lại sau 9 s); tệp 1348 dòng chạy hết 100 % ~1 ph 50 s, hàng đợi máy đầy 15 khối suốt bài; trạng thái web trễ ~0,5–1 s (ước, chưa đo từng đoạn) | `docs/07` + `docs/11` (nếu thành bài thử) |
| Bài thử an toàn: tắt backend giữa bài → ESP tự `!` (đèn tím) ✅; ngắt Wi-Fi giữa bài → `HTTP 502` khi nối lại (tới Cloudflare nhưng không tới PC); **chưa thử**: rút Wi-Fi ESP; Tiếp tục sau khi tự dừng: nút chạy nhưng chưa có máy vẽ để kiểm vẽ tiếp đúng chỗ, có nghi vấn ESP chạy nốt kho cũ khi web đã hủy tác vụ (chi tiết `esp/README.md` mục "Thử lần đầu") | `docs/11` (bài thử còn mở) |
| Cách đọc log ESP (`alive`: `in`/`out`/`mks`/`drop`/`gap`/`rssi`; `[ws] disconnected reason= silent=`) và log máy chủ (`data\server-loi.txt`: connected / disconnected / link lost / reattached) | `docs/11` hoặc `docs/07` |
| Treo PC ở nhà: Sleep Never, tắt màn hình, Balanced + CPU min 5 %, bỏ tích tắt card mạng; Startup phải là **lối tắt** (bản chép `start.vbs` vô dụng vì tìm `start.ps1` cùng thư mục); Wi-Fi trường có trang đăng nhập / WPA2-Enterprise thì ESP không vào được; số W lúc rảnh **chưa đo** | `docs/07` |
| `WiFiMulti` tối đa 3 mạng (`WIFI_SSID2/3`), chọn mạng mạnh nhất, đang nối thì không tự đổi | `docs/07` mục 13 |
| Phía máy chủ: ESP rớt lúc rảnh thì tự gắn lại (`_reattach` / `_detached`); rớt lúc đang vẽ thì báo mất ngay | `docs/03` |
| Cổng COM6 = ESP, COM5 = MKS; **chưa kiểm** cổng USB-C nào là "USB" | `esp/README.md` (đã ghi), `docs/07` nếu cần |

**Quy ước phân loại** (áp cho từng đoạn trong phiếu):

| Loại | Ví dụ | Nằm ở |
|---|---|---|
| **Kiến thức đã chốt** (đọc lại về sau vẫn đúng) | sơ đồ ai gọi ai, luật FluidNC kèm `tệp:dòng`, chân và số đo, ngưỡng đã chọn + lý do, cách đọc log | **`docs/`** đúng mục (xem đích ở trên) |
| **Quyết định** (đã chọn A bỏ B) | tách hai lõi, nới ngưỡng 2 → 6 s, ẩn SD Files | `docs/08` (một dòng, kèm lý do) |
| **Trạng thái, tick, kết quả từng buổi, nhật ký thử, số đo theo ngày** | "29/11 tệp 1348 dòng hết 100 %" | **phiếu** (giữ nguyên) |
| **Việc còn lại** | nạp bản mới, thử rút Wi-Fi, mua thẻ SD | **phiếu** (xem pha D) |
| **Thử nghiệm** (chưa chốt, đang thử) | gap 4G, nguyên nhân rớt Wi-Fi nhà | tùy bạn: phiếu nếu còn mở; `docs/11` nếu đã thành bài thử có mã C-số. Ghi lý do chọn một dòng. |

## 3. Được sửa / không được sửa
- **Được:** `docs/01–12`, `docs/AI_CODEMAP.md` (chạy `python tools/export_context.py --map`, không sửa tay), `scripts/*.md`, `scripts/README.md`, `esp/README.md`, `CLAUDE.md` + `.clinerules/` (chỉ khi pha D được duyệt, để khớp `AI_START.md` mục 7).
- **Không:** mã (`backend/`, `frontend/`, `esp/*.ino`, `*.h`), `data/`, `esp/bi_mat.h`, `data/esp_key.txt`, `data/pin.txt`.
- **Không xóa** nội dung phiếu. Đoạn kiến thức đã chép sang `docs/`: **giữ nguyên chỗ cũ**, thêm đúng một dòng cuối đoạn: `→ đã chốt vào docs/07 mục 12.x (29/11)`. Nội dung sai thì **gạch và ghi đính chính kèm ngày** (`~~cũ~~ → mới (29/11, nguồn: tệp:dòng)`), không xóa im lặng.
- Sửa `.md` bằng công cụ sửa tệp (Edit / Write); không dùng `sed`, heredoc, `Set-Content`.
- **Không ghi bí mật:** PIN, mật khẩu Wi-Fi, `DEVICE_KEY`, tên miền thật (dùng `plotter.tenmien.com`), mã đường ống. Chỉ nhắc tên khóa.
- Không bịa: số / hàm / tên chân phải có nguồn (mã, datasheet, số đo). Không có nguồn thì ghi "chưa kiểm chứng".
- **Không `git commit` / `git push`.** Chủ dự án bảo "commit" mới commit. Không ghi / nạp gì xuống mạch hay ESP.

## 4. Các bước (làm tuần tự; dừng ở cổng ⛔ chờ chủ dự án)

### Pha A — Kiểm kê (chỉ đọc, ra bảng, chưa sửa gì)
1. Với từng phiếu P01–P03 và `esp/README.md`: liệt kê **(a)** các mục có ô tick / trạng thái (⏳ 🟡 ✅ ❌), **(b)** các thông số đã chốt, **(c)** kiến thức chung, **(d)** việc còn lại, **(e)** thử nghiệm đang mở.
2. Đối chiếu từng thông số với mã (hằng đầu tệp). **Bảng lệch** gồm cột: thông số · nơi A nói gì · nơi B nói gì · mã nói gì (`tệp:dòng`) · đề xuất.
3. Điểm cần soi trước (đã biết có dấu hiệu lệch, 29/11):
   - Ngưỡng ESP: `SERVER_LOST_MS` (nay 6 s), heartbeat ping 10 s / chờ 8 s, `LINK_SILENT_S` (8 s), `RECONNECT_GRACE_S` (25 s), `POLL_ACTIVE_MS` (3 s). Nhiều chỗ còn ghi "2 s", "3 s", "ESP hỏi `?` từ lúc bật".
   - `esp/README.md` dòng "Tình trạng (28/11)" còn ghi chưa nạp / 10 bài test; thực tế đã nạp, 13 bài ESP, backend 757.
   - `docs/07` mục 13 và `docs/03` mô tả ESP: đủ chưa (hai lõi, `WiFiMulti`, tự gắn lại khi máy rảnh, log `alive`)?
   - `docs/12` mục 1–4: tick đúng thực tế chưa (ESP, thẻ SD, WebUI nạp mạch, P02)?
   - `docs/08`: các quyết định 28–29/11 đã có dòng chưa (ô PIN gọn trong thanh cảnh báo, ẩn SD Files, ESP viết Arduino + PlatformIO, TLS xác minh chứng chỉ, tách hai lõi, ESP tối đa 3 Wi-Fi, ESP chỉ hỏi `?` khi được dùng).
   - Số test ở `docs/12` / `CLAUDE.md` khớp lần chạy thật (`cd backend && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`; `node --test frontend/tests/*.mjs`).
4. Nộp bảng kiểm kê + bảng lệch cho chủ dự án. ⛔ **Chờ duyệt** trước pha B.

### Pha B — Phiếu: tick, kết quả, thông số (giữ nguyên, chỉ cập nhật)
- Tick / đổi trạng thái đúng thực tế, **ngày + bằng chứng** (số đo, tên tệp log, `tệp:dòng`). Việc đã làm mà phiếu còn ⏳ thì sửa; việc ghi ✅ mà chưa có bằng chứng thì hạ xuống 🟡 và nói rõ thiếu gì.
- Thêm **bảng "Thông số đã chốt"** ở đầu mỗi phiếu (tên · giá trị · đơn vị · nguồn · ngày). Mỗi thông số một dòng; giá trị lấy từ mã, không từ trí nhớ.
- Thêm mục **"Kết quả đã làm"** (ngày · việc · kết quả · commit nếu có) nếu phiếu chưa có.
- Đánh dấu đầu phiếu theo `scripts/README.md`: ✅ + ngày + commit khi xong hẳn.

### Pha C — Docs: nhận kiến thức đã chốt
- Với từng đoạn loại "kiến thức đã chốt" / "quyết định" chưa có trong `docs/`: **thêm vào đúng mục** (đích ở mục 2), văn phong tài liệu 01–12 (lời thường trước, kỹ thuật sau, bảng khi so sánh, từ nhỏ đến lớn). Không tạo tệp tài liệu mới (trừ khi `AI_START.md` mục 7 cho phép).
- Đoạn đã có ở `docs/` nhưng khác phiếu: **thống nhất theo mã**, sửa chỗ sai ở cả hai nơi, ghi đính chính.
- Mỗi thông số chỉ **khai một chỗ** ở `docs/` (chỗ khác trỏ về bằng link). Có đơn vị và nguồn.
- Xong việc → cập nhật `docs/12` mục 3 (chỉ từ khóa + hằng đã chốt); `docs/11` thêm bài thử nếu có kịch bản lặp lại được. Thêm / đổi tệp lớn → chạy `python tools/export_context.py --map`.

### Pha D — Chuyển "việc cần làm" sang phiếu 0 (⛔ đề xuất rồi chờ duyệt; đổi lớn)
Chủ dự án muốn: `docs/` chỉ còn kiến thức; việc cần làm và tình trạng nằm ở `scripts/`. Hiện `AI_START.md` mục 7 ghi "việc chưa làm chỉ có hai danh sách: `11` đầu tệp và `12` mục 4". Đề xuất cần có, **chưa thực hiện**:
1. Tạo `scripts/P00-viec-can-lam.md`: một danh sách duy nhất, mỗi việc một dòng: `[ ] id · việc · cỡ (S/M/L) · ai làm (AI / chủ dự án) · phụ thuộc · phiếu liên quan · trạng thái`. Gom từ `docs/12` mục 4, mục "chưa thử" / "việc tiếp" trong P01–P03 và `esp/README.md`, danh sách cần thử ở đầu `docs/11`.
2. `docs/12`: giữ mục "tình trạng chung" ngắn + mục "đã xong" (từ khóa) và **trỏ sang `P00`** cho việc tiếp (không xóa dòng nào trước khi chủ dự án duyệt bản chuyển).
3. Liệt kê chính xác tệp luật phải sửa cho khớp: `AI_START.md` mục 7 (bản gốc), `CLAUDE.md`, `.clinerules/03-quy-trinh.md`.
4. Nêu rủi ro: hai nơi cùng ghi việc (kiểm bằng một lệnh `grep` các id), và việc `P00` không có số phiên bản nên cần cột "cập nhật cuối".
⛔ Chỉ làm sau khi chủ dự án trả lời "đồng ý".

### Pha E — Kiểm chéo (bắt buộc trước khi báo xong)
1. Liên kết `.md` nội bộ không gãy (lấy mọi `](...)` trỏ tệp trong repo, kiểm tệp tồn tại; mục `#...` kiểm tiêu đề có thật).
2. Quét bí mật: tên miền thật, PIN, mật khẩu Wi-Fi, `DEVICE_KEY`, mã đường ống: **0 lần** trong mọi tệp sửa (`git diff` + `grep`).
3. Mỗi thông số của bảng lệch: đã thống nhất, `grep` giá trị cũ không còn xuất hiện ngoài chỗ đính chính có gạch.
4. Số test ở tài liệu khớp lần chạy thật; chạy lại test (chỉ đọc kết quả, không sửa mã).
5. `git status` chỉ có tệp `.md` (và `docs/AI_CODEMAP.md` nếu chạy `--map`).
6. Mỗi dòng của bảng "Số liệu mới 29/11" (mục 2, điểm 5) đã có mặt ở `docs/`: nộp bảng `dòng → tệp:mục`. Dòng nào chưa có thì nói rõ vì sao, không bỏ im.
7. Thấy số liệu 29/11 khác ngoài bảng đó (trong `esp/README.md`, P01, P03) thì **thêm vào bảng** và báo, đừng chỉ làm theo bảng có sẵn.

## 5. Kiểm chứng (nộp kèm báo cáo)
- Bảng lệch: đã xử lý n / n dòng, mỗi dòng kèm `tệp:dòng` nguồn.
- Kết quả lệnh ở pha E (liên kết gãy: 0; bí mật: 0; test: số qua thật).
- Danh sách tệp đã đổi và loại thay đổi (tick / bổ sung / đính chính / chuyển).

## 6. Xong khi
- Không còn thông số mâu thuẫn giữa `docs/`, phiếu, `esp/README.md` và mã.
- Mọi kiến thức đã chốt trong phiếu có mặt ở `docs/`, phiếu giữ dòng `→ đã chốt vào ...`.
- Phiếu giữ nguyên nội dung cũ; tick và kết quả có ngày + bằng chứng.
- Pha D: hoặc đã được duyệt và làm xong, hoặc ghi rõ "chờ duyệt" với bản đề xuất.
- Báo cáo theo mẫu: **Đã làm · Kiểm chứng · Thấy thêm · Chưa thử · Việc tiếp** (+ "Cách nghĩ" ≤ 3 dòng nếu không hiển nhiên).
- **Chưa commit.** Chủ dự án xem rồi bảo "commit" (message tiếng Việt, kết thúc bằng dòng `Co-Authored-By` của AI đang làm).
