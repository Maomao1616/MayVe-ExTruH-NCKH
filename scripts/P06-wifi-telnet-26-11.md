# Phiếu 26/11/2026: laptop là máy chính, nối mạch MKS qua Wi-Fi (telnet)

> **Ngày tạo:** 26/11/2026 (vào scripts 29/11) · **Cập nhật:** 29/11/2026
> 🟡 **Chuyển từ `data/phieu-26-11-wifi.md` sang `scripts/` ngày 29/11** để lên Git. Nội dung bên dưới giữ nguyên (câu "nằm trong `data\`", "chưa sửa docs" là của ngày 26/11, nay đã cũ).
> **Tình trạng 29/11 (đối chiếu, chưa rà từng dòng):** telnet đã chạy và đo (USB 9,0 ms, telnet 16,3 ms, 28/11: [P02](P02-do-mach-tai-nha-28-11.md), [P03](P03-hieu-duong-truyen-28-11.md) mục 5); `telnet_link.py` và kết nối `wifi` có; kiến thức mạng đã chép sang `docs/07` mục 11–12. **Còn mở:** mục 7b (ý để sau); mục 4 việc 2 và 5b đã bỏ; 5d xong (= WebUI mới, cách B, đã nạp; mục 0).
> **Quyết định của chủ dự án 29/11 cho các mục còn mở:** mục 4 việc 2 (đổi `$AP/Password`) **bỏ, không cần** (mạng điểm phát chỉ chủ dự án dùng, chính chủ cũng không nhớ mật khẩu); mục 5b (mật khẩu telnet bằng sửa firmware) **bỏ, không cần** (mạng của nhóm đã bảo mật thường); mục 5d (trang cứu hộ riêng) **đã xong**: chủ dự án xác nhận 29/11 "trang cứu hộ" chính là WebUI mới (cách B, chỉ sửa giao diện WebUI gốc), đã nạp xuống mạch (xem mục 0); mục 7b (ý để sau) **chủ dự án chưa quyết**, giữ nguyên là việc để sau.
> **Phiếu duy nhất** cho mọi việc về ý tưởng ngày 26/11 (Claude + DeepSeek cùng ghi vào đây).
> ~~**Chưa sửa docs 01–13 theo ý này** (chủ dự án dặn, 26/11): khi chốt xong mới chép sang docs (mục 7).~~ → **29/11: phần đã chốt đã chép sang `docs/07` mục 11–12** (việc 7 của mục 4 vẫn còn phần 09/08/11 — xem `docs/12`).

## 0. Kết quả đã làm (đối chiếu 29/11/2026)

| Ngày | Việc | Kết quả | Bằng chứng |
|---|---|---|---|
| 26/11 | Telnet + kiểu kết nối `wifi` trong backend | Xong, có test mạch giả | commit `3962d63` |
| 27/11 | Rà mã Wi-Fi: lọc chuỗi telnet, báo mất kết nối một lần | Xong; test lên 23 bài | `docs/07` mục 11.4 |
| 28/11 | Đo đường truyền thật: USB 9,0 ms · telnet 16,3 ms · Cloudflare 129 ms | Xong | [P02](P02-do-mach-tai-nha-28-11.md) mục 0 |
| 28/11 | `tools/do_duong_truyen.py` | Xong | `docs/07` mục 11.6 |
| 29/11 | Ẩn khối SD Files trong WebUI; ô PIN gọn; bộ nhớ mạch (flash) | Xong | commit `fbb8202`, `27c1b95` |
| 29/11 | Quyết định 4 mục còn mở (dòng ngay trên) | 2 bỏ, 1 xong, 1 chưa quyết | mục 0 tệp này |

**Mục 5d (trang cứu hộ) — bằng chứng:** chủ dự án nói đã xong 29/11. AI tìm 29/11: `git log --grep "cứu hộ"` không có commit; không có thư mục / tệp trang cứu hộ trong repo (đã tìm `*.md`, `*.gz`, thư mục con); `webui/index.html.gz` là **bản WebUI gốc đã sửa giao diện** (cách B, `docs/07` mục 12.4), không phải trang cứu hộ riêng. → **Chốt 29/11 (chủ dự án trả lời):** "trang cứu hộ" chính là **WebUI mới (cách B, chỉ sửa giao diện WebUI gốc), đã nạp xuống mạch**. Không có trang riêng nào khác. Bằng chứng trong repo: `webui/` (mã nguồn + `index.html.gz`), commit `d5be5b8`, `fe6719b`, `fbfdd81`. **5d = xong.**

## 1. Đã chốt (chủ dự án)
- Tạm bỏ MiniPC; laptop là máy chính (i5 đời 11–12, 16 GB, không card rời; tên CPU ghi sau).
- Làm **Wi-Fi trước**; cam cố định trên khung sau; cam trên bút để cuối; cảm biến (dòng, rung) tạm hoãn.
- Wi-Fi là **thêm một lựa chọn kết nối**, giữ USB.
- Mạch vào điểm phát 4G của điện thoại chủ dự án, chế độ `STA>AP` (không vào được thì tự phát mạng `FluidNC`).
- **Laptop tìm được mạch bằng `fluidnc.local`** khi cùng mạng (chủ dự án thử 26/11).
- Mất sóng: 3 giây không có dữ liệu thì coi là đứt (`LINK_SILENT_S`).
- Giao diện ↔ laptop giữ HTTP + SSE (docs/09 A6), không đổi WebSocket.
- Backend gửi G-code **từng dòng, chờ `ok`** (`services/job.py`); mạch không chạy tệp từ bộ nhớ, không cần thẻ SD.
- **Không sửa firmware FluidNC.** Không thay WebUI của FluidNC bằng giao diện của mình (mục 5).
- Đo tốc độ: chủ dự án làm sau.

