# AI_CODEMAP — FOR AI: bản đồ mã nguồn (SINH TỰ ĐỘNG)

Không sửa tay: chạy `python tools/xuat_ngu_canh.py --map` để tạo lại. Cột token là ước tính (ký tự ÷ 3,2) để
chọn đọc tệp nào; dòng mô tả lấy từ chú thích đầu tệp. Muốn đọc nhanh: xem bản đồ này, rồi chỉ lấy gói cần
(`python tools/xuat_ngu_canh.py --list`). Toàn bộ dự án ~1,314,811 token nếu đọc hết.

## API backend (đọc từ `backend/app/api/*.py`)

| Phương thức | Đường dẫn | Tệp |
|---|---|---|
| GET | `/api/auth/me` | auth.py |
| POST | `/api/auth/login` | auth.py |
| POST | `/api/auth/pin` | auth.py |
| POST | `/api/auth/logout` | auth.py |
| GET | `/api/beta/pdf/schema` | beta_pdf.py |
| POST | `/api/beta/pdf/upload` | beta_pdf.py |
| GET | `/api/beta/pdf/{doc}/page/{page}/preview.png` | beta_pdf.py |
| POST | `/api/beta/pdf/import` | beta_pdf.py |
| POST | `/api/beta/pdf/import-all` | beta_pdf.py |
| GET | `/api/beta/pdf/batch/{task}` | beta_pdf.py |
| GET | `/api/beta/font` | beta_pdf.py |
| POST | `/api/beta/font/init` | beta_pdf.py |
| PUT | `/api/beta/font/glyph/{code}` | beta_pdf.py |
| POST | `/api/beta/font/glyph/{code}/reset` | beta_pdf.py |
| PUT | `/api/beta/font/mark/{name}` | beta_pdf.py |
| POST | `/api/beta/font/mark/{name}/reset` | beta_pdf.py |
| POST | `/api/beta/font/preview` | beta_pdf.py |
| GET | `/api/beta/font/export` | beta_pdf.py |
| POST | `/api/beta/font/import` | beta_pdf.py |
| GET | `/api/board/files` | board_files.py |
| GET | `/api/board/files/{name}` | board_files.py |
| POST | `/api/board/files` | board_files.py |
| DELETE | `/api/board/files/{name}` | board_files.py |
| GET | `/api/machine/config` | config.py |
| POST | `/api/machine/config` | config.py |
| POST | `/api/machine/config/save` | config.py |
| GET | `/api/machine/config/backups` | config.py |
| GET | `/api/machine/config/backups/{name}` | config.py |
| GET | `/api/profile` | config.py |
| PUT | `/api/profile` | config.py |
| POST | `/api/customer` | customer.py |
| GET | `/api/customer` | customer.py |
| GET | `/api/customer/{item_id}/image` | customer.py |
| POST | `/api/customer/{item_id}/seen` | customer.py |
| DELETE | `/api/customer/{item_id}` | customer.py |
| GET | `/api/device` | device.py |
| GET | `/api/draw/schema` | draw.py |
| POST | `/api/draw/import` | draw.py |
| POST | `/api/draw/svg` | draw.py |
| GET | `/api/draw/tasks/{token}` | draw.py |
| POST | `/api/draw/tasks/{token}/cancel` | draw.py |
| DELETE | `/api/draw/tasks/{token}` | draw.py |
| GET | `/api/draw/tasks/{token}/preview` | draw.py |
| POST | `/api/draw/gcode` | draw.py |
| POST | `/api/draw/drafts` | draw.py |
| POST | `/api/draw/drafts/import-gcode` | draw.py |
| POST | `/api/draw/calibration` | draw.py |
| POST | `/api/draw/testsheet` | draw.py |
| GET | `/api/draw/drafts` | draw.py |
| GET | `/api/draw/drafts/{draft_id}` | draw.py |
| GET | `/api/draw/drafts/{draft_id}/gcode/{layer_file}` | draw.py |
| GET | `/api/draw/drafts/{draft_id}/preview.svg` | draw.py |
| POST | `/api/draw/drafts/reorder` | draw.py |
| PATCH | `/api/draw/drafts/{draft_id}` | draw.py |
| DELETE | `/api/draw/drafts/{draft_id}` | draw.py |
| GET | `/api/draw/settings` | draw.py |
| PUT | `/api/draw/settings` | draw.py |
| GET | `/api/events` | events.py |
| POST | `/api/motion` | machine.py |
| GET | `/api/health` | machine.py |
| GET | `/api/ports` | machine.py |
| GET | `/api/connection` | machine.py |
| POST | `/api/connect` | machine.py |
| POST | `/api/disconnect` | machine.py |
| GET | `/api/status` | machine.py |
| POST | `/api/command` | machine.py |
| POST | `/api/realtime` | machine.py |
| GET | `/api/log` | machine.py |
| POST | `/api/jobs` | machine.py |
| GET | `/api/jobs/resume` | machine.py |
| POST | `/api/jobs/resume` | machine.py |
| DELETE | `/api/jobs/resume` | machine.py |
| POST | `/api/jobs/cancel` | machine.py |
| GET | `/api/joblogs` | machine.py |
| GET | `/api/joblogs/{log_id}` | machine.py |
| GET | `/api/joblogs/{log_id}/csv` | machine.py |
| DELETE | `/api/joblogs/{log_id}` | machine.py |
| GET | `/api/share` | share.py |
| GET | `/api/macros` | storage.py |
| POST | `/api/macros` | storage.py |
| PUT | `/api/macros/{macro_id}` | storage.py |
| DELETE | `/api/macros/{macro_id}` | storage.py |
| GET | `/api/storage` | storage.py |
| GET | `/api/storage/file` | storage.py |

## Tệp theo thư mục

### `./`

| Tệp | Token | Vai trò |
|---|---|---|
| `CLAUDE.md` | ~2,138 |  |
| `README.md` | ~4,511 |  |

### `.clinerules/`

| Tệp | Token | Vai trò |
|---|---|---|
| `00-bat-dau.md` | ~450 |  |
| `01-an-toan.md` | ~502 |  |
| `02-cau-truc.md` | ~959 |  |
| `03-quy-trinh.md` | ~958 |  |
| `04-giao-tiep.md` | ~573 |  |

### `backend/app/`

| Tệp | Token | Vai trò |
|---|---|---|
| `auth.py` | ~2,389 | Phân quyền khách / quản lý bằng mã PIN (docs/07_MANG_KET_NOI_TRIEN_KHAI.md mục 6). |
| `idle.py` | ~524 | Tự tắt server khi không còn trang web nào mở (bản đóng gói chạy ẩn, không có cửa sổ để đóng). |
| `main.py` | ~1,368 |  |
| `paths.py` | ~428 | Thư mục dữ liệu của phần mềm: MỘT gốc, ba thư mục con cố định. |

