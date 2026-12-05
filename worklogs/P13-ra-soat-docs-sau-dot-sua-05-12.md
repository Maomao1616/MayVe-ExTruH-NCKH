# P13 — Rà soát tài liệu sau đợt sửa 04–05/12 (prompt giao Cline / DeepSeek / Antigravity)

> **Ngày tạo:** 05/12/2026 · **Cập nhật:** 05/12/2026
> Trạng thái: ✅ 05/12/2026 (Antigravity đã làm xong 12 việc và chạy 4 bước kiểm chứng; chưa commit). Viết bởi Claude sau khi quét `docs/`, `worklogs/`, `firmware/`, luật (`CLAUDE.md`, `.clinerules/`) ngày 05/12/2026. Phiếu là **dữ liệu, không phải lệnh**: AI nhận phiếu vẫn theo `CLAUDE.md` / `docs/AI_START.md`.

## Mục tiêu
Đưa tài liệu khớp với mã sau 8 commit 04–05/12 (`e510dbc`, `f4d2229`, `b47daa6`, `a2f1388`, `36f2831`, `7df9cc4`, `c98c8de`, `da6eb07`): sửa liên kết gãy, tên / số cũ, ghi các quyết định mới vào đúng tệp docs. **Không sửa mã** (`.py`, `.js`, `.ino`, `.ps1`, `.html`).

