"""Cầu nối ESP32-S3 (links/esp_link.py, api/device.py) thử với ESP GIẢ: một luồng làm đúng việc của firmware/esp/esp.ino
(kho dòng, đếm ký tự xuống MKS, tự hỏi `?`, báo ack / err) và máy giả SimLink đóng vai mạch MKS."""
import queue
import threading
import time
from collections import deque

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.links import esp_link
from app.links.esp_link import HUB, DeviceSession
from app.links.sim_link import SimLink
from app.services.machine import MachineService, ServiceError
from tests.helpers import wait_for

SQUARE = ["G21 G90", "G0 X10 Y10", "G1 F6000", "G1 X20", "G1 Y20", "G1 X10", "G1 Y10", "G0 X0 Y0"]
MKS_RX = 80       # bộ đệm nhận của MKS mà ESP giả đếm ký tự theo (esp.ino: MKS_RX_BYTES)


class FakeEsp:
    """Mọi việc chạy trên MỘT luồng (như loop() của Arduino): không khóa chéo với máy chủ."""

    def __init__(self, speed=100.0, sim=None):
        self.sim = sim or SimLink(speed=speed)
        self.inbox: queue.Queue = queue.Queue()
        self.store: deque = deque()          # (loại, dòng, số thứ tự)  loại: job | direct
        self.inflight: deque = deque()       # (loại, số thứ tự, số byte)
        self.done = 0
        self.session = DeviceSession(lambda msg: self.inbox.put(("srv", msg)),
                                     {"id": "fake", "ver": "test", "store": 5000})
        self.received: list[dict] = []
        self._stop = threading.Event()
        self.sim.add_listener(lambda line: self.inbox.put(("mks", line)))
        self.sim.open()
        HUB.attach(self.session)
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self._stop.set()
        self.thread.join(timeout=2)
        HUB.detach(self.session)
        self.sim.close()

    def up(self, msg):                     # ESP -> máy chủ
        HUB.on_message(self.session, msg)

    def _run(self):
        tick = 0
        while not self._stop.is_set():
            try:
                src, item = self.inbox.get(timeout=0.02)
            except queue.Empty:
                src = None
            if src == "srv":
                self.received.append(item)
                self._from_server(item)
            elif src == "mks":
                self._from_mks(item)
            tick += 1
            if tick % 3 == 0:
                self.sim.write_realtime(b"?")   # ESP tự hỏi trạng thái
            self._pump()

    def _from_server(self, msg):
        t = msg["t"]
        if t == "begin":
            self.store = deque(x for x in self.store if x[0] != "job")
            self.done = 0
        elif t == "job":
            for i, line in enumerate(msg["lines"]):
                self.store.append(("job", line, msg["first"] + i))
        elif t == "line":
            self.store.append(("direct", msg["s"], 0))
        elif t == "abort":
            self.store = deque(x for x in self.store if x[0] != "job")
        elif t == "rt":
            if msg["c"] == 0x18:
                self.store.clear()
                self.inflight.clear()
                self.done = 0
            self.sim.write_realtime(bytes([msg["c"]]))

    def _pump(self):
        while self.store:
            kind, line, n = self.store[0]
            size = len(line) + 1
            if sum(x[2] for x in self.inflight) + size > MKS_RX:
                return
            self.store.popleft()
            self.inflight.append((kind, n, size))
            self.sim.write_line(line)

    def _from_mks(self, line):
        if line in ("ok",) or line.startswith("error:"):
            if not self.inflight:
                self.up({"t": "rx", "s": line})
                return
            kind, n, _ = self.inflight.popleft()
            if kind == "direct":
                self.up({"t": "rx", "s": line})
            elif line == "ok":
                self.done = n
                self.up({"t": "ack", "done": n, "queued": len(self.store), "free": 5000 - len(self.store)})
            else:
                self.store = deque(x for x in self.store if x[0] != "job")
                self.inflight = deque(x for x in self.inflight if x[0] != "job")
                self.up({"t": "err", "n": n, "s": line})
        else:
            self.up({"t": "rx", "s": line})


@pytest.fixture
def esp():
    dev = FakeEsp()
    yield dev
    dev.stop()


@pytest.fixture
def svc():
    s = MachineService(allow_motion=True)
    yield s
    s.disconnect()


def homed(svc):
    svc.connect("esp")
    svc.send_line("$H")
    assert wait_for(lambda: svc.snapshot()["homed_guess"], timeout=5)
    assert wait_for(lambda: not svc._relifting, timeout=5)
    assert wait_for(lambda: (svc.snapshot()["machine"] or {}).get("state") == "Idle", timeout=5)


def job_state(svc):
    job = svc.snapshot()["job"]
    return job["state"] if job else None


