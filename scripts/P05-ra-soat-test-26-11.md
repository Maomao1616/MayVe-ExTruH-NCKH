# Rà soát bộ test backend — chỉ đọc, chỉ đề xuất

> **Ngày tạo:** 26/11/2026 (vào scripts 29/11) · **Cập nhật:** 29/11/2026
> ✅ Đã xử lý 26/11/2026; chuyển từ `data/ra-soat-test.md` sang `scripts/` ngày 29/11 để lưu lịch sử. Kết quả đã chốt ở `docs/12` mục 1 (siết 16 bài chỉ kiểm mã 200 / 400, xóa 1 bài trùng, giữ `test_arcs::test_default_delays_are_zero_so_no_g4`). Nội dung bên dưới giữ nguyên.

Ngày 26/11/2026 · Cline · Không sửa mã, không sửa test. Tệp này chỉ để chủ dự án quyết.

**Mốc thật lúc rà:** `pytest --collect-only` → **696 bài** thu (khớp phiếu). Số **hàm** test = 596, phần dư là `parametrize` (một hàm sinh nhiều bài).
Phạm vi đã đọc: **23 tệp** `backend/tests/*.py` (bỏ `test_stop_paths.py` theo phiếu) + **27 tệp** `tests/draw_test/` + **4 tệp** `tests/beta_pdf/` = **54 tệp**.

Cách tìm: quét máy theo 6 dấu hiệu (không assert / chỉ assert 200-hoặc-khác-None / `assert True` / `try-except` nuốt lỗi / thay hàm đang kiểm / chờ mà không assert), rồi đọc từng tệp để xác nhận. `pytest.raises(...)` được tính là assert thật.

## Lô (a) — `backend/tests/*.py`

| tệp::tên bài | loại | bằng chứng (dòng + trích) | đề xuất | độ chắc |
|---|---|---|---|---|
| `test_auth.py::test_static_frontend_stays_public` | yếu 2 | dòng 83-84: `def test_static_frontend_stays_public(guest, pin_set):` / `assert guest.get("/").status_code == 200` — không xem nội dung hay header | **sửa**: thêm `assert "text/html" in r.headers["content-type"]` và `assert "<" in r.text` (hoặc gộp vào bài `test_routes.py::test_frontend_files_must_revalidate_and_api_untouched` đang kiểm "/" + cache-control) | đã đọc kỹ |
| `test_events.py::test_events_route_is_allowed_for_guests_and_has_stream_headers` | yếu 2 | dòng 148-153: tên bài hứa "has_stream_headers" nhưng chỉ `assert ("GET", "/api/events") in paths` và `in GUEST_ROUTES` — không kiểm header nào | **sửa**: hoặc đổi tên bỏ "stream_headers", hoặc mở stream thật rồi kiểm `content-type: text/event-stream` | đã đọc kỹ |
| `test_motion_unlock.py::test_route_motion` | yếu 2 | dòng 85-87: `r = c.post("/api/motion", json={"on": True})` / `assert r.status_code == 200 and "motion_unlocked" in r.json()` / `c.post("/api/motion", json={"on": False})` — không kiểm giá trị `True`, không kiểm trạng thái máy sau khi mở/khóa, lệnh thứ hai không assert | **sửa**: `assert r.json()["motion_unlocked"] is True`, rồi khóa lại và `assert ... is False` | đã đọc kỹ |
| `test_machine_service.py::test_bad_lines_rejected` | yếu 2 | dòng 78-80: `for bad in ("", "  ", "G0 X1\nG0 X2"):` / `with pytest.raises(ServiceError): svc.send_line(bad)` — không kiểm `code`; 3 đầu vào rỗng/xuống dòng là **cùng một nhánh** | **sửa**: bắt `as e` rồi `assert e.value.code == "bad_request"` | đã đọc kỹ |
| `test_regressions.py::test_bad_cancel_mode_rejected` | yếu 2 | dòng 201-202: `with pytest.raises(ServiceError): svc.cancel_job("nonsense")` — không kiểm `code` (`bad_request`?), nên đổi sang lỗi khác vẫn xanh | **sửa**: thêm `assert e.value.code == "bad_request"` | đã đọc kỹ |
| `test_share.py::test_api_share_returns_items` | yếu 2 (nhẹ) | dòng 59-60: `r = client.get("/api/share")` / `assert r.status_code == 200 and r.json()["items"][0]["kind"] == "lan"` — không kiểm `url` trả về (đúng địa chỉ LAN mới là điều cần) | **sửa**: thêm `assert r.json()["items"][0]["url"] == "http://192.168.1.5:8000"` | đã đọc kỹ |
| `test_joblog.py::test_api_requires_admin` | trùng một phần | dòng 119-122: chỉ `assert guest.get("/api/joblogs").status_code == 401`, trong khi `test_auth.py::test_guest_is_blocked_everywhere_except_the_whitelist` (dòng 55-68) đã quét **mọi** route và xác nhận `/api/joblogs` bị 401 + `auth_required` | **giữ** (rất rẻ, nêu tên rõ ràng) — nếu muốn gọn thì bỏ được vì đã có bài quét toàn bộ | đã đọc kỹ |
| `test_sim_link.py::test_settings_dump_matches_board` | yếu 5 (nhẹ) | dòng 274-278: `$$` rồi `assert "$130=285.000" in rig.lines` — các chuỗi này do chính SimLink sinh ra, nên là "kiểm đồ giả bằng hằng của đồ giả" | **giữ**: mục đích là chốt SimLink khớp log board thật (docs/02), đổi số trong SimLink mà quên docs thì bài này đỏ là đúng ý | đã đọc kỹ |

