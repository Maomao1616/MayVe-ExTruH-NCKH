"""Font nét đơn tự chỉnh của ExtruXY (`data/fonts/chu-tay-vmu.json`).

Lưu nét chữ cái ASCII 33..126 và 7 dấu tiếng Việt theo đơn vị Hershey (đường cơ sở y = 0, âm = phía trên) để người dùng chỉnh
từng nét trên trình duyệt mà không đụng tệp font gốc của vpype. Khi tệp chưa tồn tại hoặc bị hỏng trên đĩa, `load_cached` trả
None để tab Beta không sập và `fontdata`/`viet` rơi về font mặc định.
"""
from __future__ import annotations

import copy
import json
import math
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ... import paths
from ..drawing.errors import DrawError

FONT_FORMAT = "extruxy-singleline-v1"        # định dạng tệp JSON font nét đơn của ExtruXY
DEFAULT_FONT_SLUG = "chu-tay-vmu"            # tên tệp mặc định trong data/fonts/
DEFAULT_DISPLAY_NAME = "Chữ tay VMU"         # tên hiển thị mặc định của bộ chữ
GLYPH_MIN_ORD = 33                           # mã ASCII đầu tiên chỉnh được ('!')
GLYPH_MAX_ORD = 126                          # mã ASCII cuối cùng chỉnh được ('~')
MAX_STROKES = 12                             # số nét tối đa cho mỗi chữ cái hoặc dấu
MAX_POINTS = 300                             # tổng số điểm tối đa cho mỗi chữ cái hoặc dấu
COORD_LIMIT = 60.0                           # giới hạn tọa độ ±60 đơn vị Hershey để chặn số rác
MAX_IMPORT_BYTES = 2 * 1024 * 1024           # kích thước tệp JSON nhập vào tối đa (2 MiB)
MAX_LOG_ENTRIES = 500                        # số dòng nhật ký chỉnh sửa tối đa lưu trong tệp
PREVIEW_MAX_CHARS = 120                      # giới hạn độ dài chuỗi xem trước mẫu
PREVIEW_SIZE_MM = 7.0                        # cỡ chữ (em) dựng ảnh xem trước mẫu (mm)
MARK_NAMES = ("acute", "grave", "hook", "tilde", "circ", "breve", "dot")  # 7 dấu tiếng Việt chỉnh được

_SLUG_RE = re.compile(r"^[a-z0-9-]+$")
_LOCK = threading.Lock()
_PREVIEW_LOCK = threading.Lock()             # tách khỏi _LOCK để tránh kẹt khi preview gọi lại version()
_CACHE: dict[str, tuple[tuple[int, int], dict]] = {}
_MEM_VER = 0
_DRAFT = threading.local()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fonts_dir() -> Path:
    """Thư mục lưu tệp font tự chỉnh (`<DATA_DIR>/fonts`)."""
    return paths.DATA_DIR / "fonts"


def font_path(slug: str = DEFAULT_FONT_SLUG) -> Path:
    """Đường dẫn tệp `.json` của font; từ chối slug có ký tự lạ."""
    if not isinstance(slug, str) or not _SLUG_RE.match(slug):
        raise DrawError("bad_font", "Tên tệp font không hợp lệ (chỉ dùng a-z, 0-9, '-').", 400)
    return fonts_dir() / f"{slug}.json"


def license_text() -> str:
    """Đọc nguyên văn thông báo bản quyền Hershey / axi / vpype đi kèm dữ liệu font."""
    return Path(__file__).with_name("LICENSE-HERSHEY.txt").read_text(encoding="utf-8")


def _sources() -> dict:
    return {
        "vpype": "1.15.0 (MIT)",
        "axi": "Michael Fogleman (MIT)",
        "hershey": "Dr. A. V. Hershey / James Hurt (Use Restriction)",
    }


def _round_strokes(strokes: Any) -> list[list[list[float]]]:
    return [[[round(float(x), 3), round(float(y), 3)] for x, y in s] for s in strokes]