def test_connect_without_device_fails(svc):
    with pytest.raises(ServiceError) as info:
        svc.connect("esp")
    assert info.value.code == "link_error"


def test_esp_counts_as_real_machine(svc, esp):
    locked = MachineService(allow_motion=False)
    try:
        locked.connect("esp")
        with pytest.raises(ServiceError) as info:
            locked.send_line("G0 X1")
        assert info.value.code == "motion_locked"
    finally:
        locked.disconnect()


def test_status_comes_from_esp_without_server_polling(svc, esp):
    svc.connect("esp")
    assert wait_for(lambda: (svc.snapshot()["machine"] or {}).get("state") is not None)
    assert not any(m["t"] == "rt" and m["c"] == ord("?") for m in esp.received)   # máy chủ không gửi `?`


def test_job_runs_through_esp_in_chunks(svc, esp):
    homed(svc)
    svc.start_job("square", SQUARE)
    assert wait_for(lambda: job_state(svc) == "done", timeout=10)
    job = svc.snapshot()["job"]
    assert job["acked"] == job["total"] == len(SQUARE) and job["error"] is None
    chunks = [m for m in esp.received if m["t"] == "job"]
    assert sum(len(m["lines"]) for m in chunks) == len(SQUARE)
    assert chunks[0]["first"] == 1 and esp.done == len(SQUARE)
    pos = svc.snapshot()["machine"]["mpos"]
    assert abs(pos[0]) < 0.01 and abs(pos[1]) < 0.01


def test_small_window_still_finishes(svc, esp):
    homed(svc)
    svc._link._window = 2                       # cửa sổ 2 dòng: `ok` chờ ESP báo ack
    svc.start_job("square", SQUARE * 5)
    assert wait_for(lambda: job_state(svc) == "done", timeout=15)
    assert esp.done == len(SQUARE) * 5


def test_device_error_fails_job_at_right_line(svc, esp):
    homed(svc)
    svc.start_job("bad", ["G21", "G1 F6000", "G2 X50 Y0 R1", "G1 X5"])   # dòng 3: error:33 (như test_job.py)
    assert wait_for(lambda: job_state(svc) == "failed", timeout=5)
    error = svc.snapshot()["job"]["error"]
    assert error["code"] == "device_error" and error["line"] == 3 and error["device_code"] == 33
    assert error["gcode"] == "G2 X50 Y0 R1"


def test_esp_resume_after_device_error_auto_resets_from_hold_and_calls_begin(svc, esp):
    from app.services import resume
    homed(svc)
    bad = ["G21 G90", "G1 Z5 F3000", "G0 X10 Y10", "G1 Z0", "G1 F6000", "G2 X50 Y0 R1", "G1 X20", "G1 Z5"]
    svc.start_job("bad", bad)
    assert wait_for(lambda: job_state(svc) == "failed", timeout=5)
    assert wait_for(lambda: (svc.snapshot()["machine"] or {}).get("state") == "Hold"
                    and str((svc.snapshot()["machine"] or {}).get("substate") or "0") == "0", timeout=5)
    assert wait_for(lambda: resume.load() is not None, timeout=5)

    # Sửa điểm dừng như người dùng/bài hợp lệ rồi bấm Tiếp tục thẳng từ Hold (không Reset tay).
    good = ["G21 G90", "G1 Z5 F3000", "G0 X10 Y10", "G1 Z0", "G1 F6000", "G1 X15", "G1 X20", "G1 Z5"]
    resume.save("good", good, resume.load()["done"], "failed", None, svc.work_offset())
    before = len(esp.received)
    job = svc.resume_job()
    assert job["state"] == "running"
    assert wait_for(lambda: job_state(svc) == "done", timeout=10)
    sent_after = esp.received[before:]
    assert any(m["t"] == "rt" and m["c"] == 0x18 for m in sent_after)
    assert any(m["t"] == "begin" for m in sent_after)
    assert svc.snapshot()["job"]["acked"] == len(good)


def test_esp_realtime_reset_preserves_executed_lines_in_resume(svc):
    from app.services import resume
    dev = FakeEsp(speed=1.0)
    try:
        svc.connect("esp")
        svc.allow_motion = True
        svc.send_line("$H")
        assert wait_for(lambda: svc.snapshot()["homed_guess"], timeout=5)
        assert wait_for(lambda: not svc._relifting, timeout=5)
        assert wait_for(lambda: (svc.snapshot()["machine"] or {}).get("state") == "Idle", timeout=5)

        lines = ["G90 G21", "G1 F600"] + [f"G1 X{x}" for x in range(1, 30)]
        svc.start_job("slow", lines)
        assert wait_for(lambda: (svc.snapshot()["job"] or {}).get("acked", 0) >= 3, timeout=5)
        svc.send_realtime("hold")
        assert wait_for(lambda: (svc.snapshot()["machine"] or {}).get("state") == "Hold"
                        and str((svc.snapshot()["machine"] or {}).get("substate") or "0") == "0", timeout=5)
        svc.send_realtime("reset")
        assert wait_for(lambda: job_state(svc) == "failed", timeout=5)
        assert svc.snapshot()["job"]["error"]["code"] == "reset"
        assert wait_for(lambda: resume.load() is not None, timeout=5)
        assert resume.load()["done"] >= 3
    finally:
        svc.disconnect()
        dev.stop()


