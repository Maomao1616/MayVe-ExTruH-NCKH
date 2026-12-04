"""Kiểm thử chế độ Nét + mảng (drawing/linefill.py + pipeline raster với kind='linefill')."""
import io

import cv2
import numpy as np
from PIL import Image

from app.services.drawing import linefill, raster


def _ink_canvas(strokes: list, w_mm: float, h_mm: float, pen_mm: float, scale: int = 20) -> np.ndarray:
    """Dựng ảnh mực nhị phân ở độ phân giải cao (scale px/mm) với bề rộng đầu bút thật `pen_mm`."""
    canvas = np.zeros((round(h_mm * scale), round(w_mm * scale)), np.uint8)
    thick = max(1, round(pen_mm * scale))
    for s in strokes:
        pts = np.round(np.asarray(s, dtype=np.float32) * scale).astype(np.int32).reshape(-1, 1, 2)
        if len(pts) >= 2:
            cv2.polylines(canvas, [pts], False, 255, thick, cv2.LINE_AA)
    return canvas > 0


def test_thin_lines_produce_single_centerline_stroke():
    # Khung 20 x 20 mm, nét mảnh ngang rộng 0,25 mm (< bút 0,4 mm) -> chỉ đi 1 đường giữa
    w_mm = h_mm = 20.0
    px_mm = 0.08
    n = round(w_mm / px_mm)
    mask = np.zeros((n, n), dtype=bool)
    cy = n // 2
    mask[cy - 1:cy + 2, 25:-25] = True

    strokes = linefill.mask_to_strokes(mask, w_mm, h_mm, pen_mm=0.4)
    assert len(strokes) == 1
    ys = [y for _, y in strokes[0]]
    xs = [x for x, _ in strokes[0]]
    assert max(xs) - min(xs) > 14.0
    assert abs(sum(ys) / len(ys) - w_mm / 2) < 0.25


def test_solid_square_with_hole_fills_concentric_without_bleeding():
    # Ô 30 x 30 mm, hình vuông đặc 8 x 8 mm có lỗ trắng 2,4 x 2,4 mm ở giữa
    w_mm = h_mm = 30.0
    scale = 12  # 12 px/mm (~4,8 px mỗi bề rộng bút 0,4 mm)
    mask = np.zeros((round(h_mm * scale), round(w_mm * scale)), dtype=bool)
    mask[11 * scale:19 * scale, 11 * scale:19 * scale] = True
    mask[round(13.8 * scale):round(16.2 * scale), round(13.8 * scale):round(16.2 * scale)] = False

    strokes = linefill.mask_to_strokes(mask, w_mm, h_mm, pen_mm=0.4, fill_mode="concentric")
    assert len(strokes) >= 3  # nhiều vòng đồng tâm

    ink = _ink_canvas(strokes, w_mm, h_mm, pen_mm=0.4, scale=20)
    # 1. Ruột phần đặc (vành 12..13 mm) phải phủ kín gần hết
    ring_band = ink[round(11.6 * 20):round(13.2 * 20), round(12.0 * 20):round(18.0 * 20)]
    assert float(ring_band.mean()) >= 0.90
    # 2. Tâm lỗ trắng 2,4 x 2,4 mm (14,5..15,5 mm) phải sạch mực
    hole_core = ink[round(14.5 * 20):round(15.5 * 20), round(14.5 * 20):round(15.5 * 20)]
    assert float(hole_core.mean()) == 0.0
    # 3. Ngoài mép ngoài hơn 0,15 mm (cách biên > w/2) phải sạch mực
    outside = ink[round(10.0 * 20):round(10.7 * 20), round(11.0 * 20):round(19.0 * 20)]
    assert float(outside.mean()) == 0.0


def test_hatch_fill_mode_covers_solid_square():
    w_mm = h_mm = 20.0
    scale = 12
    mask = np.zeros((round(h_mm * scale), round(w_mm * scale)), dtype=bool)
    mask[5 * scale:15 * scale, 5 * scale:15 * scale] = True

    strokes = linefill.mask_to_strokes(mask, w_mm, h_mm, pen_mm=0.4, fill_mode="hatch", angle_deg=0.0)
    assert len(strokes) >= 10
    ink = _ink_canvas(strokes, w_mm, h_mm, pen_mm=0.4, scale=20)
    interior = ink[6 * 20:14 * 20, 6 * 20:14 * 20]
    assert float(interior.mean()) >= 0.90


def test_thin_stroke_touches_solid_block_boundary_without_gap():
    # Nét mảnh 0,25 mm đâm ngang vào hình vuông đặc 6 x 6 mm -> đầu nét mảnh phải cắm sát/vào tới biên mảng đặc
    w_mm = h_mm = 20.0
    scale = 12
    mask = np.zeros((round(h_mm * scale), round(w_mm * scale)), dtype=bool)
    mask[7 * scale:13 * scale, 10 * scale:16 * scale] = True
    cy = 10 * scale
    mask[cy - 1:cy + 2, 3 * scale:11 * scale] = True

    strokes = linefill.mask_to_strokes(mask, w_mm, h_mm, pen_mm=0.4, fill_mode="concentric")
    ink = _ink_canvas(strokes, w_mm, h_mm, pen_mm=0.4, scale=20)
    # Kiểm một dải mảnh dọc đường nối từ x=4 mm tới tận x=11 mm không bị đứt trắng
    strip = ink[round(9.8 * 20):round(10.2 * 20), 4 * 20:11 * 20]
    assert np.all(strip.any(axis=0))


