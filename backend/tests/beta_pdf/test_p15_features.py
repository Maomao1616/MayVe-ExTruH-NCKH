"""Kiểm thử toàn bộ tính năng P15 của tab Beta PDF (B1..B6): tiến trình con ảnh, nạp hàng loạt, tối ưu nét hình vẽ, tô nền, ký tự toán/Hy Lạp và font tự tạo."""
from __future__ import annotations

import io
import json
import math
import os
import time
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

try:
    import pymupdf
except ImportError:
    pymupdf = None

from app.auth import auth
from app.main import app
from app.services.beta_pdf import customfont, fontdata, frame, images, options, pathing, service, text
from app.services.beta_pdf.reader import Char, FilledArea, PageContent, PdfDoc
from app.services.drawing import drafts, isolated, tasks
from app.services.drawing.errors import DrawError

MATH_GREEK_SAMPLE = "αβγδΩπμ±×÷≤≥√∞°"             # 15 ký hiệu toán học & Hy Lạp của B5
VIET_ASCII_SAMPLE = "Xin chào Thế giới 123!"      # mẫu kiểm chứng chữ Việt + ASCII + số của font `mine`
SHAPE_TOL_MM = 0.1                                # sai số phủ hình học tối đa sau `optimize_shapes` (mm)
PIN_TEST = "2468"                                 # mã PIN quản lý tạm cho kiểm thử phân quyền


def _pm():
    if pymupdf is None:
        pytest.skip("Thiếu thư viện PyMuPDF")
    return pymupdf


def gradient_png() -> bytes:
    arr = np.tile(np.linspace(255, 0, 120, dtype=np.uint8), (80, 1))
    buf = io.BytesIO()
    Image.fromarray(arr, "L").save(buf, "PNG")
    return buf.getvalue()


def make_pdf(text_on: bool = True, rect: bool = True, image: bool = False, pages: int = 1) -> bytes:
    pm = _pm()
    doc = pm.open()
    for _ in range(pages):
        page = doc.new_page(width=420, height=595)
        if text_on:
            page.insert_text((50, 100), "Hello world 123 Café", fontname="helv", fontsize=14)
            page.insert_text((50, 140), "Tiêu đề", fontname="hebo", fontsize=18)
        if rect:
            page.draw_rect(pm.Rect(40, 200, 300, 260), color=(0, 0, 0), width=1.0)
            page.draw_line((40, 300), (300, 300), color=(0, 0, 0), width=0.5)
        if image:
            page.insert_image(pm.Rect(60, 350, 260, 470), stream=gradient_png())
    return doc.tobytes()


def upload(client: TestClient, data: bytes, name: str = "mau.pdf"):
    return client.post("/api/beta/pdf/upload", files={"file": (name, data, "application/pdf")})


def wait(client: TestClient, task: str, seconds: float = 20.0) -> dict:
    end = time.time() + seconds
    while time.time() < end:
        view = client.get(f"/api/draw/tasks/{task}").json()
        if view["state"] in ("done", "failed", "cancelled"):
            return view
        time.sleep(0.05)
    raise AssertionError("tác vụ không xong")