def export_from_vpype(display_name: str = DEFAULT_DISPLAY_NAME) -> dict:
    """Khởi tạo bộ chữ hoàn chỉnh từ font `script` của vpype và bộ dấu mặc định trong `viet.py`."""
    from . import fontdata, viet

    glyphs: dict[str, dict] = {}
    for code in range(GLYPH_MIN_ORD, GLYPH_MAX_ORD + 1):
        g = fontdata.glyph(False, False, chr(code), "script")
        glyphs[str(code)] = {
            "lt": round(float(g.lt), 3),
            "rt": round(float(g.rt), 3),
            "strokes": _round_strokes(g.strokes),
            "solo": bool(g.solo),
            "origin": "vpype",
            "updated": None,
        }
    marks = {
        name: {"strokes": _round_strokes(viet.MARKS[name]), "origin": "vpype", "updated": None}
        for name in MARK_NAMES
    }
    return {
        "format": FONT_FORMAT,
        "name": display_name,
        "created": _now(),
        "sources": _sources(),
        "glyphs": glyphs,
        "marks": marks,
        "log": [],
    }


def _num(val: Any, label: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val):
        raise DrawError("bad_font", f"{label}: phải là số hữu hạn.", 400)
    f = float(val)
    if f < -COORD_LIMIT or f > COORD_LIMIT:
        raise DrawError("bad_font", f"{label}: vượt giới hạn ±{COORD_LIMIT}.", 400)
    return round(f, 3)


def validate_strokes(strokes: Any, label: str = "strokes") -> list[list[list[float]]]:
    """Kiểm tra danh sách nét: tối đa MAX_STROKES nét, mỗi nét >= 2 điểm, tổng điểm <= MAX_POINTS."""
    if not isinstance(strokes, (list, tuple)):
        raise DrawError("bad_font", f"{label}: danh sách nét không hợp lệ.", 400)
    if len(strokes) > MAX_STROKES:
        raise DrawError("bad_font", f"{label}: tối đa {MAX_STROKES} nét.", 400)
    total = 0
    cleaned: list[list[list[float]]] = []
    for s in strokes:
        if not isinstance(s, (list, tuple)) or len(s) < 2:
            raise DrawError("bad_font", f"{label}: mỗi nét cần ít nhất 2 điểm.", 400)
        total += len(s)
        if total > MAX_POINTS:
            raise DrawError("bad_font", f"{label}: tổng số điểm vượt quá {MAX_POINTS}.", 400)
        pts: list[list[float]] = []
        for pt in s:
            if not isinstance(pt, (list, tuple)) or len(pt) != 2:
                raise DrawError("bad_font", f"{label}: mỗi điểm phải có dạng [x, y].", 400)
            pts.append([_num(pt[0], label), _num(pt[1], label)])
        cleaned.append(pts)
    return cleaned


def _clean_meta(payload: dict) -> tuple[str, str | None]:
    origin = payload.get("origin", "vpype")
    if origin not in ("vpype", "edited"):
        origin = "edited"
    updated = payload.get("updated")
    if updated is not None and not isinstance(updated, str):
        updated = None
    return origin, updated


def validate_glyph(payload: Any) -> dict:
    """Kiểm tra và chuẩn hóa dữ liệu một glyph (lt, rt, strokes, solo)."""
    if not isinstance(payload, dict):
        raise DrawError("bad_font", "Dữ liệu chữ cái phải là đối tượng JSON.", 400)
    lt = _num(payload.get("lt"), "lt")
    rt = _num(payload.get("rt"), "rt")
    if rt <= lt:
        raise DrawError("bad_font", "Mép phải (rt) phải lớn hơn mép trái (lt).", 400)
    solo = payload.get("solo", False)
    if not isinstance(solo, bool):
        raise DrawError("bad_font", "solo phải là true hoặc false.", 400)
    strokes = validate_strokes(payload.get("strokes"), "glyph")
    origin, updated = _clean_meta(payload)
    return {"lt": lt, "rt": rt, "strokes": strokes, "solo": solo, "origin": origin, "updated": updated}