### `backend/app/api/`

| Tệp | Token | Vai trò |
|---|---|---|
| `__init__.py` | ~282 | Các router HTTP. Thêm router mới: tạo file trong api/ rồi thêm vào ROUTERS. |
| `auth.py` | ~722 | API đăng nhập quản lý bằng mã PIN. Mỏng: logic ở app/auth.py. |
| `beta_pdf.py` | ~2,089 | Tab Beta (in trang PDF & chỉnh font nét đơn): tải PDF, xem trang gốc, nạp 1 hoặc nhiều trang, chỉnh font tự tạ |
| `board_files.py` | ~498 | API bộ nhớ tệp của mạch (services/board_files.py). Chỉ quản lý (không có trong GUEST_ROUTES). |
| `config.py` | ~663 | API cấu hình máy (YAML trên mạch, services/machine_config.py) và hồ sơ phần mềm |
| `customer.py` | ~818 | API ảnh khách gửi (services/customer.py). Chỉ POST /api/customer mở cho khách; mọi thứ khác cần quản lý. |
| `device.py` | ~1,344 | Đường WebSocket cho thiết bị cầu nối ESP32-S3 (gói 5a, worklogs/P01-esp32-s3-cau-noi-27-11.md mục 3.1). |
| `draw.py` | ~4,290 | API tab Tạo bản vẽ. Mỏng: mọi logic nằm trong services/drawing. Không gọi máy trực tiếp (A4). |
| `events.py` | ~1,616 | Luồng sự kiện máy chủ → trình duyệt (SSE, `text/event-stream`): trạng thái máy + nhật ký terminal, thay cho hỏ |
| `machine.py` | ~1,660 | API điều khiển máy: kết nối, trạng thái, lệnh, tác vụ, mở khóa. Mỏng: logic ở MachineService. |
| `share.py` | ~182 | Địa chỉ + mã QR để mở giao diện từ máy khác (docs/07). Khách thấy địa chỉ Internet; địa chỉ mạng nhà chỉ cho q |
| `storage.py` | ~481 | API lưu trữ: macro (CRUD) và xem/tải nội dung thư mục dữ liệu (chỉ đọc). Mỏng: logic ở services. |

### `backend/app/links/`

| Tệp | Token | Vai trò |
|---|---|---|
| `base.py` | ~756 | Giao diện chung cho mọi kiểu kết nối tới bộ điều khiển (máy thật hoặc mô phỏng). |
| `esp_link.py` | ~5,144 | EspLink: nối mạch MKS qua ESP32-S3 làm cầu nối (gói 5, worklogs/P01-esp32-s3-cau-noi-27-11.md mục 3). |
| `protocol.py` | ~2,742 | Phân tích các dòng phản hồi của FluidNC v4.1.1. |
| `serial_link.py` | ~1,058 | SerialLink: kết nối FluidNC thật qua USB/serial (CH340). |
| `sim_link.py` | ~9,344 | SimLink: máy FluidNC giả để phát triển khi chưa có board. |
| `telnet_link.py` | ~2,238 | TelnetLink: kết nối FluidNC qua Wi-Fi bằng telnet (TCP thô, cổng 23), cùng giao diện với SerialLink. |

### `backend/app/services/`

| Tệp | Token | Vai trò |
|---|---|---|
| `board_files.py` | ~2,788 | Bộ nhớ tệp (LocalFS, flash) của mạch MKS: xem, tải về, nạp, xóa — như trình quản lý tệp của WebUI. |
| `customer.py` | ~3,356 | Ảnh khách gửi: khách (không đăng nhập) chọn ảnh + cắt + khổ giấy + kiểu nét "mong muốn" rồi bấm "Gửi ảnh"; quả |
| `job.py` | ~5,211 | JobRunner: chạy một tệp G-code bằng cách gửi TỪNG DÒNG và chờ `ok`/`error` của firmware. |
| `joblog.py` | ~5,919 | Số liệu thật của từng lần chạy máy: mỗi báo cáo trạng thái ghi một dòng vào data/job_logs/<id>.csv. |
| `machine.py` | ~18,638 | MachineService: quản lý kết nối, trạng thái máy và nhật ký. |
| `machine_config.py` | ~3,292 | Đọc / sửa / lưu cấu hình FluidNC qua cổng serial. |
| `macros.py` | ~1,709 | Macro (nút chạy nhanh) lưu trên máy chủ: mỗi macro một tệp `<thư mục dữ liệu>/macros/<id>.json`. |
| `profile.py` | ~824 | Hồ sơ phần mềm: thông số chỉ phần mềm dùng (không nằm trong YAML của mạch). |
| `resume.py` | ~2,419 | Điểm dừng của tác vụ G-code, để "Tiếp tục từ dòng N" sau khi hủy / lỗi / mất kết nối. |
| `share.py` | ~358 | Địa chỉ để mở giao diện từ máy khác, kèm mã QR (docs/07). Địa chỉ do launcher đặt qua biến môi trường: |
| `storage.py` | ~1,093 | Xem nội dung thư mục dữ liệu qua giao diện (MiniPC không có màn hình để mở thư mục). |

### `backend/app/services/beta_pdf/`

| Tệp | Token | Vai trò |
|---|---|---|
| `__init__.py` | ~101 | Tab Beta: in nguyên trang PDF (chữ Word tiếng Việt, bảng, khung, ảnh) bằng máy vẽ bút. |
| `customfont.py` | ~6,752 | Font nét đơn tự chỉnh của ExtruXY (`data/fonts/chu-tay-vmu.json`). |
| `fontdata.py` | ~2,458 | Font nét đơn kiểu Times (Hershey `timesr`, `timesrb`, `timesi`, `timesib`) lấy từ gói vpype (MIT, đã cài sẵn). |
| `frame.py` | ~2,648 | Đường kẻ (viền bảng, khung, gạch chân) -> nét thẳng sạch, vẽ thẳng từ vector PDF, KHÔNG qua ảnh và skeleton. |
| `images.py` | ~1,779 | Ảnh nằm trong trang PDF -> nét vẽ. Mỗi khung ảnh được nhận diện rồi đi một trong hai đường: |
| `options.py` | ~1,602 | Tham số của tab Beta (một nơi khai báo, có đơn vị). Tách riêng khỏi `drawing/spec.py` để gỡ tính năng Beta khô |
| `pathing.py` | ~1,169 | Tiện ích đi nét dùng chung: nối nét liền nhau, sắp thứ tự gần nhất, đo độ dài. Thuần hàm, không phụ thuộc PDF. |
| `reader.py` | ~3,943 | Đọc một trang PDF thành 3 loại nội dung: KÝ TỰ (có vị trí, cỡ, đậm / nghiêng), ĐƯỜNG KẺ (bảng, khung) và KHUNG |
| `service.py` | ~4,021 | Tab Beta: một trang PDF -> các lớp nét (cùng kiểu kết quả với `drawing.raster.build_raster`), nên phần xem trư |
| `store.py` | ~394 | Bộ nhớ tạm các tệp PDF đã tải lên (tải một lần, chọn trang nhiều lần). Giữ ít để tiết kiệm RAM máy yếu. |
| `text.py` | ~5,180 | Chữ trong trang -> nét vẽ. Hai cách, chọn bằng `text_mode`: |
| `viet.py` | ~1,958 | Ghép chữ tiếng Việt từ chữ Latin nét đơn: chữ gốc + dấu mũ / trăng / râu / gạch đ + dấu thanh. |