## 2. Đọc mã FluidNC (`D:\FluidNC-4.1.1`, chỉ đọc; thư mục không có Git nên chưa chắc giống hệt bản trên mạch)
| Điều | Mã nói | Tệp |
|---|---|---|
| Telnet | Mặc định bật, cổng 23 (`$Telnet/Enable`, `$Telnet/Port`) | `src/WebUI/TelnetServer.cpp` |
| Nhận gì | TCP thô: G-code + ký tự tức thời (`?` `!` `~` Ctrl-X); chỉ bỏ các chuỗi điều khiển telnet bắt đầu bằng byte 0xFF | `TelnetClient.cpp` 279–320 |
| Mật khẩu | **Không có**; số máy nối cùng lúc = trần mặc định của thư viện ESP32 (dòng giới hạn 2 bị tắt; con số chưa kiểm chứng) | `TelnetClient.cpp`, `TelnetServer.cpp` 35 |
| Mất kết nối | Chỉ xóa kênh; **không tạm dừng, không nâng bút**; chạy hết ~15 lệnh đã nhận rồi đứng | `TelnetClient::closeOnDisconnectLocked` |
| Mạng dự phòng | `FluidNC`, IP `192.168.0.1`, **mật khẩu mặc định `12345678`** (`$AP/Password`) | `WifiConfig.cpp` 681–683 (mạng dự phòng), 35–42 (chế độ `STA>AP`) |
| Tiết kiệm điện Wi-Fi | `$WiFi/PsMode` mặc định `None` (phản hồi nhanh nhất) | `esp32/WifiImpl.cpp` 98 |
| Tên / IP | `$Hostname` = `fluidnc` (mDNS `fluidnc.local`); xem IP: `$System/IP` | `NetSettings.cpp` 76, `WifiConfig.cpp` 709 |
| Bộ nhớ tệp của mạch (bản 4 MB) | 192 KB (`min_littlefs.csv`): chứa `config.yaml` + WebUI `index.html.gz` (~110 KB) | `min_littlefs.csv` |

Telnet hay WebSocket: cả hai đều chạy trên TCP nên **độ ổn định như nhau**. Chọn telnet vì đơn giản (không cần thư viện, không đóng gói khung); WebSocket của FluidNC dành cho trang WebUI trong trình duyệt.

→ đã chốt vào `docs/07` mục 11.2 (29/11/2026).

## 3. Đã làm (Claude, 26/11) — đã commit `3962d63` (26/11, cùng ngày), chưa thử mạch thật
| Tệp | Thay đổi |
|---|---|
| `backend/app/links/telnet_link.py` (mới) | `TelnetLink(BaseLink)`, `kind="wifi"`; `CONNECT_TIMEOUT_S=5`, `LINK_SILENT_S=3`, `READ_WAIT_S=0.5`; `TCP_NODELAY`, `SO_KEEPALIVE`; im lặng / đóng / lỗi → `_emit_closed("Wi-Fi: ...")` |
| `backend/app/services/machine.py` | `connect(..., host, tcp_port)`, `mode="wifi"`; `_info` thêm `host`, `tcp_port`. **Sửa an toàn:** hằng `REAL_MODES = ("serial", "wifi")` thay 6 chỗ `== "serial"` → khóa chuyển động áp cho cả Wi-Fi |
| `backend/app/api/machine.py` | `ConnectRequest`: `mode` thêm `"wifi"`, `host` (regex `^[A-Za-z0-9.-]+$`, ≤ 253), `tcp_port` 1–65535 |
| `frontend/index.html`, `js/views/settings.js`, `js/core/api.js` | Cài đặt → Kết nối: lựa chọn "Máy thật (Wi-Fi, telnet)", ô địa chỉ (mặc định `fluidnc.local`, nhớ trong `localStorage`), cảnh báo không mật khẩu, kiểm địa chỉ trước khi gửi |
| `frontend/js/views/control.js` | Dải "chỉ đọc" / "đang mở khóa" hiện cho cả Wi-Fi |
| `frontend/locales/vi.json`, `en.json` | 5 khóa: `settings.connection.wifi`, `.host`, `.wifiWarn`, `.wifiHelp`, `.badHost` |
| `backend/tests/test_telnet_link.py` (mới) | 7 bài với mạch giả qua TCP: nối; **Wi-Fi vẫn khóa chuyển động**; chạy trọn tác vụ; mất sóng giữa chừng → dừng + chạy tiếp được; im lặng → báo mất; cổng đóng → lỗi gọn; thiếu host → `bad_request` |
| `backend/tests/test_routes.py` | Thêm kiểm `host` sai / thiếu, `tcp_port` ngoài khoảng |

**Kiểm chứng (26/11):** pytest 651 qua (+1 `test_old_logs_are_pruned` hỏng khi chạy chung, đã biết, chạy riêng qua); node 68 qua; Playwright trên server thử cổng 8765, dữ liệu tạm: Wi-Fi hiện ô địa chỉ, ẩn COM; địa chỉ sai báo lỗi; không có mạch báo "Không thể mở cổng kết nối"; chế độ giả lập vẫn nối / ngắt bình thường.

