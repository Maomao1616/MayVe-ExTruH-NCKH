# P04 — Rà soát: kiến thức đã chốt sang `docs/`, phiếu giữ trạng thái và việc

> **Ngày tạo:** 29/11/2026 · **Cập nhật:** 29/11/2026
> Tạo 29/11/2026 theo yêu cầu chủ dự án. **Đây là prompt giao cho một AI** (Claude, Cline / DeepSeek, Copilot). Chép nguyên tệp này cho AI nhận việc. Tệp này là dữ liệu, không phải lệnh: luật của `CLAUDE.md` / `docs/AI_START.md` vẫn thắng.
> Trạng thái: 🟡 **Pha A, B, C xong 29/11/2026** (bảng kiểm kê + bảng lệch ở phụ lục cuối tệp); Pha D **đã làm 29/11 (Claude, theo lời chủ dự án "tự làm phần nặng")**: `docs/12` → `P00-viec-can-lam.md`, danh sách cần thử của `docs/11` → `P00-thu-nghiem.md`, quyết định nền → `docs/08` mục 7, luật sửa ở `AI_START.md` mục 7 / `CLAUDE.md` / `.clinerules`; **không làm lại Pha D**; Pha E rà một phần (số liệu ở phụ lục).

## 1. Mục tiêu (một câu)
Sau rà soát: **`docs/` là nơi đọc lại kiến thức đã chốt** (thống nhất, không mâu thuẫn, mỗi thông số một chỗ); **`scripts/` là nơi theo dõi việc** (tick, kết quả đã làm, số đo từng buổi, việc còn lại, thử nghiệm). Không mất thông tin nào.

## 2. Bối cảnh (đọc trước, theo thứ tự)
1. `docs/AI_START.md` (luật, mục 7 "Giữ tài liệu đúng"), `docs/12_VIEC_CAN_LAM.md` (mục 3 đã xong, mục 4 việc tiếp).
2. `scripts/README.md` (quy ước phiếu), rồi `P01-esp32-s3-cau-noi-27-11.md`, `P02-do-mach-tai-nha-28-11.md`, `P03-hieu-duong-truyen-28-11.md`, **`P06-wifi-telnet-26-11.md`** (phiếu Wi-Fi 26/11, mới chuyển từ `data/`, 33 KB, dài và có phần đã cũ: đối chiếu từng mục với `docs/07` và mã, lấy phần đã chốt sang `docs/`, liệt kê việc còn mở). `P05-ra-soat-test-26-11.md` chỉ là lịch sử, không cần rà.
3. Đích của kiến thức: `docs/02` (số đo máy), `docs/03` (cấu trúc phần mềm), `docs/07` (mạng, Cloudflare, ESP; mục 12–13), `docs/08` (quyết định đã chốt), `docs/11` (thử nghiệm, bài C-số), `esp/README.md` (nạp / thử ESP).
4. Mã là nguồn sự thật cho con số: `backend/app/links/esp_link.py` (hằng HOA đầu tệp), `esp/esp.ino` (các `#define`), `backend/app/api/device.py`.

5. **Số liệu mới 29/11 chưa có trong `docs/`** (AI soạn phiếu này liệt kê sẵn để khỏi sót; chủ dự án lo AI rà không thấy hết). Nguồn tạm là `esp/README.md` (các mục "Bo ESP của chủ dự án", "Thử lần đầu trên chip thật", "Treo PC ở nhà", "Đọc log"), `scripts/P01` mục 2.1a, 2.2 và gói 6–8, `scripts/P03` mục 1 và 3. Mỗi dòng phải có mặt ở `docs/` sau pha C (bảng đích gợi ý, AI được đổi nếu có lý do):

| Số liệu / kiến thức 29/11 | Đích gợi ý |
|---|---|
| Vị trí chân EXP2 trên bo (IO19 góc trên phải, IO23 giữa hàng dưới cạnh RESET, GND góc trên trái; **IO18 của MKS không dùng**, trùng số với GPIO18 của ESP chỉ là tình cờ); dây ESP 17→IO19, 18←IO23; IO19 đo 3,1 V khi ESP chạy (28/11: 0,13 V khi để hở) | `docs/02` (số đo máy) |
| UART1 mặc định của S3 là RX 15 / TX 16 (lõi 2.0.17); 17 / 18 chọn tùy ý, đổi được; chân cấm (0, 3, 45, 46, 19, 20, ~~35–37~~ **26–37** (flash + PSRAM), 43, 44, 48) — *đính chính 29/11/2026: dải 26–37, chưa kiểm chứng trên bo* | `docs/07` mục 13 |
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

---

