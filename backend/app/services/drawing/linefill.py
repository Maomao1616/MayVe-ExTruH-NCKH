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
UPSCALE_MAX_PX = 4000            # ảnh nhỏ được phóng (bicubic) tới đủ OVERSAMPLE_LINEFILL, cạnh dài tối đa chừng này (05/12: blueprint 857 px méo chữ)
OPEN_RADIUS_PEN = 1.25           # bán kính đĩa Morphological Opening (× bút): nét dày hơn ~2,5 × bút mới thành mảng đặc (05/12: 0,78 -> 1,25, nét 1,3–2,5 × bút nay đi nét đôi)
# --- 05/12/2026 (P11 "ý tưởng blueprint"): bỏ lưới nền, nét đôi giữ độ đậm, tô khối vùng xám, làm mượt nét mảnh ---
GRID_MIN_LEN_MM = 20.0           # bỏ lưới nền: đường thẳng ngang/dọc liền dài ít nhất chừng này (mm) mới coi là lưới
GRID_LOW = 0.04                  # độ đậm thấp nhất còn tính là một phần đường lưới
GRID_MAX_DARK = 0.90             # điểm lưới đậm hơn mức này (nét mực thật) thì giữ; nét thật cắt qua lưới không bị đứt
GRID_PROJ_FRAC = 0.5             # cột / hàng có điểm nhô (top-hat) trên >= chừng này chiều cao / ngang ảnh = đường lưới (bắt cả lưới bị nét xe cắt vụn)
GRID_MAX_WIDTH_MM = 0.6          # đường lưới mảnh hơn chừng này; vùng xám rộng hơn (kính, bóng) không bị coi là lưới
STRAND_MIN_PEN = 1.3             # nét dày từ 1,3 × bút (tới ngưỡng mảng đặc) vẽ nhiều đường song song để giữ độ đậm nét
STRAND_STEP_PEN = 0.8            # khoảng cách hai đường song song kề nhau (× bút): chồng mép 20 % như vòng đồng tâm
SMOOTH_PASSES = 2                # làm mượt Chaikin nét mảnh (chữ, đường cong) cho hết răng cưa điểm ảnh; 0 = tắt
SMOOTH_DP_PX = 0.7               # trước khi làm mượt: gộp bậc thang điểm ảnh (approxPolyDP, điểm ảnh)
SHARP_DEG = 50.0                 # đỉnh gấp hơn chừng này (độ) giữ nguyên góc nhọn, không làm tròn
SHADE_INK_MIN = 0.55             # tô khối bật: chỉ chỗ đậm từ mức này mới là mực (nét / mảng đặc), xám nhạt hơn để gạch thưa
SHADE_MIN = 0.12                 # tô khối: vùng xám có độ đậm từ mức này (dưới ngưỡng mực) mới gạch
SHADE_OPEN_PEN = 1.5             # tô khối: bỏ viền xám mỏng quanh nét (khử răng cưa) bằng opening bán kính này (× bút)
SHADE_MIN_AREA_MM2 = 4.0         # tô khối: bỏ vùng xám nhỏ hơn chừng này
SHADE_LEVELS = (0.15, 0.3, 0.45, 0.6)   # tô khối: độ phủ gạch được làm tròn về các mức này (gom vùng để tính nhanh)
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
# --- 05/12/2026 (P14): Nét + mảng nhiều màu (tách viền đen + lấp nền cho lớp màu) ---
LINE_L_MAX = 35.0                # độ sáng CIE L* tối đa (0..100) để nhận điểm viền đen trong chế độ nhiều màu
LINE_CHROMA_MAX = 12.0           # độ bão hòa Lab sqrt(a*² + b*²) tối đa của viền đen (hạ 20 -> 12 để giữ tóc xanh đen ở lớp màu)
LINE_DARK_GRAY_MIN = 0.75        # ngưỡng độ đậm tối thiểu coi là viền đen khi ảnh không có RGB
LINE_L_WEAK = 55.0               # 05/12 ngưỡng 2 mức: điểm xám đậm (L* tới mức này, bão hòa tới LINE_CHROMA_WEAK) MẢNH và liền với
LINE_CHROMA_WEAK = 20.0          #   điểm viền đen thật thì cũng là viền -> viền mảnh bị làm mờ mép không còn đứt quãng
LINE_DARK_WEAK = 0.55            # như trên cho ảnh không có RGB (độ đậm)
LINE_WEAK_MAX_WIDTH_MM = 0.6     # phần xám đậm rộng hơn chừng này (lốp, bóng đổ) không nối vào viền, để lớp màu / bút xám tô
LINE_INPAINT_RADIUS_PX = 2       # bán kính (điểm ảnh) lấp viền đen bằng vùng màu xung quanh trước khi tách lớp màu


