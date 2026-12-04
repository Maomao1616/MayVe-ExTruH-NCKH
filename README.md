# VMU PlotterPen (ExtruXY) — máy vẽ bút CoreXY và phần mềm điều khiển

Máy vẽ bút CoreXY tự làm (vùng làm việc 285 × 318 mm, giấy A6 / A5 / A4) và phần mềm điều khiển chạy trên trình duyệt. Máy dùng mạch **MKS DLC32 V2.1** với firmware **FluidNC v4.1.1** (không sửa firmware), hỗ trợ nối qua **cáp USB**, **Wi-Fi (telnet)**, **cầu nối ESP32-S3** (WebSocket TLS qua Cloudflare Tunnel khi đặt máy xa máy chủ), hoặc **máy giả (`SimLink`)**. Giao diện mở được từ máy tính hoặc điện thoại, không cài thêm gì; chạy nội bộ **không cần Internet**.

Bút vẽ là bút thật (Sakura 0,4 / Uniball UB-155, UM-100, hoặc bút 0,2–0,3 mm trên giấy Ivory 250 g/m²) nên nét ra có chỗ đậm chỗ nhạt, mực thấm khác nhau theo từng loại giấy — phần khó nhất của dự án nằm ở đây, không phải ở cơ khí.

Phần mềm giữ đơn giản có chủ ý: **Python + FastAPI** ở máy chủ, **JavaScript thuần** ở trình duyệt, không framework, không bước build. Thiết kế ban đầu cho máy yếu nên cách này nhẹ, và mở tệp ra là đọc được, không cần thêm công cụ.

Bốn tab, bốn việc:
- **Tab Điều khiển:** kết nối (USB / Wi-Fi / ESP32-S3 / máy giả), trạng thái, jog, Home / Zero, nâng hạ bút, nạp tệp G-code (khung 2D hiện ngay), chạy, hủy an toàn, tiếp tục tác vụ đã dừng (tự Reset thoát `Hold:0`), biểu đồ số liệu chạy máy (`job_logs`), âm báo khi xong / lỗi, terminal, macro, hàng đợi.
- **Tab Tạo bản vẽ:** nạp ảnh (chọn / kéo thả / dán `Ctrl+V`) hoặc SVG → **Gợi ý theo ảnh** (offline) → nét (gạch đan chéo, nét lượn theo hình, sóng lượn, xoắn ốc 1 nét, nét viền; **5 preset**; khoanh vùng chủ thể; vòng sửa sai tông; 1 màu, 2–4 màu hoặc tách mực theo bộ bút `kdn` / `rybk` / `cmyk` / tự chọn) → đặt lên giấy (`OVERSAMPLE = 2,0`, xem trước `multiply`) → G-code (tối đa **500 000 dòng**) → bản thảo (mặc định 1 GB) → sang Điều khiển.
- **Tab Beta (PDF):** đọc từng trang PDF bằng PyMuPDF, viết chữ bằng font nét đơn (tự ghép dấu tiếng Việt), vẽ khung bảng và ảnh trong trang.
- **Tab Cài đặt:** kết nối, trạng thái cầu nối ESP32-S3, giao diện, cấu hình máy (đọc / ghi YAML trên mạch), quản lý tệp trên mạch, hồ sơ bút, tờ thử / hiệu chỉnh, PIN quản lý, dữ liệu.

```
Trình duyệt (JS thuần) ⇄ HTTP / SSE ⇄ máy chủ Python (FastAPI) ⇄ SimLink | USB | Wi-Fi telnet | ESP32-S3 (WS TLS → UART1) → MKS DLC32 → FluidNC
```
Giao diện không bao giờ chạm cổng nối tiếp hay ESP; máy chủ là nguồn sự thật. Máy thật **mặc định chỉ đọc** cho tới khi mở khóa chuyển động. Tab Tạo bản vẽ **không bao giờ gọi máy**.

## Phần cứng: khung, mạch, firmware

![Bản dựng 3D khung máy](docs/khung-3d.png)

Khung không vẽ từ số 0: lấy mẫu **extruH pen plotter** của **pittance**, ghép thêm hai mẫu cải tiến của cộng đồng (giấy phép từng mẫu theo trang Printables):

