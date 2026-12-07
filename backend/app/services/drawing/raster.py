"""Dây chuyền ảnh raster -> đường nét: đọc -> chỉnh sắc độ -> tô nét -> tối ưu vpype.

Khổ giấy chỉ dùng làm hộp tham chiếu (phần trong lề) để tính độ phân giải và khoảng cách nét theo mm;
bản vẽ sinh ra có kích thước tự nhiên của ảnh trong hộp đó, còn phóng to / thu nhỏ do layout lo.
"""
from __future__ import annotations

import time

from . import hatch, linefill, optimize, palette, raster_in, spec, styles, tone
from .errors import DrawError
from .hatch import Field
from .layout import content_bounds, paper_size
from .shapes import Box, Layer
from .store import TASKS, Parsed
from .svg_in import document_to_layers, layer_stats


UNLIMITED_SIMPLIFY_MM = 0.02      # Bỏ giới hạn: đơn giản hóa nét tối đa 0,02 mm (thường 0,05): đường cong mượt, vẫn bớt điểm thừa
UNLIMITED_MIN_LENGTH_MM = 0.2     # ... và chỉ bỏ nét ngắn hơn 0,2 mm (thường 0,5)


def reference_box(layout_raw) -> tuple[float, float]:
    """Hộp (mm) mà ảnh phải nằm gọn: khung vẽ thật nếu frontend gửi width_mm/height_mm (cạnh theo hướng
    ảnh gốc, chưa xoay), không thì phần trong lề của tờ giấy. Nhờ vậy khoảng cách nét luôn tính theo
    kích thước thật trên giấy, không bị giãn khi người dùng kéo khung."""
    lp = spec.parse("layout", layout_raw)
    pw, ph = paper_size(lp)
    w, h = pw - 2 * lp.margin_mm, ph - 2 * lp.margin_mm
    if w <= 0 or h <= 0:
        raise DrawError("bad_param", f"layout: lề {lp.margin_mm:g} mm quá lớn so với tờ giấy {pw:g}x{ph:g} mm")
    if lp.width_mm is not None and lp.height_mm is not None:
        return lp.width_mm, lp.height_mm
    return w, h