**Không tính là yếu (đã kiểm, để khỏi rà lại):**
- `test_board_paths.py`, `test_job.py`, `test_resume.py`, `test_customer.py`, `test_storage_macros.py`, `test_machine_config.py`, `test_joblog.py` (các bài còn lại), `test_safe_stop.py`, `test_docs_tools.py`, `test_make_test_gcode.py`, `test_protocol.py`, `test_idle.py`, `test_sim_link.py` (các bài còn lại): assert vào nội dung thật (mã lỗi, toạ độ, chuỗi nhật ký, số dòng CSV).
- Các `try/finally` trong `test_board_paths.py`, `test_regressions.py`, `test_safe_stop.py`, `test_resume.py`, `test_motion_unlock.py` là **dọn dẹp** (`svc.disconnect()`), không nuốt lỗi → không phải dấu hiệu 4.
- `test_events.py`, `test_idle.py` thay hằng số (`POLL_S`, `CHECK_EVERY_S`, `os._exit`) bằng monkeypatch → đúng loại được phép theo phiếu.
- `test_regressions.py::test_no_line_written_after_cancel` chèn spy vào `write_line`/`job_write` rồi `assert wrote == []` — spy hợp lệ (kiểm "không gửi gì"), không phải thay hàm đang kiểm.

**Trùng một phần đã cân nhắc và KHÔNG đề xuất gộp** (khác đầu vào hoặc khác điều kiểm):
- `test_routes.py::test_connect_sim_status_shape_and_double_connect` ↔ `test_machine_service.py::test_connect_sim_and_status` — bài routes kiểm thêm hình dạng JSON + nối hai lần.
- `test_board_paths.py::test_real_machine_lock_still_allows_info_and_unlock` ↔ `test_machine_service.py::test_real_machine_is_read_only_by_default` — một bài kiểm danh sách lệnh được phép, một bài kiểm `status` 403 + realtime được phép.
- `test_safe_stop.py::test_finish_timeout_puts_machine_on_hold` ↔ `test_regressions.py::test_timeout_puts_machine_on_hold` — khác hằng (`FINISH_TIMEOUT_S` vs `RESPONSE_TIMEOUT_S`), khác nhánh.
- `test_regressions.py::test_soft_stop_finishes_queue_then_lifts_without_alarm` ↔ `test_safe_stop.py::test_soft_stop_confirms_pen_position` — bài sau chỉ kiểm chuỗi "pen lift confirmed (Z5)", bài trước kiểm thêm không có ALARM và giữ Home.

## Lô (b) — `backend/tests/draw_test/` (27 tệp)