def test_color_mono_mode_extracts_saturated_lines_on_white():
    # Đường màu vàng / xanh lơ sáng trên nền trắng: gray Otsu dễ bỏ sót, color_mono phải giữ được
    h = w = 240
    rgb = np.full((h, w, 3), 255, dtype=np.uint8)
    rgb[118:121, 20:220] = (240, 220, 30)   # vàng nhạt trên trắng
    rgb[40:200, 118:121] = (40, 190, 230)   # xanh lơ
    dark = 1.0 - np.mean(rgb.astype(np.float32), axis=2) / 255.0

    mask = linefill.build_mask(dark, rgb=rgb, color_mode="color_mono")
    assert mask[119, 100] and mask[100, 119]
    assert not mask[20, 20]


def test_build_raster_end_to_end_normal_blueprint_and_palette_warning():
    # Tạo PNG 1600x1600: nền trắng, mảng đặc + nét mảnh; so độ phân giải làm việc linefill (4,5 px/bút) > crosshatch (2 px/bút)
    arr = np.full((1600, 1600, 3), 255, dtype=np.uint8)
    arr[250:550, 250:550] = 0
    arr[950:960, 200:1400] = 0
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    png = buf.getvalue()

    opts = {
        "raster": {"pen_width_mm": 0.4},
        "style": {"kind": "linefill", "linefill_fill": "concentric", "linefill_color": "mono"},
        "layout": {"paper": "a5", "margin_mm": 5.0},
    }
    layers, _, info, warnings = raster.build_raster(png, "shape.png", opts)
    assert len(layers) == 1 and len(layers[0].strokes) >= 3
    assert info["work_px"]["w"] > 1200  # linefill (OVERSAMPLE_LINEFILL = 4,5) giữ nhiều chi tiết hơn mức 2,0 (~690 px)
    assert not warnings

    # Blueprint nền đen nét trắng (invert=True) + gửi palette=multi -> cảnh báo palette_ignored
    bp = io.BytesIO()
    Image.fromarray(255 - arr).save(bp, format="PNG")
    opts_bp = {
        "raster": {"pen_width_mm": 0.4},
        "style": {"kind": "linefill", "invert": True},
        "palette": {"mode": "multi"},
        "layout": {"paper": "a5", "margin_mm": 5.0},
    }
    layers_bp, _, _, warnings_bp = raster.build_raster(bp.getvalue(), "bp.png", opts_bp)
    assert len(layers_bp) == 1 and len(layers_bp[0].strokes) >= 3
    assert any(w["code"] == "palette_ignored" for w in warnings_bp)


def test_small_text_keeps_short_bars_and_dots():
    # Chữ nhỏ (~2,5 mm cao, nét mảnh ~0,16 mm ở 0,08 mm/px): chữ E (gạch giữa ngắn), dấu "-", chữ "i" (có chấm)
    scale_px = 12.5  # 0,08 mm/px
    w_mm, h_mm = 16.0, 8.0
    mask = np.zeros((round(h_mm * scale_px), round(w_mm * scale_px)), dtype=bool)
    # Chữ E tại x=2..4 mm, y=2,5..5,0 mm
    mask[round(2.5 * scale_px):round(5.0 * scale_px), round(2.0 * scale_px):round(2.2 * scale_px)] = True
    mask[round(2.5 * scale_px):round(2.7 * scale_px), round(2.0 * scale_px):round(3.6 * scale_px)] = True
    mask[round(3.7 * scale_px):round(3.9 * scale_px), round(2.0 * scale_px):round(3.2 * scale_px)] = True  # gạch giữa 1,2 mm
    mask[round(4.8 * scale_px):round(5.0 * scale_px), round(2.0 * scale_px):round(3.6 * scale_px)] = True
    # Gạch nối "-" tại x=5..6 mm
    mask[round(3.7 * scale_px):round(3.9 * scale_px), round(5.0 * scale_px):round(6.0 * scale_px)] = True
    # Chữ "i" nhỏ tại x=7,5 mm (dấu chấm 0,24 mm + thân 1,6 mm)
    mask[round(2.5 * scale_px):round(2.75 * scale_px), round(7.4 * scale_px):round(7.65 * scale_px)] = True
    mask[round(3.3 * scale_px):round(5.0 * scale_px), round(7.45 * scale_px):round(7.65 * scale_px)] = True

    strokes = linefill.mask_to_strokes(mask, w_mm, h_mm, pen_mm=0.4)
    ink = _ink_canvas(strokes, w_mm, h_mm, pen_mm=0.4, scale=20)
    assert len(strokes) >= 4
    # Gạch giữa chữ E và dấu chấm của chữ i phải còn nét mực
    assert ink[round(3.8 * 20), round(2.9 * 20)]
    assert ink[round(2.6 * 20), round(7.5 * 20)]