def build_raster(data: bytes, name: str, opts: dict, ctx=None):
    """Ảnh -> (lớp nét, khung, thông tin, cảnh báo). Hàm thuần: không đụng bộ nhớ chung, nên chạy được
    trong tiến trình riêng (isolated.py). `info["timings"]` = giây của từng bước."""
    from .service import MAX_POINTS
    rp = spec.parse("raster", opts.get("raster"))
    sp = spec.parse("style", opts.get("style"))
    op = spec.parse("optimize", opts.get("optimize"))
    pp = spec.parse("palette", opts.get("palette"))
    ref_w, ref_h = reference_box(opts.get("layout"))
    if styles.is_unlimited(sp):                              # Bỏ giới hạn: không đơn giản hóa / bỏ nét ngắn thêm (styles.UNLIMITED_*)
        op = spec.Params({**op.as_dict(), "simplify_tolerance_mm": min(op.simplify_tolerance_mm, UNLIMITED_SIMPLIFY_MM),
                          "min_length_mm": min(op.min_length_mm, UNLIMITED_MIN_LENGTH_MM)})
    if sp.kind == "linefill":                                # Nét + mảng: giữ góc sắc, giữ nét chữ/chấm nhỏ, không bắc cầu hay gộp nhầm chữ sát nhau
        op = spec.Params({**op.as_dict(), "simplify_tolerance_mm": min(op.simplify_tolerance_mm, 0.02),
                          "merge_tolerance_mm": min(op.merge_tolerance_mm, 0.05),
                          "min_length_mm": min(op.min_length_mm, linefill.MIN_STROKE_MM), "bridge": False})
    if sp.kind not in styles.FILLERS.names() and sp.kind not in styles.DETAIL_ALIASES:
        raise DrawError("unsupported_style", f"Kiểu tô '{sp.kind}' chưa có.")

    timings: dict[str, float] = {}
    clock = {"key": "read", "t": time.perf_counter()}

    def step(key: str, progress: float, message: str) -> None:
        now = time.perf_counter()
        if key != clock["key"]:
            timings[clock["key"]] = timings.get(clock["key"], 0.0) + now - clock["t"]
            clock["key"], clock["t"] = key, now
        if ctx:
            ctx.step(key, progress, message)

    warnings: list[dict] = []
    inks = pp.mode == "inks"
    resolved_inks = []
    ink_widths: list[float] = []                              # bề rộng nét từng bút (tách mực); thiếu = ô Bút vẽ
    if inks:
        resolved_inks = palette.resolve_inks(
            pp.ink_set, [pp.ink_c1, pp.ink_c2, pp.ink_c3, pp.ink_c4],
            [pp.ink_w1, pp.ink_w2, pp.ink_w3, pp.ink_w4], rp.pen_width_mm,
        )
        ink_widths = [w for *_, w in resolved_inks]
        thin = min(ink_widths)
        if thin < rp.pen_width_mm:                            # độ phân giải xử lý theo bút MẢNH nhất, bút dày dùng chung
            rp = spec.Params({**rp.as_dict(), "pen_width_mm": thin})
    multi = pp.mode in ("multi", "inks")
    if multi and sp.kind == "outline":                      # kiểu viền luôn chạy 1 bút (Nét + mảng đã hỗ trợ nhiều bút)
        multi = False
        inks = False
        warnings.append({"code": "palette_ignored", "count": 1})

    # Viền cần ảnh màu để thấy ranh giới hai mảng khác màu cùng độ sáng; Nét + mảng (ảnh màu -> 1 bút) cũng cần RGB
    wants_outline = sp.kind == "outline" or (sp.kind != "linefill" and sp.outline_overlay)
    wants_linefill_rgb = sp.kind == "linefill" and sp.linefill_color == "color_mono"
    wants_rgb = wants_outline or wants_linefill_rgb
    oversample = linefill.OVERSAMPLE_LINEFILL if sp.kind == "linefill" else raster_in.OVERSAMPLE
    step("read", 0.05, "Đọc ảnh")
    img = raster_in.load(data, rp, ref_w, ref_h, ctx, color=multi or wants_rgb or rp.subject_shape == "auto",
                         oversample=oversample,
                         upscale_to=linefill.UPSCALE_MAX_PX if sp.kind in ("linefill", "outline") else raster_in.UPSCALE_TO_PX)
    step("tone", 0.2, "Chỉnh sắc độ")
    dark = tone.apply_subject(tone.darkness(img.gray, rp, sp, ctx, img.width_mm / img.gray.shape[1]), rp, img.rgb, warnings)
    step("style", 0.3, "Tạo nét")
    field = Field(dark, img.width_mm, img.height_mm, img.rgb if wants_rgb else None)
    colors: dict[str, str] = {}
    refine_reports: list[dict] = []                              # số đo vòng sửa sai (mỗi màu / ảnh một báo cáo)
    raw_layers: list[Layer] = []
    groups_of: dict[str, list[list]] = {}                       # mã lớp -> các nhóm nét theo mức đậm nhạt (xem styles.fill_groups)
    is_lf_multi = multi and sp.kind == "linefill"
    color_dark, color_rgb, lmask = dark, img.rgb, None
    color_sp = sp
    if is_lf_multi:
        lmask, color_dark, color_rgb = _linefill_color_prep(img, dark, sp, oversample)
        color_sp = spec.Params({**sp.as_dict(), "kind": sp.linefill_color_style})
    if inks:                                                       # tách mực: mỗi bút một lớp, độ đậm theo phần mực của bút đó
        last_width = ink_widths[-1]
        black_idx = next((i for i, item in enumerate(resolved_inks) if item[0] == "black"), None)
        black_layer_idx: int | None = None
        for i, (color, offset, density) in enumerate(palette.separate_inks(color_rgb, color_dark, pp.ink_set, pp.ink_boost, resolved_inks)):
            step("style", 0.3 + 0.4 * i / len(resolved_inks), f"Tạo nét bút {i + 1}/{len(resolved_inks)}")
            f = Field(density, img.width_mm, img.height_mm)
            report: dict = {}
            groups = styles.fill_groups(f, color_sp, ink_widths[i], ctx, (sp.angle + offset) % 180.0, overlay=False, report=report)
            if report:
                refine_reports.append(report)
            if groups:
                if i == black_idx:
                    black_layer_idx = len(raw_layers)
                raw_layers.append(Layer(str(len(raw_layers) + 1), [s for g in groups for s in g]))
                groups_of[raw_layers[-1].id] = groups
                colors[raw_layers[-1].id] = color
                last_width = ink_widths[i]
        if is_lf_multi and lmask is not None and lmask.any():
            black_pen = ink_widths[black_idx] if black_idx is not None else rp.pen_width_mm
            line_strokes = linefill.mask_to_strokes(lmask, img.width_mm, img.height_mm, black_pen,
                                                    fill_mode=sp.linefill_fill, angle_deg=sp.angle, ctx=ctx)
            black_hex = resolved_inks[black_idx][1] if black_idx is not None else palette.INK_COLORS["black"]
            _append_line_layer(raw_layers, groups_of, colors, line_strokes, black_hex, black_layer_idx)
            if line_strokes and black_idx is None:
                warnings.append({"code": "linefill_no_black_ink", "count": 1})
        elif not is_lf_multi and raw_layers and sp.outline_overlay:   # Nét + mảng có lớp viền riêng: bỏ ô Viền phủ còn sót từ kiểu khác
            edge = styles.outline(field, sp, last_width, ctx)
            raw_layers[-1].strokes += edge                          # viền vẽ bằng bút cuối = bút đen
            if edge:
                groups_of[raw_layers[-1].id].append(edge)
    elif multi:
        regions = palette.split(color_rgb, pp.colors, pp.skip_background, ctx)
        for i, region in enumerate(regions):
            step("style", 0.3 + 0.4 * i / max(1, len(regions)), f"Tạo nét màu {i + 1}/{len(regions)}")
            f = Field(palette.density(color_dark, region), img.width_mm, img.height_mm)
            angle = (sp.angle + i * 180.0 / len(regions)) % 180.0       # mỗi màu một góc để dễ phân biệt
            report: dict = {}
            groups = styles.fill_groups(f, color_sp, rp.pen_width_mm, ctx, angle, overlay=False, report=report)
            if report:
                refine_reports.append(report)
            if groups:
                raw_layers.append(Layer(str(len(raw_layers) + 1), [s for g in groups for s in g]))
                groups_of[raw_layers[-1].id] = groups
                colors[raw_layers[-1].id] = region.color
        if is_lf_multi and lmask is not None and lmask.any():
            line_strokes = linefill.mask_to_strokes(lmask, img.width_mm, img.height_mm, rp.pen_width_mm,
                                                    fill_mode=sp.linefill_fill, angle_deg=sp.angle, ctx=ctx)
            _append_line_layer(raw_layers, groups_of, colors, line_strokes, "#000000")
        elif not is_lf_multi and raw_layers and sp.outline_overlay:     # viền vẽ bằng bút đậm nhất (lớp 1)
            edge = styles.outline(field, sp, rp.pen_width_mm, ctx)
            raw_layers[0].strokes += edge
            if edge:
                groups_of[raw_layers[0].id].append(edge)
    else:
        report = {}
        groups = styles.fill_groups(field, sp, rp.pen_width_mm, ctx, report=report)
        if report:
            refine_reports.append(report)
        if groups:
            raw_layers.append(Layer("1", [s for g in groups for s in g]))
            groups_of["1"] = groups
    # nối nét gần: chỉ ảnh đơn sắc có tô (nhiều màu thì đoạn nối có thể lấn sang mảng màu khác; viền thì kẻ ngang mép)
    bridge_dark = (hatch.blur(field, styles.LINE_WIDTH_RATIO * rp.pen_width_mm * 2)
                   if op.bridge and not multi and sp.kind not in ("outline", "linefill") else None)
    del dark, field
    if not raw_layers:
        raise DrawError("empty_drawing", "Không có vùng nào đủ đậm để vẽ (ảnh quá sáng — thử hạ mức trắng hoặc tăng gamma).")
    before = layer_stats(raw_layers)
    if before["points"] > MAX_POINTS:
        raise DrawError("too_many_points", f"{before['points']} điểm, vượt giới hạn {MAX_POINTS} (tăng khoảng cách nét).")

    step("optimize", 0.7, "Tối ưu nét")
    layers, meta = _optimize(raw_layers, groups_of, op)
    bridged = 0
    if bridge_dark is not None:
        reach = optimize.BRIDGE_PEN * styles.LINE_WIDTH_RATIO * rp.pen_width_mm
        for layer in layers:
            layer.strokes, n = optimize.bridge(layer.strokes, bridge_dark, img.width_mm, img.height_mm, reach)
            bridged += n
    del bridge_dark
    if not layers:
        raise DrawError("empty_drawing", "Sau khi tối ưu không còn nét nào (thử giảm 'bỏ nét ngắn').")
    for layer, m in zip(layers, meta):                        # mã màu nằm ngay trong tên lớp -> tên tệp G-code
        hexcolor = colors.get(layer.id)
        layer.id = m["id"] = f"{layer.id}-{hexcolor[1:]}" if hexcolor else layer.id
        colors[layer.id] = hexcolor
    if ctx:
        ctx.check()

    frame = Box(0.0, 0.0, img.width_mm, img.height_mm)       # cả tấm ảnh, giữ phần trắng ở rìa
    b = content_bounds(layers)
    info = {
        "mode": "raster", "name": name,
        "image_px": {"w": img.source_px[0], "h": img.source_px[1]},
        "work_px": {"w": int(img.gray.shape[1]), "h": int(img.gray.shape[0])},
        "frame": "page",
        "page_mm": {"w": img.width_mm, "h": img.height_mm},
        "bounds": {"x": b.x, "y": b.y, "w": b.w, "h": b.h},
        "layers": [dict(m, color=colors.get(l.id), **layer_stats([l])) for m, l in zip(meta, layers)],
        "optimize": {"before": before, "after": layer_stats(layers), "bridged": bridged,
                     "pipeline": optimize.build_pipeline(op, before["strokes"])},
        "refine": _refine_summary(refine_reports),
    }
    timings[clock["key"]] = timings.get(clock["key"], 0.0) + time.perf_counter() - clock["t"]
    info["timings"] = {k: round(v, 3) for k, v in timings.items()}
    info["timings"]["total"] = round(sum(timings.values()), 3)
    return layers, frame, info, warnings


