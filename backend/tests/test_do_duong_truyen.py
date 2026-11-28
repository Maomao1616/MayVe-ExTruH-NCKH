"""Công cụ đo đường truyền (tools/do_duong_truyen.py): chỉ gửi lệnh đọc, đếm đúng lần hỏng, không treo. Không chạm máy thật."""
import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from app.links.base import BaseLink
from app.links.sim_link import SimLink
from app.links.telnet_link import TelnetLink
from tests.test_telnet_link import FakeBoard

ROOT = Path(__file__).resolve().parents[2]


def load():
    spec = importlib.util.spec_from_file_location("do_duong_truyen", ROOT / "tools" / "do_duong_truyen.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m = load()


def test_stats_empty_single_and_p95():
    assert m.stats([])["median_ms"] is None
    one = m.stats([0.010])
    assert one["median_ms"] == one["p95_ms"] == one["max_ms"] == pytest.approx(10.0)
    s = m.stats([i / 1000 for i in range(1, 101)])           # 1..100 ms
    assert s["p95_ms"] == pytest.approx(95.0) and s["max_ms"] == pytest.approx(100.0)


class RecordingSim(SimLink):
    """Máy giả ghi lại mọi thứ được gửi xuống, để chắc công cụ chỉ gửi lệnh đọc."""

    def __init__(self):
        super().__init__()
        self.sent = []

    def write_line(self, text):
        self.sent.append(text)
        super().write_line(text)

    def write_realtime(self, data):
        self.sent.append(data)
        super().write_realtime(data)


def test_sim_all_answered_and_only_read_commands_sent():
    link = RecordingSim()
    link.open()
    try:
        r = m.measure_link(link, 10)
    finally:
        link.close()
    assert r["$G"]["n"] == 10 and r["$G"]["fails"] == 0
    assert r["?"]["n"] == 10 and r["?"]["fails"] == 0
    assert set(map(str, link.sent)) == {"$G", str(b"?")}


class SilentLink(BaseLink):
    kind = "silent"

    def is_open(self):
        return True

    def open(self):
        pass

    def close(self):
        pass

    def write_line(self, text):
        pass

    def write_realtime(self, data):
        pass


def test_no_answer_counts_as_fail_without_hanging(monkeypatch):
    monkeypatch.setattr(m, "DRAIN_S", 0.0)
    r = m.measure_link(SilentLink(), 3, wait_s=0.05)
    assert r["$G"]["fails"] == 3 and r["$G"]["n"] == 0 and r["$G"]["median_ms"] is None
    assert "hỏng 3" in m.report("x", r["$G"])


def test_over_telnet_fake_board():
    board = FakeBoard()
    link = TelnetLink("127.0.0.1", board.port)
    link.open()
    try:
        r = m.measure_link(link, 20)
    finally:
        link.close()
        board.close()
    assert r["$G"]["fails"] == 0 and r["?"]["fails"] == 0
    assert r["$G"]["median_ms"] > 0


@pytest.fixture
def web():
    hits = {"n": 0}

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"                         # giữ kết nối mở như máy chủ thật

        def do_GET(self):
            hits["n"] += 1
            ok = self.path == "/api/status"
            body = json.dumps({"ok": ok}).encode()
            self.send_response(200 if ok else 404)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", hits
    srv.shutdown()
    srv.server_close()


def test_url_keeps_one_connection_and_times_first_separately(web):
    url, hits = web
    r = m.measure_url(url + "/", 6)
    assert hits["n"] == 6
    assert r["n"] == 5 and r["fails"] == 0 and r["reconnects"] == 0 and r["first_ms"] is not None


def test_url_wrong_path_counts_fails(web):
    url, _ = web
    r = m.measure_url(url + "/khong-co", 3)
    assert r["fails"] == 3 and r["n"] == 0


def test_url_must_be_http():
    with pytest.raises(ValueError):
        m.measure_url("plotter.tenmien.com", 1)