def validate_mark(payload: Any) -> dict:
    """Kiểm tra và chuẩn hóa dữ liệu một dấu tiếng Việt."""
    if not isinstance(payload, dict):
        raise DrawError("bad_font", "Dữ liệu dấu phải là đối tượng JSON.", 400)
    strokes = validate_strokes(payload.get("strokes"), "mark")
    origin, updated = _clean_meta(payload)
    return {"strokes": strokes, "origin": origin, "updated": updated}


def validate_font(data: Any) -> dict:
    """Kiểm tra toàn bộ tệp JSON font và trả về bản sao đã chuẩn hóa."""
    if not isinstance(data, dict):
        raise DrawError("bad_font", "Tệp font phải là đối tượng JSON.", 400)
    if data.get("format") != FONT_FORMAT:
        raise DrawError("bad_font", f"Định dạng font phải là '{FONT_FORMAT}'.", 400)
    name = data.get("name")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
        raise DrawError("bad_font", "Tên font phải dài 1..80 ký tự.", 400)

    glyphs_raw = data.get("glyphs")
    if not isinstance(glyphs_raw, dict):
        raise DrawError("bad_font", "Thiếu mục 'glyphs'.", 400)
    glyphs: dict[str, dict] = {}
    for k, v in glyphs_raw.items():
        if not isinstance(k, str) or not k.isdigit() or k != str(int(k)):
            raise DrawError("bad_font", f"Mã ký tự '{k}' không hợp lệ.", 400)
        code = int(k)
        if not (GLYPH_MIN_ORD <= code <= GLYPH_MAX_ORD):
            raise DrawError("bad_font", f"Mã ký tự {code} ngoài khoảng {GLYPH_MIN_ORD}..{GLYPH_MAX_ORD}.", 400)
        glyphs[k] = validate_glyph(v)

    marks_raw = data.get("marks")
    if not isinstance(marks_raw, dict):
        raise DrawError("bad_font", "Thiếu mục 'marks'.", 400)
    marks: dict[str, dict] = {}
    for k, v in marks_raw.items():
        if k not in MARK_NAMES:
            raise DrawError("bad_font", f"Tên dấu '{k}' không hợp lệ.", 400)
        marks[k] = validate_mark(v)

    log_raw = data.get("log", [])
    if not isinstance(log_raw, list):
        raise DrawError("bad_font", "Mục 'log' phải là danh sách.", 400)
    log = [entry for entry in log_raw if isinstance(entry, dict)][-MAX_LOG_ENTRIES:]

    created = data.get("created") if isinstance(data.get("created"), str) else _now()
    sources = data.get("sources") if isinstance(data.get("sources"), dict) else _sources()
    return {
        "format": FONT_FORMAT,
        "name": name.strip(),
        "created": created,
        "sources": sources,
        "glyphs": glyphs,
        "marks": marks,
        "log": log,
    }


def version(slug: str = DEFAULT_FONT_SLUG) -> tuple[bool, int, int, int]:
    """Khóa phiên bản `(exists, st_mtime_ns, st_size, _MEM_VER)` để làm mới cache ở `fontdata`/`text`."""
    path = font_path(slug)
    try:
        st = path.stat()
        disk = (True, st.st_mtime_ns, st.st_size)
    except OSError:
        disk = (False, 0, 0)
    with _LOCK:
        mem = _MEM_VER
    return (*disk, mem)


def load_cached(slug: str = DEFAULT_FONT_SLUG) -> dict | None:
    """Đọc font từ đĩa (có cache theo mtime/size). Trả None nếu chưa có hoặc tệp bị hỏng — không bao giờ làm sập tab Beta."""
    path = font_path(slug)
    try:
        st = path.stat()
    except OSError:
        with _LOCK:
            _CACHE.pop(slug, None)
        return None
    sig = (st.st_mtime_ns, st.st_size)
    with _LOCK:
        hit = _CACHE.get(slug)
        if hit is not None and hit[0] == sig:
            return hit[1]
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        data = validate_font(raw)
    except (OSError, ValueError, TypeError, DrawError):
        with _LOCK:
            _CACHE.pop(slug, None)
        return None
    with _LOCK:
        _CACHE[slug] = (sig, data)
    return data