## 4. Còn phải làm
| # | Việc | Ai | Ghi chú |
|---|---|---|---|
| 1 | Kiểm trên mạch (chỉ đọc): `$WiFi/Mode`, `$Telnet/Enable`, `$Telnet/Port`, `$WiFi/PsMode`, `$System/IP`; `$AP/Password` chỉ trả lời "còn mặc định hay đã đổi" | chủ dự án | |
| 2 | Đổi mật khẩu mạng dự phòng (`$AP/Password`) hoặc đặt `$WiFi/Mode=STA` | chủ dự án | ghi xuống mạch = người bấm |
| 3 | Nối thử qua Wi-Fi, **chỉ xem trạng thái**, không chạy | chủ dự án | khởi động lại phần mềm trước |
| 4 | `tools/do_duong_truyen.py`: gửi 500 lần `$G` (chỉ đọc, chạy được cả khi Alarm), in số dòng/giây, thời gian đi–về (trung vị / 95 % / lớn nhất); `--serial COMx` hoặc `--host fluidnc.local` | Claude | chưa làm |
| 5 | Đo: lượt `$G` USB vs Wi-Fi; tệp 7.6 bút nâng vẽ trên không (mốc USB ~125 dòng/giây, docs/02 F13); tắt điểm phát giữa chừng → ghi số giây báo mất, mạch chạy thêm bao lâu, bút ở đâu | chủ dự án | để sau |
| 6 | Quyết theo số đo: gần bằng USB → dùng; chậm → kế hoạch gửi dồn; hay rớt → chép tệp lên mạch hoặc giữ USB chính | cùng quyết | |
| 7 | Chép sang docs khi đã chốt: 09 (mục O10 mới; O1, O6 tạm hoãn), 02 (số đo), 03 (`telnet_link.py`), 04 (kết nối), 08 + 13 (mạng điện thoại, `fluidnc.local`, cảnh báo telnet), 11 (thứ tự việc, số test); chạy `python tools/export_context.py --map` | Claude | **chưa làm theo dặn** |

Thử mạch rời ở nhà (không động cơ): đo `$G` không cần hết Alarm. Muốn Idle thì nối tắt chân tín hiệu công tắc X, Y xuống GND (công tắc NC) — **xem sơ đồ `D:\FluidNC-4.1.1\MKS DLC32 V2.1_003 SCH.pdf` trước**. Mạch chạy chỉ bằng nguồn USB: chưa kiểm.

## 5. Thay WebUI của FluidNC bằng tab Điều khiển của mình? → Không nên
| | Thực tế |
|---|---|
| Chỗ chứa | Bộ nhớ tệp của mạch 192 KB, đã có `config.yaml` + WebUI ~110 KB. JS lõi + tab Điều khiển của ta ~96 KB chưa nén: nén có thể vừa, nhưng sát |
| Phần khó thật | Tab Điều khiển chỉ là vỏ; khóa chuyển động, PIN, gửi từng dòng, dừng an toàn, chạy tiếp, nhật ký đều nằm ở **backend Python**. Trên mạch không có Python: phải viết lại hết bằng JS chạy trong trình duyệt, nói chuyện WebSocket với FluidNC |
| An toàn | Thêm một cửa điều khiển thứ hai không qua PIN / khóa của backend (giống WebUI hiện nay) |
| Kết luận | Giữ WebUI gốc làm đường cứu hộ (có mật khẩu Wi-Fi), mọi điều khiển đi qua backend trên laptop |

→ đã chốt vào `docs/07` mục 12.3 (29/11/2026).

