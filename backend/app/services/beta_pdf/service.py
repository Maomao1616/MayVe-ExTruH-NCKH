"""Tab Beta: một trang PDF -> các lớp nét (cùng kiểu kết quả với `drawing.raster.build_raster`), nên phần xem trước, bố trí, tạo G-code,
lưu bản thảo của tab Tạo bản vẽ dùng lại được nguyên vẹn.

Dây chuyền (chi tiết và lý do ở docs/10_TAB_BETA_PDF.md):
  đọc trang (reader.py) -> đường kẻ (frame.py) + chữ (text.py) + ảnh (images.py) -> hai lớp -> lưu vào TASKS như một bản vẽ đã nạp.
Lớp 1 = chữ + đường kẻ (bút bi, `pen_mm`), lớp 2 = ảnh (bút tô, `image_pen_mm`). Mỗi lớp một tệp G-code, đổi bút giữa hai tệp.
"""
from __future__ import annotations

import copy
import re
import threading
import time
from collections import OrderedDict

from .. import machine_config, profile
from ..drawing import drafts, layout, service as drawing_service, spec
from ..drawing.errors import DrawError
from ..drawing.shapes import Box, Layer
from ..drawing.store import TASKS, Parsed
from ..drawing.svg_in import layer_stats
from . import frame, images, options, pathing, text
from .reader import PdfDoc

TEXT_COLOR = "#141414"
IMAGE_COLOR = "#067a4e"
MAX_PAGES_BATCH = 50             # tối đa 50 trang mỗi lần nạp hàng loạt (tránh đầy ổ đĩa và chạy quá lâu)
KEEP_BATCH_REPORTS = 8           # giữ báo cáo của 8 tác vụ nạp nhiều trang gần nhất
DEFAULT_BATCH_MACHINE = {"work_w": 285.0, "work_h": 318.0, "z_travel": 5.0, "rapid_feed": 8000.0}  # thông số máy mặc định khi lưu hàng loạt
DEFAULT_BATCH_GCODE = {"pen_up_z": 3.0, "pen_down_z": 0.0}                                        # thông số G-code mặc định khi lưu hàng loạt

_batch_lock = threading.Lock()
BATCH_REPORTS: OrderedDict[str, dict] = OrderedDict()


def page_info(data: bytes) -> dict:
    """Số trang và khổ từng trang (mm) để giao diện hiện bộ chọn trang."""
    with PdfDoc(data) as doc:
        sizes = doc.page_sizes()
        return {"pages": doc.page_count, "sizes": [{"w": w, "h": h} for w, h in sizes]}


def page_preview(data: bytes, page: int, dpi: float) -> bytes:
    """PNG của trang gốc để so sánh với nét sinh ra."""
    with PdfDoc(data) as doc:
        return doc.render_png(page - 1, None, dpi)