| tệp::tên bài | loại | bằng chứng (dòng + trích) | đề xuất | độ chắc |
|---|---|---|---|---|
| `test_arcs.py::test_default_delays_are_zero_so_no_g4` | **trùng** | dòng 146-148: `lines, _, _ = gc.build_gcode([[(0, 0), (5, 0)], [(10, 10), (12, 10)]], G(), M)` / `assert not any(l.startswith("G4") for l in lines)` — cùng đầu vào "chờ = 0 mặc định", cùng điều kiểm | **xóa** bài này. Người vẫn bảo vệ: `test_draw_gcode.py::test_zero_delay_removes_g4` (dòng 64-68) kiểm cả hai chiều: chờ 0 → không G4; chờ 0,5 / 0,25 → có `G4 P0.5`, `G4 P0.25` | đã đọc kỹ |
| `test_hatch.py::test_unknown_style_is_error` | **trùng** + yếu 2 | dòng 92-93: `with pytest.raises(DrawError):` / `FILLERS.get("nope")` — không kiểm `code`; cùng hành vi `Registry.get` với bài ở tệp khác | **xóa** bài này. Người vẫn bảo vệ: `test_draw_registry.py::test_unknown_name_gives_stable_code` (dòng 25-28) kiểm `e.value.code == "unknown_option"` | đã đọc kỹ |
| `test_draw_gcode.py::test_duplicate_points_and_tiny_strokes_are_dropped_with_warning` | yếu 5 (nhẹ) | dòng 95: `assert not any("X0 Y0" in l and l.startswith("G1 X") for l in lines[3:])` — dò một chuỗi rất cụ thể nên gần như luôn đúng; điều cần khẳng định là **không có nét dài 0** | **sửa**: kiểm bằng số (đếm số lệnh `G1` của phần vẽ, hoặc so toạ độ liên tiếp khác nhau) | đã đọc kỹ |
| `test_draw_gcode.py::test_pen_down_feed_is_range_checked` | yếu 2 (nhẹ) | dòng 87-88: `with pytest.raises(DrawError): G(pen_down_feed=5)` — không kiểm `code` | **sửa**: `assert e.value.code == "bad_param"` | đã đọc kỹ |
| `test_draw_layout.py::test_empty_layers_are_rejected` | yếu 2 (nhẹ) | dòng 99-100: `with pytest.raises(DrawError):` / `lo.content_bounds([Layer("1", [])])` — không kiểm `code` (bài cùng tệp `test_single_point_is_empty_drawing` đã kiểm `empty_drawing`) | **sửa**: thêm assert mã lỗi, hoặc gộp vào `test_single_point_is_empty_drawing` | đã đọc kỹ |
| `test_draw_optimize.py::test_bad_values_are_rejected` | yếu 2 (nhẹ) | dòng 42-44: vòng 4 đầu vào sai rồi `with pytest.raises(DrawError)` — không kiểm `code` | **sửa**: bắt `as e` + `code == "bad_param"` | đã đọc kỹ |
| `test_draw_store.py::test_drop_is_idempotent` | yếu 2 (nhẹ) | dòng 42-43: `with pytest.raises(DrawError): s.get(t)` — không kiểm mã; bài cùng tệp `test_oldest_is_evicted_beyond_capacity` đã kiểm `unknown_task` | **sửa**: thêm assert `unknown_task` | đã đọc kỹ |
| `test_draw_routes.py::test_does_not_touch_the_machine` | yếu 2 | dòng 49-52: tên bài hứa "không chạm máy" nhưng chỉ `assert client.post("/api/draw/gcode", json=BODY).status_code == 200` — không kiểm máy vẫn chưa nối, không kiểm không có dòng nào gửi đi | **sửa**: `assert machine.connection_info()["connected"] is False` và `assert machine.log_since(0)["entries"] == []` | đã đọc kỹ |
| `test_subject.py::test_parameters_are_validated` | yếu 2 | dòng 57-60: `with pytest.raises(Exception):` (hai lần) — bắt **mọi** lỗi, kể cả TypeError do mã hỏng | **sửa**: `pytest.raises(DrawError) as e` + `assert e.value.code == "bad_param"` | đã đọc kỹ |
| `test_subject.py::test_subject_poly_is_a_validated_text_parameter` | yếu 2 | dòng 134-137: `with pytest.raises(Exception):` (hai lần) | **sửa**: như trên | đã đọc kỹ |
| `test_calibration.py::test_calibration_rejects_bad_pen_width` | yếu 2 (nhẹ) | dòng 39-41: `for bad in (0.01, 5):` / `assert r.status_code == 400` — không kiểm `error.code` | **sửa**: thêm `r.json()["error"]["code"] == "bad_param"` | đã đọc kỹ |
| `test_calibration.py::test_calibration_rejects_unknown_paper` | yếu 2 (nhẹ) | dòng 71-72: `assert r.status_code == 400` — không kiểm mã | **sửa**: như trên | đã đọc kỹ |