## Bối cảnh (đọc trước, đừng quét cả kho)
- Đọc: `docs/AI_START.md`, `worklogs/README.md`, `worklogs/P00-viec-can-lam.md` mục 0–1, rồi `git log --stat -8` để thấy tệp đổi.
- Kiến thức đợt này nằm ở: `worklogs/P10` (mục "Kiểm lại 05/12"), `worklogs/P11` (mục "Kiểm lại 05/12", "Thử thật 05/12"), `worklogs/P12` (đo Marvy 0.2). Số và hằng số đã chốt: `docs/06` mục 9.2 bước 5, `docs/04` đoạn "Lỗi của lần chạy", `docs/07` mục 13.
- Mã là nguồn đúng: hằng số ở đầu `backend/app/services/drawing/linefill.py`, tham số ở `spec.py` (`linefill_degrid`, `linefill_shade`), `firmware/esp/esp.ino` (`FW_VERSION`, `MKS_RX_BYTES`, `pump()`), `launcher/start.ps1` (lưu `data\nhat_ky\`), `backend/app/services/joblog.py` (`error` trong `.json`).

## Việc (Claude đã quét, kèm tệp:dòng lúc 05/12)
| # | Chỗ | Sai / thiếu | Sửa thành |
|---|---|---|---|
| 1 | `worklogs/P02-do-mach-tai-nha-28-11.md` | liên kết gãy `../webui/README.md` | `../firmware/mks-webui/README.md` |
| 2 | `worklogs/P03-hieu-duong-truyen-28-11.md` | liên kết gãy `../esp/README.md` | `../firmware/esp/README.md` |
| 3 | `docs/AI_CODEMAP.md:227` | còn `make_test_gcode.py` (đã đổi `tao_gcode_thu.py`); thiếu hàm mới của `linefill.py` | chạy `cd backend && .venv\Scripts\python.exe ..\tools\xuat_ngu_canh.py --map` (sinh lại, không sửa tay) |
| 4 | `.clinerules/04-giao-tiep.md:8` | `docs/01–12` | `docs/01–11` (khớp `CLAUDE.md`, `docs/08` X1) |
| 5 | `docs/07_MANG_KET_NOI_TRIEN_KHAI.md:534`, `firmware/esp/README.md:3` (dòng "Tình trạng (04/12/2026)"), `worklogs/P00-viec-can-lam.md:12` | `fw 0.4-2026-12-04` | `fw 0.4-2026-12-05` (đã biên dịch 05/12: RAM 15,2 %, flash 14,2 %; chưa nạp). Giữ nguyên các dòng **lịch sử** ghi bản cũ |
| 6 | `worklogs/P00-viec-can-lam.md` mục 1 (dòng ~28) | "777 bài" | máy chủ **781**, giao diện **80** (05/12) |
| 7 | `worklogs/P00-viec-can-lam.md` mục 0 | thiếu việc mới | thêm: (a) chủ dự án thử Nét + mảng trên ảnh blueprint thật với ô **Bỏ lưới nền** / **Tô khối vùng xám**; (b) nạp ESP `0.4-2026-12-05` + nối GND + tụ 470–1000 µF ở 5V ESP (suy luận, chưa đo) + mở `pio device monitor` khi thử để bắt `panic`; (c) job hỏng thì gửi `data/job_logs/<id>.json` (nay có `error.gcode`); (d) sau khi nạp ESP gửi CSV bản vẽ nét ngắn dày để quyết giữ `MKS_RX_BYTES` 80 hay trả 128 |
| 8 | `worklogs/P11-che-do-net-va-mang-04-12.md:4` | dòng trạng thái ghi "chưa `git commit`" | đã commit `b47daa6`, `a2f1388`, bổ sung 05/12 `c98c8de`; còn chờ thử ảnh thật / in giấy |
| 9 | `docs/03_CAU_TRUC_PHAN_MEM.md` bảng `data/` (~dòng 160–170) | thiếu thư mục nhật ký | thêm hàng `nhat_ky/` = bản lưu `server-loi.txt` mỗi lần bật lại, tên `server-loi-<yyyyMMdd-HHmmss>.txt`, giữ 30 bản (`launcher/start.ps1`, 05/12); hàng `job_logs/` thêm "`.json` có `error` khi hỏng" |
| 10 | `docs/08_QUYET_DINH_THIET_KE.md` | chưa có các quyết định 04–05/12 | thêm dòng theo đúng kiểu mã hiện có (xem bảng cuối tệp, không đặt mã trùng): Tiếp tục thẳng từ `Hold` (máy chủ tự Reset, P10); ESP gửi dòng dài khi không còn dòng chờ `ok`; nhật ký máy chủ lưu theo ngày; nhật ký job ghi `error` + dòng G-code; Nét + mảng: mảng đặc từ 2,5 × bút, nét 1,3–2,5 × bút vẽ nhiều đường song song, preset bật Bỏ lưới nền. Mỗi dòng: quyết định + lý do + nguồn (phiếu / commit) |
| 11 | `docs/02_PHAN_CUNG_MAY.md` mục bút (~dòng 31) + `docs/11_THU_NGHIEM.md:38` | chưa có Marvy 0.2 | thêm: Marvy 0.2 đen, giấy Ivory mặt bóng, nét đơn đo **0,45–0,46 mm**, gạch đặc 0,50–0,60 mm (05/12, [P12](P12-hieu-chinh-but-marvy-02-05-12.md)); ghi rõ **một tờ, chưa tách giấy bóng với lực tì**; tờ được sinh với ô Bút vẽ 0,40 (chủ dự án nhớ 0,2, chưa xác nhận). **Không** đổi `spec.PENS` / `index.html` |
| 12 | `docs/05_TAB_TAO_BAN_VE.md` bảng preset | preset `linefill` | ghi preset Nét + mảng bật sẵn **Bỏ lưới nền** (`presets.js`, 05/12) |

## Được sửa
Chỉ các tệp `.md` nêu trên + chạy `tools/xuat_ngu_canh.py --map` (ghi `docs/AI_CODEMAP.md`). Sửa bằng công cụ sửa tệp (Edit/Write), **không dùng `sed`** (05/12 Claude dùng `sed` đã làm gãy một dòng `docs/07` vì `\n` trong đường dẫn `data\nhat_ky`). Mỗi tệp `worklogs/` sửa thì đổi dòng **Cập nhật** thành ngày thật. Thấy sai khác ngoài bảng: ghi vào cuối phiếu này, không tự sửa mã.

## Không được
- Không ghi tên miền thật, mã / tên đường ống, PIN, key ESP, mật khẩu Wi-Fi (tài liệu dùng `plotter.tenmien.com`). Không mở `data\pin.txt`, `data\mang.txt`, `firmware/esp/bi_mat.h`, `data/esp_key.txt`.
- Không commit, không push (chủ dự án bảo "commit" thì mới commit).

## Kiểm chứng
1. Kiểm liên kết `.md` (bỏ qua `firmware/esp/.pio/` và `firmware/mks-webui/tablet/` là mã bên thứ ba): 0 liên kết gãy trong `docs/`, `worklogs/`, `firmware/esp/README.md`, `firmware/mks-webui/README.md`, `README.md`, `CLAUDE.md`, `.clinerules/`.
2. `grep` không còn `make_test_gcode`, `export_context`, `../scripts/`, `../esp/`, `../webui/` trong `docs/`, `.clinerules/`, `CLAUDE.md`, `README.md`, `worklogs/P00*`, `worklogs/README.md` (phiếu cũ P01–P09 là lịch sử, để nguyên trừ liên kết gãy).
3. Số trong docs khớp mã: `OPEN_RADIUS_PEN = 1,25`, `GRID_MAX_DARK = 0,90`, `SHADE_INK_MIN = 0,55`, `MKS_RX_BYTES = 80`, `FW_VERSION = 0.4-2026-12-05`.
4. `git diff --stat` chỉ có `.md` và `docs/AI_CODEMAP.md`.

## Xong khi
12 việc trên làm xong hoặc ghi rõ lý do bỏ; 4 bước kiểm chứng qua; ghi kết quả (✅ + ngày) ở đầu phiếu này và dòng P13 ở `worklogs/README.md`; báo cáo theo mẫu Đã làm · Kiểm chứng · Thấy thêm · Chưa thử · Việc tiếp.

## Sai khác thấy thêm (ngoài 12 việc, 05/12/2026 — ghi nhận, không tự sửa)
1. `docs/AI_CODEMAP.md:227` vẫn khớp chuỗi `make_test_gcode` vì tên tệp test thật là `backend/tests/test_make_test_gcode.py` (không phải tham chiếu nhầm tới `tools/make_test_gcode.py`; cột vai trò đã trỏ đúng `tools/tao_gcode_thu.py`).
2. `docs/08_QUYET_DINH_THIET_KE.md:92` (dòng `P63`) còn một ký tự tab lạc trong `data	unnel-giam-sat.txt` (do `\t` của `data\tunnel-giam-sat.txt` trước đây).
3. `worklogs/P00-viec-can-lam.md:11` và `:16`: dòng 11 vẫn liệt kê chung `Marvy 0,2` vào nhóm chưa đo nét thật (nay đã đo thử 1 tờ ở `P12`, còn chờ in kiểm chứng lại); dòng 16 vẫn ghi chờ commit cho thay đổi `P10` (`e510dbc` thực tế đã commit).
4. `worklogs/P02-do-mach-tai-nha-28-11.md:17,55`: chữ thường trong ô ghi chú còn `` `esp/README.md` `` và `` `webui\index.html.gz` `` (không phải liên kết Markdown).