def build(data: bytes, name: str, raw_options: dict | None, ctx=None):
    """(các lớp, khung, thông tin, cảnh báo) của một trang. Hàm thuần: không đụng bộ nhớ chung."""
    from ..drawing.service import MAX_POINTS
    o = options.parse(raw_options)
    timings: dict[str, float] = {}

    def step(key: str, progress: float, message: str) -> None:
        if ctx:
            ctx.step(key, progress, message)

    t0 = time.perf_counter()
    step("read", 0.05, "Đọc trang PDF")
    with PdfDoc(data) as doc:
        index = o.page - 1
        content = doc.read_page(index)
        timings["read"] = time.perf_counter() - t0
        warnings: list[dict] = []
        if content.stats["page_rotation"]:
            warnings.append({"code": "beta_page_rotated", "count": 1})
        if content.stats["rotated_chars"]:
            warnings.append({"code": "beta_rotated_text", "count": content.stats["rotated_chars"]})
        if not o.fill_areas and content.stats["filled_areas"]:
            warnings.append({"code": "beta_filled_areas", "count": content.stats["filled_areas"]})

        t1 = time.perf_counter()
        step("style", 0.2, "Dựng nét chữ và đường kẻ")
        frame_lines = frame.build(content.segments, o) if o.frame else []
        fills = frame.build_fills(content.fills, o) if o.fill_areas else []
        lines = frame_lines + fills
        words, tstats = text.build(content, o, doc, index)
        if tstats["missing"]:
            warnings.append({"code": "beta_missing_chars", "count": tstats["missing"]})
        if tstats["missing_sample"]:
            warnings.append({"code": "beta_fallback_chars", "count": tstats["fallback"], "detail": tstats["missing_sample"]})
        if ctx:
            ctx.check()
        step("style", 0.5, "Tô ảnh trong trang")
        pictures, diagrams, image_warnings = images.build(doc, index, content.images, o, ctx=ctx) if o.images else ([], [], [])
        warnings += image_warnings
        timings["style"] = time.perf_counter() - t1

    t2 = time.perf_counter()
    step("optimize", 0.8, "Gộp nét")
    if o.lineart_with_text:
        ink_shapes = lines + diagrams
        pics_raw = pictures
    else:
        ink_shapes = lines
        pics_raw = pictures + diagrams
    ink_raw = ink_shapes + words

    before_raw: list[Layer] = []
    if ink_raw:
        before_raw.append(Layer("1", ink_raw))
    if pics_raw:
        before_raw.append(Layer("2", pics_raw))
    if not before_raw:
        raise DrawError("empty_drawing", "Trang không có chữ, đường kẻ hay ảnh để vẽ (trang rỗng, hoặc PDF dạng quét: hãy bật 'Ảnh trong trang').")
    before_stats = layer_stats(before_raw)

    pipelines: list[str] = []
    if ink_shapes:
        opt_shapes, p1 = pathing.optimize_shapes(ink_shapes)
        if p1:
            pipelines.append(p1)
    else:
        opt_shapes = []
    if pics_raw:
        pictures, p2 = pathing.optimize_shapes(pics_raw)
        if p2:
            pipelines.append(p2)
    else:
        pictures = []
    ink = opt_shapes + words

    raw: list[tuple[str, str, str, list]] = []
    if ink:
        raw.append(("1", "Chữ và đường kẻ", TEXT_COLOR, ink))
    if pictures:
        raw.append(("2", "Ảnh", IMAGE_COLOR, pictures))
    if not raw:
        raise DrawError("empty_drawing", "Trang không có chữ, đường kẻ hay ảnh để vẽ (trang rỗng, hoặc PDF dạng quét: hãy bật 'Ảnh trong trang').")
    total_points = sum(len(s) for _, _, _, st in raw for s in st)
    if total_points > MAX_POINTS:
        raise DrawError("too_many_points", f"{total_points} điểm, vượt giới hạn {MAX_POINTS}.")
    layers: list[Layer] = []
    metas: list[dict] = []
    for lid, label, color, strokes in raw:
        layer = Layer(f"{lid}-{color[1:]}", strokes)
        layers.append(layer)
        metas.append({"id": layer.id, "name": label, "color": color, **layer_stats([layer])})
    timings["optimize"] = time.perf_counter() - t2

    page = Box(0.0, 0.0, content.width_mm, content.height_mm)
    b = layout.content_bounds(layers)
    stats = layer_stats(layers)
    timings["total"] = sum(timings.values())
    info = {
        "mode": "beta_pdf", "name": name, "page": o.page,
        "page_mm": {"w": round(content.width_mm, 2), "h": round(content.height_mm, 2)},
        "frame": "page",
        "bounds": {"x": b.x, "y": b.y, "w": b.w, "h": b.h},
        "layers": metas,
        "optimize": {"before": before_stats, "after": stats, "pipeline": pipelines},
        "beta": {"text": tstats, "frame_strokes": len(frame_lines), "fill_strokes": len(fills),
                 "image_boxes": len(content.images), "image_strokes": len(pictures), "diagram_strokes": len(diagrams),
                 "mode": o.text_mode, "pdf": content.stats},
        "timings": {k: round(v, 3) for k, v in timings.items()},
    }
    return layers, page, info, warnings


def import_page(data: bytes, name: str, raw_options: dict | None, token: str | None = None, ctx=None) -> dict:
    """Chạy `build` rồi đặt kết quả vào bộ nhớ tạm bản vẽ (như `raster.import_raster`). Trả {task, source, warnings}."""
    layers, page, info, warnings = build(data, name, raw_options, ctx)
    token = TASKS.put(Parsed(layers, page, info), token)
    return {"task": token, "source": info, "warnings": warnings}


def _save_batch_report(token: str, report: dict) -> None:
    snapshot = copy.deepcopy(report)
    with _batch_lock:
        BATCH_REPORTS[token] = snapshot
        BATCH_REPORTS.move_to_end(token)
        while len(BATCH_REPORTS) > KEEP_BATCH_REPORTS:
            BATCH_REPORTS.popitem(last=False)


def get_batch_report(task_id: str) -> dict | None:
    """Báo cáo tiến trình / kết quả của tác vụ nạp nhiều trang."""
    with _batch_lock:
        report = BATCH_REPORTS.get(task_id)
        return copy.deepcopy(report) if report is not None else None


