# webui/ — mã nguồn trang WebUI nạp vào mạch MKS (FluidNC)

Đây là trang bấm nút có sẵn **trong mạch** (mở `http://fluidnc.local` hoặc `192.168.0.1` khi mạch tự phát Wi-Fi). Nó là đường cứu hộ, **không** thay phần mềm ExtruXY. Giải thích đầy đủ: `docs/07` mục 12.

## Nguồn gốc và giấy phép
| | |
|---|---|
| Gốc | `github.com/MitchBradley/ESP3D-WEBUI`, nhánh `revamp`, commit `028ae9cf` (13/10/2026). Bản FluidNC tách từ ESP3D-WEBUI 2.x của Luc Lebosse |
| Bản trên mạch hiện nay | `@a690c889` (đi kèm FluidNC 4.1.1), **111 625 byte** (tệp `D:\index.html.gz`, giữ để trả về). Giải nén ra: **một tệp duy nhất** 505 KB (JS, CSS, HTML chung), dùng **Bootstrap 3.3.7**, JS gọi mạch qua WebSocket |
| `tablet/` | Repo con `MitchBradley/WebUI-tablet-extension` `v1.22.0`, chép thẳng (không phải submodule) |
| Giấy phép | Phần chính **GPL-3.0** (`LICENSE`); `tablet/` **MIT** (`tablet/LICENSE`). GPL: được sửa và phát hành lại, nhưng **phải công khai mã đã sửa** (chính thư mục này) và giữ giấy phép |
| README gốc | `README-goc.md` (tiếng Anh, giữ nguyên) |

Không lấy ESP3D-WEBUI 3.x (`luc-github/ESP3D-WEBUI`): bản đó chỉ ghi hỗ trợ ESP3D 3.1, grblHAL, không có FluidNC. Bản `revamp` mới hơn 12 commit so với bản trên mạch và chạy được với 4.1.1; tính năng `/ui/<tên>/` chỉ bật khi đặt WebUI ở đó (ta đặt ở gốc `/`).

## Đóng gói (cần Node.js; đã thử Node 24.22, npm 11.19)
```
cd webui
npm ci --ignore-scripts      # cài đúng phiên bản trong package-lock.json, không chạy script của gói
npx gulp package --lang en   # ra webui/index.html.gz (~121 KB; bản đang có 28/11 = 122 999 byte, thêm CSS bản thảo)
```
- `node_modules/`, `dist/`, `index.html.gz` không lên Git (`.gitignore`).
- Dòng phiên bản trong trang: `MitchBradley/ESP3D-WEBUI@028ae9cf+ExtruXY@<commit ExtruXY>` (`gulpfile.js`, hàm `replaceVersion`).
- **Không** chạy `tablet/build.ps1` / `build.sh`: script đó gửi mã lên trang nén trên mạng; gói chính lấy thẳng `tablet/src/tablet/*.js`.

Kiểm 27/11/2026: đóng lại bản `a690c889` bằng cách này ra **cùng 330 hàm, 370 `id`** với tệp tải từ mạch (khác thứ tự ghép JS, lệch 51 byte).

## Luật sửa
- **Chỉ đổi giao diện, giữ nguyên chức năng.** JS tìm phần tử bằng `id(...)` (442 chỗ): **không đổi, không xóa `id` nào**. Hai chỗ dựa vào cha/con: `www/js/tabs.js` dòng 8 và 15 (nút tab và nội dung tab phải nằm trong khối có `id` của thanh tab).
- Ẩn phần không dùng (spindle, laser, trục A B C, macro rỗng) bằng CSS, không xóa HTML.
- Sửa ở `www/sub/*.html` (từng khối), `www/css/*.css`. Ghi mỗi thay đổi so với gốc vào bảng dưới.
- Nạp lên mạch: **chủ dự án tự làm** (tab Tệp của WebUI, tải lên đúng tên `index.html.gz`), giữ `D:\index.html.gz` để trả lại. Trước khi nạp xem bộ nhớ tệp còn trống đủ ~121 KB không.

## Quản lý tệp bộ nhớ flash của mạch (WebUI gốc đã có, không sửa)
- Khối **SD Files** ở Dashboard chỉ dành cho thẻ SD (`files.js` dùng `FILE_VOLUME_SD`, gọi `/upload`). Mạch MKS của mình không khai `sdcard` nên khối này luôn báo "No SD card".
- Tệp **flash** (LocalFS: cấu hình, `index.html.gz`, macro) nằm ở tab **FluidNC**, nút thư mục xanh lá (tooltip "Manage local files", `sub/settingstab.html:22`). Nút gọi `SPIFFSdlg('/')`, mở hộp thoại có tải về, nạp, xóa, đổi tên, tạo thư mục (`js/SPIFFSdlg.js`, `FILE_VOLUME_FLASH`, gọi `/files`).
- Web mình có khối tương đương ở Cài đặt → **Bộ nhớ mạch** (`views/boardfiles.js`), thêm nút Chạy tệp.

## Đã sửa so với gốc
| Ngày | Tệp | Sửa gì |
|---|---|---|
| 27/11/2026 | `gulpfile.js` | Dòng phiên bản ghi gốc `@028ae9cf` + commit ExtruXY (trước: ghi commit ExtruXY như thể của MitchBradley) |
| 28/11/2026 | `www/images/jogdial.svg`, `tablet/src/tablet/populate-dom.js`, `tablet/src/tablet/tablet.js` | **Đảo vị trí Y** cho giống tab Điều khiển (↑ = Y−, ↓ = Y+): bánh xe đổi lệnh của 8 vùng bấm và hai nhãn `±Y`; tab Tablet đổi chỗ hai nút Y và phím ↑ ↓. Lệnh mỗi nút **không đổi** (nút `Y+` vẫn gửi `Y+`), chỉ đổi chỗ đặt. Đã thử bằng cách bấm giả trên mạch giả; chưa thử trên máy thật |
| 28/11/2026 | `www/sub/controlspanel.html` | Thêm khối **Bút** 3 nút (`pen_up_btn` / `pen_mid_btn` / `pen_down_btn`): Lên Z5, Giữa Z3, Xuống Z0, gửi `$J=G90 G21 F3000 Z…` (Z làm việc, nhảy tuyệt đối). Muốn đổi độ cao: sửa số Z trong lệnh và nhãn ngay cạnh. Số khớp `frontend/js/core/config.js` (`penUpZ` / `penMidZ` / `penDownZ` / `penFeed`) |
| 28/11/2026 | `www/css/zz-extruxy.css` (mới) | **Bản thảo** giao diện: màu theo `tokens.css`; Dashboard xếp hai cột như tab Điều khiển của web mình (trái: Controls + SD Files, phải: GRBL gọn + Commands); ẩn Override / spindle / flood / mist / trục A. Chỉ CSS, không đụng HTML và JS. Tên `zz-` để gulp gộp nó **sau** các tệp CSS khác. Xem trước bằng mạch giả (`scratchpad`), chưa nạp vào mạch thật |