def _linefill_color_prep(img, dark, sp, oversample: float):
    """Tách mặt nạ viền đen, lấp vùng viền bằng nền xung quanh và thu về ~2,0 điểm/bút để tô màu nhanh."""
    import cv2

    px_mm = img.width_mm / img.gray.shape[1]
    work_dark, grid = dark, None
    if sp.linefill_degrid:
        work_dark, grid = linefill.remove_grid(
            dark, int(round(linefill.GRID_MIN_LEN_MM / px_mm)),
            int(round(linefill.GRID_MAX_WIDTH_MM / px_mm)),
        )
    lmask = linefill.line_mask(img.rgb, work_dark, grid=grid, px_mm=px_mm)
    color_dark, color_rgb = linefill.inpaint_lines(work_dark, img.rgb, lmask)
    scale = min(1.0, raster_in.OVERSAMPLE / oversample)
    if scale < 0.99:
        cw = max(1, int(round(color_dark.shape[1] * scale)))
        ch = max(1, int(round(color_dark.shape[0] * scale)))
        color_dark = cv2.resize(color_dark, (cw, ch), interpolation=cv2.INTER_AREA)
        if color_rgb is not None:
            color_rgb = cv2.resize(color_rgb, (cw, ch), interpolation=cv2.INTER_AREA)
    return lmask, color_dark, color_rgb