def remove_grid(dark: np.ndarray, len_px: int, thick_px: int) -> tuple[np.ndarray, np.ndarray]:
    """Bỏ lưới nền: (độ đậm đã bỏ lưới, mặt nạ điểm lưới).

    Lưới = phần nhô lên khỏi nền xám quanh nó (top-hat, nhân vuông thick_px: đường mảnh hơn thick_px mới nổi lên)
    tạo thành đường ngang / dọc liền dài >= len_px, và nhạt hơn GRID_MAX_DARK (nét mực thật cắt qua lưới giữ nguyên).
    Điểm lưới được thay bằng độ xám NỀN (không xóa trắng) nên lưới chạy qua vùng xám (kính, bóng) không để lại vệt."""
    empty = np.zeros(dark.shape, dtype=bool)
    if dark.size == 0 or len_px < 3:
        return dark, empty
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (max(2, thick_px), max(2, thick_px)))
    d32 = dark.astype(np.float32)
    bg = cv2.morphologyEx(d32, cv2.MORPH_OPEN, k)
    cand = ((d32 - bg) >= GRID_LOW).astype(np.uint8)
    h = cv2.morphologyEx(cand, cv2.MORPH_OPEN, np.ones((1, len_px), np.uint8))
    v = cv2.morphologyEx(cand, cv2.MORPH_OPEN, np.ones((len_px, 1), np.uint8))
    # lưới bị nét hình cắt vụn (đoạn < len_px): nhận theo cả cột / hàng (lệch 1 điểm ảnh vẫn tính)
    proj = np.zeros_like(cand)
    proj[:, cv2.dilate(cand, np.ones((1, 3), np.uint8)).mean(axis=0) >= GRID_PROJ_FRAC] = 1
    proj[cv2.dilate(cand, np.ones((3, 1), np.uint8)).mean(axis=1) >= GRID_PROJ_FRAC, :] = 1
    lines = cv2.dilate(h | v | proj, np.ones((3, 3), np.uint8)) > 0   # lấy cả viền khử răng cưa của đường lưới
    grid = lines & (cand > 0) & (dark < GRID_MAX_DARK)
    if not grid.any():
        return dark, empty
    return np.where(grid, bg, d32).astype(dark.dtype, copy=False), grid


