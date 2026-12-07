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

    # Blueprint nền đen nét trắng (invert=True) chạy 1 bút sạch cảnh báo
    bp = io.BytesIO()
    Image.fromarray(255 - arr).save(bp, format="PNG")
    opts_bp = {
        "raster": {"pen_width_mm": 0.4},
        "style": {"kind": "linefill", "invert": True},
        "palette": {"mode": "mono"},
        "layout": {"paper": "a5", "margin_mm": 5.0},
    }
    layers_bp, _, _, warnings_bp = raster.build_raster(bp.getvalue(), "bp.png", opts_bp)
    assert len(layers_bp) == 1 and len(layers_bp[0].strokes) >= 3
    assert not warnings_bp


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


# --- 05/12/2026: bỏ lưới nền, nét đôi, tô khối, làm mượt ---------------------------------------------------------------
def _style(**kw):
    from types import SimpleNamespace
    base = dict(linefill_color="mono", linefill_fill="concentric", angle=45.0, linefill_degrid=False, linefill_shade=False)
    return SimpleNamespace(**{**base, **kw})


def _blueprint(scale=11.25, w_mm=60.0, h_mm=40.0):
    """Lưới xám nhạt 8 mm (đậm 0,4–0,7 xen kẽ, kiểu ảnh lưới bị ngưỡng cắt vụn) + nét đen thật cắt ngang + ô xám 0,35."""
    P = lambda v: int(round(v * scale))
    img = np.zeros((P(h_mm), P(w_mm)), np.float32)
    for i, x in enumerate(range(4, int(w_mm), 8)):
        img[:, P(x):P(x) + 2] = 0.4 if i % 2 else 0.7
    for i, y in enumerate(range(4, int(h_mm), 8)):
        img[P(y):P(y) + 2, :] = np.maximum(img[P(y):P(y) + 2, :], 0.7 if i % 2 else 0.4)
    img[P(30):P(30) + 3, P(5):P(55)] = 1.0                           # nét thật dài 50 mm, cắt qua 6 đường lưới dọc
    img[P(10):P(18), P(30):P(50)] = np.maximum(img[P(10):P(18), P(30):P(50)], 0.35)   # ô xám (kính)
    return img, P


def test_degrid_removes_background_grid_but_keeps_real_line():
    from app.services.drawing import styles
    from app.services.drawing.hatch import Field
    img, P = _blueprint()
    plain = styles.linefill_style(Field(img, 60.0, 40.0, None), _style(), 0.4)
    clean = styles.linefill_style(Field(img, 60.0, 40.0, None), _style(linefill_degrid=True), 0.4)
    ink_plain = _ink_canvas(plain, 60.0, 40.0, 0.4)
    ink_clean = _ink_canvas(clean, 60.0, 40.0, 0.4)
    # đường lưới dọc x = 12 mm, đoạn y 20..28 mm (xa nét thật): không bỏ lưới thì có mực, bỏ lưới thì sạch
    assert ink_plain[20 * 20:28 * 20, 12 * 20 - 4:12 * 20 + 6].any()
    assert not ink_clean[20 * 20:28 * 20, 12 * 20 - 4:12 * 20 + 6].any()
    # nét thật y = 30 mm vẫn liền từ 6 đến 54 mm
    assert ink_clean[30 * 20 - 4:30 * 20 + 8, 6 * 20:54 * 20].any(axis=0).all()


def test_shade_hatches_grey_area_sparsely():
    from app.services.drawing import styles
    from app.services.drawing.hatch import Field
    img, P = _blueprint()
    off = styles.linefill_style(Field(img, 60.0, 40.0, None), _style(linefill_degrid=True), 0.4)
    on = styles.linefill_style(Field(img, 60.0, 40.0, None), _style(linefill_degrid=True, linefill_shade=True), 0.4)
    box = (slice(11 * 20, 17 * 20), slice(31 * 20, 49 * 20))
    assert _ink_canvas(off, 60.0, 40.0, 0.4)[box].mean() > 0.9      # tắt tô khối: Otsu coi ô xám là mảng mực, tô đặc (như cũ)
    cover = _ink_canvas(on, 60.0, 40.0, 0.4)[box].mean()
    assert 0.15 <= cover <= 0.5                                       # gạch thưa theo độ xám 0,35, không tô đặc


def test_thick_line_drawn_as_parallel_strands_covering_its_width():
    # nét ngang dày 0,8 mm (= 2 bút 0,4) -> nhiều đường song song phủ đủ bề dày, không còn 1 đường giữa mảnh
    scale = 11.25
    mask = np.zeros((round(20 * scale), round(40 * scale)), dtype=bool)
    mask[round(9.6 * scale):round(10.4 * scale), round(5 * scale):round(35 * scale)] = True
    strokes = linefill.mask_to_strokes(mask, 40.0, 20.0, pen_mm=0.4)
    assert len(strokes) >= 2
    ink = _ink_canvas(strokes, 40.0, 20.0, 0.4)
    col = ink[:, 20 * 20]
    assert 0.7 <= col.sum() / 20 <= 1.0


