"""EspLink: nối mạch MKS qua ESP32-S3 làm cầu nối (gói 5, worklogs/P01-esp32-s3-cau-noi-27-11.md mục 3).

Đường đi:  máy chủ ──WebSocket (/api/device/ws, qua Cloudflare)──> ESP32-S3 ──UART 115200──> MKS (uart_channel1)

ESP là người GỌI VÀO máy chủ (không cần mở cổng ở nơi đặt máy vẽ). Mỗi lúc chỉ một ESP nối (DeviceHub giữ phiên).
EspLink cùng giao diện BaseLink nên MachineService dùng như USB / telnet, chỉ khác ba chỗ:

1. Dòng của TÁC VỤ (write_job_line) không chờ `ok` qua Internet: EspLink trả `ok` ngay khi dòng vào được "cửa sổ"
   (số dòng ESP đang giữ chưa chạy xong < WINDOW_LINES), gom thành gói gửi xuống; ESP giữ kho và tự đếm ký tự xuống
   MKS. Từng dòng chờ `ok` qua mạng thì 3000 dòng mất ~570 s thay vì ~12 s (tools/mo_phong_gui_lenh.py).
   Vì `ok` đến sớm hơn nét vẽ: tiến độ và điểm dừng lấy số dòng ESP BÁO ĐÃ CHẠY (job_executed), máy được coi là
   còn chạy khi ESP còn dòng (backlog), lỗi `error:` của dòng tác vụ báo riêng qua on_job_error.
2. `?` không gửi đi: ESP tự hỏi `?` 10 lần/giây tại chỗ và chuyển dòng `<...>` lên (P01 mục 3.2 cách b).
3. Mất tin từ ESP quá LINK_SILENT_S thì coi là mất kết nối. Phía ESP: mất tin máy chủ quá 6 s (SERVER_LOST_MS, esp.ino) khi đang chạy thì
   tự gửi `!` (tạm dừng) xuống MKS. Máy chủ gửi `ping` mỗi PING_S để ESP biết máy chủ còn sống.

Giao thức (JSON, một tin một khung chữ):
  ESP -> máy chủ: hello {id, key, ver, store} · rx {s} dòng MKS nguyên văn · ack {done, queued, free}
                  err {n, s} dòng tác vụ thứ n bị error (ESP đã xóa kho) · pong
  máy chủ -> ESP: welcome · begin · job {first, lines} · line {s} lệnh lẻ · rt {c} ký tự tức thời · abort · ping
                  (`end` ESP hiểu nhưng máy chủ chưa gửi: ESP tự chạy khi kho đủ PREFILL hoặc 300 ms không có gói mới)
CHƯA thử với ESP thật (về ~29/11/2026); đã thử với ESP giả trong backend/tests/test_esp_link.py.
"""
from __future__ import annotations

import logging
import re
import threading
import time
from collections import deque
from typing import Callable

from .base import BaseLink, LinkError

log = logging.getLogger(__name__)

WINDOW_LINES = 4000      # dòng tác vụ ESP được giữ cùng lúc (kho ESP 5000, chừa 1000; P01 mục 3 "Chốt")
CHUNK_LINES = 200        # gom tối đa chừng này dòng một gói (~6 KB): thư viện WebSocket phía ESP (Links2004)
                         # giới hạn tin ~15 KB (WEBSOCKETS_MAX_DATA_SIZE, chưa kiểm trên chip); mô phỏng đề xuất
                         # gói ~1000 dòng nhưng điều quyết định là kho ESP đủ lớn, không phải cỡ gói
FLUSH_S = 0.02           # gom dòng tối đa 20 ms rồi gửi (job.py đưa từng dòng một)
PING_S = 0.5             # máy chủ báo "còn sống" cho ESP; ESP tự `!` sau 6 s không nghe gì khi đang chạy
RECONNECT_GRACE_S = 25.0  # máy rảnh mà ESP rớt WebSocket: chờ ESP nối lại tới chừng này giây (29/11: nối lại TLS
                          # mất ~9 s, server-loi.txt 16:06:30 -> 16:06:39) rồi mới báo mất. Đang chạy tác vụ thì báo ngay.
LINK_SILENT_S = 8.0      # không nhận tin nào từ ESP 8 s thì coi là mất kết nối (ESP gửi trạng thái 10 lần/giây).
                         # 29/11: 3 s quá sát, 4G điện thoại có lúc lặng ~2-3 s (firmware/esp/README.md "Thử lần đầu")