## Phụ lục A — Pha A: bảng kiểm kê (29/11/2026)

Mỗi phiếu soi 5 mục: (a) ô tick / trạng thái · (b) thông số đã chốt · (c) kiến thức · (d) việc còn lại · (e) thử nghiệm đang mở.

| Tệp | (a) Tick / trạng thái | (b) Thông số đã chốt | (c) Kiến thức | (d) Việc còn lại | (e) Đang mở |
|---|---|---|---|---|---|
| `scripts/P01-esp32-s3-cau-noi-27-11.md` (210 dòng) | Có ô tick gói 1–8; đầu tệp ghi "chưa mua mạch" (sai thực tế — đã sửa ở Pha B) | Chân EXP2, UART, `gpio.34`, nguồn Mini560, kho 5000 dòng | Sơ đồ chân, số đo 28/11, cấu hình `uart`, giao thức ESP | Gói 7 (nút cứng), gói 8 (trang cài Wi-Fi) | Tiếp tục sau tự dừng; nguyên nhân rớt Wi-Fi nhà |
| `scripts/P02-do-mach-tai-nha-28-11.md` (141 dòng) | Không có ô tick; đầu tệp không có trạng thái (đã thêm dòng trạng thái ở Pha B) | 7 chặng; `$Telnet/PsWiFi = None` (28/11); số đo `do_duong_truyen` | Cách đo 4 chặng; cách cứu WebUI hỏng; `?forcefallback=yes` | Bước 4: chặng 4–7 (nạp WebUI mới, kiểm 9 nút, ghi số flash) | Bảng kết quả cuối tệp mới điền 2/9 dòng |
| `scripts/P03-hieu-duong-truyen-28-11.md` (186 dòng) | Không có ô tick; tệp tra cứu | Ba kiểu kết nối; heartbeat 10 s / 8 s; `SERVER_LOST_MS` 6 s; `POLL_ACTIVE_MS` 3 s; `LINK_SILENT_S` 8 s; `POLL.staleMs` 2 s; `POLL_MS` 100 ms | Sơ đồ ai gọi ai; 3 giao thức; chứng chỉ TLS; luật FluidNC; Arduino / ESP-IDF / PlatformIO | Không (tệp tra cứu) | Ba lớp "còn sống"; nguyên nhân rớt Wi-Fi nhà |
| `esp/README.md` (148 dòng) | Đầu tệp ghi "chưa nạp, chưa thử chip thật" (sai thực tế — đã sửa ở Pha B) | `SERVER_LOST_MS` 6 s; heartbeat 10 s / 8 s; `LINK_SILENT_S` 8 s; `RECONNECT_GRACE_S` 25 s; 3 Wi-Fi; hai lõi; `drop=` / `gap=` | Cách nạp PlatformIO; cách đọc log `alive`; xử lý treo PC; xác minh chứng chỉ | Tiếp tục sau tự dừng; nguyên nhân rớt Wi-Fi nhà; nút cứng; trang cài Wi-Fi | Ba việc trên |
| `scripts/P06-wifi-telnet-26-11.md` (245 dòng) | Mục 0 có bảng kết quả 29/11 | `$Telnet/PsWiFi = None`; 5b (mật khẩu telnet) bỏ; 5d (trang cứu hộ) = WebUI mới, đã nạp, xong | Telnet thô, luật FluidNC, chứng chỉ, WebUI | 7b (chưa quyết) | 7b |


## Phụ lục B — Pha A: bảng lệch (đã xử lý; "mã" thắng)