### 5b. Thêm mật khẩu cho telnet bằng sửa firmware? (hỏi 26/11, chưa quyết)
- FluidNC có sẵn `ENABLE_AUTHENTICATION` (`src/Config.h` dòng 29, tắt sẵn, phải biên dịch lại): chỉ khóa **đọc / ghi cài đặt `$`** theo mức admin / user / guest (`ProcessSettings.cpp` `auth_failed`), **không khóa G-code**; mọi dòng từ telnet chạy ở mức guest (`Protocol.cpp` 204, 361, 550). Chính chú thích trong `Config.h` ghi: mật khẩu truyền dạng chữ thường, chỉ là "lời nhắc", không phải bảo mật thật.
- Muốn telnet đòi mật khẩu thật phải **tự viết thêm** trong `TelnetClient` (dòng đầu phải đúng mật khẩu mới nhận lệnh). Backend làm phần mình dễ: ô mật khẩu ở Cài đặt → Kết nối, nối xong gửi dòng mật khẩu trước. Mật khẩu là bí mật: để ở `data\`, không vào Git / localStorage.
- Nhưng mạch còn **cửa khác không mật khẩu**: WebUI (HTTP cổng 80, WebSocket 81/82). Khóa telnet mà không khóa các cửa đó thì kẻ lạ dùng WebUI. Phải khóa hết, việc lớn dần.
- Đề xuất: khóa thật nằm ở **mật khẩu điểm phát điện thoại** (WPA2, chỉ mình biết) + đổi `$AP/Password`. Sửa firmware để sau, chỉ khi phải dùng mạng chung.

### 5c. Viết lại hẳn WebUI bằng JS hoặc C++? (hỏi 26/11)
- Giao diện web luôn là HTML/JS chạy **trong trình duyệt điện thoại**; mạch chỉ gửi tệp đi. Viết bằng C++ chỉ là phần trả lời phía mạch, không phải giao diện.
- Tài nguyên mạch: tốn chỗ chứa (192 KB), CPU ít. Vấn đề thật: không có laptop thì **ai gửi G-code**? Nếu trang trên điện thoại gửi từng dòng → điện thoại tắt màn / khóa máy là bản vẽ dừng. Muốn chắc phải chép tệp lên mạch cho mạch tự chạy → mất gửi từng dòng, dừng an toàn, chạy tiếp, nhật ký, PIN (đều ở backend Python).
- Kết luận: không làm; giữ laptop + backend là "bộ não", mạch là "tay chân".

### 5d. Trang cứu hộ riêng thay WebUI gốc (ý của chủ dự án 26/11, ~~chưa quyết, chưa làm~~ → **xong 29/11 theo cách B: WebUI gốc sửa giao diện, đã nạp**; không viết trang riêng — xem mục 0)
Mục đích: lúc khẩn không có laptop, điện thoại vào thẳng mạch, giao diện gọn, dễ bấm trên điện thoại (WebUI gốc thừa tính năng, khó nhìn).
- **Không cần sửa firmware.** Mạch chỉ phát tệp `index.html.gz` trong bộ nhớ tệp (`WebUIServer.cpp` dòng 667); tệp ở đường dẫn khác thì bị **tải về** thay vì hiện (dòng 708–709), nên trang của mình phải **thay đúng tên `index.html.gz`**. Giữ bản gốc để trả lại (có thể là `D:\index.html.gz`, 110 KB — chủ dự án xác nhận).
- Tài nguyên: trang chạy trong trình duyệt điện thoại, mạch chỉ gửi tệp; mục tiêu ≤ 30 KB sau nén (bộ nhớ tệp 192 KB, phải chừa `config.yaml`).
- Nói chuyện với mạch: `/command?plain=<lệnh>` (HTTP, `WebUIServer.cpp` dòng 377) hoặc WebSocket. Mã ở ổ D đặt WebSocket tại `/` cổng 80 (dòng 353); bản cũ dùng cổng 81 → **phải kiểm trên mạch thật** trước khi chọn.
- Chức năng tối thiểu: trạng thái + tọa độ; Mở khóa `$X`; Home; jog X/Y (bước 1 / 10 mm); bút lên / xuống; Tạm dừng `!` / Chạy tiếp `~` / Dừng (Ctrl-X); chạy tệp đã có trên mạch. **Không** xử lý ảnh, không gửi từng dòng (điện thoại tắt màn là dừng).
- Không có PIN: ai vào được mạng là bấm được → vẫn dựa vào mật khẩu Wi-Fi (5b).
- Là mã chạy trên trình duyệt nhưng **không** nằm trong `frontend/` (khác backend); chỗ để trong repo phải hỏi chủ dự án (cây thư mục không được thêm tầng mới).

### 5e. Giao diện chính trên điện thoại khó dùng (chủ dự án 26/11)
Laptop / tablet ổn, điện thoại "trông khổ". Việc riêng: chụp từng tab ở bề rộng 390 px, liệt kê chỗ vỡ / khó bấm, đề xuất sửa từng chỗ (không đổi `tokens.css` hay bố cục lớn khi chưa hỏi). Chưa làm.

## 6. Rủi ro đã biết
| Rủi ro | Cách giảm |
|---|---|
| Telnet không mật khẩu: ai cùng mạng gửi lệnh thẳng vào mạch, **vượt PIN và khóa** | Chỉ dùng điểm phát điện thoại có mật khẩu; không dùng Wi-Fi trường / quán |
| Mạng dự phòng mật khẩu mặc định | Việc 4.2 |
| Mất sóng giữa bản vẽ: bút có thể đang hạ → loang mực | Chạy tiếp bằng "Tiếp tục từ điểm dừng"; đo ở việc 4.5 |
| Điện thoại gọi điện / tắt màn / hết pin → tắt điểm phát | Cắm sạc; đo ở việc 4.5 |
| Mạch rơi về mạng dự phòng → laptop vào mạng `FluidNC` → mất Internet → mất đường hầm Cloudflare | Chỉ điều khiển tại chỗ lúc đó |
| Dừng khẩn không qua Wi-Fi được | Nút cứng (docs/09 O9), việc sau |
| **Mạch nhận lệnh từ mọi cổng cùng lúc** (telnet của backend, WebUI / trang cứu hộ trên điện thoại, USB): đang vẽ qua backend mà ai bấm jog / Home trên WebUI thì mạch vẫn làm, backend không chặn được | Đang vẽ thì không bấm gì trên WebUI; mật khẩu Wi-Fi là khóa chung cho mọi cổng |

→ đã chốt vào `docs/07` mục 11.5 (29/11/2026).

## 6b. Cách hiểu đã thống nhất (26/11)
- Backend trên laptop **nối thẳng** vào mạch qua telnet (`fluidnc.local`, cổng 23), không qua WebUI, không đăng nhập. Chỉ laptop cần cùng mạng với mạch; người xem web của mình ở đâu cũng được (qua laptop / Cloudflare).
- Điện thoại gõ `fluidnc.local` = vào cổng 80, mạch gửi trang WebUI; trang đó chỉ là **bàn phím bấm hộ**, gửi cùng loại lệnh vào cùng bộ xử lý của FluidNC (qua WebSocket / HTTP `/command`). Điện thoại phải cùng mạng với mạch.
- "Gửi lệnh" (telnet, WebUI) khác "nạp firmware" (USB hoặc trang cập nhật).

→ đã chốt vào `docs/07` mục 11.1 (29/11/2026).

## 6c. Nguồn gốc WebUI / telnet / WebSocket (tra 26/11; phần lịch sử là suy luận, chưa có nguồn nói thẳng)
- Grbl gốc (Arduino) chỉ có cổng serial. Grbl_ESP32 (2018) đưa lên ESP32; phần mạng (máy chủ web, telnet) lấy từ ESP3D của Luc Lebosse — đầu tệp `WebUIServer.cpp`, `TelnetServer.cpp` ghi "Copyright (c) 2014 Luc Lebosse". WebUI (ESP3D-WEBUI) là dự án riêng của cùng tác giả, Luc chỉnh lại cho Grbl_ESP32 (wiki Grbl_ESP32).
- WebSocket có từ dòng ESP3D để **đẩy chữ trả lời của máy lên trình duyệt ngay** (HTTP thường chỉ trả lời khi được hỏi). Kênh WebSocket hiện tại của FluidNC viết lại năm 2022 (`WSChannel.cpp`, Mitch Bradley).
- Không có WebUI vẫn bấm qua cổng 80 được: mạch có sẵn trang nhỏ ~6,8 KB nhúng trong firmware (`NoFile.h`, chủ yếu quản lý tệp để nạp `index.html.gz`), và đường `http://fluidnc.local/command?plain=<lệnh>` gõ thẳng trên thanh địa chỉ.

