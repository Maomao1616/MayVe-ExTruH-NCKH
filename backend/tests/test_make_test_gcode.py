"""tools/tao_gcode_thu.py: các tệp bài thử tốc độ phải qua bộ làm sạch G-code của backend và nằm trong vùng máy."""
import importlib.util
import re
from pathlib import Path

from app.services.job import clean_gcode

ROOT = Path(__file__).resolve().parents[2]


def load_tool():
    spec = importlib.util.spec_from_file_location("tao_gcode_thu", ROOT / "tools" / "tao_gcode_thu.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_test_file_passes_the_backend_cleaner_and_stays_in_the_work_area():
    tool = load_tool()
    files = tool.build_all(3.0, 0.0, 3000.0, 5000.0, 2000.0)
    assert len(files) >= 9
    for name, text in files.items():
        cleaned = clean_gcode(text.splitlines())
        assert cleaned, name
        xs = [float(v) for v in re.findall(r"X(-?[\d.]+)", text)]
        ys = [float(v) for v in re.findall(r"Y(-?[\d.]+)", text)]
        assert min(xs) >= 0 and max(xs) <= tool.WORK_W, name
        assert min(ys) >= 0 and max(ys) <= tool.WORK_H, name
        assert not re.search(r"\$|G10|G92|G28|G53|G5[5-9]", text), name       # không đổi gốc, không Home


def test_lift_cost_has_100_strokes_and_the_requested_delay():
    tool = load_tool()
    text = tool.lift_cost(5.0, 0.0, 3000.0, 3000.0, delay=0.05)
    assert text.count("G1 Z0") == 100 and text.count("G4 P0.05") >= 200
    low = tool.lift_cost(5.0, 0.0, 3000.0, 3000.0, delay=0.1, up_z=2.0)
    assert "G1 Z2 " in low and "G1 Z5 " not in low.split("\n", 3)[3]


def test_lost_steps_draws_the_same_cross_twice():
    tool = load_tool()
    text = tool.lost_steps(5.0, 0.0, 3000.0, 3000.0)
    assert text.count("G0 X8 Y15") == 2 and text.count("G0 X15 Y8") == 2


def test_down_feed_slows_only_the_descent_and_drag_test_travels_far():
    tool = load_tool()
    text = tool.drag_test(3.0, 0.0, 3000.0, 5000.0, delay=0.05, down_feed=2000.0)
    assert "G1 Z0 F2000" in text and "G1 Z3 F3000" in text
    xs = [float(v) for v in re.findall(r"G0 X(-?[\d.]+)", text)]
    assert max(xs) - min(xs) >= 240                      # chạy G0 dài: chỗ dễ lộ vệt kéo
    assert "G1 Z0 F3000" not in tool.lift_cost(3.0, 0.0, 3000.0, 5000.0, delay=0.05, down_feed=2000.0)


def test_uart_test_files_return_to_start_and_pass_the_cleaner():
    # 10/12/2026: tệp thử dây UART ESP <-> MKS (worklogs/P10): bút nâng, đi rồi về, tổng dịch chuyển G91 = 0
    tool = load_tool()
    for moving, lines in ((False, tool.UART_STILL_LINES), (True, tool.UART_MOVE_LINES)):
        text = tool.uart_test(3.0, 3000.0, moving=moving)
        cleaned = clean_gcode(text.splitlines())
        rel = cleaned[cleaned.index("G91") + 1:cleaned.index("G90", cleaned.index("G91"))]
        assert len(rel) == lines
        assert abs(sum(float(v) for v in re.findall(r"X(-?[\d.]+)", " ".join(rel)))) < 1e-9
        assert abs(sum(float(v) for v in re.findall(r"Y(-?[\d.]+)", " ".join(rel)))) < 1e-9
        assert "G1 Z3 F3000" in cleaned and not re.search(r"Z0\b|\$|G10|G92|G28|G53", text)   # bút nâng, không đổi gốc
        start = cleaned[cleaned.index("G91") - 1]
        assert start == f"G0 X{tool.num(tool.WORK_W / 2)} Y{tool.num(tool.WORK_H / 2)}"
        if moving:
            assert set("0123456789.-") <= set("".join(rel))    # mọi chữ số và dấu đều được gửi qua dây