| Phần | Nguồn |
|---|---|
| Khung CoreXY (mẫu gốc) | [extruH pen plotter](https://www.printables.com/model/734327-extruh-pen-plotter) |
| Cụm gá bút + servo cho micro servo | [Pen bracket update](https://www.printables.com/model/1323373-penbracket-update) |
| Chi tiết phụ, đi dây gọn | [ExtruXY GRBL — remix](https://www.printables.com/model/1526086-extruxy-grbl-grbl-remix-of-extruxy-remix-of-extruh) |
| Cách lắp ráp (video) | [Playlist YouTube](https://youtube.com/playlist?list=PLQQNsxNs4rQY3_Fx0UpvSxl-MGIwFmLt1) |

| Linh kiện | Đang dùng | Ghi chú |
|---|---|---|
| Nguồn tổng | **12 V 6 A** (Mean Well) | chọn 12 V cho gọn, rẻ; **khuyến khích 24 V nếu mua được** (khoẻ hơn, chạy nhanh hơn). Mạch nhận 12–24 V, nhưng đổi nguồn thì phải chỉnh lại dòng driver |
| Mạch điều khiển | **MKS DLC32 V2.1** (ESP32) | sơ đồ và tệp phần cứng: [MKS-DLC32 V2.1_003](https://github.com/makerbase-mks/MKS-DLC32/tree/fcedc0ebb0e73e4e45024685bd0464f60a8fc355/MKS-DLC32-main/hardware/MKS%20DLC32%20V2.1_003) |
| Firmware | **FluidNC v4.1.1** | [bản phát hành](https://github.com/bdring/FluidNC/releases/tag/v4.1.1) · [kho mã](https://github.com/bdring/FluidNC) (GPL-3.0). **Không sửa firmware**, chỉ nạp và ghi tệp cấu hình YAML |
| Servo nâng bút | **JX PS-1109MG** 9 g, bánh răng kim loại, analog | **cấp nguồn 6 V riêng** (hạ áp XL4005 từ 12 V, GND nối chung với mạch); dùng chung nguồn với mạch thì servo giật và mạch dễ reset |
| Động cơ, driver | 2 × NEMA17 17HS4401, 2 × TMC2209 | dòng, Vref, bước/mm, chân, cấu hình: [02_PHAN_CUNG_MAY.md](docs/02_PHAN_CUNG_MAY.md) |
| Cầu nối không dây *(tùy chọn)* | **ESP32-S3 N16R8** (`firmware/esp/esp.ino`) | nối UART1 (`IO17/IO18 ↔ MKS IO19/IO23`), giữ kho 5 000 dòng trong PSRAM, tự hỏi `?` tại chỗ, tự `!` nếu mất máy chủ > 6 s; cấp 5 V qua hạ áp Mini560 (nối dây `GND` trực tiếp về ESP32-S3) |

Cụm bút: bút **hạ xuống giấy bằng trọng lực**, servo chỉ làm nhiệm vụ nhấc lên — lực đè lên giấy đều, không phụ thuộc servo khoẻ hay yếu.

## Tài liệu
Mọi thứ nằm trong `docs/`: số đo, lý do chọn cách này mà không chọn cách kia, bài nào đã thử trên giấy. Đọc từ **[docs/01_TONG_QUAN.md](docs/01_TONG_QUAN.md)**; tài liệu đánh số từ nhỏ đến lớn, viết cho người không học lập trình:

| # | Tệp | Nội dung |
|---|---|---|
| 01 | [Tổng quan](docs/01_TONG_QUAN.md) | dự án là gì, hệ thống, các tab, từ điển, bản đồ tài liệu |
| 02 | [Phần cứng và thông số máy](docs/02_PHAN_CUNG_MAY.md) | linh kiện, cấu hình FluidNC, hành vi firmware, kết quả thử máy |
| 03 | [Cấu trúc phần mềm](docs/03_CAU_TRUC_PHAN_MEM.md) | cây thư mục, frontend, backend, dữ liệu, cách tìm / sửa mã, kiểm tra |
| 04 | [Tab Điều khiển](docs/04_TAB_DIEU_KHIEN.md) | nút, luồng lệnh, gửi G-code, dừng an toàn, tiếp tục |
| 05 | [Tab Tạo bản vẽ](docs/05_TAB_TAO_BAN_VE.md) | nút, preset, luồng dữ liệu, tham số, API, bản thảo |
| 06 | [Thuật toán xử lý ảnh](docs/06_THUAT_TOAN_XU_LY_ANH.md) | ảnh → nét chi tiết từng bước, thư viện dùng / không dùng / có thể thêm |
| 07 | [Mạng, kết nối và triển khai](docs/07_MANG_KET_NOI_TRIEN_KHAI.md) | bản mang đi Windows, phân quyền, mạng / tên miền / Cloudflare, các phương án nối máy (USB, Wi-Fi, ESP32-S3), sơ đồ truyền dữ liệu |
| 08 | [Quyết định thiết kế](docs/08_QUYET_DINH_THIET_KE.md) | chọn gì, vì sao |
| 09 | [Hướng phát triển](docs/09_HUONG_PHAT_TRIEN.md) | ý tưởng để dành |
| 10 | [Tab Beta PDF](docs/10_TAB_BETA_PDF.md) | in trang PDF: thuật toán chữ, hằng số, cách gỡ |
| 11 | [Thử nghiệm](docs/11_THU_NGHIEM.md) | cách đo bề rộng nét / tông, bảng công cụ đo, mẫu gửi kết quả |
| — | [Việc cần làm](worklogs/P00-viec-can-lam.md) · [Bài thử](worklogs/P00-thu-nghiem.md) | phiếu: tình trạng, việc tiếp theo, bài cần thử |
| AI | [AI_START](docs/AI_START.md), [AI_CODEMAP](docs/AI_CODEMAP.md) | chỉ dành cho AI |

## Cài đặt và chạy (máy phát triển)
Lệnh dưới đây cho Windows PowerShell. Cần **Python 3.12** (3.15 quá mới, thiếu gói) và **Git**:
```powershell
git clone <địa-chỉ-kho>
cd <thư-mục-kho>\backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest
uvicorn app.main:app --reload
```
Mở `http://127.0.0.1:8000/`. Chưa có máy: Cài đặt → Kết nối → chế độ `sim` (máy giả).
- PowerShell báo "running scripts is disabled": `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- Linux: `python3.12 -m venv .venv && source .venv/bin/activate`, còn lại giống nhau (chưa thử trên Ubuntu thật).
- Máy không cài Python: dùng **bản mang đi** (thư mục `Python/` + `launcher/`, bấm icon), xem [07_MANG_KET_NOI_TRIEN_KHAI.md](docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 5.

## Kiểm tra
| Việc | Lệnh |
|---|---|
| Test máy chủ | trong `backend`, đã bật venv: `python -m pytest` (769 bài; 8 bài Tab Beta tự bỏ qua nếu thiếu PyMuPDF) |
| Test giao diện | PowerShell ở thư mục gốc: `Get-ChildItem frontend\tests\*.mjs \| ForEach-Object { node --test $_.FullName }` (76 bài trên 11 tệp: `beta`, `chart`, `gcode`, `imageprep`, `locales`, `notify`, `odometer`, `paper`, `preview`, `subject`, `suggest`) |
| Thử API bằng tay | `http://127.0.0.1:8000/docs` |

- `python -m pytest` chạy cả bộ; `test_old_logs_are_pruned` (`backend/tests/test_joblog.py:76`) đôi khi hết giờ khi chạy chung — chạy riêng thì qua: `python -m pytest tests/test_joblog.py -k pruned`.
- Chỉ chạy phần tab vẽ: `python -m pytest tests/draw_test`.

## Dùng máy thật an toàn
Máy có động cơ thật: một lệnh sai có thể đâm bút xuống bàn, rách giấy hoặc kẹt tay. Nguyên tắc: **máy chỉ đọc cho tới khi mở khóa chuyển động**, không để máy chạy khi chưa tin cấu hình.
- Cắm USB, chọn cổng ở Cài đặt → Kết nối. Chế độ chỉ đọc chỉ xem trạng thái và gửi lệnh đọc.
- Muốn máy chạy: **Mở khóa chuyển động** (tự khóa sau 15 phút). Chỉ mở khi có người đứng cạnh, tay gần công tắc nguồn.
- Nút Reset / Dừng trên web **không phải dừng khẩn cấp**. Dừng khẩn cấp thật là công tắc cắt nguồn 12 V.
- **Hai vai trò**: khách (không đăng nhập) chỉ xem, được **Gửi ảnh**; quản lý nhập PIN. Chưa đặt PIN thì ai vào cũng là quản lý: khi cho máy khác vào mạng, đặt PIN quản lý trong `data\pin.txt` (dòng `admin=…`; dòng `unlock=` **không dùng**) — hoặc đổi ngay trong Cài đặt → PIN quản lý. Xem [07_MANG_KET_NOI_TRIEN_KHAI.md](docs/07_MANG_KET_NOI_TRIEN_KHAI.md) mục 6.3 (phân quyền, PIN) và 9.6 (an toàn khi mở ra ngoài).
- Tắt Wi-Fi của mạch MKS trước khi cho người khác vào mạng (WebUI FluidNC vượt qua mọi khóa của phần mềm).

## Thư mục
```
backend/app/{api,services,links}   HTTP mỏng → logic → kết nối máy (USB / Wi-Fi telnet / ESP32-S3 / SimLink)
backend/app/services/drawing/      dây chuyền tab Tạo bản vẽ
backend/app/services/beta_pdf/     đọc PDF, font chữ viết tay nét đơn & dấu tiếng Việt (Tab Beta)
backend/tests/                     pytest (draw_test/ cho tab vẽ)
frontend/                          index.html, css, js/{core,lib,stores,views}, locales, tests
firmware/esp/                      firmware cầu nối ESP32-S3 (`esp.ino`, `platformio.ini`, chứng chỉ gốc công khai)
firmware/mks-webui/                fork ESP3D-WEBUI dự phòng nạp flash MKS (overlay `zz-extruxy.css`)
launcher/  Cap nhat.bat            bản mang đi Windows, cài máy mới (`Cai may moi.bat`), giám sát Cloudflare Tunnel
tools/                             `xuat_ngu_canh.py` (xuất mã cho AI, sinh AI_CODEMAP) · `dong_goi.ps1` · `tao_gcode_thu.py`
                                   `mo_phong_muc.py` · `do_muc_that.py` · `do_thoi_gian.py` · `do_duong_truyen.py` · `mo_phong_gui_lenh.py` · `doc_thang_tong.py` · `doc_log_chay.py` · `xem_thu_kieu_ve.py` · `kiem_tra_vpype.py`
docs/                              tài liệu 01–11 (bảng trên) + AI_START, AI_CODEMAP
worklogs/                          phiếu giao việc và lịch sử làm (P00–P10)
data/                              (không lên Git) bản thảo, macro, nhật ký chạy, sao lưu, hồ sơ, PIN, chứng thực tunnel/ESP
```

## Ghi công: ý tưởng, thư viện, giấy phép
**Giao diện:** tab Điều khiển tham khảo cách bố trí của [AxioCNC](https://github.com/rsteckler/AxioCNC) (giao diện web điều khiển CNC, dựng trên cncjs) — **chỉ lấy ý tưởng, không dùng mã**. Ý tưởng tính năng: 4 repo của [Tonino-RB](https://github.com/Tonino-RB) — [SVGroom](https://github.com/Tonino-RB/SVGroom) · [Plotterosaurus](https://github.com/Tonino-RB/Plotterosaurus) · [PlotHatcher](https://github.com/Tonino-RB/PlotHatcher) · [vpyposaurus](https://github.com/Tonino-RB/vpyposaurus); việc cụ thể và giấy phép từng repo ở [09_HUONG_PHAT_TRIEN.md](docs/09_HUONG_PHAT_TRIEN.md) mục 4.1. Kho này **không chứa dòng mã nào của họ**.

**Thư viện dùng trực tiếp** (giấy phép đọc từ gói đã cài, `pip` metadata ngày 17/11/2026):

| Thư viện | Giấy phép | Dùng cho |
|---|---|---|
| FastAPI · Starlette · Uvicorn · Pydantic | MIT · BSD-3 · BSD-3 · MIT | máy chủ HTTP, API, kiểm dữ liệu vào |
| NumPy | BSD-3 | mọi phép trên ảnh và tọa độ |
| OpenCV (`opencv-python-headless`) | Apache-2.0 | làm mờ, Canny, hình thái học, CLAHE, k-means, Douglas–Peucker |
| scikit-image | BSD-3 | `skeletonize` — gọt nét dày thành đường giữa |
| SciPy | BSD-3 | `cKDTree` (tìm điểm gần nhất), `gaussian_filter1d` |
| Pillow | MIT-CMU | đọc / ghi ảnh, xoay theo EXIF |
| Shapely | BSD-3 | rút gọn nét cho bản xem nháp |
| vpype (kèm `vpype_cli`) | MIT | đọc SVG, nối nét, bớt điểm, sắp thứ tự nét (2-opt) |
| pyserial | BSD | nói chuyện với cổng USB |
| PyYAML | MIT | đọc / ghi cấu hình FluidNC |
| python-multipart | Apache-2.0 | nhận tệp tải lên |
| PyMuPDF *(tùy chọn, Tab Beta)* | AGPL-3.0 | đọc chữ / vector / ảnh từ PDF (`beta_pdf/`, dùng nội bộ; phân phối lại cần lưu ý AGPL-3.0) |

**Firmware ESP32-S3 (`firmware/esp/platformio.ini`):** lõi Arduino `espressif32`, **WebSocketsClient** (Links2004, LGPL-2.1), **ArduinoJson** (MIT).
**Phần giao diện không dùng thư viện ngoài** (JS thuần, không CDN) → không có giấy phép bên thứ ba nào trong trình duyệt.

Phụ thuộc kéo theo, mã dự án **không gọi trực tiếp**: `networkx`, `svgelements`, `svgwrite`, `imageio`, `websockets`, `asteval`, `multiprocess`, `pyphen`, `pnoise`… (do vpype / FastAPI kéo vào). ⚠ `pyphen` (GPL-2.1+ / LGPL-2.1+ / MPL-1.1) và `pnoise` (LGPL-2.1) là hai gói ràng buộc mạnh nhất — dùng nội bộ thì không sao, **bán sản phẩm thì phải xem lại**.

**Thuật toán: cái nào mượn, cái nào tự viết** (bảng hàm thư viện đầy đủ ở [06_THUAT_TOAN_XU_LY_ANH.md](docs/06_THUAT_TOAN_XU_LY_ANH.md) mục 15):

| Thuật toán / ý tưởng | Lấy từ đâu | Trong mã |
|---|---|---|
| Sắp thứ tự nét cho quãng nhấc bút ngắn nhất (2-opt) | vpype `linesort --two-opt` | `optimize.py` |
| Làm mảnh nét thành đường giữa | `skimage.morphology.skeletonize` | `edges.py` |
| CLAHE, Canny, hình thái học, Douglas–Peucker | OpenCV | `tone.py`, `edges.py`, `trace.py` |
| XDoG / FDoG (DoG có ngưỡng mềm + trung bình dọc hướng nét) | ý tưởng từ tài liệu công khai, **tự viết** | `edges.py` |
| Nối chuỗi điểm thành cung `G2/G3` | **tự viết**, sai lệch ≤ 0,02 mm | `arcs.py` |
| 5 kiểu tô, thang tông, vòng sửa sai, khoanh vùng chủ thể | **tự viết** (đường dòng theo ý tưởng Jobard–Lefer), số đo ở tài liệu 06 | `styles.py`, `flow.py`, `tone.py`, `hatch.py`, `refine.py` |
| Tách mực theo bộ bút (`kdn`, `rybk`, `cmyk`, tự chọn) | quy đổi mật độ quang học (subtractive ink separation), **tự viết** | `palette.py` |
| Gợi ý bộ thông số theo ảnh (offline JS) | phân tích sáng/tương phản/màu da/bão hòa trên trình duyệt, **tự viết** | `frontend/js/lib/suggest.js` |
| Chữ viết tay nét đơn từ PDF (kèm ghép dấu tiếng Việt) | bộ chữ Hershey công cộng + bộ ghép dấu tiếng Việt **tự viết** | `beta_pdf/` |
| Ước tính thời gian vẽ (gia tốc, qua góc, nhấc bút) | **tự viết**; cách đối chiếu với phần mềm AxiDraw học từ SVGroom | `gcode.py` |

## Git
Trước khi làm: `git pull`. Xong một việc: `git add .`, `git commit -m "mô tả ngắn"`, `git push`. Không đẩy mật khẩu, PIN, `.venv`, `data/`.