def _point_to_seg_dist(pt: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    abx, aby = b[0] - a[0], b[1] - a[1]
    denom = abx * abx + aby * aby
    t = 0.0 if denom == 0.0 else max(0.0, min(1.0, ((pt[0] - a[0]) * abx + (pt[1] - a[1]) * aby) / denom))
    return math.dist(pt, (a[0] + t * abx, a[1] + t * aby))


def _min_dist_to_strokes(pt: tuple[float, float], strokes: list) -> float:
    best = float("inf")
    for s in strokes:
        for a, b in zip(s, s[1:]):
            d = _point_to_seg_dist(pt, a, b)
            if d < best:
                best = d
    return best


def _page_content_from_text(sample: str, baseline: float = 25.0, size_mm: float = 5.0) -> PageContent:
    chars: list[Char] = []
    x = 10.0
    adv = size_mm * 0.65
    for ch in sample:
        chars.append(Char(ch, x, x + adv, baseline, size_mm, False, False, 1))
        x += adv
    return PageContent(max(120.0, x + 10.0), 100.0, chars=chars)


@pytest.fixture(autouse=True)
def _clean_beta_state():
    auth.reset()
    customfont._CACHE.clear()
    with service._batch_lock:
        service.BATCH_REPORTS.clear()
    fontdata._metrics.cache_clear()
    text._glyph_cached.cache_clear()
    yield
    auth.reset()
    customfont._CACHE.clear()
    with service._batch_lock:
        service.BATCH_REPORTS.clear()
    fontdata._metrics.cache_clear()
    text._glyph_cached.cache_clear()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def admin_client(monkeypatch):
    monkeypatch.setenv("EXTRUXY_ADMIN_PIN", PIN_TEST)
    auth.reset()
    c = TestClient(app)
    assert c.post("/api/auth/login", json={"pin": PIN_TEST}).status_code == 200
    yield c
    auth.reset()


@pytest.fixture
def guest_client(monkeypatch):
    monkeypatch.setenv("EXTRUXY_ADMIN_PIN", PIN_TEST)
    auth.reset()
    yield TestClient(app)
    auth.reset()


# ---------- B1: ảnh qua tiến trình con ----------
def test_b1_subprocess_matches_inproc_for_photo(monkeypatch):
    pdf = make_pdf(text_on=False, rect=False, image=True)

    monkeypatch.delenv("EXTRUXY_DRAW_INPROC", raising=False)
    layers_sub, _, info_sub, _ = service.build(pdf, "photo.pdf", {"image_dpi": 100})

    monkeypatch.setenv("EXTRUXY_DRAW_INPROC", "1")
    layers_in, _, info_in, _ = service.build(pdf, "photo.pdf", {"image_dpi": 100})

    assert len(layers_sub) == len(layers_in) == 1
    assert info_sub["layers"][0]["strokes"] == info_in["layers"][0]["strokes"] > 0
    assert pathing.stats(layers_sub[0].strokes) == pathing.stats(layers_in[0].strokes)
    assert layers_sub[0].strokes == layers_in[0].strokes


def test_b1_worker_crash_and_timeout_raise_while_skip_errors_warn(monkeypatch):
    pdf = make_pdf(text_on=False, rect=False, image=True)
    with PdfDoc(pdf) as doc:
        content = doc.read_page(0)
        o = options.parse({"image_dpi": 100})

        for err_code, status in (("worker_crashed", 500), ("worker_timeout", 504)):
            def _raise_worker(*args, _c=err_code, _s=status, **kwargs):
                raise DrawError(_c, "boom", _s)

            monkeypatch.setattr(isolated, "run_import", _raise_worker)
            with pytest.raises(DrawError) as exc:
                images.build(doc, 0, content.images, o)
            assert exc.value.code == err_code

        for skip_code in ("empty_drawing", "bad_image"):
            def _raise_skip(*args, _c=skip_code, **kwargs):
                raise DrawError(_c, "skip", 400)

            monkeypatch.setattr(isolated, "run_import", _raise_skip)
            photos, lines, warns = images.build(doc, 0, content.images, o)
            assert photos == [] and lines == []
            assert warns == [{"code": "beta_image_skipped", "count": 1, "detail": skip_code}]


# ---------- B2: nạp hàng loạt nhiều trang ----------
def test_b2_api_import_all_creates_drafts_and_report(client):
    pdf = make_pdf(pages=3)
    up = upload(client, pdf, name="mau.pdf")
    assert up.status_code == 201
    doc_id = up.json()["doc"]

    job = client.post("/api/beta/pdf/import-all", json={"doc": doc_id, "options": {}})
    assert job.status_code == 202
    task = job.json()["task"]

    view = wait(client, task)
    assert view["state"] == "done"

    rep_r = client.get(f"/api/beta/pdf/batch/{task}")
    assert rep_r.status_code == 200
    rep = rep_r.json()
    assert rep["done"] == 3 and rep["failed"] == 0
    assert rep["total_pages"] == 3 and rep["processed"] == 3
    assert [d["name"] for d in rep["drafts"]] == ["mau – trang 1", "mau – trang 2", "mau – trang 3"]

    drafts_r = client.get("/api/draw/drafts")
    assert drafts_r.status_code == 200
    saved_names = {d["name"] for d in drafts_r.json()["drafts"]}
    assert {"mau – trang 1", "mau – trang 2", "mau – trang 3"}.issubset(saved_names)


def test_b2_fault_isolation_blank_middle_page():
    pm = _pm()
    doc = pm.open()
    for page_idx in range(3):
        page = doc.new_page(width=420, height=595)
        if page_idx != 1:
            page.insert_text((50, 100), f"Trang {page_idx + 1}", fontname="helv", fontsize=14)
    pdf = doc.tobytes()

    res = service.import_all_pages(pdf, "lo.pdf", {}, None, None, None, "tok-fault")
    rep = service.get_batch_report("tok-fault")
    assert rep == res["source"]
    assert rep["done"] == 2 and rep["failed"] == 1 and rep["processed"] == 3
    assert len(rep["errors"]) == 1
    assert rep["errors"][0]["page"] == 2 and rep["errors"][0]["code"] == "empty_drawing"
    assert [d["page"] for d in rep["drafts"]] == [1, 3]
    assert {d["name"] for d in drafts.list_drafts()} == {"lo – trang 1", "lo – trang 3"}


def test_b2_max_pages_batch_truncates_with_warning(monkeypatch):
    monkeypatch.setattr(service, "MAX_PAGES_BATCH", 2)
    pdf = make_pdf(pages=3)

    res = service.import_all_pages(pdf, "dai.pdf", {}, None, None, None, "tok-trunc")
    rep = res["source"]
    assert rep["total_pages"] == 3 and rep["limit"] == 2
    assert rep["done"] == 2 and rep["failed"] == 0
    assert len(rep["drafts"]) == 2 and len(drafts.list_drafts()) == 2
    assert any(w["code"] == "beta_batch_truncated" for w in res["warnings"])
    assert any(w["code"] == "beta_batch_truncated" for w in rep["warnings"])


def test_b2_cooperative_cancel_preserves_partial_drafts(monkeypatch):
    pdf = make_pdf(pages=3)
    job = tasks.Job()
    ctx = tasks.Context(job)
    orig_create = drafts.create

    def _create_then_cancel(*args, **kwargs):
        created = orig_create(*args, **kwargs)
        job.cancel_flag.set()
        return created

    monkeypatch.setattr(drafts, "create", _create_then_cancel)

    with pytest.raises(tasks.Cancelled):
        service.import_all_pages(pdf, "huy.pdf", {}, None, None, None, "tok-cancel", ctx=ctx)

    rep = service.get_batch_report("tok-cancel")
    assert rep["stopped"] is True
    assert rep["done"] == 1 and rep["processed"] == 1
    assert len(rep["drafts"]) == 1 and len(drafts.list_drafts()) == 1


def test_b2_guest_auth_blocked_on_batch_routes(guest_client):
    r_post = guest_client.post("/api/beta/pdf/import-all", json={"doc": "abc", "options": {}})
    assert r_post.status_code == 401 and r_post.json()["error"]["code"] == "auth_required"

    r_get = guest_client.get("/api/beta/pdf/batch/tok")
    assert r_get.status_code == 401 and r_get.json()["error"]["code"] == "auth_required"


# ---------- B3: tối ưu đường đi hình vẽ ----------
def test_b3_optimize_shapes_merges_sorts_and_preserves_geometry():
    raw = [
        [(10.0, 10.0), (25.0, 10.0)],
        [(90.0, 80.0), (105.0, 80.0)],
        [(40.0, 10.0), (25.0, 10.0)],
        [(120.0, 100.0), (105.0, 100.0)],
        [(40.0, 30.0), (40.0, 10.0)],
        [(90.0, 80.0), (90.0, 100.0)],
        [(10.0, 30.0), (40.0, 30.0)],
        [(105.0, 80.0), (120.0, 80.0)],
        [(10.0, 10.0), (10.0, 30.0)],
        [(120.0, 80.0), (120.0, 100.0)],
        [(90.0, 100.0), (105.0, 100.0)],
    ]
    before = pathing.stats(raw)
    opt, pipeline = pathing.optimize_shapes(raw)
    after = pathing.stats(opt)

    assert "linemerge" in pipeline and "reloop" in pipeline and "linesort" in pipeline
    assert after["strokes"] < before["strokes"]
    assert after["pen_up_mm"] < before["pen_up_mm"]

    for seg in raw:
        a, b = seg[0], seg[1]
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            sample = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
            assert _min_dist_to_strokes(sample, opt) <= SHAPE_TOL_MM


def test_b3_service_build_populates_optimize_and_keeps_text_reading_order():
    pm = _pm()
    doc = pm.open()
    page = doc.new_page(width=420, height=595)
    page.insert_text((50, 70), "Dong thu nhat", fontname="helv", fontsize=12)
    page.insert_text((50, 130), "Dong thu hai", fontname="helv", fontsize=12)
    page.insert_text((50, 190), "Dong thu ba", fontname="helv", fontsize=12)
    page.draw_line((200, 420), (350, 420), color=(0, 0, 0), width=1.0)
    page.draw_line((40, 320), (180, 320), color=(0, 0, 0), width=1.0)
    page.draw_rect(pm.Rect(40, 340, 300, 400), color=(0, 0, 0), width=1.0)
    pdf = doc.tobytes()

    layers, _, info, _ = service.build(pdf, "order.pdf", {})
    opt_info = info["optimize"]
    assert opt_info["before"]["strokes"] >= opt_info["after"]["strokes"]
    assert opt_info["pipeline"] and any("linemerge" in p for p in opt_info["pipeline"])

    with PdfDoc(pdf) as parsed_doc:
        content = parsed_doc.read_page(0)
    words, _ = text.build(content, options.parse({}))
    ink_strokes = layers[0].strokes
    assert len(ink_strokes) >= len(words) > 0
    assert ink_strokes[-len(words):] == words

    # 3 dòng văn bản nằm quanh y ≈ 24.7 mm, 45.9 mm, 67.0 mm -> thứ tự từ trên xuống phải giữ nguyên
    band_indices: list[list[int]] = [[], [], []]
    for idx, stroke in enumerate(ink_strokes[-len(words):]):
        ym = sum(y for _, y in stroke) / len(stroke)
        if ym < 35.0:
            band_indices[0].append(idx)
        elif ym < 56.0:
            band_indices[1].append(idx)
        else:
            band_indices[2].append(idx)
    assert all(band_indices)
    assert max(band_indices[0]) < min(band_indices[1])
    assert max(band_indices[1]) < min(band_indices[2])


# ---------- B4: tô vùng màu đặc ----------
def test_b4_fill_areas_default_vs_enabled_and_build_fills_density():
    o = options.parse({"fill_areas": True, "pen_mm": 0.5})
    rect = [(10.0, 10.0), (50.0, 10.0), (50.0, 40.0), (10.0, 40.0)]
    assert frame.build_fills([FilledArea(rect, 0.0)], o) == []
    grey20 = frame.build_fills([FilledArea(rect, 0.2)], o)
    grey60 = frame.build_fills([FilledArea(rect, 0.6)], o)
    assert len(grey20) > 0
    assert len(grey60) > len(grey20)

    pm = _pm()
    doc = pm.open()
    page = doc.new_page(width=420, height=595)
    page.draw_rect(pm.Rect(40, 40, 160, 100), color=None, fill=(1.0, 1.0, 1.0))
    page.draw_rect(pm.Rect(40, 120, 160, 180), color=None, fill=(0.8, 0.8, 0.8))
    page.draw_rect(pm.Rect(40, 200, 240, 280), color=None, fill=(0.4, 0.4, 0.4))
    page.insert_text((60, 245), "Noi dung", fontname="helv", fontsize=14)
    pdf = doc.tobytes()

    _, _, info_off, warn_off = service.build(pdf, "fill.pdf", {})
    assert info_off["beta"]["fill_strokes"] == 0
    assert any(w["code"] == "beta_filled_areas" for w in warn_off)

    _, _, info_on, warn_on = service.build(pdf, "fill.pdf", {"fill_areas": True})
    assert not any(w["code"] == "beta_filled_areas" for w in warn_on)
    assert info_on["beta"]["fill_strokes"] > 0
    assert info_on["beta"]["text"]["single"] >= 7


# ---------- B5: ký hiệu toán học và chữ Hy Lạp Hershey ----------
def test_b5_math_and_greek_symbols_render_without_fallback():
    o = options.parse({})
    content = _page_content_from_text(MATH_GREEK_SAMPLE)
    strokes, tstats = text.build(content, o, doc=None)
    assert tstats["missing"] == 0 and tstats["fallback"] == 0 and tstats["single"] == 15
    assert len(strokes) >= 15

    for ch in MATH_GREEK_SAMPLE:
        single_strokes, single_stats = text.build(_page_content_from_text(ch), o, doc=None)
        assert single_stats["missing"] == 0 and single_stats["fallback"] == 0 and single_stats["single"] == 1
        assert single_strokes and all(len(s) >= 2 for s in single_strokes), f"Ký tự {ch!r} không ra nét"


def test_b5_unknown_cjk_falls_back_and_emits_warning(monkeypatch):
    o = options.parse({})
    content = PageContent(
        100.0, 100.0,
        chars=[Char("中", 10.0, 16.0, 25.0, 6.0, False, False, 1)],
        stats={"rotated_chars": 0, "filled_areas": 0, "page_rotation": 0},
    )

    strokes_none, t_none = text.build(content, o, doc=None)
    assert strokes_none == []
    assert t_none["missing"] == 1 and t_none["fallback"] == 0 and t_none["missing_sample"] == "中"

    class _FakeDoc:
        def render_gray(self, page_index: int, bbox, dpi: float):
            px_w = max(24, int(round((bbox[2] - bbox[0]) * dpi / 25.4)))
            px_h = max(24, int(round((bbox[3] - bbox[1]) * dpi / 25.4)))
            img = np.full((px_h, px_w), 255, dtype=np.uint8)
            img[px_h // 2 - 1 : px_h // 2 + 2, 4:-4] = 0
            img[4:-4, px_w // 2 - 1 : px_w // 2 + 2] = 0
            return img

    fake = _FakeDoc()
    strokes_fk, t_fk = text.build(content, o, doc=fake)
    assert t_fk["fallback"] == 1 and t_fk["missing"] == 0 and t_fk["missing_sample"] == "中"
    assert len(strokes_fk) >= 1

    pdf = make_pdf(text_on=True, rect=False, image=False)
    monkeypatch.setattr(PdfDoc, "read_page", lambda self, idx: content)
    monkeypatch.setattr(PdfDoc, "render_gray", lambda self, idx, bbox, dpi: fake.render_gray(idx, bbox, dpi))
    _, _, info, warn = service.build(pdf, "cjk.pdf", {})
    assert info["beta"]["text"]["fallback"] == 1
    assert any(w["code"] == "beta_fallback_chars" and w["count"] == 1 and w["detail"] == "中" for w in warn)


# ---------- B6: font tự tạo (`chu-tay-vmu.json` & `/api/beta/font/*`) ----------
def test_b6_license_file_contains_required_attributions():
    license_path = Path(customfont.__file__).with_name("LICENSE-HERSHEY.txt")
    assert license_path.is_file()
    txt = customfont.license_text()
    for name in ("Dr. A. V. Hershey", "James Hurt", "Michael Fogleman", "Antoine Beyeler"):
        assert name in txt


def test_b6_customfont_export_save_backup_and_validation():
    exported = customfont.export_from_vpype()
    assert len(exported["glyphs"]) == 126 - 33 + 1
    assert set(exported["marks"]) == set(customfont.MARK_NAMES)

    saved = customfont.save_font(exported)
    reloaded = customfont.load_cached()
    assert reloaded == saved
    assert reloaded["glyphs"].keys() == {str(c) for c in range(33, 127)}
    assert reloaded["marks"].keys() == set(customfont.MARK_NAMES)

    customfont.save_font(exported)
    bak = customfont.font_path().with_suffix(".truoc.json")
    assert bak.is_file()

    too_many_strokes = {"lt": 0, "rt": 10, "strokes": [[[0, 0], [1, 1]]] * 13, "solo": False}
    too_many_points = {"lt": 0, "rt": 10, "strokes": [[[float(i % 50), 0.0] for i in range(301)]], "solo": False}
    out_of_bounds = {"lt": 0, "rt": 10, "strokes": [[[0, 0], [65, 0]]], "solo": False}
    bad_bounds = {"lt": 10, "rt": 10, "strokes": [[[0, 0], [5, 5]]], "solo": False}

    for payload in (too_many_strokes, too_many_points, out_of_bounds, bad_bounds):
        with pytest.raises(DrawError) as exc:
            customfont.validate_glyph(payload)
        assert exc.value.code == "bad_font"

    with pytest.raises(DrawError) as exc_json:
        customfont.import_font(b"{not-json")
    assert exc_json.value.code == "bad_font"


def test_b6_mine_matches_script_when_missing_and_updates_selectively():
    assert customfont.load_cached() is None
    sample_content = _page_content_from_text(VIET_ASCII_SAMPLE)
    strokes_mine, _ = text.build(sample_content, options.parse({"font": "mine"}), doc=None)
    strokes_script, _ = text.build(sample_content, options.parse({"font": "script"}), doc=None)
    assert strokes_mine == strokes_script

    customfont.init_font()
    custom_a = {"lt": 0, "rt": 12, "strokes": [[[0, 0], [6, -12], [12, 0], [0, 0]]], "solo": False}
    customfont.update_glyph(ord("a"), custom_a)

    a_mine = text.word_strokes([Char("a", 0.0, 5.0, 20.0, 5.0, False, False, 1)], "mine")
    a_script = text.word_strokes([Char("a", 0.0, 5.0, 20.0, 5.0, False, False, 1)], "script")
    b_mine = text.word_strokes([Char("b", 0.0, 5.0, 20.0, 5.0, False, False, 1)], "mine")
    b_script = text.word_strokes([Char("b", 0.0, 5.0, 20.0, 5.0, False, False, 1)], "script")
    assert a_mine != a_script
    assert b_mine == b_script

    # Xóa chữ 'c' khỏi tệp font -> vẫn rơi về `script` bình thường
    fpath = customfont.font_path()
    data = json.loads(fpath.read_text(encoding="utf-8"))
    del data["glyphs"][str(ord("c"))]
    customfont.save_font(data)
    c_mine = text.word_strokes([Char("c", 0.0, 5.0, 20.0, 5.0, False, False, 1)], "mine")
    c_script = text.word_strokes([Char("c", 0.0, 5.0, 20.0, 5.0, False, False, 1)], "script")
    assert c_mine == c_script

    # Sửa trực tiếp JSON trên đĩa (cập nhật size + mtime) -> `fontdata.glyph(..., "mine")` nhận ngay không cần khởi động lại
    disk_data = json.loads(fpath.read_text(encoding="utf-8"))
    disk_data["glyphs"][str(ord("d"))] = {
        "lt": 0.0, "rt": 15.0, "strokes": [[[0.0, 0.0], [15.0, -15.0]]], "solo": False, "origin": "edited", "updated": None,
    }
    fpath.write_text(json.dumps(disk_data), encoding="utf-8")
    st = fpath.stat()
    os.utime(fpath, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))
    g_d = fontdata.glyph(False, False, "d", "mine")
    assert g_d is not None and g_d.rt == 15.0 and g_d.strokes == (((0.0, 0.0), (15.0, -15.0)),)

    # Tệp JSON hỏng trên đĩa -> `load_cached()` trả None và `service.build` không sập
    fpath.write_text("{not-json", encoding="utf-8")
    assert customfont.load_cached() is None
    pdf = make_pdf(text_on=True, rect=False, image=False)
    layers_bad, _, _, _ = service.build(pdf, "corrupt.pdf", {"font": "mine"})
    layers_ref, _, _, _ = service.build(pdf, "corrupt.pdf", {"font": "script"})
    assert layers_bad[0].strokes == layers_ref[0].strokes


def test_b6_api_font_endpoints_full_flow(admin_client):
    r_state = admin_client.get("/api/beta/font")
    assert r_state.status_code == 200
    state = r_state.json()
    assert state["exists"] is False
    assert len(state["font"]["glyphs"]) == 94
    assert len(state["font"]["marks"]) == 7

    r_init = admin_client.post("/api/beta/font/init", json={"overwrite": False})
    assert r_init.status_code == 200 and r_init.json()["exists"] is True

    r_put_g = admin_client.put(
        "/api/beta/font/glyph/97",
        json={"lt": 0, "rt": 12, "strokes": [[[0, 0], [6, -12], [12, 0], [0, 0]]], "solo": False},
    )
    assert r_put_g.status_code == 200 and r_put_g.json()["font"]["glyphs"]["97"]["origin"] == "edited"

    r_rst_g = admin_client.post("/api/beta/font/glyph/97/reset")
    assert r_rst_g.status_code == 200 and r_rst_g.json()["font"]["glyphs"]["97"]["origin"] == "vpype"

    r_put_m = admin_client.put("/api/beta/font/mark/acute", json={"strokes": [[[-2, 2], [2, -2]]]})
    assert r_put_m.status_code == 200 and r_put_m.json()["font"]["marks"]["acute"]["origin"] == "edited"

    r_rst_m = admin_client.post("/api/beta/font/mark/acute/reset")
    assert r_rst_m.status_code == 200 and r_rst_m.json()["font"]["marks"]["acute"]["origin"] == "vpype"

    pv_plain = admin_client.post("/api/beta/font/preview", json={"text": "ab"})
    assert pv_plain.status_code == 200
    pv_draft = admin_client.post(
        "/api/beta/font/preview",
        json={
            "text": "ab",
            "draft_glyph": {"code": 97, "lt": 0, "rt": 10, "strokes": [[[0, 0], [5, -14], [10, 0], [0, 0]]], "solo": False},
        },
    )
    assert pv_draft.status_code == 200
    pv_body = pv_draft.json()
    assert {"strokes", "bounds", "baseline_mm"} <= set(pv_body)
    assert pv_body["strokes"] != pv_plain.json()["strokes"]

    r_exp = admin_client.get("/api/beta/font/export")
    assert r_exp.status_code == 200
    exported_bytes = r_exp.content
    assert json.loads(exported_bytes)["format"] == customfont.FONT_FORMAT

    r_imp_ok = admin_client.post(
        "/api/beta/font/import",
        files={"file": ("chu-tay-vmu.json", exported_bytes, "application/json")},
    )
    assert r_imp_ok.status_code == 200 and r_imp_ok.json()["exists"] is True

    r_imp_bad = admin_client.post(
        "/api/beta/font/import",
        files={"file": ("bad.json", b"{not-json", "application/json")},
    )
    assert r_imp_bad.status_code == 400 and r_imp_bad.json()["error"]["code"] == "bad_font"


def test_b6_guest_auth_blocked_on_all_font_routes(guest_client):
    calls = (
        ("GET", "/api/beta/font", {}),
        ("POST", "/api/beta/font/init", {"json": {"overwrite": False}}),
        ("PUT", "/api/beta/font/glyph/97", {"json": {"lt": 0, "rt": 10, "strokes": [[[0, 0], [5, -5]]], "solo": False}}),
        ("POST", "/api/beta/font/glyph/97/reset", {}),
        ("PUT", "/api/beta/font/mark/acute", {"json": {"strokes": [[[-1, 1], [1, -1]]]}}),
        ("POST", "/api/beta/font/mark/acute/reset", {}),
        ("POST", "/api/beta/font/preview", {"json": {"text": "abc"}}),
        ("GET", "/api/beta/font/export", {}),
        ("POST", "/api/beta/font/import", {"files": {"file": ("f.json", b"{}", "application/json")}}),
    )
    for method, url, kwargs in calls:
        res = guest_client.request(method, url, **kwargs)
        assert res.status_code == 401, f"{method} {url} trả {res.status_code}"
        assert res.json()["error"]["code"] == "auth_required", f"{method} {url} trả {res.text}"