def test_small_image_is_upscaled_for_linefill_but_not_for_other_styles():
    # 05/12/2026: blueprint 857 × 1200 px trên A4 chỉ ~4 px/mm -> chữ méo; Nét + mảng phóng ảnh nhỏ tới đủ 4,5 px / bút
    arr = np.full((600, 430, 3), 255, dtype=np.uint8)
    arr[100:110, 50:380] = 0
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    layout = {"paper": "a4", "margin_mm": 5.0}
    _, _, info_lf, _ = raster.build_raster(buf.getvalue(), "small.png",
                                           {"raster": {"pen_width_mm": 0.4}, "style": {"kind": "linefill"}, "layout": layout})
    _, _, info_ol, _ = raster.build_raster(buf.getvalue(), "small.png",
                                           {"raster": {"pen_width_mm": 0.4}, "style": {"kind": "outline"}, "layout": layout})
    _, _, info_ch, _ = raster.build_raster(buf.getvalue(), "small.png",
                                           {"raster": {"pen_width_mm": 0.4}, "style": {"kind": "crosshatch"}, "layout": layout})
    assert info_lf["work_px"]["h"] > 2000                 # ~287 mm ÷ 0,4 × 4,5 ≈ 3200, phóng từ 600
    assert info_ol["work_px"]["h"] > 1000                 # Việc A (05/12): Nét viền tự phóng tới ~287 ÷ 0,4 × 2,0 ≈ 1435 px
    assert info_ch["work_px"]["h"] <= 720                 # kiểu khác giữ giới hạn phóng cũ (UPSCALE_TO_PX)


def _synthetic_colored_blueprint() -> tuple[bytes, dict, float, float]:
    """Ảnh tổng hợp nền trắng (100 × 70 mm): chữ nhật đỏ 40×25 mm + chữ nhật xám đậm 30×20 mm có viền đen 0,5 mm + đường đen 0,25 mm."""
    w_mm, h_mm, scale = 100.0, 70.0, 12
    arr = np.full((round(h_mm * scale), round(w_mm * scale), 3), 255, dtype=np.uint8)
    P = lambda v: int(round(v * scale))
    bw = max(2, round(0.5 * scale))
    # Hình chữ nhật đỏ phẳng 40 x 25 mm (x=10..50, y=10..35) viền đen 0,5 mm
    arr[P(10):P(35), P(10):P(50)] = (210, 40, 40)
    cv2.rectangle(arr, (P(10), P(10)), (P(50), P(35)), (0, 0, 0), bw)
    # Hình chữ nhật xám đậm 30 x 20 mm (x=60..90, y=12..32) viền đen 0,5 mm
    arr[P(12):P(32), P(60):P(90)] = (95, 95, 95)
    cv2.rectangle(arr, (P(60), P(12)), (P(90), P(32)), (0, 0, 0), bw)
    # Đường đen mảnh 0,25 mm
    arr[P(52):P(52) + max(2, round(0.25 * scale)), P(15):P(85)] = (0, 0, 0)
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    layout = {"paper": "custom", "paper_width_mm": w_mm + 10.0, "paper_height_mm": h_mm + 10.0,
              "margin_mm": 5.0, "width_mm": w_mm, "height_mm": h_mm}
    return buf.getvalue(), layout, w_mm, h_mm


def test_multicolor_inks_separates_red_grey_and_black_outline():
    data, layout, w_mm, h_mm = _synthetic_colored_blueprint()
    opts = {
        "raster": {"pen_width_mm": 0.4},
        "style": {"kind": "linefill", "linefill_color_style": "crosshatch"},
        "palette": {"mode": "inks", "ink_set": "kdn"},
        "layout": layout,
    }
    layers, _, info, warnings = raster.build_raster(data, "multi.png", opts)
    assert not any(w["code"] == "palette_ignored" for w in warnings)
    assert len(layers) >= 2
    by_color = {m["color"]: l.strokes for m, l in zip(info["layers"], layers)}
    assert "#c8283c" in by_color and "#141414" in by_color
    assert info["layers"][-1]["color"] == "#141414"    # lớp đen vẽ sau cùng

    red_ink = _ink_canvas(by_color["#c8283c"], w_mm, h_mm, 0.4)
    blk_ink = _ink_canvas(by_color["#141414"], w_mm, h_mm, 0.4)
    # Lớp đỏ có nét tô bên trong hình đỏ; lớp đen phủ < 5 % diện tích ruột hình đỏ
    interior = (slice(12 * 20, 33 * 20), slice(12 * 20, 48 * 20))
    assert red_ink[interior].mean() > 0.05
    assert blk_ink[interior].mean() < 0.05
    # Lớp đen có nét dọc cả 4 cạnh viền hình đỏ và đường mảnh y = 52 mm
    assert blk_ink[10 * 20 - 6:10 * 20 + 6, 15 * 20:45 * 20].any(axis=0).mean() > 0.9
    assert blk_ink[35 * 20 - 6:35 * 20 + 6, 15 * 20:45 * 20].any(axis=0).mean() > 0.9
    assert blk_ink[15 * 20:30 * 20, 10 * 20 - 6:10 * 20 + 6].any(axis=1).mean() > 0.9
    assert blk_ink[15 * 20:30 * 20, 50 * 20 - 6:50 * 20 + 6].any(axis=1).mean() > 0.9
    assert blk_ink[52 * 20 - 6:52 * 20 + 8, 20 * 20:80 * 20].any(axis=0).mean() > 0.9