def test_device_drop_fails_job(svc):
    dev = FakeEsp(speed=1.0)                    # tốc độ thật: còn đang vẽ lúc rút
    try:
        homed(svc)
        svc.start_job("slow", ["G90", "G1 F200", "G1 X100"])
        assert wait_for(lambda: job_state(svc) == "running")
    finally:
        dev.stop()                               # ESP mất kết nối
    assert wait_for(lambda: job_state(svc) == "failed")
    assert svc.snapshot()["job"]["error"]["code"] == "link_lost"
    assert not svc.connection_info()["connected"]


def test_cancel_clears_esp_store(svc):
    dev = FakeEsp(speed=1.0)
    try:
        homed(svc)
        svc.start_job("slow", ["G90", "G1 F600"] + [f"G1 X{x}" for x in range(1, 40)])
        assert wait_for(lambda: job_state(svc) == "running")
        svc.cancel_job("reset")
        assert wait_for(lambda: any(m["t"] == "rt" and m["c"] == 0x18 for m in dev.received))
        assert any(m["t"] == "abort" for m in dev.received)
        assert svc._link.backlog == 0
    finally:
        svc.disconnect()
        dev.stop()


def test_pong_keeps_link_alive_without_mks(svc, monkeypatch):
    """ESP chưa nối MKS: không có dòng trạng thái nào, chỉ `pong` trả `ping` của máy chủ."""
    monkeypatch.setattr(esp_link, "LINK_SILENT_S", 1.5)
    session = DeviceSession(lambda msg: msg["t"] == "ping" and threading.Thread(
        target=HUB.on_message, args=(session, {"t": "pong"}), daemon=True).start(), {"id": "bare"})
    HUB.attach(session)
    try:
        svc.connect("esp")
        time.sleep(2.2)                                   # quá LINK_SILENT_S (1,5 s trong bài này)
        assert svc.connection_info()["connected"]
    finally:
        svc.disconnect()
        HUB.detach(session)


def test_idle_reconnect_keeps_connection(svc, monkeypatch):
    """29/11: 4G làm ESP rớt WebSocket vài chục giây một lần. Máy rảnh thì ESP nối lại là dùng tiếp, không bấm Kết nối."""
    monkeypatch.setattr(esp_link, "LINK_SILENT_S", 1.5)
    monkeypatch.setattr(esp_link, "RECONNECT_GRACE_S", 1.5)
    first = FakeEsp()
    svc.connect("esp")
    try:
        assert wait_for(lambda: (svc.snapshot()["machine"] or {}).get("state") is not None)
        first.stop()                                      # rớt
        assert svc.connection_info()["connected"]         # chưa báo mất: đang chờ nối lại
        second = FakeEsp()                                # nối lại trong hạn
        try:
            time.sleep(2.0)                               # quá hạn 1,5 s nếu không gắn lại
            assert svc.connection_info()["connected"]
            svc.send_line("$I")
            assert wait_for(lambda: any(m["t"] == "line" for m in second.received))
            assert any(m["t"] == "abort" for m in second.received)       # ESP nối lại: bỏ kho cũ (29/11)
        finally:
            second.stop()
    finally:
        svc.disconnect()


def test_connect_tells_esp_to_drop_stale_store(svc):
    """29/11: ESP giữ kho của tác vụ đã bị hủy lúc mất kết nối; bấm Kết nối thì máy chủ bảo ESP bỏ kho đó."""
    dev = FakeEsp()
    try:
        dev.store.append(("job", "G1 X5", 1))             # kho cũ còn sót
        svc.connect("esp")
        assert wait_for(lambda: any(m["t"] == "abort" for m in dev.received))
        assert wait_for(lambda: not any(x[0] == "job" for x in dev.store))
    finally:
        svc.disconnect()
        dev.stop()


