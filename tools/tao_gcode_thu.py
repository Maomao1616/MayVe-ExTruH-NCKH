"""Sinh sẵn các tệp G-code cho các bài thử máy (docs/11_THU_NGHIEM.md mục 6). Chỉ dùng thư viện chuẩn.

    python tools/tao_gcode_thu.py                 # ghi vào export/test-gcode/ (không lên Git)
    python tools/tao_gcode_thu.py --up 3 --down 0 --pen-feed 3000 --out thu-muc-khac
    python tools/tao_gcode_thu.py --uart          # 2 tệp thử dây UART ESP <-> MKS (10/12/2026)

Nạp từng tệp ở tab Điều khiển → Xem trước → Chạy như mọi G-code khác. Z lấy theo hồ sơ máy (mặc định 3 / 0).
Mọi tệp nằm trong vùng 285 × 318 mm, chỉ dùng G0 / G1 / G4, không đổi gốc tọa độ, không Home.

Từ 09/11/2026 các bộ sinh nằm ở backend/app/services/drawing/testgcode.py (dùng chung với giao diện: Cài đặt → "Tờ thử /
hiệu chỉnh" tạo thẳng bản thảo, khỏi chạy lệnh tay). Tệp này chỉ còn là lớp vỏ dòng lệnh; tên hàm giữ nguyên.
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Nạp theo đường dẫn tệp (không `import app...`): chạy được cả khi chưa cài thư viện ảnh của backend.
_spec = importlib.util.spec_from_file_location("testgcode", ROOT / "backend" / "app" / "services" / "drawing" / "testgcode.py")
_core = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_core)

WORK_W, WORK_H = _core.WORK_W, _core.WORK_H
num, Writer = _core.num, _core.Writer
lift_cost, lost_steps, accel = _core.lift_cost, _core.lost_steps, _core.accel
speed_strips, drag_test, build_all = _core.speed_strips, _core.drag_test, _core.build_all


# --- Thử dây UART ESP32-S3 <-> MKS (10/12/2026, worklogs/P10 mục "Phân tích log buổi chạy 10/12") ----------------------
# Máy chủ gửi đúng mà MKS nhận sai 1 bit (`.` -> `*`): đo xem dây UART lỗi bao nhiêu khi động cơ đứng yên / đang chạy.
# Tệp đi tới giữa vùng vẽ (bút nâng) rồi chạy G91 (tương đối): mỗi cặp dòng đi rồi về đúng chỗ cũ, nên ký tự bị
# lật bit lộ ra thành `error:` (tác vụ dừng) hoặc thành LỆCH VỊ TRÍ cuối bài. Lật một chữ số chỉ dời tối đa ~10 mm.
UART_DISTANCES = (1.357, 2.468, 0.975, 2.031, 1.864, 0.642)   # đủ 10 chữ số 0-9 và dấu `.` / `-` để mọi bit đều được thử
UART_STILL_LINES = 20000        # dòng "đứng yên" (G1 0 mm): MKS chỉ đọc lệnh, động cơ không bước
UART_MOVE_LINES = 10000         # dòng "chạy nhẹ" (đi rồi về 1-2,5 mm): động cơ bước liên tục như khi vẽ
UART_MOVE_FEED = 3000.0         # mm/phút: đủ nhanh để động cơ chạy liên tục, đủ chậm để dễ quan sát


def uart_test(up: float, pen_feed: float, *, moving: bool, lines: int | None = None,
              feed: float = UART_MOVE_FEED) -> str:
    """G-code thử dây UART. moving=False: G1 0 mm (đứng yên); True: cặp G1 đi rồi về (tổng dịch chuyển = 0)."""
    count = lines if lines is not None else (UART_MOVE_LINES if moving else UART_STILL_LINES)
    count -= count % 2
    cx, cy = num(WORK_W / 2), num(WORK_H / 2)
    kind = "chạy nhẹ" if moving else "đứng yên"
    out = [
        f"; Thử dây UART ESP32-S3 <-> MKS ({kind}, {count} dòng). Bút NÂNG suốt bài, không có nét vẽ.",
        f"; Cuối bài đọc WPos: phải đúng X{cx} Y{cy}. Lệch = có dòng bị lật bit mà máy không báo lỗi.",
        "; Tác vụ dừng vì error:N = dòng hỏng có báo lỗi: ghi số dòng rồi CHẠY LẠI TỆP (G91 không tiếp tục từ điểm dừng được).",
        "G21",
        "G90",
        f"G1 Z{num(up)} F{num(pen_feed)}",
        f"G0 X{cx} Y{cy}",
        "G91",
    ]
    for i in range(count // 2):
        if moving:
            dx = UART_DISTANCES[i % len(UART_DISTANCES)]
            dy = UART_DISTANCES[(i + 3) % len(UART_DISTANCES)]
            out.append(f"G1 X{dx:.3f} Y{dy:.3f} F{num(feed)}")
            out.append(f"G1 X-{dx:.3f} Y-{dy:.3f}")
        else:
            out.append(f"G1 X0.000 Y0.000 F{num(feed)}")
            out.append("G1 X0.000 Y0.000")
    out.append("G90")
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description="Sinh G-code cho các bài thử tốc độ (docs/11_THU_NGHIEM.md mục 6).")
    ap.add_argument("--up", type=float, default=3.0, help="Z khi nâng bút (mm), mặc định 3")
    ap.add_argument("--down", type=float, default=0.0, help="Z khi hạ bút (mm), mặc định 0")
    ap.add_argument("--pen-feed", type=float, default=3000.0, help="tốc độ nâng bút (mm/phút), mặc định 3000")
    ap.add_argument("--down-feed", type=float, default=2000.0, help="tốc độ hạ bút (mm/phút), mặc định 2000")
    ap.add_argument("--draw-feed", type=float, default=8000.0, help="tốc độ vẽ (mm/phút), mặc định 8000")
    ap.add_argument("--out", default=str(ROOT / "export" / "test-gcode"), help="thư mục ghi (mặc định export/test-gcode)")
    ap.add_argument("--uart", action="store_true",
                    help="chỉ sinh 2 tệp thử dây UART ESP <-> MKS (uart-1-dung-yen, uart-2-chay-nhe)")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")          # console Windows (cp1252) không in được tiếng Việt
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.uart:
        files = {"uart-1-dung-yen.gcode": uart_test(args.up, args.pen_feed, moving=False),
                 "uart-2-chay-nhe.gcode": uart_test(args.up, args.pen_feed, moving=True)}
    else:
        files = build_all(args.up, args.down, args.pen_feed, args.draw_feed, args.down_feed)
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8")
        print(f"{name}: {text.count(chr(10))} dòng")
    print(f"Đã ghi vào {out}")


if __name__ == "__main__":
    main()