def _batch_defaults(machine_raw: dict | None, gcode_raw: dict | None, layout_raw: dict | None) -> tuple[dict, dict, dict]:
    prof = profile.load()
    load_mc = getattr(machine_config, "load_profile", None)
    mc_prof = load_mc() if callable(load_mc) else {}
    m_cfg = {**DEFAULT_BATCH_MACHINE, **{k: mc_prof[k] for k in DEFAULT_BATCH_MACHINE if k in mc_prof}, **(machine_raw or {})}
    g_base = {
        **DEFAULT_BATCH_GCODE,
        "pen_up_z": prof.get("gcode_up_z", DEFAULT_BATCH_GCODE["pen_up_z"]),
        "pen_down_z": prof.get("pen_down_z", DEFAULT_BATCH_GCODE["pen_down_z"]),
        "pen_feed": prof.get("pen_feed", 3000.0),
    }
    g_cfg = {**g_base, **(gcode_raw or {})}
    l_cfg = dict(layout_raw or {})
    return m_cfg, g_cfg, l_cfg


def _merge_warnings(target: list[dict], incoming: list[dict]) -> None:
    for w in incoming:
        key = (w.get("code"), w.get("detail"), w.get("layer"))
        match = next((x for x in target if (x.get("code"), x.get("detail"), x.get("layer")) == key), None)
        if match is not None and "count" in match and "count" in w:
            match["count"] += w["count"]
        else:
            target.append(dict(w))


def import_all_pages(data: bytes, name: str, raw_options: dict | None, machine_raw: dict | None,
                     gcode_raw: dict | None, layout_raw: dict | None, token: str, ctx=None) -> dict:
    """Nạp tuần tự tất cả trang PDF (tối đa MAX_PAGES_BATCH) thành các bản thảo G-code; lỗi một trang không làm dừng lô."""
    options.parse(raw_options)
    base_opts = dict(raw_options or {})
    m_cfg, g_cfg, l_cfg = _batch_defaults(machine_raw, gcode_raw, layout_raw)
    m_parsed = spec.parse("machine", m_cfg).as_dict()
    spec.parse("layout", l_cfg)
    spec.parse("gcode", g_cfg)

    with PdfDoc(data) as doc:
        total_pages = doc.page_count
    limit = min(total_pages, MAX_PAGES_BATCH)
    stem = re.sub(r"\.pdf$", "", name, flags=re.I) or "trang"

    report: dict = {
        "name": name,
        "total_pages": total_pages,
        "limit": limit,
        "processed": 0,
        "done": 0,
        "failed": 0,
        "stopped": False,
        "strokes": 0,
        "draw_mm": 0.0,
        "pen_up_mm": 0.0,
        "est_seconds": 0.0,
        "drafts": [],
        "errors": [],
        "warnings": [],
    }
    _save_batch_report(token, report)

    for idx in range(limit):
        page_no = idx + 1
        if idx > 0 and ctx is not None:
            job = getattr(ctx, "_job", None)
            if job is not None and job.cancel_flag.is_set():
                report["stopped"] = True
                _save_batch_report(token, report)
                ctx.check()
        if ctx is not None:
            try:
                ctx.step("batch", idx / limit, f"Trang {page_no}/{limit}")
            except Exception:
                if idx > 0:
                    report["stopped"] = True
                    _save_batch_report(token, report)
                raise

        draft_name = f"{stem[:65]} – trang {page_no}"
        params = {
            "machine": m_cfg, "layout": l_cfg, "gcode": g_cfg,
            "source": {"mode": "beta_pdf", "name": name, "page": page_no},
        }
        try:
            layers, page_box, _info, warns = build(data, name, {**base_opts, "page": page_no}, ctx=None)
            result, placed = drawing_service.build(layers, m_cfg, l_cfg, g_cfg, (0.0, 0.0, page_box.w, page_box.h))
            draft = drafts.create(draft_name, result, placed, m_parsed, params)
        except DrawError as exc:
            report["failed"] += 1
            report["errors"].append({"page": page_no, "code": exc.code, "message": exc.message})
        except Exception as exc:
            report["failed"] += 1
            report["errors"].append({"page": page_no, "code": "internal_error", "message": str(exc)})
        else:
            report["done"] += 1
            report["strokes"] += sum(f["stats"].get("strokes", 0) for f in result["files"])
            report["draw_mm"] = round(report["draw_mm"] + sum(f["stats"].get("draw_mm", 0.0) for f in result["files"]), 2)
            report["pen_up_mm"] = round(report["pen_up_mm"] + sum(f["stats"].get("travel_mm", 0.0) for f in result["files"]), 2)
            report["est_seconds"] = round(report["est_seconds"] + sum(f["stats"].get("est_seconds", 0.0) for f in result["files"]), 1)
            report["drafts"].append({"page": page_no, "id": draft["id"], "name": draft["name"]})
            _merge_warnings(report["warnings"], warns)
            _merge_warnings(report["warnings"], result["warnings"])
        finally:
            report["processed"] = idx + 1
            _save_batch_report(token, report)

    if total_pages > MAX_PAGES_BATCH:
        _merge_warnings(report["warnings"], [{"code": "beta_batch_truncated", "count": total_pages, "detail": f"{limit}/{total_pages}"}])
        _save_batch_report(token, report)
    return {"task": token, "source": report, "warnings": report["warnings"]}
