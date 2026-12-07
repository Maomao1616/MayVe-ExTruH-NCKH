"""Tiện ích đi nét dùng chung: nối nét liền nhau, sắp thứ tự gần nhất, đo độ dài. Thuần hàm, không phụ thuộc PDF."""
from __future__ import annotations

import math

JOIN_MM = 0.25                   # đầu nét này cách đuôi nét trước không quá mức này thì nối thành một nét (đỡ một lần nhấc bút)
SHAPE_MERGE_TOL_MM = 0.25        # gộp đầu nét gần nhau trong khoảng này (mm) khi tối ưu hình vẽ
SHAPE_RELOOP_TOL_MM = 0.05       # khép vòng kín nếu hai đầu gần nhau trong khoảng này (mm)
SHAPE_TWO_OPT_MAX = 15_000       # ngưỡng số nét tối đa chạy 2-opt (quá ngưỡng chỉ linesort thường để tránh O(n²))
SHAPE_TWO_OPT_PASSES = 50        # số lượt 2-opt khi tối ưu thứ tự nét hình vẽ


def length(stroke) -> float:
    return sum(math.dist(a, b) for a, b in zip(stroke, stroke[1:]))


def join(strokes, gap: float = JOIN_MM) -> list:
    """Nối nét kế nhau nếu điểm cuối nét trước gần điểm đầu (hoặc điểm cuối, khi đó đảo chiều) nét sau. Giữ nguyên thứ tự."""
    out: list = []
    for s in strokes:
        if len(s) < 2:
            continue
        if out and math.dist(out[-1][-1], s[0]) <= gap:
            out[-1].extend(s[1:])
        elif out and math.dist(out[-1][-1], s[-1]) <= gap:
            out[-1].extend(reversed(s[:-1]))
        else:
            out.append(list(s))
    return out


def order_nearest(strokes, start=(0.0, 0.0)) -> list:
    """Sắp các nét theo "láng giềng gần nhất" (có đảo chiều nét nếu đầu kia gần hơn). O(n²): dùng cho vài nghìn nét trở xuống."""
    left = [list(s) for s in strokes if len(s) >= 2]
    out: list = []
    pos = start
    while left:
        best, flip, best_d = 0, False, float("inf")
        for i, s in enumerate(left):
            d0 = math.dist(pos, s[0])
            d1 = math.dist(pos, s[-1])
            if d0 < best_d:
                best, flip, best_d = i, False, d0
            if d1 < best_d:
                best, flip, best_d = i, True, d1
        s = left.pop(best)
        if flip:
            s.reverse()
        out.append(s)
        pos = s[-1]
    return out


def stats(strokes) -> dict:
    """Số nét (≈ số lần nhấc bút), tổng độ dài vẽ và độ dài di chuyển trên không (mm)."""
    draw = pen_up = 0.0
    prev = None
    points = 0
    for s in strokes:
        points += len(s)
        draw += length(s)
        if prev is not None:
            pen_up += math.dist(prev, s[0])
        prev = s[-1]
    return {"strokes": len(strokes), "points": points, "draw_mm": round(draw, 2), "pen_up_mm": round(pen_up, 2)}


def optimize_shapes(strokes, merge_tol_mm: float = SHAPE_MERGE_TOL_MM,
                    reloop_tol_mm: float = SHAPE_RELOOP_TOL_MM) -> tuple[list, str]:
    """Tối ưu tập nét hình vẽ (khung, sơ đồ, ảnh) bằng vpype: linemerge -> reloop -> linesort [--two-opt]."""
    valid = [list(s) for s in strokes if len(s) >= 2]
    if not valid:
        return [], ""
    import numpy as np
    import vpype
    import vpype_cli

    from ..drawing.svg_in import PX_PER_MM

    doc = vpype.Document()
    lc = vpype.LineCollection()
    for s in valid:
        a = np.asarray(s, dtype=float) * PX_PER_MM
        lc.append(a[:, 0] + 1j * a[:, 1])
    doc.add(lc, 1)

    sort_cmd = f"linesort --two-opt --passes {SHAPE_TWO_OPT_PASSES}" if len(valid) <= SHAPE_TWO_OPT_MAX else "linesort"
    pipeline = f"linemerge --tolerance {merge_tol_mm:g}mm reloop --tolerance {reloop_tol_mm:g}mm {sort_cmd}"
    doc = vpype_cli.execute(pipeline, doc)

    out: list = []
    for lc_out in doc.layers.values():
        for line in lc_out.lines:
            if len(line) < 2:
                continue
            pts = [(float(z.real / PX_PER_MM), float(z.imag / PX_PER_MM)) for z in line]
            if len(pts) >= 2:
                out.append(pts)
    return out, pipeline