## 7. Việc giao DeepSeek (CHỈ ĐỌC; tách khỏi phiếu P16)
**Luật chung:** không sửa tệp nào trong repo (kể cả docs), không chạy gì với máy thật, không mở `data\pin.txt`, `data\mang.txt`. Chỉ ghi vào **mục 8 của phiếu này**. Mỗi điểm: tệp:dòng · vấn đề · cách tái hiện / bằng chứng · mức (cao / thấp). Không chắc thì ghi "chưa kiểm chứng". Phiếu P16 (sửa docs theo dữ liệu trước 26/11) làm riêng, **không** đưa ý Wi-Fi / MiniPC / cam vào docs.

**7.1 Quét mã Wi-Fi**
- Đọc: các tệp ở mục 3, `backend/app/links/base.py`, `serial_link.py`, `services/job.py`.
- Tìm: lỗi luồng (khóa, đóng socket khi đang đọc / ghi, `_lost` gọi hai lần), chỗ Wi-Fi còn bị đối xử khác USB (tìm `"serial"` trong `backend/app` và `frontend/js`), test thiếu, chữ hiển thị thiếu khóa dịch vi / en.
- Kiểm chứng được phép: `cd backend && .venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_telnet_link.py tests/test_routes.py`.

**7.2 Đối chiếu các điều về FluidNC trong phiếu với mã `D:\FluidNC-4.1.1`**
- Với từng dòng ở mục 2, 5b, 5d, 6c: mở đúng tệp / dòng đã ghi, ghi "đúng" / "sai" / "không tìm thấy" kèm dòng thật.
- Thêm: tìm xem thư mục ổ D là bản chính thức 4.1.1 hay bản đã sửa / mới hơn (gợi ý: `$HTTP/GET`, `network/type` Ethernet, các tệp `CHAT_HISTORY_*`); WebSocket mở ở cổng nào (`WebUIServer.cpp`, `WSChannel.cpp`); `/command?plain=` trả về gì (có trả lời của mạch không).

**7.3 Không làm:** sửa mã, sửa docs, viết trang cứu hộ, sửa giao diện điện thoại.