def save_font(data: dict, slug: str = DEFAULT_FONT_SLUG) -> dict:
    """Kiểm tra, sao lưu bản trước (`.truoc.json`) và ghi đè nguyên tử tệp font."""
    global _MEM_VER
    clean = validate_font(data)
    target = font_path(slug)
    target.parent.mkdir(parents=True, exist_ok=True)
    text_out = json.dumps(clean, ensure_ascii=False, indent=1)
    if target.exists():
        bak = target.with_suffix(".truoc.json")
        bak_tmp = target.with_suffix(".truoc.json.tmp")
        bak_tmp.write_bytes(target.read_bytes())
        bak_tmp.replace(bak)
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(text_out, encoding="utf-8")
    tmp.replace(target)
    st = target.stat()
    with _LOCK:
        _CACHE[slug] = ((st.st_mtime_ns, st.st_size), clean)
        _MEM_VER += 1
    return clean


def get_glyph(ch: str, slug: str = DEFAULT_FONT_SLUG) -> tuple | None:
    """Trả `(strokes_tuple, lt, rt, solo)` cho `fontdata.py`, hoặc None nếu không có."""
    if len(ch) != 1:
        return None
    draft = getattr(_DRAFT, "glyph", None)
    if draft is not None and ord(ch) == draft["code"]:
        return draft["value"]
    data = load_cached(slug)
    if data is None:
        return None
    entry = data["glyphs"].get(str(ord(ch)))
    if entry is None:
        return None
    strokes = tuple(tuple((float(x), float(y)) for x, y in s) for s in entry["strokes"])
    return (strokes, float(entry["lt"]), float(entry["rt"]), bool(entry.get("solo", False)))


def get_mark(name: str, slug: str = DEFAULT_FONT_SLUG) -> list | None:
    """Trả `list[list[tuple[float, float]]]` cho `viet.py`, hoặc None nếu không có."""
    draft = getattr(_DRAFT, "mark", None)
    if draft is not None and name == draft["name"]:
        return draft["value"]
    data = load_cached(slug)
    if data is None:
        return None
    entry = data["marks"].get(name)
    if entry is None:
        return None
    return [[(float(x), float(y)) for x, y in s] for s in entry["strokes"]]


def get_editor_state(slug: str = DEFAULT_FONT_SLUG) -> dict:
    """Trạng thái đầy đủ cho trình chỉnh font trên giao diện."""
    from . import fontdata

    cached = load_cached(slug)
    exists = cached is not None
    font = cached if exists else export_from_vpype()
    try:
        m = fontdata.metrics("mine")
    except KeyError:
        m = fontdata.metrics("script")
    return {
        "exists": exists,
        "font": font,
        "metrics": {"x_height": m.x_height, "cap_height": m.cap_height, "ascender": m.ascender},
        "license": license_text(),
        "limits": {
            "max_strokes": MAX_STROKES,
            "max_points": MAX_POINTS,
            "coord_limit": COORD_LIMIT,
            "min_ord": GLYPH_MIN_ORD,
            "max_ord": GLYPH_MAX_ORD,
        },
    }


def init_font(overwrite: bool = False, slug: str = DEFAULT_FONT_SLUG) -> dict:
    """Tạo tệp font từ vpype nếu chưa có (hoặc ghi đè khi `overwrite=True`)."""
    if not overwrite and load_cached(slug) is not None:
        return get_editor_state(slug)
    save_font(export_from_vpype(), slug)
    return get_editor_state(slug)


def _load_or_export(slug: str) -> dict:
    cached = load_cached(slug)
    return copy.deepcopy(cached) if cached is not None else export_from_vpype()


def _append_log(font: dict, target: str, action: str) -> None:
    log = list(font.get("log") or [])
    log.append({"at": _now(), "target": target, "action": action})
    font["log"] = log[-MAX_LOG_ENTRIES:]


