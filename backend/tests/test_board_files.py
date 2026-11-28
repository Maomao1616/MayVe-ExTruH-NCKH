"""Bộ nhớ tệp của mạch (services/board_files.py + api/board_files.py) và chạy tệp từ bộ nhớ trong máy giả.
Đường HTTP thử với một "mạch giả HTTP" bắt chước /files của FluidNC 4.1.1. Không chạm mạch thật."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

import pytest
from fastapi.testclient import TestClient

from app.api import board_files as board_files_api
from app.links.sim_link import SimLink
from app.main import app
from app.services import board_files as bf
from app.services.machine import MachineService
from tests.helpers import wait_for


# --- máy giả: kho tệp + $LocalFS/Run -------------------------------------------------
def collect(link):
    lines = []
    link.add_listener(lines.append)
    return lines


def test_sim_fs_overwrite_in_place_and_space_limit():
    link = SimLink()
    total = link.fs_list()["total"]
    assert total == 192 * 1024
    assert link.fs_write("a.gcode", b"x" * 1000)
    assert link.fs_write("a.gcode", b"y" * 500)                     # ghi đè: không tính cỡ cũ hai lần
    used = link.fs_list()["used"]
    assert not link.fs_write("big.bin", b"z" * (total - used + 1))   # vượt chỗ trống
    assert link.fs_write("a.gcode", b"w" * (total - used + 500))     # đủ khi tính cả cỡ tệp cũ
    assert link.fs_read("a.gcode")[:1] == b"w" and link.fs_delete("a.gcode") and not link.fs_delete("a.gcode")


def test_sim_runs_file_from_flash_without_ok_per_line():
    link = SimLink(must_home=False, speed=50)
    link.fs_write("vuong.gcode", b"G21 G90\nG0 X10 Y10\nG1 F3000 X20\nG1 Y20\n")
    link.open()
    try:
        lines = collect(link)
        link.write_line("$LocalFS/Run=/vuong.gcode")
        assert wait_for(lambda: "ok" in lines)
        assert wait_for(lambda: (link.write_realtime(b"?") or True) and any(
            l.startswith("<Idle") and "20.000,20.000" in l for l in lines[-3:]), timeout=5)
        assert lines.count("ok") == 1                                  # chỉ ok cho lệnh Run, không cho từng dòng tệp
    finally:
        link.close()


def test_sim_run_missing_file_is_error_and_error_in_file_stops_it():
    link = SimLink(must_home=False, speed=50)
    link.fs_write("hong.gcode", b"G0 X5\n$LENHLA\nG0 X50\n")            # lệnh $ lạ: máy giả trả error:3
    link.open()
    try:
        lines = collect(link)
        link.write_line("$LocalFS/Run=/khong-co.gcode")
        assert wait_for(lambda: "error:65" in lines)
        link.write_line("$LocalFS/Run=/hong.gcode")
        assert wait_for(lambda: any(l.startswith("error:") and l != "error:65" for l in lines))
        assert wait_for(lambda: (link.write_realtime(b"?") or True) and any(l.startswith("<Idle") for l in lines[-2:]), timeout=5)
        assert not any("50.000" in l for l in lines)                    # dòng sau lỗi không chạy
    finally:
        link.close()


def test_sim_localfs_size_line():
    link = SimLink()
    link.open()
    try:
        lines = collect(link)
        link.write_line("$LocalFS/Size")
        assert wait_for(lambda: any(l.startswith("LocalFS  Total:192.00 KB") for l in lines))
    finally:
        link.close()


# --- service qua máy giả (chế độ sim) -----------------------------------------------
@pytest.fixture
def svc_sim():
    svc = MachineService(allow_motion=False)
    svc.connect("sim", sim_speed=100)
    assert wait_for(lambda: svc.snapshot()["machine"] is not None)
    yield svc
    svc.disconnect()


def test_sim_list_upload_download_delete(svc_sim):
    first = bf.list_files(svc_sim)
    assert first["source"] == "sim" and first["total"] == 192 * 1024
    assert any(f["name"].endswith(".yaml") for f in first["files"])
    after = bf.write_file(svc_sim, "thu.gcode", b"G0 X1\n")
    assert {"name": "thu.gcode", "size": 6} in after["files"] and after["used"] == first["used"] + 6
    assert bf.read_file(svc_sim, "thu.gcode") == b"G0 X1\n"
    assert all(f["name"] != "thu.gcode" for f in bf.delete_file(svc_sim, "thu.gcode")["files"])


def test_active_config_cannot_be_deleted(svc_sim):
    active = next(f["name"] for f in bf.list_files(svc_sim)["files"] if f["name"].endswith(".yaml"))
    with pytest.raises(bf.BoardFilesError) as exc:
        bf.delete_file(svc_sim, active)
    assert exc.value.code == "active_config"


@pytest.mark.parametrize("name", ["", "../x", "a b.gcode", "/sd/x", "x" * 65, ".an"])
def test_bad_names_refused(svc_sim, name):
    with pytest.raises(bf.BoardFilesError) as exc:
        bf.write_file(svc_sim, name, b"x")
    assert exc.value.code == "bad_name"


def test_size_limits(svc_sim):
    with pytest.raises(bf.BoardFilesError) as exc:
        bf.write_file(svc_sim, "rong.gcode", b"")
    assert exc.value.code == "empty_file"
    with pytest.raises(bf.BoardFilesError) as exc:
        bf.write_file(svc_sim, "to.bin", b"x" * (bf.MAX_UPLOAD_BYTES + 1))
    assert exc.value.code == "too_large"
    used = bf.list_files(svc_sim)["used"]
    with pytest.raises(bf.BoardFilesError) as exc:
        bf.write_file(svc_sim, "day.bin", b"x" * (bf.MAX_UPLOAD_BYTES - used + 1))
    assert exc.value.code == "no_space"


def test_write_refused_while_machine_runs(svc_sim, monkeypatch):
    real = svc_sim.snapshot
    monkeypatch.setattr(svc_sim, "snapshot", lambda: {**real(), "machine": {"state": "Run"}})
    with pytest.raises(bf.BoardFilesError) as exc:
        bf.write_file(svc_sim, "a.gcode", b"x")
    assert exc.value.code == "machine_busy"
    with pytest.raises(bf.BoardFilesError):
        bf.delete_file(svc_sim, "a.gcode")


def test_parse_size():
    assert bf.parse_size("192.00 KB") == 196608 and bf.parse_size("512 B") == 512
    assert bf.parse_size(1234) == 1234 and bf.parse_size("??") is None


# --- đường HTTP: mạch giả bắt chước /files của FluidNC ---------------------------------
class HttpBoard:
    def __init__(self):
        self.files = {"config.yaml": b"name: x\n", "index.html.gz": b"\x1f\x8b" + b"0" * 100}
        board = self

        class H(BaseHTTPRequestHandler):
            def _json(self, status="Ok"):
                used = sum(len(b) for b in board.files.values())
                body = json.dumps({"files": [{"name": n, "shortname": n, "size": len(b), "datetime": ""}
                                             for n, b in board.files.items()] + [{"name": "dir", "size": -1}],
                                   "path": "/", "total": "192.00 KB", "used": f"{used / 1024:.2f} KB",
                                   "occupation": used * 100 // (192 * 1024), "status": status}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                url = urlsplit(self.path)
                if url.path == "/files":
                    q = parse_qs(url.query)
                    if q.get("action") == ["delete"]:
                        board.files.pop(q["filename"][0], None)
                    return self._json()
                name = unquote(url.path.lstrip("/"))
                if name not in board.files:
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Length", str(len(board.files[name])))
                self.end_headers()
                self.wfile.write(board.files[name])

            def do_POST(self):
                raw = self.rfile.read(int(self.headers["Content-Length"]))
                boundary = self.headers["Content-Type"].split("boundary=")[1].encode()
                for part in raw.split(b"--" + boundary):
                    head, _, body = part.partition(b"\r\n\r\n")
                    if b'name="myfile[]"' in head:
                        fname = head.split(b'filename="')[1].split(b'"')[0].decode().lstrip("/")
                        board.files[fname] = body[:-2]                       # bỏ \r\n cuối phần
                    if b'name="/' in head and head.rstrip().endswith(b'S"'):
                        board.size_marker = int(body.strip())
                self._json()

            def log_message(self, *a):
                pass

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.host = f"127.0.0.1:{self.srv.server_address[1]}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


class FakeSvc:
    """Máy chủ máy đang nối mạch thật (Wi-Fi hoặc USB), không có máy giả."""

    def __init__(self, mode, host=None, ip_reply=("192.168.1.5",)):
        self.mode, self.host, self.ip_reply, self.queries = mode, host, list(ip_reply), []

    def connection_info(self):
        return {"connected": True, "mode": self.mode, "host": self.host}

    def sim_link(self):
        return None

    def snapshot(self):
        return {"job": {"state": "idle"}, "machine": {"state": "Idle"}, "stopping": False}

    def query(self, command, timeout=5.0):
        self.queries.append(command)
        if command == "$System/IP":
            return self.ip_reply
        if command == "$Config/Filename":
            return ["$Config/Filename=config.yaml"]
        return []


@pytest.fixture
def http_board():
    b = HttpBoard()
    yield b
    b.close()


def test_http_list_skips_dirs_and_parses_sizes(http_board):
    r = bf.list_files(FakeSvc("wifi", http_board.host))
    assert [f["name"] for f in r["files"]] == ["config.yaml", "index.html.gz"]
    assert r["total"] == 196608 and r["source"] == http_board.host


def test_http_upload_uses_webui_form_and_overwrites(http_board):
    svc = FakeSvc("wifi", http_board.host)
    data = b"\x1f\x8b" + bytes(range(256)) * 4                          # nhị phân, có \r\n bên trong
    r = bf.write_file(svc, "index.html.gz", data)
    assert http_board.files["index.html.gz"] == data and http_board.size_marker == len(data)
    assert {"name": "index.html.gz", "size": len(data)} in r["files"]
    assert bf.read_file(svc, "index.html.gz") == data


def test_http_delete_and_missing_download(http_board):
    svc = FakeSvc("wifi", http_board.host)
    http_board.files["cu.gcode"] = b"G0"
    assert all(f["name"] != "cu.gcode" for f in bf.delete_file(svc, "cu.gcode")["files"])
    with pytest.raises(bf.BoardFilesError) as exc:
        bf.read_file(svc, "cu.gcode")
    assert exc.value.code == "not_found"
    with pytest.raises(bf.BoardFilesError) as exc:
        bf.delete_file(svc, "config.yaml")
    assert exc.value.code == "active_config" and "config.yaml" in http_board.files


def test_usb_mode_asks_board_ip(monkeypatch):
    svc = FakeSvc("serial", ip_reply=["192.168.4.20"])                   # mạch in IP trần
    urls = []
    monkeypatch.setattr(bf, "_http", lambda url, *a, **k: urls.append(url) or json.dumps(
        {"files": [], "total": "192.00 KB", "used": "100.00 KB", "status": "Ok"}).encode())
    r = bf.list_files(svc)
    assert svc.queries == ["$System/IP"] and urls == ["http://192.168.4.20/files?path=%2F"]
    assert r["used"] == 102400


def test_usb_mode_without_wifi_is_clear_error():
    svc = FakeSvc("serial", ip_reply=["0.0.0.0"])
    with pytest.raises(bf.BoardFilesError) as exc:
        bf.list_files(svc)
    assert exc.value.code == "board_no_wifi"


def test_board_not_storing_upload_is_reported(monkeypatch):
    # mạch trả danh sách bình thường nhưng không có tệp vừa nạp (hết chỗ / đứt giữa chừng)
    monkeypatch.setattr(bf, "_http", lambda *a, **k: json.dumps(
        {"files": [], "total": "192.00 KB", "used": "190.00 KB", "status": "Ok"}).encode())
    with pytest.raises(bf.BoardFilesError) as exc:
        bf.write_file(FakeSvc("wifi", "10.0.0.9"), "a.gcode", b"G0")
    assert exc.value.code == "upload_failed"


def test_board_status_not_ok_is_reported(monkeypatch):
    monkeypatch.setattr(bf, "_http", lambda *a, **k: json.dumps({"status": "Upload failed"}).encode())
    with pytest.raises(bf.BoardFilesError) as exc:
        bf.write_file(FakeSvc("wifi", "10.0.0.9"), "a.gcode", b"G0")
    assert exc.value.code == "board_refused"


# --- API (chế độ sim) -------------------------------------------------------------------
def test_api_round_trip(svc_sim, monkeypatch):
    monkeypatch.setattr(board_files_api, "machine", svc_sim)
    client = TestClient(app)
    r = client.post("/api/board/files", files={"file": ("api.gcode", b"G0 X2\n", "text/plain")})
    assert r.status_code == 200 and any(f["name"] == "api.gcode" for f in r.json()["files"])
    r = client.get("/api/board/files/api.gcode")
    assert r.status_code == 200 and r.content == b"G0 X2\n"
    assert 'filename="api.gcode"' in r.headers["content-disposition"]
    assert client.delete("/api/board/files/api.gcode").status_code == 200
    r = client.get("/api/board/files/api.gcode")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
    r = client.post("/api/board/files", files={"file": ("a b.gcode", b"x", "text/plain")})
    assert r.status_code == 400 and r.json()["error"]["code"] == "bad_name"