def _append_line_layer(raw_layers: list[Layer], groups_of: dict[str, list[list]], colors: dict[str, str],
                       line_strokes: list, color_hex: str, black_layer_idx: int | None = None) -> None:
    """Cộng nét viền đen vào lớp đen hiện có hoặc tạo lớp mới ở cuối."""
    if not line_strokes:
        return
    if black_layer_idx is not None:
        layer = raw_layers[black_layer_idx]
        layer.strokes += line_strokes
        groups_of[layer.id].append(line_strokes)
        return
    lid = str(len(raw_layers) + 1)
    raw_layers.append(Layer(lid, list(line_strokes)))
    groups_of[lid] = [list(line_strokes)]
    colors[lid] = color_hex


def _refine_summary(reports: list[dict]) -> dict | None:
    """Gộp báo cáo vòng sửa sai (nhiều màu = nhiều báo cáo): sai số độ phủ trước / sau (trung bình theo màu), số lượt tối đa."""
    if not reports:
        return None
    n = len(reports)
    return {"error_before": round(sum(r["error_before"] for r in reports) / n, 4),
            "error_after": round(sum(r["error_after"] for r in reports) / n, 4),
            "passes": max(r["passes"] for r in reports),
            "strokes_before": sum(r["strokes_before"] for r in reports),
            "strokes_after": sum(r["strokes_after"] for r in reports)}