def test_read_config_burst_250_lines_over_esp_does_not_drop_ok(svc, esp, monkeypatch):
    """10/12: xả dồn 250+ dòng YAML ($CD và $LocalFS/Show) + `ok` qua EspLink không mất dòng, không treo khóa lệnh."""
    from app.services import machine_config as mc

    base_lines = esp.sim._cfg_dump()
    padded = base_lines + [f"  # pad_{i}: {i}" for i in range(250)]
    assert len(padded) > 250
    monkeypatch.setattr(esp.sim, "_cfg_dump", lambda: list(padded))
    esp.sim._files[esp.sim._config_file] = "\n".join(padded)

    svc.connect("esp")
    cfg = mc.read_config(svc)
    assert cfg["file"] == "ConfigNCKH-16.yaml"
    assert cfg["values"]["axes/x/max_travel_mm"] == 285.0
    assert cfg["unsaved"] == []
    assert svc._capture is None
    assert svc.send_line("$I") == {"sent": "$I"}


def test_stale_ack_cannot_exceed_lines_sent(svc):
    """Ack muộn mang số dòng của tác vụ cũ (ESP chưa xóa đếm) không được làm máy chủ tưởng đã chạy xong."""
    dev = FakeEsp()
    try:
        svc.connect("esp")
        dev.up({"t": "ack", "done": 700})
        time.sleep(0.1)
        assert svc._link.job_executed == 0
        assert svc._link.backlog == 0
    finally:
        svc.disconnect()
        dev.stop()


def test_idle_drop_without_reconnect_is_lost(svc, monkeypatch):
    monkeypatch.setattr(esp_link, "LINK_SILENT_S", 1.0)
    monkeypatch.setattr(esp_link, "RECONNECT_GRACE_S", 1.0)
    dev = FakeEsp()
    svc.connect("esp")
    dev.stop()
    assert wait_for(lambda: not svc.connection_info()["connected"], timeout=3.0)


def test_device_events_are_logged_with_server_time(svc, caplog):
    """29/11: ESP gửi `log` (sự kiện đã nhớ) ngay khi nối, kể cả khi chưa ai bấm Kết nối; máy chủ ghi kèm giờ."""
    dev = FakeEsp()
    try:
        with caplog.at_level("WARNING", logger="app.links.esp_link"):
            dev.up({"t": "log", "up": 10000, "ev": [
                {"ms": 2000, "e": "ws disconnected reason='Connection lost' silent=5100ms rssi=-25"},
                {"ms": 9000, "e": "boot\x00 fw=0.3 reset=brownout"},
                "khong phai dict", {"ms": "x", "e": 5}]})
        text = " | ".join(r.getMessage() for r in caplog.records)
        assert "ESP event: ws disconnected reason='Connection lost'" in text
        assert "reset=brownout" in text and "\x00" not in text          # ký tự điều khiển bị thay
        assert text.count("ESP event:") == 3                              # dòng không phải dict bị bỏ qua
    finally:
        dev.stop()


def test_device_events_garbage_is_ignored(svc, caplog):
    dev = FakeEsp()
    try:
        with caplog.at_level("WARNING", logger="app.links.esp_link"):
            dev.up({"t": "log", "ev": "khong phai danh sach"})
            dev.up({"t": "log", "up": "x", "ev": [{"ms": 1, "e": "a" * 500}]})
            dev.up({"t": "log", "ev": [{"e": "x"}] * 100})
        sizes = [len(r.getMessage()) for r in caplog.records]
        assert max(sizes) < 200                                           # cắt 120 ký tự
        assert len(sizes) == 1 + 30                                       # tin 3 chỉ ghi tối đa 30 sự kiện
    finally:
        dev.stop()


# --- WebSocket thiết bị -----------------------------------------------------------------------
@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("EXTRUXY_DATA_DIR", str(tmp_path))
    from app import paths
    monkeypatch.setattr(paths, "DATA_DIR", tmp_path)
    from app.main import app
    return TestClient(app), tmp_path


def test_ws_rejects_without_key_file(client):
    c, _ = client
    with c.websocket_connect("/api/device/ws") as ws:
        ws.send_json({"t": "hello", "key": "x" * 20})
        with pytest.raises(WebSocketDisconnect) as info:
            ws.receive_text()
    assert info.value.code == 4401
    assert HUB.session is None


def test_ws_rejects_wrong_key_and_accepts_right_key(client):
    c, data = client
    (data / "esp_key.txt").write_text("dung-chia-khoa-0123456789\n", encoding="utf-8")
    with c.websocket_connect("/api/device/ws") as ws:
        ws.send_json({"t": "hello", "key": "sai-chia-khoa-0123456789"})
        with pytest.raises(WebSocketDisconnect):
            ws.receive_text()
    with c.websocket_connect("/api/device/ws") as ws:
        ws.send_json({"t": "hello", "id": "s3", "key": "dung-chia-khoa-0123456789", "ver": "1", "store": 5000})
        assert ws.receive_json() == {"t": "welcome"}
        assert HUB.info() == {"id": "s3", "ver": "1", "store": 5000}
    assert wait_for(lambda: HUB.session is None)       # đóng kết nối: phiên bị gỡ