STATUS_QUERY = 0x3F      # `?`: ESP tự hỏi, máy chủ không gửi
SOFT_RESET = 0x18        # Ctrl-X: ESP xóa kho rồi chuyển xuống MKS


MAX_EVENTS = 30          # số sự kiện tối đa ghi từ một tin `log` của ESP (ESP nhớ tối đa 20)
MAX_EVENT_CHARS = 120    # cắt dòng sự kiện: nội dung do ESP gửi là DỮ LIỆU, không tin


def _number(value) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def log_device_events(msg: dict) -> None:
    """ESP gửi `{"t":"log","up":<ms>,"ev":[{"ms":..,"e":".."},..]}` (29/11): nhật ký sự kiện của ESP (rớt Wi-Fi, rớt
    WebSocket, lý do khởi động lại...). Ghi ra log máy chủ (data\\server-loi.txt) kèm GIỜ MÁY CHỦ tính ngược từ mốc
    uptime của ESP: giờ = bây giờ - (up - ms) / 1000. Chạy cả khi chưa bấm Kết nối."""
    events = msg.get("ev")
    if not isinstance(events, list):
        return
    now = time.time()
    up = _number(msg.get("up"))
    for ev in events[:MAX_EVENTS]:
        if not isinstance(ev, dict):
            continue
        ms = _number(ev.get("ms"))
        text = re.sub(r"[^\x20-\x7e\u00a0-\uffff]", "?", str(ev.get("e", "")))[:MAX_EVENT_CHARS]
        when = now - (up - ms) / 1000.0 if up is not None and ms is not None and 0 <= ms <= up else now
        log.warning("%s ESP event: %s", time.strftime("%H:%M:%S", time.localtime(when)), text)


class DeviceSession:
    """Một ESP đang nối. `sender(dict)` phải an toàn khi gọi từ luồng bất kỳ (api/device.py lo việc đó)."""

    def __init__(self, sender: Callable[[dict], None], hello: dict) -> None:
        self.sender = sender
        self.hello = hello
        self.closed = False

    def send(self, msg: dict) -> None:
        if self.closed:
            raise LinkError("ESP32-S3 disconnected")
        self.sender(msg)