### `backend/app/services/drawing/`

| Tệp | Token | Vai trò |
|---|---|---|
| `__init__.py` | ~319 | Tab Tạo bản vẽ: ảnh/SVG -> đường nét -> G-code. Không gọi máy. |
| `arcs.py` | ~1,576 | Gộp chuỗi điểm của một nét thành ít lệnh hơn: cung tròn G2/G3 và đoạn thẳng G1 dài (bỏ điểm gần thẳng hàng). |
| `calibration.py` | ~4,081 | Tờ mẫu hiệu chỉnh bút: tạo thành một BẢN THẢO như mọi bản khác (xem trước, nạp sang Điều khiển, chạy). |
| `drafts.py` | ~3,264 | Bản thảo trên đĩa: G-code từng lớp + ảnh minh họa + meta.json, mỗi bản một thư mục con. |
| `edges.py` | ~4,814 | Nét viền phác họa: ảnh -> mặt nạ đường mảnh 1 điểm ảnh (trace.py dò thành nét liền). |
| `errors.py` | ~108 | Lỗi của tab Tạo bản vẽ. `code` ổn định để frontend dịch (quy ước E3), `message` chỉ để tra cứu. |
| `flow.py` | ~3,298 | Kiểu tô "Theo dáng ảnh" (flow field), sửa 14/11/2026 (docs/06_THUAT_TOAN_XU_LY_ANH.md mục 8.10). |
| `gcode.py` | ~3,325 | Đường nét (mm, đã bố trí) -> dòng G-code + thống kê. Không gọi máy. |
| `gcode_import.py` | ~2,112 | Nhập một tệp G-code có sẵn (từ phần mềm khác) thành MỘT BẢN THẢO: một tệp = một bản. |
| `hatch.py` | ~7,616 | Lõi tô bằng nét: bản đồ độ đậm -> mặt nạ từng mức -> đường quét song song / xoắn ốc -> các nét (mm). |
| `isolated.py` | ~2,329 | Chạy việc nặng (ảnh -> nét) trong TIẾN TRÌNH RIÊNG, ưu tiên thấp. |
| `layout.py` | ~1,620 | Bố trí: đặt đường nét vào KHUNG VẼ nằm trong TỜ GIẤY, tờ giấy nằm trong vùng làm việc của máy. |
| `linefill.py` | ~7,417 | Lõi hình học "Nét + mảng" (linefill): tách nét mảnh và mảng đặc theo bề rộng vật lý của bút. |
| `optimize.py` | ~1,148 | Tối ưu nét bằng vpype: nối nét gần nhau, đơn giản hóa, bỏ nét ngắn, sắp xếp giảm quãng bút nâng. |
| `palette.py` | ~3,427 | Chia 2–4 màu: k-means (OpenCV) trên Lab, ảnh thu nhỏ ~300 px; mỗi màu một vùng, mỗi vùng một lớp bút. |
| `preview.py` | ~409 | Nét xem nháp: rút gọn để vẽ lên canvas (tọa độ NGUỒN, trước bố trí; frontend tự di chuyển/co giãn). |
| `raster.py` | ~5,303 | Dây chuyền ảnh raster -> đường nét: đọc -> chỉnh sắc độ -> tô nét -> tối ưu vpype. |
| `raster_in.py` | ~2,001 | Nạp ảnh raster -> ảnh xám ở độ phân giải làm việc + kích thước thật (mm). |
| `refine.py` | ~2,220 | Vòng sửa sai (17/11/2026, docs/06 mục 8.13): vẽ thử → dựng lại mực → so với độ phủ định vẽ → chỉnh ảnh mục tiê |
| `registry.py` | ~379 | Sổ đăng ký: gom các biến thể cùng loại (kiểu vector hóa...). Thêm kiểu mới không sửa chỗ khác. |
| `service.py` | ~1,353 | Ghép các bước: kiểm tra tham số -> bố trí -> G-code (mỗi lớp một tệp) -> kiểm bằng chính bộ làm sạch |
| `shapes.py` | ~174 | Kiểu dữ liệu dùng chung. Tọa độ đường nét: (x, y) tính bằng mm, gốc ở góc trên trái, Y xuống. |
| `spec.py` | ~4,995 | Khai báo tham số MỘT chỗ: tên, kiểu, mặc định, giới hạn. Dùng để kiểm tra đầu vào VÀ để trả cho |
| `store.py` | ~463 | Bộ nhớ tạm các bản vẽ đã nạp (để đổi tham số bố trí/G-code không phải nạp lại ảnh/SVG). |
| `styles.py` | ~12,759 | Kiểu tô: mỗi kiểu nhận Field (độ đậm) -> danh sách nét (mm). |
| `svg_in.py` | ~1,559 | Nạp SVG (nhiều lớp) bằng vpype -> các lớp đường nét tính bằng mm. |
| `tasks.py` | ~1,287 | Tác vụ nền của tab vẽ: MỘT luồng worker tại một thời điểm, có tiến trình và hủy hợp tác. |
| `testgcode.py` | ~4,472 | Sinh G-code cho các tờ thử máy (docs/11_THU_NGHIEM.md mục 6): nhấc bút, mất bước, gia tốc / góc, tốc độ vẽ, vệ |
| `testsheets.py` | ~1,729 | Tờ thử máy thành BẢN THẢO thường (xem trước, nạp sang Điều khiển, chạy): nhấc bút, mất bước, gia tốc / góc, tố |
| `tone.py` | ~3,018 | Chỉnh sắc độ: ảnh xám uint8 -> bản đồ độ đậm float32 0..1 (1 = đen nhất, cần nhiều mực nhất). |
| `trace.py` | ~1,726 | Mặt nạ nét -> làm mảnh (skeleton) -> dò thành các nét liền (mm). |

### `backend/tests/`