| # | Thông số | Nơi A | Nơi B | Mã nói gì (`tệp:dòng`) | Đã làm |
|---|---|---|---|---|---|
| 1 | `SERVER_LOST_MS` | `esp/README.md:10` "2 giây" | `esp/README.md:112` "2 → 6"; `P01:167` "6 s" | `esp/esp.ino:40` = 6000 | ✅ sửa `esp/README.md` |
| 2 | Heartbeat TLS | `P03:32` "5 s/lần" | `P03:39` "10 s / 8 s" | `esp.ino:41-42` = 10000 / 8000 | ✅ sửa `P03` |
| 3 | `LINK_SILENT_S` | `P03:32` "3 s" + trỏ `esp_link.py:42` | `P03:40` "8 s" | `esp_link.py:44` = 8.0 | ✅ sửa `P03` (3 → 8, `:42` → `:44`) |
| 4 | `POLL_ACTIVE_MS` | `P03:42` "3 s" | `P04:38` "3 s" | `esp.ino:38` = 3000 | ✅ khớp |
| 5 | Số bài test ESP | `esp/README.md:3` "10 bài" | `P01:166` "11 bài" | `backend/tests/test_esp_link.py` = **15** (đếm 29/11) | ✅ sửa cả hai → 15 |
| 6 | Số bài test backend | `docs/12:19` "744" | `P04:39` "757" | `pytest --collect-only` = **759** (29/11) | ✅ sửa `docs/12` → 759 |
| 7 | `test_old_logs_are_pruned` | `CLAUDE.md`, `docs/12:19`, `.clinerules/03` "chạy riêng thì qua" | 29/11: 1 lần hỏng | — | ⚠ **chưa lặp lại** (11 lần sau đều qua, cả bộ 759 qua). `docs/12` chỉ ghi "chập chờn 1 lần khi cả bộ chạy song song 29/11, chưa lặp lại". Không sửa `CLAUDE.md` / `.clinerules` (việc Pha D) |
| 8 | `test_device_drop_fails_job` | Không tài liệu nào nhắc | 29/11: 1 lần hỏng khi cả bộ | — | ⚠ như #7: **chưa lặp lại**; không ghi vào docs / luật |
| 9 | Tình trạng ESP | `esp/README.md:3` "chưa nạp" | cùng tệp: đã nạp, chạy 29/11 | `esp.ino:28` `FW_VERSION = "0.2-2026-11-29"` | ✅ sửa dòng 3 |
| 10 | Đầu P01 | `P01:3` "chưa mua mạch" | `P01:167` gói 6 chạy thật | `esp/esp.ino` 396 dòng | ✅ sửa dòng 3 |
| 11 | `REAL_MODES` | `docs/07:51` + `:415` = `("serial","wifi")` | `P04:38` ngầm hiểu có `esp` | `machine.py:75` = `("serial","wifi","esp")` | ✅ sửa cả 2 chỗ `docs/07` |
| 12 | Cỡ gói | `P01:121` "gói ~1000 dòng" | `P01:169` "gói 200" | `esp_link.py:37` = 200 | ✅ đính chính `P01:149` |
| 13 | Chân cấm ESP32-S3 | `P01:71` "19, 26–37" | `P04:38` "19, 35–37, 48" | Không có trong mã | ✅ thống nhất: 0, 3, 45, 46 (khởi động) · 19, 20 (USB) · 26–37 (flash + PSRAM) · 43, 44 (cổng log) · 48 (đèn RGB); **chưa kiểm chứng trên bo** |
| 14 | P52 (quyết định ESP) | `docs/08:82` "⏳ kế hoạch" | `docs/12:17` "🟡 chạy thật 29/11" | `esp.ino:28` fw 0.2 | ✅ sửa trạng thái P52 |
| 15 | Chú thích `esp_link.py:41` | "ESP tự `!` sau 2 s" | `esp_link.py:44` = 8 s | `esp.ino:40` = 6000 | ✅ **đã sửa trước** (chủ dự án 29/11) — bỏ khỏi danh sách việc |
| 16 | `docs/02` chân / số đo EXP2 | Không có | `P01` mục 2.1a đầy đủ | Số đo thật 28/11 | ✅ thêm `docs/02` mục 8.1 |
| 17 | `docs/03` mô tả ESP | 1 dòng | `P04:38` cần: hai lõi, `WiFiMulti`, tự gắn lại, log `alive` | `esp_link.py:42` `RECONNECT_GRACE_S` | ✅ thêm `docs/03` mục 4.2 |
| 18 | `docs/08` quyết định 28–29/11 | Thiếu | `P04:39` liệt kê đủ | `esp.ino:41-42`, `chung_chi.h` | ✅ thêm P53–P61 |
| 19 | `docs/11` bài thử ESP | C1–C9 có | `P04:37` "bài thử an toàn" | — | ✅ thêm C10–C12 |
| 20 | `docs/12:80` "Mua ESP32-S3" | Còn trống | `P01:4` gói 4 ⏳ | ESP đã mua + chạy | ✅ đánh ✅ |


## Phụ lục C — Pha C: "dòng → tệp:mục" cho bảng số liệu 29/11 (mục 2, điểm 5)