class DeviceHub:
    """Giữ phiên ESP hiện tại và EspLink đang dùng nó. ESP nối lại thì phiên mới thay phiên cũ."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._session: DeviceSession | None = None
        self._link: EspLink | None = None

    @property
    def session(self) -> DeviceSession | None:
        with self._lock:
            return self._session

    def info(self) -> dict | None:
        s = self.session
        if s is None:
            return None
        return {k: s.hello.get(k) for k in ("id", "ver", "store")}

    def attach(self, session: DeviceSession) -> None:
        with self._lock:
            old, self._session = self._session, session
            link = self._link
        if link is not None and (old is not None or link._session is None):
            link._reattach(session)            # gắn phiên mới TRƯỚC khi đóng phiên cũ: vòng _loop không gửi vào phiên đã đóng
        if old is not None:
            old.closed = True

    def detach(self, session: DeviceSession) -> None:
        with self._lock:
            if self._session is not session:
                return
            self._session = None
            link = self._link
        if link is not None:
            link._detached()
        session.closed = True

    def bind(self, link: EspLink | None) -> None:
        with self._lock:
            self._link = link

    def on_message(self, session: DeviceSession, msg: dict) -> None:
        with self._lock:
            if session is not self._session:
                return
            link = self._link
        if msg.get("t") == "log":
            log_device_events(msg)           # không cần liên kết: ESP gửi ngay khi nối, trước khi ai bấm Kết nối
            return
        if link is not None:
            link._on_device(msg)


HUB = DeviceHub()


class EspLink(BaseLink):
    kind = "esp"

    def __init__(self, hub: DeviceHub = HUB, window: int = WINDOW_LINES) -> None:
        super().__init__()
        self._hub = hub
        self._session: DeviceSession | None = None
        self._lock = threading.Lock()
        self._wake = threading.Condition(self._lock)
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._window = window
        self._pending: deque[str] = deque()   # dòng tác vụ chưa vào cửa sổ (chưa trả `ok`)
        self._outbox: list[str] = []          # dòng đã trả `ok`, chờ gom gửi xuống ESP
        self._sent = 0                         # dòng tác vụ đã trả `ok` (đã vào cửa sổ) từ lúc begin_job
        self._first_out = 1                    # số thứ tự dòng đầu của _outbox
        self._done = 0                         # dòng tác vụ ESP báo MKS đã `ok`
        self._last_rx = 0.0
        self._last_ping = 0.0
        self.on_job_error: Callable[[int, int, str], None] | None = None   # (dòng, mã lỗi, nguyên văn)

    # --- vòng đời -------------------------------------------------------------
    @property
    def is_open(self) -> bool:
        # Không xét _session: lúc ESP đang nối lại (máy rảnh) kết nối vẫn tính là mở, chờ tới LINK_SILENT_S.
        return self._thread is not None and not self._stop.is_set()

    def open(self) -> None:
        session = self._hub.session
        if session is None:
            raise LinkError("ESP32-S3 is not connected to the server")
        self._session = session
        self._stop.clear()
        self._last_rx = time.monotonic()
        self._hub.bind(self)
        self._thread = threading.Thread(target=self._loop, name="esp-link", daemon=True)
        self._thread.start()
        self._drop_stale_store(session)

    def _drop_stale_store(self, session: DeviceSession) -> None:
        """29/11: mất kết nối giữa bài thì ESP giữ kho và `!` nhưng không xóa kho; máy chủ thì đã hủy tác vụ. Lúc nối
        lại (hoặc bấm Kết nối) máy chủ không có tác vụ nào, nên bảo ESP bỏ dòng tác vụ cũ để bấm Tiếp tục không chạy
        nốt kho cũ mà web không biết. Gửi thẳng vào phiên (không qua _send): lỗi gửi không được làm mất liên kết ở đây."""
        try:
            session.send({"t": "abort"})
        except Exception as exc:                          # phiên vừa đứt: vòng _loop sẽ tự xử lý
            log.warning("%s abort after (re)connect failed: %s", time.strftime("%H:%M:%S"), exc)

    def close(self) -> None:
        self._stop.set()
        with self._wake:
            self._wake.notify_all()
        self._hub.bind(None)
        thread = self._thread
        if thread and thread is not threading.current_thread():
            thread.join(timeout=1.0)
        self._thread = None
        self._session = None

    def _lost(self, reason: str) -> None:
        with self._lock:
            if self._stop.is_set():
                return
            self._stop.set()
            self._wake.notify_all()
        log.warning("%s ESP link lost: %s", time.strftime("%H:%M:%S"), reason)
        self._emit_closed(reason)
        self.close()

    def _idle(self) -> bool:
        with self._lock:
            return not self._pending and self._sent == self._done

    def _reattach(self, session: DeviceSession) -> None:
        """ESP nối lại (29/11): máy rảnh thì gắn phiên mới, không bắt người dùng bấm Kết nối lại.
        Đang chạy tác vụ thì vẫn báo mất: dòng gửi trong lúc đứt đã mất, không ghép tiếp được."""
        if not self._idle():
            self._lost("ESP32-S3 reconnected during a job: job stopped")
            return
        self._session = session
        self._last_rx = time.monotonic()
        log.warning("%s ESP reattached (idle)", time.strftime("%H:%M:%S"))
        self._drop_stale_store(session)

    def _detached(self) -> None:
        """ESP rớt WebSocket. Máy rảnh: chờ ESP nối lại tới RECONNECT_GRACE_S (vòng _loop đếm). Đang chạy: báo mất ngay."""
        if not self._idle():
            self._lost("ESP32-S3 disconnected")
            return
        self._session = None
        # Tính hạn chờ từ LÚC RỚT (không từ tin cuối: tin cuối có khi đã cũ ~6 s trước khi rớt).
        self._last_rx = time.monotonic() + RECONNECT_GRACE_S - LINK_SILENT_S

    def _send(self, msg: dict) -> None:
        session = self._session
        if session is None:
            raise LinkError("ESP32-S3 is reconnecting, try again")
        try:
            session.send(msg)
        except LinkError as exc:
            self._lost(str(exc))
            raise
        except Exception as exc:                       # lỗi gửi bất kỳ: coi như mất kết nối
            self._lost(f"ESP32-S3 send failed: {exc}")
            raise LinkError(f"ESP32-S3 send failed: {exc}") from exc

    # --- BaseLink -------------------------------------------------------------
    def write_line(self, text: str) -> None:
        """Lệnh lẻ (jog, $X, $H, query...): ESP gửi ngay sau kho, `ok` thật của MKS đi ngược lên như USB."""
        self._send({"t": "line", "s": text.strip()})

    def write_realtime(self, data: bytes) -> None:
        for byte in data:
            if byte == STATUS_QUERY:
                continue                          # ESP tự hỏi `?` tại chỗ
            if byte == SOFT_RESET:
                self._clear_job()                 # ESP xóa kho khi nhận Ctrl-X
            self._send({"t": "rt", "c": byte})

    # --- tác vụ (MachineService gọi nếu link có các hàm này) -----------------------------------
    def begin_job(self) -> None:
        self._clear_job()
        self._send({"t": "begin"})

    def write_job_line(self, line: str) -> None:
        """Không chặn (được gọi khi MachineService đang giữ khóa). `ok` phát ngay nếu cửa sổ còn chỗ."""
        with self._lock:
            if self._pending or self._sent - self._done >= self._window:
                self._pending.append(line)
                return
            self._admit(line)
            self._wake.notify_all()
        self._emit("ok")

    def drop_job_queue(self) -> None:
        """Hủy tác vụ: bỏ dòng chưa gửi, bảo ESP xóa kho (dòng đã nằm trong MKS vẫn chạy nốt như USB)."""
        self._clear_job()
        self._send({"t": "abort"})

    @property
    def job_executed(self) -> int:
        with self._lock:
            return self._done

    @property
    def backlog(self) -> int:
        """Dòng tác vụ chưa chạy xong (máy chủ + ESP). > 0 thì máy vẫn đang vẽ dù MKS tạm Idle."""
        with self._lock:
            return len(self._pending) + self._sent - self._done

    # --- nội bộ ---------------------------------------------------------------
    def _admit(self, line: str) -> None:            # giữ self._lock
        if not self._outbox:
            self._first_out = self._sent + 1
        self._outbox.append(line)
        self._sent += 1

    def _clear_job(self) -> None:
        with self._lock:
            self._pending.clear()
            self._outbox.clear()
            self._sent = self._done = 0
            self._first_out = 1

    def _loop(self) -> None:
        while not self._stop.is_set():
            oks = 0
            with self._wake:
                self._wake.wait(FLUSH_S)
                while self._pending and self._sent - self._done < self._window:
                    self._admit(self._pending.popleft())
                    oks += 1
                batch, first = self._outbox[:CHUNK_LINES], self._first_out
                del self._outbox[:CHUNK_LINES]
                self._first_out += len(batch)
            now = time.monotonic()
            try:
                if batch:
                    self._send({"t": "job", "first": first, "lines": batch})
                elif self._session is not None and now - self._last_ping >= PING_S:
                    self._send({"t": "ping"})
                    self._last_ping = now
            except LinkError:
                return
            for _ in range(oks):                    # dòng vừa vào cửa sổ: trả `ok` cho JobRunner
                self._emit("ok")
            if now - self._last_rx > LINK_SILENT_S:
                self._lost(f"ESP32-S3: no message for {LINK_SILENT_S:g} s (network lost?)")
                return

    def _on_device(self, msg: dict) -> None:
        self._last_rx = time.monotonic()
        kind = msg.get("t")
        if kind == "rx":
            text = str(msg.get("s", "")).strip("\r\n")
            if text.strip():
                self._emit(text)
        elif kind == "ack":
            with self._wake:
                # Kẹp theo số dòng đã gửi: ack muộn của tác vụ cũ (ESP chưa xóa đếm) không được làm _done vượt _sent.
                self._done = max(self._done, min(int(msg.get("done", 0)), self._sent))
                self._wake.notify_all()
        elif kind == "err":
            text = str(msg.get("s", "error"))
            try:
                code = int(text.split(":", 1)[1])
            except (IndexError, ValueError):
                code = -1
            line_no = int(msg.get("n", 0))
            with self._lock:
                self._done = max(self._done, line_no - 1)   # mọi dòng trước dòng lỗi đã chạy
            callback = self.on_job_error
            if callback is not None:
                callback(line_no, code, text)    # TRƯỚC khi xóa đếm: điểm dừng cần job_executed
            self._clear_job()
            # Ghi nhật ký dạng [MSG:], KHÔNG phát dòng `error:` trần: dòng đó sẽ bị tính nhầm là trả lời
            # của một lệnh lẻ đang chờ (MachineService._pending_acks).
            self._emit(f"[MSG:ESP: job line {line_no} rejected: {text}]")