def _check_code(code: int) -> None:
    if isinstance(code, bool) or not isinstance(code, int) or not (GLYPH_MIN_ORD <= code <= GLYPH_MAX_ORD):
        raise DrawError("bad_font", f"Mã ký tự phải trong {GLYPH_MIN_ORD}..{GLYPH_MAX_ORD}.", 400)


def _check_mark(name: str) -> None:
    if name not in MARK_NAMES:
        raise DrawError("bad_font", f"Tên dấu '{name}' không hợp lệ.", 400)


def update_glyph(code: int, payload: dict, slug: str = DEFAULT_FONT_SLUG) -> dict:
    """Lưu nét chỉnh sửa của một ký tự ASCII 33..126."""
    _check_code(code)
    g = validate_glyph(payload)
    g["origin"] = "edited"
    g["updated"] = _now()
    font = _load_or_export(slug)
    font["glyphs"][str(code)] = g
    _append_log(font, chr(code), "edit")
    save_font(font, slug)
    return get_editor_state(slug)


def reset_glyph(code: int, slug: str = DEFAULT_FONT_SLUG) -> dict:
    """Khôi phục một ký tự về nguyên bản vpype."""
    _check_code(code)
    g = export_from_vpype()["glyphs"][str(code)]
    font = _load_or_export(slug)
    font["glyphs"][str(code)] = g
    _append_log(font, chr(code), "reset")
    save_font(font, slug)
    return get_editor_state(slug)


def update_mark(name: str, payload: dict, slug: str = DEFAULT_FONT_SLUG) -> dict:
    """Lưu nét chỉnh sửa của một dấu tiếng Việt."""
    _check_mark(name)
    m = validate_mark(payload)
    m["origin"] = "edited"
    m["updated"] = _now()
    font = _load_or_export(slug)
    font["marks"][name] = m
    _append_log(font, name, "edit")
    save_font(font, slug)
    return get_editor_state(slug)


def reset_mark(name: str, slug: str = DEFAULT_FONT_SLUG) -> dict:
    """Khôi phục một dấu tiếng Việt về nguyên bản."""
    _check_mark(name)
    m = export_from_vpype()["marks"][name]
    font = _load_or_export(slug)
    font["marks"][name] = m
    _append_log(font, name, "reset")
    save_font(font, slug)
    return get_editor_state(slug)


def import_font(raw: bytes | str | dict, slug: str = DEFAULT_FONT_SLUG) -> dict:
    """Nhập tệp JSON font (tối đa MAX_IMPORT_BYTES), kiểm tra hợp lệ rồi lưu."""
    if isinstance(raw, (bytes, bytearray)):
        if len(raw) > MAX_IMPORT_BYTES:
            raise DrawError("bad_font", "Tệp font quá lớn (tối đa 2 MB).", 400)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise DrawError("bad_font", "Tệp JSON không hợp lệ.", 400) from exc
    elif isinstance(raw, str):
        if len(raw.encode("utf-8")) > MAX_IMPORT_BYTES:
            raise DrawError("bad_font", "Tệp font quá lớn (tối đa 2 MB).", 400)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise DrawError("bad_font", "Chuỗi JSON không hợp lệ.", 400) from exc
    elif isinstance(raw, dict):
        data = raw
    else:
        raise DrawError("bad_font", "Dữ liệu font không hợp lệ.", 400)
    save_font(data, slug)
    return get_editor_state(slug)


def export_font_json(slug: str = DEFAULT_FONT_SLUG) -> str:
    """Xuất JSON font hiện tại (hoặc mặc định từ vpype nếu chưa khởi tạo) để tải về."""
    data = load_cached(slug) or export_from_vpype()
    return json.dumps(data, ensure_ascii=False, indent=1)


def _bump_mem_ver() -> None:
    global _MEM_VER
    with _LOCK:
        _MEM_VER += 1


def _clear_font_caches(fontdata, text_mod) -> None:
    for fn in (getattr(fontdata, "metrics", None), getattr(text_mod, "_glyph", None)):
        clear = getattr(fn, "cache_clear", None)
        if callable(clear):
            clear()