def _optimize(raw_layers: list[Layer], groups_of: dict[str, list[list]], op):
    """Tối ưu nét bằng vpype. `group_levels` bật (mặc định) và có nhiều mức thì mỗi MỨC đậm nhạt là một lớp vpype riêng
    (vpype sắp xếp từng lớp độc lập), rồi ghép lại đúng thứ tự nhạt → đậm, viền cuối: bút vẽ hết mức này mới sang mức
    khác, không nhảy lẫn giữa các mảng. Tắt thì cả bức sắp xếp chung (quãng nhấc bút ngắn nhất, thứ tự lộn xộn hơn)."""
    if not (op.group_levels and any(len(g) > 1 for g in groups_of.values())):
        return document_to_layers(optimize.run(optimize.layers_to_document(raw_layers), op))
    pieces: list[Layer] = []
    owner: list[str] = []                                       # vị trí lớp vpype (từ 1) -> mã lớp gốc
    for layer in raw_layers:
        for group in groups_of[layer.id]:
            pieces.append(Layer(str(len(pieces) + 1), group))
            owner.append(layer.id)
    tmp_layers, _ = document_to_layers(optimize.run(optimize.layers_to_document(pieces), op))
    merged: dict[str, list] = {layer.id: [] for layer in raw_layers}
    for piece in tmp_layers:                                    # đã sắp theo mã tăng dần = thứ tự nhóm
        merged[owner[int(piece.id) - 1]].extend(piece.strokes)
    layers = [Layer(lid, strokes) for lid, strokes in merged.items() if strokes]
    return layers, [{"id": layer.id, "name": None, "color": None} for layer in layers]


def import_raster(data: bytes, name: str, opts: dict, token: str | None = None, ctx=None) -> dict:
    """Chạy ngay trong tiến trình này (test, chế độ gỡ lỗi). Đường chính dùng isolated.run_import."""
    layers, frame, info, warnings = build_raster(data, name, opts, ctx)
    token = TASKS.put(Parsed(layers, frame, info), token)
    return {"task": token, "source": info, "warnings": warnings}