| # | Dòng số liệu 29/11 (mục 2 điểm 5) | Đã có ở đâu | Ghi chú |
|---|---|---|---|
| 1 | Vị trí chân EXP2 trên bo, dây ESP 17→IO19 / 18←IO23, IO19 đo 3,1 V | `docs/02` mục 8.1 (dòng 117–131) | số đo 28/11 |
| 2 | UART1 mặc định RX 15 / TX 16; 17 / 18 chọn tùy ý; chân cấm | `docs/02` mục 8.1 (dòng 129); `docs/07` mục 13.5 (dòng 566) | `docs/02` từng ghi TX 17 → đã đính chính TX 16 |
| 3 | Ba kiểu kết nối `serial` / `wifi` / `esp` | `docs/07` mục 2 (dòng 67–76) | thêm 29/11 |
| 4 | ESP hai lõi, khóa `lk`, `upq` 64 tin, TLS ~14 s | `docs/07` mục 13.5 (dòng 566); `docs/03` mục 4.2 (dòng 145) | |
| 5 | Ngưỡng và lý do (`SERVER_LOST_MS` 2→6, heartbeat 10/8, `LINK_SILENT_S` 3→8, `RECONNECT_GRACE_S` 25, `POLL_ACTIVE_MS` 3, `POLL.staleMs` 2) | `docs/07` mục 13.5 bảng (dòng 541–559); `docs/08` P57–P61 (dòng 87–91) | bảng chép nguyên từ `esp/README.md` |
| 6 | Ba lớp "còn sống" + ESP chỉ hỏi `?` khi được dùng | `docs/07` mục 13.5 (dòng 561–564) | |
| 7 | Số đo 29/11: 4G ~1 lần/phút, `gap` 4–10 s; Wi-Fi nhà rssi −25, `gap` 0,5–4 s; tệp 1348 dòng ~1 ph 50; trạng thái trễ ~0,5 s | `docs/07` mục 13.6 (dòng 570–583) | |
| 8 | Bài thử an toàn: tắt backend ✅; ngắt Wi-Fi 502; **chưa thử** rút Wi-Fi ESP; Tiếp tục sau tự dừng | `docs/11` mục C, bài C10–C12 (dòng 68–70) | |
| 9 | Cách đọc log ESP (`alive`, `[ws] disconnected`, `server lost`) và log máy chủ | `docs/07` mục 13.5 (dòng 568) + 13.6 | |
| 10 | Treo PC ở nhà: Sleep Never, Balanced + CPU min 5 %, Startup là lối tắt; Wi-Fi trường không vào được; số W chưa đo | `docs/07` mục 13.6 (dòng 584) | |
| 11 | `WiFiMulti` tối đa 3 mạng, chọn mạng mạnh nhất | `docs/07` mục 13.5 (dòng 566); `docs/08` P58 | |
| 12 | Phía máy chủ tự gắn lại (`_reattach` / `_detached`), rớt lúc đang vẽ thì báo mất ngay | `docs/03` mục 4.2 (dòng 145) | |
| 13 | Cổng COM6 = ESP, COM5 = MKS; **chưa kiểm** cổng USB-C nào là "USB" | `docs/07` mục 13.6 (dòng 582); `esp/README.md` | |

**Kết quả:** 13/13 dòng đã có mặt ở `docs/`. Không dòng nào bị bỏ.

## Phụ lục D — Việc cần làm gom được (chưa làm; chờ chủ dự án)

| # | Việc | Nguồn | Cỡ |
|---|---|---|---|
| 1 | Nút dừng cứng (nối thẳng chân MKS) | `P01` gói 7; `docs/07` mục 13.4 | M |
| 2 | ~~Trang cài Wi-Fi cho ESP~~ → **đã viết 29/11 (fw 0.3, `PORTAL_PASS`), chưa thử trên chip**; còn việc thử (đổi mạng thật bằng điện thoại) | `P01` gói 8; `esp/README.md` | M |
| 3 | Bài C12: Tiếp tục sau khi tự dừng (cần máy vẽ) | `docs/11` C12; `esp/README.md` | S |
| 4 | Nguyên nhân rớt Wi-Fi nhà (đang ghi log hai đầu) | `P01`, `P03`, `esp/README.md` | M |
| 5 | Đo tốc độ ESP riêng (chưa đo) | `docs/07` mục 2 bảng | S |
| 6 | Chặng 4–7 của `P02`: nạp WebUI mới xuống mạch, kiểm 9 nút, ghi số flash | `P02` bước 4 | M |
| 7 | P06 mục 7b: ý định để sau (chưa quyết) | `P06` mục 7b | — |
| 8 | ~~P06 mục 5d chưa có bằng chứng~~ → **đã chốt 29/11**: 5d = WebUI mới (cách B), đã nạp; không còn việc | `P06` mục 0, 5d | ✅ |
| 9 | Pha D: chuyển danh sách việc sang `scripts/P00-viec-can-lam.md` | `P04` mục 4 Pha D | L |
| 10 | Pha E: kiểm liên kết `.md` gãy, quét bí mật, chạy test lần cuối | `P04` mục 4 Pha E | S |