| Tệp | Token | Vai trò |
|---|---|---|
| `conftest.py` | ~194 |  |
| `test_auth.py` | ~3,009 | Phân quyền khách / quản lý bằng PIN (app/auth.py, docs/07_MANG_KET_NOI_TRIEN_KHAI.md mục 6). |
| `test_board_files.py` | ~4,118 | Bộ nhớ tệp của mạch (services/board_files.py + api/board_files.py) và chạy tệp từ bộ nhớ trong máy giả. |
| `test_board_paths.py` | ~2,262 | Mọi nút và mọi dòng terminal phải tới được board; hành vi theo log MKS DLC32 thật |
| `test_customer.py` | ~3,048 | Ảnh khách gửi (services/customer.py, api/customer.py): lưu ảnh đã giải mã lại, thông số sạch, giới hạn, tự xóa |
| `test_do_duong_truyen.py` | ~1,252 | Công cụ đo đường truyền (tools/do_duong_truyen.py): chỉ gửi lệnh đọc, đếm đúng lần hỏng, không treo. Không chạ |
| `test_docs_tools.py` | ~866 | Tài liệu và công cụ xuất mã không được mục: gói xuất phải trỏ tới tệp có thật, liên kết trong docs phải sống. |
| `test_esp_link.py` | ~5,436 | Cầu nối ESP32-S3 (links/esp_link.py, api/device.py) thử với ESP GIẢ: một luồng làm đúng việc của firmware/esp/ |
| `test_events.py` | ~2,142 | Luồng SSE /api/events: trạng thái cho mọi người, nhật ký chỉ cho quản lý, nhịp tim, đóng khi ngắt / hết phiên, |
| `test_idle.py` | ~489 | app/idle.py: tự tắt server khi đóng hết trang (chỉ khi đặt EXTRUXY_IDLE_EXIT_MIN). |
| `test_job.py` | ~2,133 | Tác vụ G-code: làm sạch dòng, chạy từng dòng chờ ok, lỗi, hủy, chặn lệnh khác. |
| `test_joblog.py` | ~4,268 | Số liệu từng lần chạy máy (services/joblog.py): ghi CSV khi chạy, tóm tắt, API, dọn bớt, không làm hỏng luồng  |
| `test_machine_config.py` | ~2,514 | Đọc / sửa / lưu cấu hình FluidNC (machine_config.py) và hồ sơ phần mềm (profile.py). |
| `test_machine_service.py` | ~2,231 |  |
| `test_make_test_gcode.py` | ~1,032 | tools/tao_gcode_thu.py: các tệp bài thử tốc độ phải qua bộ làm sạch G-code của backend và nằm trong vùng máy. |
| `test_mo_phong_gui_lenh.py` | ~487 | Mô hình gửi G-code qua mạng có trễ (tools/mo_phong_gui_lenh.py): giữ kết luận chọn kho lệnh trên ESP32-S3. |
| `test_motion_unlock.py` | ~1,024 |  |
| `test_protocol.py` | ~562 |  |
| `test_regressions.py` | ~2,275 | Hồi quy cho các lỗi đã gặp ở Giai đoạn "xác thực" (28/10/2026). |
| `test_resume.py` | ~2,776 | Tiếp tục từ dòng N: chọn dòng bắt đầu lại an toàn (hàm thuần) + ghi điểm dừng khi hủy/lỗi (máy giả). |
| `test_routes.py` | ~2,172 | Kiểm tra lớp HTTP: đường dẫn, mã trạng thái, hình dạng JSON mà frontend dựa vào. |
| `test_safe_stop.py` | ~3,044 | Hồi quy cho đợt tối ưu backend 29/10/2026 (cac_van_de_can_toi_uu_backend.txt). |
| `test_share.py` | ~950 | Địa chỉ + QR để mở giao diện từ máy khác (docs/07). |
| `test_sim_link.py` | ~3,724 | SimLink phải khớp hành vi đã thấy trên board thật (docs/02_PHAN_CUNG_MAY.md mục 5, 29/10/2026). |
| `test_stop_paths.py` | ~5,713 | Đường dừng an toàn và đường LỖI của MachineService (hủy tác vụ: Feed Hold -> Reset -> mở khóa Alarm -> nâng bú |
| `test_storage_macros.py` | ~1,818 | Macro lưu ở máy chủ + xem/tải nội dung thư mục dữ liệu qua API. |
| `test_telnet_link.py` | ~3,008 | Đường Wi-Fi (telnet): mạch giả là máy chủ TCP trên máy này, bọc SimLink. Không chạm máy thật. |

### `backend/tests/beta_pdf/`

| Tệp | Token | Vai trò |
|---|---|---|
| `test_layout_pieces.py` | ~3,244 | Phần thuần của tab Beta không cần PDF thật: tham số, tiện ích nét, đường kẻ, xếp chữ (dùng đối tượng giả cho k |
| `test_p15_features.py` | ~7,621 | Kiểm thử toàn bộ tính năng P15 của tab Beta PDF (B1..B6): tiến trình con ảnh, nạp hàng loạt, tối ưu nét hình v |
| `test_script_font.py` | ~1,277 | Font chữ viết tay nối nét (family "script"): cả từ là một nét liền, chấm / dấu viết sau, đậm nghiêng bị bỏ, kí |
| `test_service_and_api.py` | ~2,589 | Tab Beta từ đầu đến cuối với PDF thật (cần PyMuPDF; thiếu thì bỏ qua): đọc trang, dựng lớp, lưu bản vẽ, API tả |
| `test_viet_glyphs.py` | ~1,092 | Ghép chữ tiếng Việt nét đơn (beta_pdf/viet.py + fontdata.py): đủ chữ, dấu đúng chỗ, ì í ỉ ĩ bỏ chấm, dấu nặng  |

### `backend/tests/draw_test/`

| Tệp | Token | Vai trò |
|---|---|---|
| `test_arcs.py` | ~1,813 | Gộp chuỗi điểm thành cung G2/G3 + đoạn G1 dài (arcs.py) và chỗ dùng nó trong gcode.build_gcode. |
| `test_calibration.py` | ~2,981 | Tờ mẫu hiệu chỉnh bút: tạo được bản thảo, tỷ lệ 1:1, nằm trong tờ A5, G-code hợp lệ. |
| `test_draw_contract.py` | ~3,704 | Hợp đồng API của tab vẽ: nạp nền + tiến trình + hủy, nét nháp, bản thảo trên đĩa, xoay. |
| `test_draw_gcode.py` | ~2,242 |  |
| `test_draw_layout.py` | ~1,454 |  |
| `test_draw_optimize.py` | ~1,179 |  |
| `test_draw_registry.py` | ~196 |  |
| `test_draw_routes.py` | ~1,318 | Lớp HTTP của tab vẽ. Cần fastapi/httpx (chạy ở máy bạn). |
| `test_draw_service.py` | ~1,027 |  |
| `test_draw_spec.py` | ~822 |  |
| `test_draw_store.py` | ~347 |  |
| `test_draw_svg_in.py` | ~1,556 |  |
| `test_flow.py` | ~1,467 | Kiểu tô "Theo dáng ảnh" (flow.py, bản thô): nét dọc theo dáng ảnh, khoảng cách theo độ đậm, không râu vụn. |
| `test_gcode_import.py` | ~958 | Nhập một tệp G-code có sẵn thành một bản thảo. |
| `test_group_levels.py` | ~1,637 | optimize.group_levels: vẽ lần lượt từng mức đậm nhạt (nhạt → đậm, viền cuối), mỗi mức tự sắp xếp riêng. |
| `test_hatch.py` | ~2,742 |  |
| `test_isolated.py` | ~1,131 | Xử lý ảnh trong tiến trình riêng: kết quả như chạy thẳng, hủy / quá giờ / sập đều gọn. |
| `test_linefill.py` | ~5,665 | Kiểm thử chế độ Nét + mảng (drawing/linefill.py + pipeline raster với kind='linefill'). |
| `test_outline_cleanup.py` | ~760 | Viền nét đơn: cắt râu của nét dày, khép vòng kín. |
| `test_palette.py` | ~2,704 |  |
| `test_raster_in.py` | ~1,617 |  |
| `test_refine.py` | ~1,565 | Vòng sửa sai (refine.py, 17/11/2026): dựng mực đúng độ rộng, chỉnh mục tiêu làm sai số nhỏ đi, không thêm nét  |
| `test_soft_styles.py` | ~4,116 | Chuyển mức mềm (soft_levels), gạch chéo chồng lớp (crosshatch), sóng biến thiên (wave_am). Đo bằng mô phỏng mự |
| `test_subject.py` | ~2,052 | Vùng chủ thể (tone.apply_subject, 17/11/2026): ngoài vùng nhạt đi, trong vùng giữ nguyên, tính đúng khi ảnh bị |
| `test_testsheets.py` | ~2,843 | Tờ thử máy thành bản thảo (services/drawing/testsheets.py, POST /api/draw/testsheet). |
| `test_tone_curve.py` | ~595 | Đường cong tông (styles.TONE_CURVES, đo 13/11/2026) (kiểu lai đan chéo + theo dáng đã xóa 17/11/2026). |
| `test_upload_names.py` | ~920 | Nạp ảnh: nhận dạng bằng nội dung, tên tệp dài / ký tự lạ không làm hỏng (lỗi thật 11/11/2026: ảnh 200 KB tên d |
| `test_xdog.py` | ~642 | XDoG cho lớp ranh giới mảng (edges.xdog_edges, 13/11/2026): Nét viền tích "Dùng XDoG", lớp viền phủ lên kiểu t |

### `docs/`

| Tệp | Token | Vai trò |
|---|---|---|
| `01_TONG_QUAN.md` | ~3,370 |  |
| `02_PHAN_CUNG_MAY.md` | ~4,894 |  |
| `03_CAU_TRUC_PHAN_MEM.md` | ~6,776 |  |
| `04_TAB_DIEU_KHIEN.md` | ~6,256 |  |
| `05_TAB_TAO_BAN_VE.md` | ~6,608 |  |
| `06_THUAT_TOAN_XU_LY_ANH.md` | ~23,141 |  |
| `07_MANG_KET_NOI_TRIEN_KHAI.md` | ~19,838 |  |
| `08_QUYET_DINH_THIET_KE.md` | ~12,997 |  |
| `09_HUONG_PHAT_TRIEN.md` | ~4,075 |  |
| `10_TAB_BETA_PDF.md` | ~11,457 |  |
| `11_THU_NGHIEM.md` | ~5,692 |  |
| `AI_CODEMAP.md` | ~11,345 |  |
| `AI_START.md` | ~4,678 |  |

### `firmware/esp/`

| Tệp | Token | Vai trò |
|---|---|---|
| `README.md` | ~7,610 |  |

### `firmware/mks-webui/`

| Tệp | Token | Vai trò |
|---|---|---|
| `gulpfile.js` | ~2,989 |  |
| `package.json` | ~384 |  |
| `README-goc.md` | ~2,912 |  |
| `README.md` | ~1,471 |  |

### `firmware/mks-webui/tablet/`

| Tệp | Token | Vai trò |
|---|---|---|
| `README.md` | ~2,078 |  |

### `firmware/mks-webui/tablet/src/tablet/`

| Tệp | Token | Vai trò |
|---|---|---|
| `displayer.js` | ~5,892 | Display the XY-plane projection of a GCode toolpath on a 2D canvas |
| `expression.js` | ~3,705 |  |
| `flowcontrol.js` | ~3,829 | Ported from FluidNC/src/FlowControl.cpp. See GCode.cpp's O-word dispatch: |
| `gcodekbd.css` | ~1,232 | GCode keyboard - colors follow numpad.css |
| `gcodekbd.js` | ~6,749 | On-screen keyboard tuned for entering GCode, replacing the device's |
| `grbl.js` | ~3,950 |  |
| `numpad.css` | ~548 | (A) WRAPPER |
| `numpad.js` | ~2,035 | (A) CREATE NUMPAD HTML |
| `parameters.js` | ~3,598 | Copyright (c) 2024 - Mitch Bradley |
| `populate-dom.js` | ~4,131 |  |
| `probewiz.css` | ~1,263 | Probe Wizard - colors follow numpad.css/gcodekbd.css.  Sits just below |
| `probewiz.js` | ~10,272 | Probe Wizard, ported from the P4 tablet UI (FluidNC TabletGui's Probe |
| `simple-interpreter.js` | ~2,127 | eslint no-continue: 0 |
| `simple-parser.js` | ~1,427 | This file was derived from |
| `subfile.js` | ~1,599 | Handles $sd/run=NAME and $localfs/run=NAME lines. On real hardware these |
| `system_parameters.js` | ~1,812 | JavaScript version of the FluidNC C++ code for predefined parameters |
| `tablet.css` | ~1,572 |  |
| `tablet.js` | ~14,111 |  |
| `toolpath.js` | ~10,183 | Adapted from https://github.com/cncjs/gcode-toolpath |
| `utils.js` | ~198 |  |

### `firmware/mks-webui/tablet/src/webui3/`

| Tệp | Token | Vai trò |
|---|---|---|
| `interfase.js` | ~4,593 | The navbar is outside the parent element |
| `panel.css` | ~322 | Panel Extension |

### `firmware/mks-webui/www/`

| Tệp | Token | Vai trò |
|---|---|---|
| `index.html` | ~1,501 |  |

### `firmware/mks-webui/www/css/`

| Tệp | Token | Vai trò |
|---|---|---|
| `bootstrap.css` | ~36,689 | ! |
| `config.json` | ~5,604 |  |
| `extratablet.css` | ~379 |  |
| `menu.css` | ~390 |  |
| `modaldlg.css` | ~854 | The Modal (background) |
| `style.css` | ~2,185 |  |
| `tabs.css` | ~362 | Style the tab |
| `tooltip.css` | ~155 | visibility: hidden; |
| `wizard.css` | ~527 | Style the step |
| `zz-extruxy.css` | ~2,841 | ExtruXY: lop ao cho WebUI tren mach (ban thao 28/11/2026). |

### `firmware/mks-webui/www/docs/`

| Tệp | Token | Vai trò |
|---|---|---|
| `dropsdown.html` | ~432 |  |
| `libglyph.html` | ~25,910 |  |
| `library.html` | ~1,511 |  |
| `modal.html` | ~1,487 |  |
| `nav.html` | ~281 |  |
| `roundtab-index.html` | ~1,032 |  |
| `tabs.html` | ~949 |  |

### `firmware/mks-webui/www/js/`

| Tệp | Token | Vai trò |
|---|---|---|
| `alertdlg.js` | ~118 | alert dialog |
| `app.js` | ~5,743 |  |
| `camera.js` | ~545 |  |
| `commands.js` | ~1,563 |  |
| `config.js` | ~4,682 |  |
| `confirmdlg.js` | ~120 | confirm dialog |
| `connectdlg.js` | ~815 | Connect dialog |
| `controls.js` | ~3,190 |  |
| `creditsdlg.js` | ~44 | Credits dialog |
| `custom.js` | ~349 | Functions to handle custom messages sent via serial. |
| `dropmenu.js` | ~421 |  |
| `files.js` | ~6,129 |  |
| `filetransport.js` | ~1,346 | Shared file-management transport for FluidNC's two file-serving |
| `grblProbe.js` | ~1,280 |  |
| `http.js` | ~3,243 | When served from FluidNC's /ui/<name>/, the WebSocket, commands and |
| `icons.js` | ~6,150 | bootstrap icons |
| `inputdlg.js` | ~219 | input dialog |
| `interface.js` | ~5,544 |  |
| `localstorage.js` | ~218 |  |
| `macrodlg.js` | ~4,213 | Macro dialog |
| `modaldlg.js` | ~543 | Create the modal |
| `preferencesdlg.js` | ~12,983 | Preferences dialog |
| `printercmd.js` | ~567 |  |
| `restartdlg.js` | ~389 | restart dialog |
| `scanwifidlg.js` | ~1,150 | scanwifi dialog |
| `settings.js` | ~6,215 |  |
| `setupdlg.js` | ~1,799 | setup dialog |
| `SPIFFSdlg.js` | ~3,698 | SPIFFS dialog |
| `statusdlg.js` | ~1,039 | status dialog |
| `tabs.js` | ~255 |  |
| `translate.js` | ~1,465 | removeIf(de_lang_disabled) |
| `UIdisableddlg.js` | ~89 | UIdisabled dialog |
| `updatedlg.js` | ~1,403 | update dialog |
| `util.js` | ~286 |  |
| `wasmbridge.js` | ~6,370 | FluidNC WASM demo bridge for the three transport gateways |
| `wizard.js` | ~182 |  |

### `firmware/mks-webui/www/js/language/`

| Tệp | Token | Vai trò |
|---|---|---|
| `de.js` | ~5,727 | removeIf(de_lang_disabled) |
| `en.js` | ~1,667 | removeIf(en_lang_disabled) |
| `es.js` | ~6,038 | removeIf(es_lang_disabled) |
| `fl.js` | ~1,535 | removeIf(fl_lang_disabled) |
| `fr.js` | ~6,812 | french |
| `hu.js` | ~6,692 | removeIf(hu_lang_disabled) |
| `it.js` | ~5,864 | removeIf(it_lang_disabled) |
| `ja.js` | ~14,704 | ja |
| `pl.js` | ~6,317 | removeIf(pl_lang_disabled) |
| `ptbr.js` | ~7,038 | removeIf(ptbr_lang_disabled) |
| `ru.js` | ~5,948 | removeIf(ru_lang_disabled) |
| `tr.js` | ~7,042 | removeIf(tr_lang_disabled) |
| `uk.js` | ~5,921 | removeIf(uk_lang_disabled) |
| `zh_CN.js` | ~10,020 | zh_CN |

### `firmware/mks-webui/www/sub/`

| Tệp | Token | Vai trò |
|---|---|---|
| `alertdlg.html` | ~437 |  |
| `cameratab.html` | ~1,233 |  |
| `commandpanel.html` | ~607 |  |
| `configtab.html` | ~674 |  |
| `confirmdlg.html` | ~607 |  |
| `connectdlg.html` | ~308 |  |
| `controlspanel.html` | ~4,081 |  |
| `creditsdlg.html` | ~376 |  |
| `dashtab.html` | ~146 |  |
| `files.html` | ~2,282 |  |
| `grblpanel.html` | ~13,179 |  |
| `inputdlg.html` | ~361 |  |
| `macrodlg.html` | ~595 |  |
| `navbar.html` | ~3,473 |  |
| `preferencesdlg.html` | ~8,050 |  |
| `restartdlg.html` | ~237 |  |
| `scanwifidlg.html` | ~939 |  |
| `settingstab.html` | ~2,192 |  |
| `setupdlg.html` | ~1,902 |  |
| `SPIFFSdlg.html` | ~1,979 |  |
| `statusdlg.html` | ~803 |  |
| `tablettab.html` | ~5,742 |  |
| `UIdisableddlg.html` | ~241 |  |
| `updatedlg.html` | ~681 |  |

### `firmware/mks-webui/www/tools/`

| Tệp | Token | Vai trò |
|---|---|---|
| `includes.js` | ~1,800 | W3Data ver 1.31 by W3Schools.com |

### `frontend/`

| Tệp | Token | Vai trò |
|---|---|---|
| `index.html` | ~50,218 |  |

### `frontend/assets/css/`

| Tệp | Token | Vai trò |
|---|---|---|
| `tokens.css` | ~1,128 | 1. BANG MAU - SUA CAC BIEN NAY DE DOI MAU - TOI |

### `frontend/css/`

| Tệp | Token | Vai trò |
|---|---|---|
| `beta.css` | ~3,316 | TAB BETA: in trang PDF (docs/10_TAB_BETA_PDF.md) |
| `customer.css` | ~690 | Ảnh khách gửi (views/customer.js). Chỉ dùng biến màu có sẵn ở tokens.css. |
| `drawing.css` | ~3,068 | 9. TAB TAO BAN VE |
| `icons.css` | ~4,336 | ICON NUT (24/11/2026) |
| `jobchart.css` | ~1,753 | Biểu đồ số liệu chạy máy (views/jobchart.js). Chỉ dùng biến màu có sẵn ở tokens.css. |
| `mobile.css` | ~2,800 | ĐIỆN THOẠI, KHỐI THU GỌN, NÚT "CHI TIẾT", HIỆU ỨNG (26/11/2026) |
| `polish.css` | ~22,197 | POLISH: lop tinh chinh giao dien |
| `style.css` | ~13,182 |  |
| `testsheet.css` | ~649 | Tờ thử / hiệu chỉnh (Cài đặt, views/settings.js initTestSheets). Chỉ dùng biến màu có sẵn ở tokens.css. |

### `frontend/js/`

| Tệp | Token | Vai trò |
|---|---|---|
| `app.js` | ~3,110 |  |

### `frontend/js/core/`

| Tệp | Token | Vai trò |
|---|---|---|
| `api.js` | ~3,004 | DUY NHẤT nơi gọi fetch. Chỉ dùng các endpoint có trong backend v0.2.0. |
| `auth.js` | ~519 | vai trò của trình duyệt này: khách hay quản lý (backend: app/auth.py). |
| `config.js` | ~814 | Hằng số máy và giao diện. Mọi giả định chưa kiểm chứng ghi ở đây để sửa một chỗ. |
| `confirm.js` | ~808 | hộp xác nhận chung của app (cùng kiểu "Bỏ điểm dừng"), thay cho window.confirm của trình duyệt. |
| `i18n.js` | ~439 |  |
| `state.js` | ~3,042 | NƠI DUY NHẤT nhận dữ liệu từ backend. Không đụng vào DOM. |

### `frontend/js/lib/`

| Tệp | Token | Vai trò |
|---|---|---|
| `chart.js` | ~1,145 | phần THUẦN của biểu đồ số liệu chạy máy (không DOM, không mạng): chia vạch trục, bảng so sánh hai lần chạy. |
| `drafts.js` | ~505 | định dạng thông tin bản thảo (meta.json do backend trả). THUẦN (không DOM, không mạng). |
| `gcode.js` | ~5,879 | đọc G-code thành các đoạn đường để xem trước. THUẦN (không DOM, không mạng). |
| `imageprep.js` | ~3,004 | chuẩn bị ảnh ngay trong trình duyệt TRƯỚC khi gửi, và xem trước độ sáng. |
| `notify.js` | ~905 | báo "vẽ xong / lỗi" cho người đứng xa máy: âm báo + tiêu đề tab nhấp nháy. |
| `odometer.js` | ~903 | Số lăn kiểu công-tơ-mét cho bảng tọa độ (26/11/2026): chữ số nào đổi thì trượt nhẹ lên / xuống, các chữ số khá |
| `paper.js` | ~1,502 | bố trí bản vẽ trên tờ giấy. THUẦN (không DOM, không mạng). |
| `subject.js` | ~1,113 | vùng chủ thể (hàm thuần, có test): hình elip / chữ nhật theo tỷ lệ 0..1 của ảnh gốc. |
| `suggest.js` | ~3,885 | phân tích ảnh thuần JS (không cần mạng / mô hình AI) để gợi ý thông số vẽ. |

### `frontend/js/stores/`

| Tệp | Token | Vai trò |
|---|---|---|
| `draftstore.js` | ~878 | danh sách bản thảo (GET /api/draw/drafts), dùng chung cho tab Tạo bản vẽ và Hàng đợi |
| `jobstore.js` | ~253 | tệp G-code đang nạp ở trình duyệt. control.js ghi, preview.js đọc. |
| `macros.js` | ~1,253 | dữ liệu macro dùng chung (Dock đọc/ghi, không import view nào). |

### `frontend/js/views/`

| Tệp | Token | Vai trò |
|---|---|---|
| `auth.js` | ~695 | khung "Khách / Quản lý" ở đầu trang: chủ ghi #auth-box và các phần tử con. |
| `boardfiles.js` | ~2,450 | Cài đặt → Bộ nhớ mạch: tệp trong flash (LocalFS) của mạch MKS, như trình quản lý tệp của WebUI. |
| `control.js` | ~11,469 | Tab Điều khiển. |
| `customer.js` | ~2,418 | ảnh khách gửi (backend: api/customer.py, services/customer.py). |
| `dock.js` | ~2,833 | khối tiện ích bên trái, luôn có mặt ở mọi tab. |
| `drafts.js` | ~4,755 | danh sách bản thảo ở HAI nơi (cùng dữ liệu từ stores/draftstore.js): |
| `drawing.js` | ~12,911 | Tab Tạo bản vẽ: điều phối. Luồng (docs/05_TAB_TAO_BAN_VE.md mục 4): |
| `header.js` | ~1,562 | chỉ báo ở đầu trang: backend / máy / công việc, ô trạng thái trên |
| `jobchart.js` | ~6,448 | Biểu đồ số liệu chạy máy, nằm trong "Khung nhìn 2D" của tab Điều khiển (nút chuyển [Đường vẽ | Biểu đồ]). |
| `preview.js` | ~6,794 | Khung nhìn 2D. Chủ sở hữu của #preview-canvas và thanh phát lại. |
| `settings.js` | ~14,804 | Tab Cài đặt. Một hàm vào cửa, mỗi khối trên giao diện một hàm: |
| `share.js` | ~843 | nút QR trên header: hiện địa chỉ để mở giao diện từ máy khác (mạng nhà và/hoặc Internet) kèm mã QR. |
| `storage.js` | ~1,834 | Cài đặt → Lưu trữ dữ liệu: XEM (không sửa) nội dung thư mục dữ liệu của máy chủ. |
| `terminal.js` | ~3,878 | CHỦ SỞ HỮU DUY NHẤT của #terminal-output và các nút an toàn. |

### `frontend/js/views/beta/`

| Tệp | Token | Vai trò |
|---|---|---|
| `fonteditor.js` | ~7,142 | Trang con "Soạn font" trong tab Viết chữ (P15 B6 Bước 4–5). |
| `fontmodel.js` | ~2,519 | hàm thuần cho trình soạn font Hershey (test: frontend/tests/fonteditor.test.mjs). |
| `index.js` | ~6,536 | Tab Beta "In trang PDF" (docs/10_TAB_BETA_PDF.md). Luồng: |
| `model.js` | ~1,614 | hàm thuần của tab Beta (có test: frontend/tests/beta.test.mjs). Không đụng DOM, không gọi mạng. |

### `frontend/js/views/drawing/`

| Tệp | Token | Vai trò |
|---|---|---|
| `canvas.js` | ~6,920 | canvas khung vẽ: tờ giấy (A6/A5/A4 như khung dán thật trên bàn), lề, nét xem nháp |
| `crop.js` | ~3,108 | cắt ảnh ngay trên khung "ảnh gốc" của tab Tạo bản vẽ. |
| `params.js` | ~8,142 | các ô thông số của tab Tạo bản vẽ <-> dữ liệu gửi backend. |
| `presets.js` | ~1,551 | bộ thông số dựng sẵn cho tiền xử lý ảnh + kiểu nét (chỉ là dữ liệu). |
| `subject.js` | ~4,201 | khoanh vùng chủ thể trên ảnh gốc (elip / chữ nhật). Ngoài vùng bản vẽ nhạt đi (backend |
| `tonepreview.js` | ~1,124 | khung "ảnh gốc" của tab Tạo bản vẽ: xem ảnh gốc hoặc ảnh SAU chỉnh sáng |

### `frontend/locales/`

| Tệp | Token | Vai trò |
|---|---|---|
| `en.json` | ~26,907 |  |
| `vi.json` | ~26,089 |  |

### `frontend/tests/`

| Tệp | Token | Vai trò |
|---|---|---|
| `beta.test.mjs` | ~1,051 | Kiểm views/beta/model.js: node --test frontend/tests/beta.test.mjs |
| `chart.test.mjs` | ~904 | Kiểm lib/chart.js (vạch trục, tìm cột theo thời gian, bảng so sánh). Chạy: node --test frontend/tests/chart.te |
| `fonteditor.test.mjs` | ~2,372 | Kiểm views/beta/fontmodel.js: node --test frontend/tests/fonteditor.test.mjs |
| `gcode.test.mjs` | ~3,298 | Kiểm lib/gcode.js (bộ đọc G-code quyết định xem trước + cảnh báo). Chạy: node --test frontend/tests/gcode.test |
| `imageprep.test.mjs` | ~1,403 | Đối chiếu lib/imageprep.js với backend: node --test frontend/tests/imageprep.test.mjs |
| `locales.test.mjs` | ~616 | Kiểm tệp dịch: không trùng khóa (JSON.parse nuốt âm thầm, khóa sau đè khóa trước: từng làm tờ hiệu chỉnh tông  |
| `notify.test.mjs` | ~327 | Kiểm lib/notify.js (phần thuần): node --test frontend/tests/notify.test.mjs |
| `odometer.test.mjs` | ~390 | Số lăn: chỉ chữ số phần nguyên đổi mới lăn, hướng theo tăng / giảm. node --test frontend/tests/odometer.test.m |
| `paper.test.mjs` | ~1,895 | Đối chiếu lib/paper.js với backend (layout.py). Sinh bởi script từ chính backend — chạy: node --test frontend/ |
| `preview.test.mjs` | ~561 | Kiểm views/preview.js phần thuần: makeTransform (mapX / mapY phải khớp toScreen, vì vòng lặp vẽ tệp dùng mapX  |
| `subject.test.mjs` | ~987 | Kiểm lib/subject.js: node --test frontend/tests/subject.test.mjs |
| `suggest.test.mjs` | ~1,453 |  |

### `tools/`

| Tệp | Token | Vai trò |
|---|---|---|
| `do_duong_truyen.py` | ~2,398 | Đo đường truyền: tới mạch (USB / Wi-Fi telnet / máy giả) hoặc tới máy chủ qua tên miền (Cloudflare). |
| `do_muc_that.py` | ~1,230 | Đo sai tông của một kiểu tô trên ẢNH THẬT, trước / sau vòng sửa sai (backend/app/services/drawing/refine.py). |
| `do_thoi_gian.py` | ~5,284 | Đo thời gian từng bước + RAM đỉnh của dây chuyền ảnh -> nét -> G-code, để so laptop với MiniPC. |
| `doc_log_chay.py` | ~1,390 | Đọc nhật ký chạy máy data/job_logs/<id>.csv (services/joblog.py): hàng đợi cạn lúc nào, tốc độ thật, từng vùng |
| `doc_thang_tong.py` | ~3,352 | Đọc ảnh chụp Thang tông / tờ hiệu chỉnh tông -> độ đậm mắt thấy của 16 ô (docs/11 mục 2, docs/06 mục 8.12). |
| `kiem_tra_vpype.py` | ~153 |  |
| `mo_phong_gui_lenh.py` | ~2,975 | Mô phỏng gửi G-code qua mạng có trễ: so 3 cách gửi để chọn cỡ kho lệnh cho ESP32-S3 (docs/07 mục 13). |
| `mo_phong_muc.py` | ~1,921 | Mô phỏng mực: nét (mm) -> ảnh độ phủ mực với bề rộng nét thật, so với độ đậm mong muốn. Không cần in giấy. |
| `tao_gcode_thu.py` | ~1,708 | Sinh sẵn các tệp G-code cho các bài thử máy (docs/11_THU_NGHIEM.md mục 6). Chỉ dùng thư viện chuẩn. |
| `xem_thu_kieu_ve.py` | ~1,664 | Vẽ thử một ảnh với nhiều kiểu tô / preset ra PNG để so (không cần mở giao diện), kèm số nét, thời gian ước tín |
| `xuat_ngu_canh.py` | ~4,888 | Xuất mã nguồn thành MỘT tệp markdown gọn để đưa cho AI khác, tiết kiệm token. |

### `worklogs/`

| Tệp | Token | Vai trò |
|---|---|---|
| `P00-thu-nghiem.md` | ~4,577 |  |
| `P00-viec-can-lam.md` | ~6,522 |  |
| `P01-esp32-s3-cau-noi-27-11.md` | ~7,533 |  |
| `P02-do-mach-tai-nha-28-11.md` | ~3,176 |  |
| `P03-hieu-duong-truyen-28-11.md` | ~4,193 |  |
| `P04-ra-soat-docs-va-phieu-29-11.md` | ~6,632 |  |
| `P05-ra-soat-test-26-11.md` | ~4,228 |  |
| `P06-wifi-telnet-26-11.md` | ~9,574 |  |
| `P07-loi-duong-truyen-29-11.md` | ~2,772 |  |
| `P08-ra-soat-md-sau-khi-tach-29-11.md` | ~1,476 |  |
| `P09-tong-hop-docs-sau-dot-sua-03-12.md` | ~3,534 |  |
| `P10-on-dinh-esp-va-tiep-tuc-tu-hold-04-12.md` | ~4,254 |  |
| `P11-che-do-net-va-mang-04-12.md` | ~6,644 |  |
| `P12-hieu-chinh-but-marvy-02-05-12.md` | ~2,102 |  |
| `P13-ra-soat-docs-sau-dot-sua-05-12.md` | ~2,197 |  |
| `P14-net-mang-nhieu-mau-va-phong-anh-net-vien-05-12.md` | ~4,005 |  |
| `P15-don-ton-dong-va-hoan-thien-tab-beta-07-12.md` | ~5,728 |  |
| `P16-loi-uart-esp-mks-va-tu-chay-tiep-10-12.md` | ~2,151 |  |
| `README.md` | ~2,720 |  |