## 7a. Máy chạy cố định = laptop của bạn cùng dự án (chủ dự án 26/11)
- Laptop của bạn cùng làm dự án sẽ là **máy chạy cố định**; máy ở nhà chỉ để code. Bỏ cách mang SSD đi.
- Gửi cả `data` (kể cả `pin.txt`, chìa khóa `cloudflared\`) cho bạn đó (người cùng dự án, chủ dự án chấp nhận). Laptop đó: clone repo, cài thư viện (`Cai may moi.bat`), tải `cloudflared.exe` từ GitHub (kiểm mã băm), cập nhật mã bằng `git pull`.
- **`data` trên laptop đó thành bản chính**; `data` ở nhà chỉ để thử.
- **Chỉ laptop đó bật đường hầm.** Máy ở nhà: bỏ dòng `tunnel=` trong `data\mang.txt` (hoặc tạo đường hầm thứ hai riêng cho máy nhà) — hai máy cùng bật thì Cloudflare chia người xem sang cả hai.
- Chép sang docs (08, 13, 11) khi cập nhật docs đợt Wi-Fi (mục 4 việc 7).

## 7c. Giao diện điện thoại (làm 26/11, chưa commit, docs chưa cập nhật)
Đề xuất của AGY/Copilot (`data\de-xuat-giao-dien.md`), chủ dự án chọn. Chỉ màn <= 760 px đổi; laptop / tablet giữ nguyên (đã chụp lại 1280 px).
| Việc | Tệp |
|---|---|
| Thanh tab xuống đáy (biểu tượng + chữ, cao 52 px) | `css/mobile.css` (tệp mới, nạp sau `icons.css`; xóa tệp + dòng `<link>` là về cũ) |
| Bỏ 5 nút chỉnh tốc độ (−10 −1 100% +1 +10) và câu hướng dẫn; **giữ ô chỉ báo % chỉ đọc** (tốc độ có thể bị đổi từ WebUI) | `index.html`, `views/control.js`, `css/style.css`, locales (bỏ 2 khóa) |
| Thẻ trạng thái: Firmware / Planner / RX / Cập nhật cuối ẩn sau nút "Chi tiết kỹ thuật" (chỉ điện thoại) | `index.html`, `control.js`, `mobile.css`, locales (+1 khóa) |
| Tab Tạo bản vẽ: nạp ảnh lên đầu; mọi khối rộng bằng nhau (lỗi cũ `align-items: start`) | `mobile.css` |
| Tab Beta: một khung xem trước + nút chuyển "Trang trong PDF" / "Nét sẽ vẽ" (tạo xong tự sang "Nét"), nút Tạo nét lên ngay dưới khung, ẩn câu "Ctrl + cuộn chuột" | `index.html`, `views/beta/index.js`, `css/beta.css` |
| Cài đặt: 7 khối thành `<details>` thu gọn được (mọi cỡ màn); điện thoại đóng sẵn trừ "Giao diện chung" và "Kết nối máy"; Terminal, Thông tin bản vẽ cũng đóng sẵn trên điện thoại | `index.html`, `js/app.js` (`data-mobile-closed`; lần đóng sẵn không bị ghi nhớ như lựa chọn của người dùng) |
| Ô nhập cao 44 px, chữ 16 px (iPhone không tự phóng to); ô tích 22 px; nút chính cao 44 px | `mobile.css` |
Không làm: chế độ ngoài trời / đổi bảng màu, GSAP và hiệu ứng rung / chớp, đổi nút `XY 0`, nhấn giữ Reset (Reset đã có hộp xác nhận). Việc cho sau: tiêu đề khối bấm cả hàng (đã đúng), đồng bộ cỡ nút phụ.
Chép sang docs (04, 05, 12, 03 sơ đồ CSS, 11) khi cập nhật docs đợt này.

### 7c-2. Đợt hai (26/11, chưa commit)
| Việc | Tệp |
|---|---|
| **Bỏ hẳn lệnh đổi tốc độ (feed override), kể cả laptop**: backend không còn nhận 5 hành động `feed_*` (422); vẫn đọc `Ov` từ mạch để hiện ô chỉ báo | `services/machine.py`, `api/machine.py`, `links/protocol.py` (bỏ 5 hằng `FEED_OV_*`), `tests/test_board_paths.py`, `tests/test_routes.py` |
| Nút "Mở rộng / Thu gọn" (chữ đổi theo trạng thái, mũi tên vẽ bằng viền, quay êm 0,25 s, không nảy) | `index.html`, `mobile.css`, `app.js` (`initMoreToggles`), locales (`common.action.expand/collapse`) |
| "Thông tin bản vẽ" thu gọn: chỉ Nguồn, G-code, Số lần nhấc bút, Thời gian ước tính; 5 dòng còn lại ẩn sau nút (dòng "Trong vùng làm việc? = Không" vẫn tự hiện) | `index.html`, `mobile.css` |
| Thanh tiến trình: vệt sáng laser quét liên tục khi máy chạy (`.progress-fill.is-active::after`) | `mobile.css` |
| Số lăn (odometer): **chỉ cột Workspace, chỉ phần trước dấu chấm** (chủ dự án chốt); cột Machine chữ thường | `lib/odometer.js`, `tests/odometer.test.mjs`, `views/control.js` |
| Đợt ba (cùng ngày): tab đang chọn sáng ngay lúc vào (trước đây không tab nào sáng tới khi bấm); khối chỉ thu gọn / mở khi bấm mũi tên (không tô xám cả hàng); bỏ nút ↻ làm mới ở đầu trang (+2 khóa dịch); bảng tóm tắt công việc: "% đói lệnh" 0,0 tô xanh, "Tốc độ vẽ TB" in đậm; Hủy tác vụ chuyển lên cạnh Đường vẽ / Biểu đồ, luôn hiện (xám khi không có tác vụ); lưới khung 2D tab Điều khiển mặc định tắt; Tiền xử lý ảnh + Thông số vẽ đóng sẵn trên điện thoại | `app.js` (`initTabs`, `initChevronOnlyToggle`), `drawing.css`, `jobchart.js/css`, `header.js`, `index.html`, `control.js`, locales |
| Terminal luôn mở trên màn >= 761 px (không thu gọn được, bỏ mũi tên; điện thoại vẫn thu gọn) | `app.js` (`initTerminalAlwaysOpen`), `mobile.css` |
| Giao diện luôn hỏi lại bản mới: tệp html/css/js gửi kèm `Cache-Control: no-cache` (trước đây không có nên điện thoại / Cloudflare giữ bản cũ hàng giờ; /api không đổi) + test | `backend/app/main.py` (`local_guard`), `tests/test_routes.py` |
| Màn cảm ứng: khối không giữ viền / phát sáng "đang rê chuột" sau khi chạm; bỏ dòng "Chưa có bản vẽ…" trên khung vẽ | `mobile.css`, `drawing.css`, `index.html`, `drawing.js`, locales |
Hiệu ứng tắt khi hệ điều hành bật "giảm chuyển động". Không làm: GSAP, đèn đỏ chớp, "Chạy rà khung" / 4 nút góc giấy (làm máy chuyển động, phải hỏi riêng).
Docs cần sửa sau: docs/04 dòng bảng "−10 −1 100% +1 +10 | ghi đè tốc độ… 0x90…0x94", docs/05 (RealtimeRequest còn 5 hành động), docs/11, docs/12.
Ảnh cho AGY: `data\anh-giao-dien\v2-dt-*.png` (điện thoại), `v2-lap-*.png` (laptop 1280 px).

## 7b. Ý định để sau (chưa giao ai)
| Việc | Trạng thái |
|---|---|
| ~~Trang cứu hộ thay `index.html.gz` (5d)~~ | **xong 29/11**: là WebUI mới (cách B, `webui/`), không có trang riêng, không cần `firmware_ui/` |
| Giao diện chính trên điện thoại (5e) | đề xuất làm trước trang cứu hộ; Claude chụp 390 px rồi liệt kê |
| Mật khẩu telnet bằng sửa firmware (5b) | không làm; dùng mật khẩu Wi-Fi |
| Cam cố định trên khung | sau Wi-Fi |
| Nút cứng, cam trên bút, cảm biến | để sau |
| Thuật toán khi không còn bị MiniPC giới hạn | giữ đóng băng (P36); in thử + đo laptop trước khi bàn lại |

## 8. Góp ý / kết quả quét

### 8.1 Quét mã Wi-Fi (mục 7.1) — Cline, 26/11/2026, chỉ đọc
Đã đọc: `links/telnet_link.py`, `links/base.py`, `links/serial_link.py`, `services/job.py`, `services/machine.py`, `api/machine.py`, `tests/test_telnet_link.py`, `views/settings.js`, `views/control.js`, `core/api.js`, `locales/vi.json`, `locales/en.json`.
Test được phép chạy: `cd backend; .venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_telnet_link.py tests/test_routes.py` → **20 passed in 7,00 s** (Python 3.12.10). Không sửa tệp nào trong repo.

| # | Tệp:dòng | Vấn đề | Bằng chứng | Mức |
|---|---|---|---|---|
| 1 | `frontend/js/views/settings.js:673` | Khối "Áp dụng cấu hình mạch" chỉ chặn khi `mode === "serial"`. Wi-Fi cũng là máy thật nhưng nút vẫn bấm được → bấm rồi mới ăn lỗi 403 `motion_locked` từ máy chủ | dòng 673 so với `services/machine.py:365-368` (máy chủ chặn đúng, nhờ `REAL_MODES`); nên đổi điều kiện cho bằng `control.js:238` | thấp (chỉ giao diện; an toàn không thủng) |
| 2 | `backend/app/links/telnet_link.py:50` | `settimeout(0.5)` đặt trên socket nên **áp cho cả `sendall`**: mạng khựng > 0,5 s là lệnh ghi ném `LinkError` → tác vụ dừng oan dù mạch vẫn sống | dòng 50 (`sock.settimeout(READ_WAIT_S)`) + 111-119; `serial_link.py` không đặt timeout ghi. Muốn chắc: đặt lại timeout riêng lúc ghi | thấp |
| 3 | `backend/app/links/telnet_link.py:5` | Chú thích trỏ `docs/09 O10`, nhưng `git grep -n O10` chỉ ra đúng dòng này → **docs/09 chưa có O10** | mục 4.7 phiếu này ghi "chưa chép sang docs" | thấp |
| 4 | `backend/app/links/telnet_link.py:7` | Trỏ `export/ke-hoach-26-11-wifi.md` — tệp **không tồn tại** | `Get-ChildItem export -Filter *ke-hoach* -Recurse` → rỗng; phiếu thật ở `data\phieu-26-11-wifi.md` | thấp |
| 5 | `backend/app/links/telnet_link.py:98-103` | Dòng cuối không có `\n` bị bỏ (buffer không xả khi đóng) | FluidNC luôn gửi `\r\n` nên không ảnh hưởng thực tế | thấp |
| 6 | `backend/tests/test_telnet_link.py` (175 dòng, 7 bài) | Thiếu 4 ca: ghi khi cổng đã đóng (`LinkError("Wi-Fi link is not open")`), `close()` gọi 2 lần, lọc byte `0xFF` (mạch giả không bao giờ gửi `0xFF`), dòng dài > 4096 byte | đọc hết tệp test | thấp |
| 7 | `frontend/locales/vi.json:494-498`, `en.json:481-485` | **Không thiếu khóa dịch**: 5 khóa `settings.connection.wifi/.host/.wifiWarn/.wifiHelp/.badHost` có đủ hai tệp | grep | — (đóng việc, không có lỗi) |
| 8 | `frontend/css/style.css:63-65` | Ẩn ô COM / ô địa chỉ bằng thuộc tính `hidden` vẫn đúng vì có `[hidden] { display: none !important; }` | đọc `style.css:63-65` | — (đóng việc, không có lỗi) |
| 9 | `links/telnet_link.py:56-76` | **Không tìm thấy** lỗi luồng kiểu "`_lost` gọi hai lần" hay "đóng socket khi đang đọc": `_lost` chỉ gọi từ luồng đọc, có `if not self._stop.is_set()` rồi `return`; `close()` bỏ qua `join` khi gọi từ chính luồng đọc (dòng 69-70) | đọc mã | — (không tìm thấy lỗi) |
| 10 | `backend/app/**`, `frontend/js/**` | Chỗ còn đối xử Wi-Fi khác USB: chỉ còn **1 chỗ thật** là dòng 1 ở trên; các chỗ khác dùng `"serial"` đều hợp lý (cổng COM / baud chỉ có ở USB) | `git grep -n '"serial"'` → 12 dòng, đọc từng dòng | — |

### 8.2 Đối chiếu mã FluidNC ở `D:\FluidNC-4.1.1` (mục 7.2) — Cline, 26/11/2026
Đường dẫn gốc thật là `D:\FluidNC-4.1.1\FluidNC\src\` (không có `D:\FluidNC-4.1.1\src\`); `min_littlefs.csv` nằm ở gốc `D:\FluidNC-4.1.1\`.

| Điều phiếu ghi | Mã thật | Kết luận |
|---|---|---|
| Telnet mặc định bật, cổng 23 | `TelnetServer.h:17-18` (`DEFAULT_TELNET_STATE = 1`, `DEFAULT_TELNETSERVER_PORT = 23`); `TelnetServer.cpp:25,27` | **đúng** |
| Nhận TCP thô, chỉ lọc byte `0xFF` | `TelnetClient.cpp:279-320` bỏ **cả chuỗi IAC** (IAC, SB…IAC SE, WILL/WONT/DO/DONT đều bị nuốt), không chỉ byte `0xFF` | **sai (thiếu)**: sửa câu thành "bỏ cả chuỗi điều khiển telnet"; với ta không khác biệt vì ta không gửi IAC |
| Không có mật khẩu | grep `password\|Password` trong `TelnetClient.cpp` → 0 dòng | **đúng** |
| Không giới hạn số máy nối | `TelnetServer.h:23` có `MAX_TLNT_CLIENTS = 2` nhưng dòng tạo server **bị comment** (`TelnetServer.cpp:35`), dùng `new WiFiServer(_port)` (dòng 36) | **sai**: không phải "không giới hạn", mà là trần mặc định của thư viện ESP32 (**chưa kiểm chứng con số**) |
| Mất kết nối: chỉ xóa kênh, không tạm dừng, không nâng bút | `TelnetClient.cpp:47-56` — chỉ `allChannels.kill(this)` | **đúng**. Nhưng "chạy hết ~15 lệnh rồi đứng" là **suy luận, chưa đo** |
| Mạng dự phòng `FluidNC`, IP `192.168.0.1`, mật khẩu `12345678` | `WifiConfig.cpp:681` (AP/IP), `:682` (AP/Password), `:683` (AP/SSID) | **đúng**; nên dẫn 681-683 thay cho "35–42" (35-42 là bảng chế độ `STA>AP`) |
| `$WiFi/PsMode` mặc định `None` | `esp32/WifiImpl.cpp:98` → `WIFI_PS_NONE` | **đúng** |
| `$Hostname = fluidnc` (mDNS), `$System/IP` | `NetSettings.cpp:76`; `WifiConfig.cpp:709` | **đúng** |
| Bộ nhớ tệp 192 KB (`min_littlefs.csv`) | `spiffs … 0x30000` = 196 608 B = 192 KiB | **đúng** |
| 5b: `ENABLE_AUTHENTICATION` ở `Config.h` dòng 29, tắt sẵn | `Config.h:29` → `// #define ENABLE_AUTHENTICATION` (bị comment) | **đúng** |
| 5b: `auth_failed` khoá đọc/ghi `$` theo mức | `ProcessSettings.cpp:52-54`, bọc trong `#ifdef ENABLE_AUTHENTICATION` → **tắt xác thực thì không kiểm mức nào** | **đúng** |
| 5b: mọi dòng telnet chạy ở mức guest | `Protocol.cpp:204, 361, 550` → `LEVEL_GUEST` | **đúng**. Thêm: lệnh vào từ WebUI `/command` cũng qua `pollChannels` → cùng mức guest (`WebClient.cpp:41-46` → `Protocol.cpp:204`); `WebUIServer.cpp:1627` trả `LEVEL_ADMIN` khi tắt xác thực nhưng **chỉ dùng cho việc vào trang** |
| 5d: mạch gửi `index.html.gz`; tệp tên khác thì bị tải về | `WebUIServer.cpp:667` xin `"index.html"`; `myStreamFile` tự thử `path` hoặc `path + ".gz"` (`:495-496, 525, 543, 567`); dòng 708-709: cờ `true` = tải về | **đúng**; ghi chính xác: mã xin `index.html`, tệp thật là `index.html.gz` |
| 5d: `/command?plain=` ở dòng 377 | `WebUIServer.cpp:377` (route `/command`), `:830-832` (đọc tham số `plain`), `:735-760` chạy lệnh rồi **trả lời của mạch về** trong HTTP | **đúng**. Thêm: đang chạy thì trả `503 Try again when not moving` khi `http_block_during_motion` bật (`:738-739`) |
| 5d: WebSocket ở `/` cổng 80 | `WebUIServer.cpp:353` `new AsyncWebSocket("/")` trên server HTTP (`:314`, `DEFAULT_HTTP_PORT = 80` ở `WebUIServer.h:26`); trần 4 máy (`WEBUI_MAX_WS_CLIENTS 4`, `:56-58, 1600`) | **đúng** |
| 6c: `WebUIServer.cpp`, `TelnetServer.cpp` ghi Luc Lebosse 2014 | dòng 1 cả hai tệp | **đúng** |
| 6c: WebSocket viết lại 2022 (Mitch Bradley) | `WSChannel.cpp:1` — và **`TelnetClient.cpp:1` cũng "Copyright 2022 Mitch Bradley"** | **đúng**, thêm: phần telnet cũng đã viết lại 2022, không còn thuần ESP3D |
| 6c: trang cứu hộ nhỏ ~6,8 KB trong firmware | `NoFile.h:439` `PAGE_NOFILES_SIZE = 6828` | **đúng** |
| Câu hỏi thêm: ổ D có phải bản 4.1.1 chính thức? | Không có `.git` (`Test-Path` = False); có 3 tệp `CHAT_HISTORY_2026-*.md`, `WEBSOCKETPP_INTEGRATION_PLAN.md`, `ASYNCWEB_API_USAGE.md`, `INPUTFILE_*`, `OUTPUT_SUPPRESSION_ANALYSIS.md`, `CONFIG_ITEM_ISSUES.md`, `clear-flags.ps1`, thư mục `X86TestSupport`, `posix`, `wasm`, `win32`; dùng `AsyncWebServer` + `AsyncTCP` + `WebDAV.h`; **không có `$HTTP/GET`** (grep toàn `src` = 0); **có** `network/type` (`NetSettings.cpp:77`) | **chưa kiểm chứng** là 4.1.1 gốc — dấu hiệu cho thấy là bản đã sửa / mới hơn; tên thư mục không phải bằng chứng. **Việc cần làm (chỉ đọc):** đọc `$I` trên mạch để lấy đúng phiên bản rồi đối chiếu lại mục 2 |

### 8.3 Kết luận ngắn
> Claude 26/11: đã kiểm và sửa theo 8.1 (#1 settings.js, #2 timeout ghi, #3–#4 chú thích, #6 thêm 3 test) và 3 câu ở mục 2.
- Mã Wi-Fi của ta: **không có lỗi luồng nghiêm trọng**. Hai chỗ đáng sửa là `settings.js:673` (giao diện) và timeout ghi của telnet; thêm 2 chú thích trỏ sai đường dẫn (dòng 5, 7) và 4 ca test còn thiếu — tất cả **mức thấp**.
- Phiếu mục 2 / 5b / 5d / 6c: **đúng phần lớn**; cần sửa 3 câu chữ: "chỉ lọc 0xFF", "không giới hạn số máy nối", và dẫn dòng 681-683 thay 35-42.
- Mọi kết luận ở 8.2 chỉ đúng cho **bản mã trên ổ D**; chưa đối chiếu với firmware đang nằm trên mạch.

