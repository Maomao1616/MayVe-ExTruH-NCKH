"""Lõi hình học "Nét + mảng" (linefill): tách nét mảnh và mảng đặc theo bề rộng vật lý của bút.

Dùng chung cho Tab Tạo bản vẽ (ảnh đen-trắng / blueprint / ảnh màu -> 1 bút) và Tab Beta PDF (sơ đồ dạng ảnh):
- Mảng dày hơn ~1,35 × bút -> chuyển đa giác (shapely), co biên vào trong w/2 để mực không tràn lấp khe trắng, rồi tô
  kín bằng vòng đồng tâm (mặc định) hoặc gạch song song cắt đúng theo biên.
- Nét mảnh (phần còn lại) -> rút xương (skeleton) trên toàn mặt nạ gốc rồi chỉ cắt bỏ phần lõi mảng dày để mọi nét mảnh
  cắm khít tới biên mảng, giữ góc sắc (approxPolyDP).
"""
from __future__ import annotations

import math

import cv2
import numpy as np

from . import edges, trace

OVERSAMPLE_LINEFILL = 4.5        # số điểm ảnh trên mỗi bề rộng bút cho chế độ Nét + mảng (đủ mịn để đo bề rộng nét)
OPEN_RADIUS_PEN = 0.78           # bán kính đĩa Morphological Opening (× bút): nét dày hơn ~1,56 × bút mới thành mảng đặc (giữ chữ nhỏ/đậm đi 1 nét)
INSET_PEN = 0.5                  # co biên mảng đặc vào trong đúng nửa bề rộng bút (mm) để mực chạm đúng viền ảnh
CONCENTRIC_STEP_PEN = 0.80       # bước co vòng đồng tâm kế tiếp (× bút): 0,80 ≈ chồng mép 20 % cho kín mực
HATCH_STEP_PEN = 0.80            # khoảng cách gạch song song tô đặc (× bút)
CORE_ERODE_PEN = 0.42            # ăn mòn lõi mảng đặc khi cắt xương để nét mảnh chạm khít tới biên mảng co w/2
APPROX_EPS_MM = 0.025            # sai số làm gọn đường nét (mm): giữ góc sắc và nét chữ nhỏ
MIN_STROKE_MM = 0.15             # giữ cả nét ngang ngắn / dấu chấm / hai chấm của chữ nhỏ
MIN_SOLID_AREA_PEN2 = 0.25       # bỏ đốm mảng đặc nhỏ hơn chừng này × pen_mm²
COLOR_DELTA_E = 18.0             # ngưỡng khác biệt màu Lab so với nền trong chế độ ảnh màu -> 1 bút đen
SPUR_PEN = 0.45                  # chỉ tỉa râu cụt rất ngắn ở ngã ba (kèm radius để bảo vệ nhánh chữ nhỏ)
OTSU_MIN_THR = 64                # chặn dưới ngưỡng Otsu (0..255) để ảnh sáng phẳng không biến nền thành mực
OTSU_MAX_THR = 192               # chặn trên ngưỡng Otsu (0..255)
MAX_CONCENTRIC_RINGS = 200       # giới hạn vòng lặp co vào trong chống kẹt với kích thước lớn