def preview_sample(
    sample_text: str,
    draft_glyph: dict | None = None,
    draft_mark: dict | None = None,
    slug: str = DEFAULT_FONT_SLUG,
) -> dict:
    """Dựng nét mẫu (tối đa 120 ký tự) qua đúng dây chuyền font `mine`, hỗ trợ chèn nháp trong RAM."""
    if not isinstance(sample_text, str):
        raise DrawError("bad_font", "Văn bản mẫu phải là chuỗi.", 400)
    sample = sample_text[:PREVIEW_MAX_CHARS]

    draft_g = None
    if draft_glyph is not None:
        if not isinstance(draft_glyph, dict):
            raise DrawError("bad_font", "draft_glyph không hợp lệ.", 400)
        code = draft_glyph.get("code")
        _check_code(code)
        g = validate_glyph(draft_glyph)
        draft_g = {
            "code": code,
            "value": (
                tuple(tuple((float(x), float(y)) for x, y in s) for s in g["strokes"]),
                float(g["lt"]),
                float(g["rt"]),
                bool(g["solo"]),
            ),
        }

    draft_m = None
    if draft_mark is not None:
        if not isinstance(draft_mark, dict):
            raise DrawError("bad_font", "draft_mark không hợp lệ.", 400)
        name = draft_mark.get("name")
        _check_mark(name)
        m = validate_mark(draft_mark)
        draft_m = {
            "name": name,
            "value": [[(float(x), float(y)) for x, y in s] for s in m["strokes"]],
        }

    from . import fontdata, text as text_mod, viet
    from .reader import Char

    has_draft = draft_g is not None or draft_m is not None
    all_strokes: list = []
    size_mm = PREVIEW_SIZE_MM

    with _PREVIEW_LOCK:
        _DRAFT.glyph = draft_g
        _DRAFT.mark = draft_m
        if has_draft:
            _bump_mem_ver()
            _clear_font_caches(fontdata, text_mod)
        try:
            family = "mine"
            try:
                fontdata.glyph(False, False, "a", family)
            except KeyError:
                family = "script"

            unit = size_mm / fontdata.EM_UNITS
            sp = fontdata.glyph(False, False, " ", family)
            space_mm = (sp.rt - sp.lt) * unit if sp is not None and sp.rt > sp.lt else size_mm * 0.35

            for row, line in enumerate(sample.splitlines() or [""]):
                y_base = size_mm + row * size_mm * 1.6
                x = 0.0
                expanded = [e for ch in line for e in text_mod.expand(Char(ch, 0.0, 0.0, y_base, size_mm, False, False))]
                word: list[Char] = []
                for c in expanded:
                    if c.ch.isspace():
                        if word:
                            all_strokes.extend(text_mod.word_strokes(word, family))
                            word = []
                        x += space_mm
                        continue
                    g_built = viet.build(c.ch, False, False, family)
                    if g_built is None:
                        if word:
                            all_strokes.extend(text_mod.word_strokes(word, family))
                            word = []
                        x += size_mm * 0.5
                        continue
                    w_mm = max(0.0, (g_built.rt - g_built.lt) * unit)
                    word.append(Char(c.ch, x, x + w_mm, y_base, size_mm, False, False))
                    x += w_mm
                if word:
                    all_strokes.extend(text_mod.word_strokes(word, family))
        finally:
            _DRAFT.glyph = None
            _DRAFT.mark = None
            if has_draft:
                _bump_mem_ver()
                _clear_font_caches(fontdata, text_mod)

    if all_strokes:
        xs = [px for s in all_strokes for px, _ in s]
        ys = [py for s in all_strokes for _, py in s]
        bounds = {
            "x": round(min(xs), 3),
            "y": round(min(ys), 3),
            "w": round(max(xs) - min(xs), 3),
            "h": round(max(ys) - min(ys), 3),
        }
    else:
        bounds = {"x": 0.0, "y": 0.0, "w": 0.0, "h": 0.0}

    return {
        "strokes": _round_strokes(all_strokes),
        "bounds": bounds,
        "baseline_mm": round(size_mm, 3),
    }