def build_mask(dark: np.ndarray, rgb: np.ndarray | None = None, color_mode: str = "mono",
               grid: np.ndarray | None = None, min_dark: float = 0.0) -> np.ndarray:
    """Ảnh độ đậm `dark` (0..1, 1 = mực) [+ `rgb`] -> mặt nạ bool. `color_mode`: 'mono' | 'color_mono'.
    `dark` đã bỏ lưới (remove_grid) thì truyền kèm `grid` để chế độ màu cũng bỏ các điểm lưới đó.
    min_dark: ngưỡng mực thấp nhất (0..1), dùng khi tô khối để vùng xám không thành mảng đặc."""
    if dark.size == 0:
        return np.zeros(dark.shape, dtype=bool)
    u8 = np.clip(dark * 255.0, 0, 255).astype(np.uint8)
    if float(dark.max()) >= 0.2:
        thr, _ = cv2.threshold(u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        thr = max(OTSU_MIN_THR, min(OTSU_MAX_THR, int(thr)), int(round(min_dark * 255)))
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
        color = dist >= COLOR_DELTA_E
        if grid is not None:
            color &= ~grid
        return color | dark_mask
    return dark_mask


def line_mask(rgb: np.ndarray | None, dark: np.ndarray, grid: np.ndarray | None = None,
              px_mm: float = 0.0) -> np.ndarray:
    """Mặt nạ viền đen mảnh/đặc trong chế độ Nét + mảng nhiều màu: điểm gần đen và ít màu trong Lab.
    px_mm > 0: thêm ngưỡng 2 mức — điểm xám đậm mảnh (<= LINE_WEAK_MAX_WIDTH_MM) liền với điểm đen thật cũng là viền."""
    if dark.size == 0:
        return np.zeros(dark.shape, dtype=bool)
    if rgb is not None and rgb.shape[:2] == dark.shape:
        lab = cv2.cvtColor(np.ascontiguousarray(rgb), cv2.COLOR_RGB2LAB).astype(np.float32)
        light = lab[..., 0] * (100.0 / 255.0)
        chroma = np.hypot(lab[..., 1] - 128.0, lab[..., 2] - 128.0)
        mask = (light <= LINE_L_MAX) & (chroma <= LINE_CHROMA_MAX)
        weak = (light <= LINE_L_WEAK) & (chroma <= LINE_CHROMA_WEAK)
    else:
        mask = dark >= LINE_DARK_GRAY_MIN
        weak = dark >= LINE_DARK_WEAK
    if grid is not None:
        mask &= ~grid
        weak &= ~grid
    if px_mm > 0 and mask.any():
        r = max(1, int(round(LINE_WEAK_MAX_WIDTH_MM / 2.0 / px_mm)))
        disk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        wide = cv2.morphologyEx(weak.astype(np.uint8), cv2.MORPH_OPEN, disk) > 0
        cand = (weak & ~wide) | mask
        n, lab_id = cv2.connectedComponents(cand.astype(np.uint8), connectivity=8)
        keep = np.zeros(n, dtype=bool)
        keep[np.unique(lab_id[mask])] = True
        keep[0] = False
        mask = keep[lab_id]
    return mask


def inpaint_lines(dark: np.ndarray, rgb: np.ndarray | None,
                  mask: np.ndarray) -> tuple[np.ndarray, np.ndarray | None]:
    """Lấp điểm viền đen bằng màu / độ đậm vùng quanh nó để lớp màu không tô đè viền và không hở khe trắng."""
    if dark.size == 0 or not mask.any():
        return dark, rgb
    m8 = mask.astype(np.uint8) * 255
    d8 = np.clip(dark * 255.0, 0, 255).astype(np.uint8)
    filled_dark = (cv2.inpaint(d8, m8, LINE_INPAINT_RADIUS_PX, cv2.INPAINT_TELEA).astype(np.float32) / 255.0)
    filled_rgb = rgb
    if rgb is not None and rgb.shape[:2] == dark.shape:
        filled_rgb = cv2.inpaint(np.ascontiguousarray(rgb), m8, LINE_INPAINT_RADIUS_PX, cv2.INPAINT_TELEA)
    return filled_dark.astype(dark.dtype, copy=False), filled_rgb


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


def _hatch_geometry(geom, pen_mm: float, angle_deg: float, step: float | None = None) -> list[list[tuple[float, float]]]:
    from shapely.geometry import LineString

    step = HATCH_STEP_PEN * pen_mm if step is None else step
    inner = geom.buffer(-min(0.6 * step, 0.6 * pen_mm), join_style="mitre", mitre_limit=2.5)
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


def _chaikin(run: np.ndarray, passes: int) -> np.ndarray:
    """Làm mượt Chaikin, giữ nguyên hai đầu."""
    for _ in range(passes):
        if len(run) < 3:
            return run
        a, b = run[:-1], run[1:]
        cut = np.empty((2 * len(a), 2), dtype=np.float32)
        cut[0::2] = 0.75 * a + 0.25 * b
        cut[1::2] = 0.25 * a + 0.75 * b
        run = np.concatenate([run[:1], cut[1:-1], run[-1:]])
    return run


def _smooth_px(p: np.ndarray) -> np.ndarray:
    """Đường điểm ảnh -> bỏ bậc thang (approxPolyDP) -> làm mượt Chaikin từng đoạn giữa các góc nhọn (> SHARP_DEG)."""
    if len(p) > 2:
        p = cv2.approxPolyDP(p.reshape(-1, 1, 2), SMOOTH_DP_PX, False).reshape(-1, 2).astype(np.float32)
    if SMOOTH_PASSES <= 0 or len(p) < 3:
        return p
    d = np.diff(p, axis=0)
    ang = np.degrees(np.abs(np.arctan2(d[1:, 0] * d[:-1, 1] - d[1:, 1] * d[:-1, 0], (d[1:] * d[:-1]).sum(axis=1))))
    keep = [0] + [i + 1 for i in np.nonzero(ang > SHARP_DEG)[0]] + [len(p) - 1]
    parts = [p[:1]]
    for s, e in zip(keep, keep[1:]):
        parts.append(_chaikin(p[s:e + 1], SMOOTH_PASSES)[1:])
    return np.concatenate(parts)


def _trace_thin_skeleton(skel: np.ndarray, px_x: float, px_y: float,
                         radius: np.ndarray | None = None, pen_mm: float = 0.0) -> list[list[tuple[float, float]]]:
    """Dò đường mảnh từ skeleton, bỏ răng cưa nhưng giữ góc nhọn (_smooth_px).
    Có `radius` (distanceTransform của mặt nạ) và pen_mm: nét dày >= STRAND_MIN_PEN × bút vẽ nhiều đường song song
    cách nhau <= STRAND_STEP_PEN × bút để phủ đúng bề dày nét gốc (giữ độ đậm nét của blueprint)."""
    if not skel.any():
        return []
    from shapely.geometry import LineString

    px_mm = min(px_x, px_y)
    scale = np.array([px_x, px_y], dtype=np.float32)
    out: list[list[tuple[float, float]]] = []
    for p in trace.paths(skel):
        width = 0.0
        if radius is not None and pen_mm > 0:
            ix = np.clip(p[:, 0].astype(int), 0, radius.shape[1] - 1)
            iy = np.clip(p[:, 1].astype(int), 0, radius.shape[0] - 1)
            width = max(0.0, 2.0 * float(np.median(radius[iy, ix])) - 1.0) * px_mm
        closed = len(p) > 6 and float(np.hypot(*(p[0] - p[-1]))) <= trace.CLOSE_PX
        if closed:
            p = np.concatenate([p, p[:1]])
        p = _smooth_px(p)
        if closed and len(p) > 2 and (p[-1] != p[0]).any():
            p = np.concatenate([p, p[:1]])
        mm = (p + 0.5) * scale
        length = float(np.hypot(*np.diff(mm, axis=0).T).sum()) if len(mm) > 1 else 0.0
        if length < MIN_STROKE_MM:
            continue
        line = [(round(float(x), 3), round(float(y), 3)) for x, y in mm]
        if width < STRAND_MIN_PEN * pen_mm or len(line) < 2:
            out.append(line)
            continue
        width = min(width, 2.0 * OPEN_RADIUS_PEN * pen_mm)
        half = (width - pen_mm) / 2.0
        n = max(2, int(math.ceil(2.0 * half / (STRAND_STEP_PEN * pen_mm))) + 1)
        base = LineString(line)
        for k, off in enumerate(np.linspace(-half, half, n)):
            if abs(off) < 1e-6:
                out.append(line)
                continue
            try:
                curve = base.offset_curve(float(off), join_style="mitre", mitre_limit=2.0)
            except Exception:                                    # đường quá ngắn / suy biến: giữ đường giữa
                continue
            _collect_lines(curve, bool(k % 2), out)
    return out


def shade_strokes(dark: np.ndarray, mask: np.ndarray, width_mm: float, height_mm: float, pen_mm: float,
                  angle_deg: float = 45.0, ctx=None) -> list[list[tuple[float, float]]]:
    """Tô khối: vùng xám vừa (dưới ngưỡng mực, ngoài nét) gạch thưa theo độ xám, gom về SHADE_LEVELS."""
    if dark.size == 0 or pen_mm <= 0:
        return []
    h, w = dark.shape
    px_x, px_y = width_mm / w, height_mm / h
    px_mm = min(px_x, px_y)
    ink = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    mid = ((dark >= SHADE_MIN) & ~ink).astype(np.uint8)
    r_px = max(1, int(round(SHADE_OPEN_PEN * pen_mm / px_mm)))
    mid = cv2.morphologyEx(mid, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_px + 1, 2 * r_px + 1)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mid, connectivity=8)
    if n <= 1:
        return []
    min_px = SHADE_MIN_AREA_MM2 / (px_x * px_y)
    area = stats[:, cv2.CC_STAT_AREA].astype(np.float64)
    mean = np.bincount(lab.ravel(), weights=dark.ravel().astype(np.float64), minlength=n) / np.maximum(area, 1)
    levels = np.array(SHADE_LEVELS)
    pick = np.abs(mean[:, None] - levels[None, :]).argmin(axis=1)
    out: list[list[tuple[float, float]]] = []
    for li, cover in enumerate(levels):
        ids = [i for i in range(1, n) if area[i] >= min_px and pick[i] == li]
        if not ids:
            continue
        if ctx:
            ctx.check()
        geom = _mask_to_geometry(np.isin(lab, ids), px_x, px_y)
        if geom is not None:
            out.extend(_hatch_geometry(geom, pen_mm, angle_deg, step=pen_mm / float(cover)))
    return out


def mask_to_strokes(mask: np.ndarray, width_mm: float, height_mm: float, pen_mm: float,
                    fill_mode: str = "concentric", angle_deg: float = 45.0, ctx=None,
                    shade_dark: np.ndarray | None = None) -> list[list[tuple[float, float]]]:
    """Mặt nạ bool -> nét vẽ (mm): tách mảng dày để tô có bù w/2 + nét mảnh rút xương cắm khít biên mảng.
    shade_dark (độ đậm 0..1 cùng cỡ): thêm tô khối vùng xám vừa (shade_strokes)."""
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
    thin_strokes = _trace_thin_skeleton(thin_skel, px_x, px_y, radius=radius, pen_mm=pen_mm)
    shade = []
    if shade_dark is not None and shade_dark.shape == mask.shape:
        shade = shade_strokes(shade_dark, mask, width_mm, height_mm, pen_mm, angle_deg, ctx)
    return shade + solid_strokes + thin_strokes