def build_mask(dark: np.ndarray, rgb: np.ndarray | None = None, color_mode: str = "mono") -> np.ndarray:
    """Ảnh độ đậm `dark` (0..1, 1 = mực) [+ `rgb`] -> mặt nạ bool. `color_mode`: 'mono' | 'color_mono'."""
    if dark.size == 0:
        return np.zeros(dark.shape, dtype=bool)
    u8 = np.clip(dark * 255.0, 0, 255).astype(np.uint8)
    if float(dark.max()) >= 0.2:
        thr, _ = cv2.threshold(u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        thr = max(OTSU_MIN_THR, min(OTSU_MAX_THR, int(thr)))
        dark_mask = u8 >= thr
    else:
        dark_mask = np.zeros(dark.shape, dtype=bool)

    if color_mode == "color_mono" and rgb is not None and rgb.shape[:2] == dark.shape:
        lab = cv2.cvtColor(np.ascontiguousarray(rgb), cv2.COLOR_RGB2LAB).astype(np.float32)
        h, w = lab.shape[:2]
        pad = max(1, min(4, min(h, w) // 8))
        border = np.concatenate([
            lab[:pad, :].reshape(-1, 3),
            lab[-pad:, :].reshape(-1, 3),
            lab[:, :pad].reshape(-1, 3),
            lab[:, -pad:].reshape(-1, 3),
        ], axis=0)
        bg_lab = np.median(border, axis=0)
        dist = np.linalg.norm(lab - bg_lab, axis=-1)
        return (dist >= COLOR_DELTA_E) | dark_mask
    return dark_mask


def _remove_small_components(mask: np.ndarray, min_pixels: int) -> np.ndarray:
    if min_pixels <= 1 or not mask.any():
        return mask
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    keep = np.zeros(n, dtype=bool)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_pixels
    return keep[lab]


def _mask_to_geometry(mask: np.ndarray, px_x: float, px_y: float):
    """Chuyển mặt nạ bool (có thể gồm nhiều mảnh và lỗ thủng) thành hình học shapely hợp lệ theo mm."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    contours, hierarchy = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if not contours or hierarchy is None:
        return None
    hier = hierarchy[0]
    polys = []
    for idx, cnt in enumerate(contours):
        if hier[idx][3] != -1 or len(cnt) < 3:
            continue
        shell = [((float(p[0][0]) + 0.5) * px_x, (float(p[0][1]) + 0.5) * px_y) for p in cnt]
        holes = []
        child = hier[idx][2]
        while child != -1:
            hc = contours[child]
            if len(hc) >= 3:
                holes.append([((float(p[0][0]) + 0.5) * px_x, (float(p[0][1]) + 0.5) * px_y) for p in hc])
            child = hier[child][0]
        poly = Polygon(shell, holes)
        if not poly.is_valid:
            poly = poly.buffer(0)
        if not poly.is_empty and poly.area > 0:
            polys.append(poly)
    if not polys:
        return None
    geom = unary_union(polys)
    return None if geom.is_empty else geom


def _ring_stroke(coords) -> list[tuple[float, float]] | None:
    pts = [(round(float(x), 3), round(float(y), 3)) for x, y in coords]
    if len(pts) < 3:
        return None
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    length = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
    return pts if length >= MIN_STROKE_MM else None


def _collect_rings(geom, out: list[list[tuple[float, float]]]) -> None:
    if geom is None or geom.is_empty:
        return
    gtype = geom.geom_type
    if gtype == "Polygon":
        ext = _ring_stroke(geom.exterior.coords)
        if ext:
            out.append(ext)
        for hole in geom.interiors:
            ring = _ring_stroke(hole.coords)
            if ring:
                out.append(ring)
    elif gtype in ("MultiPolygon", "GeometryCollection"):
        for sub in geom.geoms:
            _collect_rings(sub, out)


def _collect_lines(geom, reverse: bool, out: list[list[tuple[float, float]]]) -> None:
    if geom is None or geom.is_empty:
        return
    gtype = geom.geom_type
    if gtype == "LineString":
        pts = [(round(float(x), 3), round(float(y), 3)) for x, y in geom.coords]
        if len(pts) >= 2:
            if reverse:
                pts.reverse()
            length = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
            if length >= MIN_STROKE_MM:
                out.append(pts)
    elif gtype in ("MultiLineString", "GeometryCollection"):
        segs = []
        for sub in geom.geoms:
            _collect_lines(sub, reverse, segs)
        if reverse and len(segs) > 1:
            segs.reverse()
        out.extend(segs)


def _hatch_geometry(geom, pen_mm: float, angle_deg: float) -> list[list[tuple[float, float]]]:
    from shapely.geometry import LineString

    step = HATCH_STEP_PEN * pen_mm
    inner = geom.buffer(-0.6 * step, join_style="mitre", mitre_limit=2.5)
    if inner.is_empty:
        return []
    a = math.radians(angle_deg)
    d = np.array([math.cos(a), math.sin(a)])
    n = np.array([-math.sin(a), math.cos(a)])
    minx, miny, maxx, maxy = inner.bounds
    corners = np.array([[minx, miny], [maxx, miny], [minx, maxy], [maxx, maxy]])
    us = corners @ d
    vs = corners @ n
    u0, u1 = float(us.min()) - pen_mm, float(us.max()) + pen_mm
    v0, v1 = float(vs.min()), float(vs.max())

    out: list[list[tuple[float, float]]] = []
    v = v0 + 0.5 * step
    row = 0
    while v <= v1 + 1e-6:
        p0 = d * u0 + n * v
        p1 = d * u1 + n * v
        hit = inner.intersection(LineString([(float(p0[0]), float(p0[1])), (float(p1[0]), float(p1[1]))]))
        _collect_lines(hit, bool(row % 2), out)
        v += step
        row += 1
    return out


def fill_solid_geometry(geom, pen_mm: float, fill_mode: str = "concentric",
                        angle_deg: float = 45.0, ctx=None) -> list[list[tuple[float, float]]]:
    """Co biên đa giác vào trong w/2 rồi tô kín bên trong bằng vòng đồng tâm hoặc gạch song song."""
    if geom is None or geom.is_empty or pen_mm <= 0:
        return []
    core = geom.buffer(-INSET_PEN * pen_mm, join_style="mitre", mitre_limit=2.5)
    if core.is_empty:
        return []
    core = core.simplify(APPROX_EPS_MM * 0.5, preserve_topology=True)
    strokes: list[list[tuple[float, float]]] = []
    _collect_rings(core, strokes)

    if fill_mode == "hatch":
        strokes.extend(_hatch_geometry(core, pen_mm, angle_deg))
        return strokes

    step = CONCENTRIC_STEP_PEN * pen_mm
    cur = core
    for _ in range(MAX_CONCENTRIC_RINGS):
        if ctx:
            ctx.check()
        cur = cur.buffer(-step, join_style="mitre", mitre_limit=2.5)
        if cur.is_empty:
            break
        cur = cur.simplify(APPROX_EPS_MM * 0.5, preserve_topology=True)
        before = len(strokes)
        _collect_rings(cur, strokes)
        if len(strokes) == before:
            break
    return strokes


def _trace_thin_skeleton(skel: np.ndarray, px_x: float, px_y: float) -> list[list[tuple[float, float]]]:
    """Dò đường mảnh từ skeleton, giữ nguyên góc sắc (approxPolyDP), không làm mượt Gauss nặng."""
    if not skel.any():
        return []
    px_mm = min(px_x, px_y)
    eps_px = max(0.35, APPROX_EPS_MM / px_mm)
    scale = np.array([px_x, px_y], dtype=np.float32)
    out: list[list[tuple[float, float]]] = []
    for p in trace.paths(skel):
        closed = len(p) > 6 and float(np.hypot(*(p[0] - p[-1]))) <= trace.CLOSE_PX
        if closed:
            p = np.concatenate([p, p[:1]])
        if len(p) > 2:
            p = cv2.approxPolyDP(p.reshape(-1, 1, 2), eps_px, False).reshape(-1, 2)
        if closed and len(p) > 2 and (p[-1] != p[0]).any():
            p = np.concatenate([p, p[:1]])
        mm = (p + 0.5) * scale
        length = float(np.hypot(*np.diff(mm, axis=0).T).sum()) if len(mm) > 1 else 0.0
        if length >= MIN_STROKE_MM:
            out.append([(round(float(x), 3), round(float(y), 3)) for x, y in mm])
    return out


def mask_to_strokes(mask: np.ndarray, width_mm: float, height_mm: float, pen_mm: float,
                    fill_mode: str = "concentric", angle_deg: float = 45.0, ctx=None) -> list[list[tuple[float, float]]]:
    """Mặt nạ bool -> nét vẽ (mm): tách mảng dày để tô có bù w/2 + nét mảnh rút xương cắm khít biên mảng."""
    from skimage.morphology import skeletonize

    if mask.size == 0 or not mask.any() or width_mm <= 0 or height_mm <= 0 or pen_mm <= 0:
        return []
    h, w = mask.shape
    px_x, px_y = width_mm / w, height_mm / h
    px_mm = min(px_x, px_y)

    # 1. Tách mảng dày hơn bút bằng Morphological Opening
    r_px = max(1, int(round(OPEN_RADIUS_PEN * pen_mm / px_mm)))
    kern = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_px + 1, 2 * r_px + 1))
    solid = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_OPEN, kern) > 0
    min_solid_px = max(4, int(round(MIN_SOLID_AREA_PEN2 * pen_mm * pen_mm / (px_x * px_y))))
    solid = _remove_small_components(solid, min_solid_px)

    if ctx:
        ctx.check()

    solid_strokes: list[list[tuple[float, float]]] = []
    if solid.any():
        geom = _mask_to_geometry(solid, px_x, px_y)
        solid_strokes = fill_solid_geometry(geom, pen_mm, fill_mode=fill_mode, angle_deg=angle_deg, ctx=ctx)

    # 2. Rút xương trên mặt nạ gốc, cắt bỏ phần lõi nằm sâu bên trong mảng dày đã tô
    if ctx:
        ctx.check()
    skel = skeletonize(mask)
    if solid_strokes:
        er_px = max(1, int(round(CORE_ERODE_PEN * pen_mm / px_mm)))
        er_kern = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * er_px + 1, 2 * er_px + 1))
        core_mask = cv2.erode(solid.astype(np.uint8), er_kern) > 0
        thin_skel = skel & (~core_mask)
    else:
        thin_skel = skel

    radius = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 3)
    thin_skel = edges.prune_spurs(thin_skel, SPUR_PEN * pen_mm / px_mm, radius=radius)
    thin_strokes = _trace_thin_skeleton(thin_skel, px_x, px_y)
    return solid_strokes + thin_strokes