def test_multicolor_inks_without_black_warns_and_appends_black_layer():
    data, layout, _, _ = _synthetic_colored_blueprint()
    opts = {
        "raster": {"pen_width_mm": 0.4},
        "style": {"kind": "linefill"},
        "palette": {"mode": "inks", "ink_set": "custom", "ink_c1": "red", "ink_c2": "blue", "ink_c3": "", "ink_c4": ""},
        "layout": layout,
    }
    layers, _, info, warnings = raster.build_raster(data, "noblack.png", opts)
    assert any(w["code"] == "linefill_no_black_ink" for w in warnings)
    assert len(layers) >= 2 and info["layers"][-1]["color"] == "#141414"


def test_multicolor_split_mode_appends_black_outline_layer():
    data, layout, _, _ = _synthetic_colored_blueprint()
    opts = {
        "raster": {"pen_width_mm": 0.4},
        "style": {"kind": "linefill", "linefill_color_style": "flow"},
        "palette": {"mode": "multi", "colors": 3, "skip_background": True},
        "layout": layout,
    }
    layers, _, info, warnings = raster.build_raster(data, "split.png", opts)
    assert not any(w["code"] == "palette_ignored" for w in warnings)
    assert len(layers) >= 2 and info["layers"][-1]["color"] == "#000000"


def test_multicolor_linefill_without_black_lines_ignores_stale_outline_overlay(monkeypatch):
    # 07/12/2026: Nét + mảng nhiều bút, ảnh không có viền đen (lmask rỗng): ô "Viền phủ" còn bật từ kiểu khác thì không được chạy styles.outline
    from app.services.drawing import styles
    arr = np.full((600, 800, 3), 255, np.uint8)
    arr[100:500, 100:700] = (210, 40, 40)                   # một mảng đỏ phẳng, không có điểm gần đen
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    layout = {"paper": "custom", "paper_width_mm": 90.0, "paper_height_mm": 70.0,
              "margin_mm": 5.0, "width_mm": 80.0, "height_mm": 60.0}
    called = []
    monkeypatch.setattr(styles, "outline", lambda *a, **k: called.append(1) or [])
    for palette in ({"mode": "inks", "ink_set": "kdn"}, {"mode": "multi", "colors": 2, "skip_background": True}):
        opts = {"raster": {"pen_width_mm": 0.4}, "style": {"kind": "linefill", "outline_overlay": True},
                "palette": palette, "layout": layout}
        raster.build_raster(buf.getvalue(), "red.png", opts)
    assert called == []


def test_line_mask_hysteresis_joins_soft_grey_line_but_not_wide_grey_area():
    # 05/12/2026: viền mảnh bị làm mờ mép (xám đậm) liền với điểm đen thật thì vẫn là viền; mảng xám đậm rộng (lốp) thì không
    rgb = np.full((200, 300, 3), 255, np.uint8)
    rgb[100:103, 20:120] = 10                              # đoạn viền đen thật
    rgb[100:103, 120:280] = 100                            # nối tiếp: viền xám đậm (L* ~ 42), mảnh 3 px
    rgb[20:80, 150:280] = 100                              # mảng xám đậm rộng, chạm viền đen ở góc
    rgb[78:103, 148:152] = 10                              # vạch đen nối mảng rộng với viền
    dark = 1.0 - rgb[..., 0].astype(np.float32) / 255.0
    strict = linefill.line_mask(rgb, dark)
    joined = linefill.line_mask(rgb, dark, px_mm=0.1)      # 0,1 mm/px: viền 0,3 mm là mảnh, mảng 6 mm là rộng
    assert not strict[101, 200] and joined[101, 200]       # viền xám mảnh nay liền với viền đen
    assert not joined[50, 220]                             # mảng xám rộng không thành viền