**Đã kiểm, KHÔNG tính là yếu** (bộ quét gắn cờ "không assert" chỉ vì bài dùng `pytest.raises`): `test_draw_spec.py::test_params_are_immutable` (AttributeError), `test_draw_registry.py::test_duplicate_name_is_rejected` (ValueError), `test_draw_service.py` (mọi bài đều kiểm mã), `test_draw_contract.py` (kiểm trạng thái tác vụ + nội dung tệp trên đĩa), `test_isolated.py` (so kết quả in-proc với tiến trình con và kiểm `poll()` của tiến trình con), `test_refine.py`, `test_soft_styles.py`, `test_hatch.py` (các bài còn lại — đo bằng mô phỏng mực), `test_group_levels.py`, `test_xdog.py`, `test_raster_in.py`, `test_testsheets.py`, `test_upload_names.py`, `test_flow.py`, `test_palette.py`, `test_outline_cleanup.py`, `test_draw_svg_in.py`, `test_gcode_import.py`, `test_draw_layout.py` (các bài còn lại), `test_calibration.py` (các bài còn lại).
- `test_draw_contract.py::slow_import` và `test_draw_svg_in.py::test_import_glue_with_fake_vpype` thay `raster.import_raster` / `read_svg` / `optimize.run` — nhưng **assert vào trạng thái tác vụ và kết quả thật**, không assert vào đồ giả → không phải dấu hiệu 3.
## Lô (c) — `backend/tests/beta_pdf/` (4 tệp)

| tệp::tên bài | loại | bằng chứng (dòng + trích) | đề xuất | độ chắc |
|---|---|---|---|---|
| `test_layout_pieces.py::test_defaults_and_validation` | yếu 2 (nhẹ) | dòng 16-25: sáu chỗ `with pytest.raises(DrawError):` cho 6 đầu vào sai, **không kiểm `code`** | **giữ** (mỗi đầu vào một nhánh khác nhau; bài gom hợp lệ) — muốn chặt thì thêm `as e` + `bad_param` | đã đọc kỹ |
| `test_viet_glyphs.py::test_every_vietnamese_letter_can_be_built` | yếu 2 (nhẹ, **chấp nhận**) | dòng 21-23: `g = viet.build(ch, bold, italic, family)` / `assert g is not None and g.strokes, ch` — chỉ kiểm "dựng được, có nét" | **giữ**: mục đích là quét đủ 146 chữ × 3 họ font × 4 kiểu; vị trí dấu đã có 4 bài riêng kiểm bằng số | đã đọc kỹ |

**Không có cặp trùng trong lô (c).** `test_script_font.py`, `test_service_and_api.py` và các bài còn lại của `test_layout_pieces.py` đều assert vào số đo, chuỗi hoặc mã lỗi cụ thể (có bài còn kiểm kết quả kết xuất skeleton bằng `FakeDoc` có hình dạng xác định trước).

## Tóm tắt

- **696 bài thu** / **596 hàm test** (phần dư là `parametrize`). Đã đọc **54/54 tệp**: 23 tệp `tests/*.py` (bỏ `test_stop_paths.py` theo phiếu) + 27 tệp `draw_test/` + 4 tệp `beta_pdf/`.
- **16 bài yếu** có bằng chứng — 6 ở lô (a), 10 ở lô (b) (đều nên **sửa**). Thêm **3 bài** bị gắn cờ nhưng đề xuất **giữ** (1 ở lô a: `test_sim_link::test_settings_dump_matches_board`; 2 ở lô c: `test_layout_pieces::test_defaults_and_validation`, `test_viet_glyphs::test_every_vietnamese_letter_can_be_built`). Đa số là "kiểm 400/200 mà không kiểm mã lỗi"; 2 bài `pytest.raises(Exception)` quá rộng; 1 bài assert gần như vô nghĩa.
- **2 cặp trùng**, mỗi cặp đề xuất xóa 1 bài (bài còn lại phủ rộng hơn): `test_arcs::test_default_delays_are_zero_so_no_g4` ↔ `test_draw_gcode::test_zero_delay_removes_g4`; `test_hatch::test_unknown_style_is_error` ↔ `test_draw_registry::test_unknown_name_gives_stable_code`. Thêm 1 bài trùng một phần **nên giữ**: `test_joblog::test_api_requires_admin`.
- **Ba việc nên làm trước:** (1) xóa 2 bài trùng — rẻ, không mất độ phủ; (2) sửa 6 bài chỉ kiểm `status_code` sang kiểm nội dung thật (`test_static_frontend_stays_public`, `test_route_motion`, `test_api_share_returns_items`, 2 bài calibration, `test_does_not_touch_the_machine`); (3) thay `pytest.raises(Exception)` ở `test_subject.py` bằng `DrawError` + mã, và thêm `assert e.value.code` cho 4 bài `pytest.raises` trống.
- **Không đề xuất xóa bài nào khác**: mọi bài còn lại assert vào hành vi cụ thể (toạ độ, chuỗi nhật ký, số dòng CSV, mã lỗi, số đo độ phủ mực, thứ tự nét).
- **Chưa kiểm chứng:** chưa chạy lại bộ test sau khi hình dung các đề xuất (phiếu chỉ đọc); kết luận "trùng" dựa trên đọc mã, không dựa trên đo thời gian chạy.