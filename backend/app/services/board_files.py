"""Bộ nhớ tệp (LocalFS, flash) của mạch MKS: xem, tải về, nạp, xóa — như trình quản lý tệp của WebUI.

Đi qua máy chủ web của CHÍNH mạch (FluidNC 4.1.1, `WebUI/WebUIServer.cpp`), giống WebUI:
  GET  http://<mạch>/files?path=/                         -> JSON danh sách + Total / Used (dòng 386, 140–175)
  GET  http://<mạch>/<tệp>                                -> tải về nguyên tệp (handle_not_found -> myStreamFile, 691–709)
  POST http://<mạch>/files  (multipart, như WebUI)        -> nạp; ghi đè tại chỗ (1407–1423)
  GET  http://<mạch>/files?action=delete&filename=..&path=/
Vì vậy mạch phải đang có Wi-Fi: chế độ Wi-Fi dùng địa chỉ đang nối; chế độ USB hỏi `$System/IP`.
Chế độ sim: dùng kho tệp của máy giả (SimLink.fs_*), không có mạng.

Chạy tệp KHÔNG ở đây: giao diện gửi `$LocalFS/Run=/<tệp>` qua /api/command để giữ nguyên khóa chuyển động.
Ghi / xóa bị chặn khi máy đang chạy: ghi flash của ESP32 làm khựng xung bước.
"""
from __future__ import annotations

import json
import re
import uuid
from urllib import error as urlerror
from urllib import request as urlrequest
from urllib.parse import quote, urlencode

from . import machine_config
from .machine import ServiceError

HTTP_TIMEOUT_S = 10.0           # danh sách / xóa / tải về: mạch trả trong < 1 s khi Wi-Fi tốt
UPLOAD_TIMEOUT_S = 60.0         # nạp ~123 KB (WebUI) qua Wi-Fi yếu
MAX_UPLOAD_BYTES = 192 * 1024   # cả bộ nhớ tệp của mạch bản 4 MB là 192 KB (docs/07 mục 11.2)
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")    # chỉ thư mục gốc, không dấu cách, không "/"
IP_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")
SIZE_RE = re.compile(r"^\s*([\d.]+)\s*(B|KB|MB|GB)\s*$", re.IGNORECASE)
_UNITS = {"B": 1, "KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3}
BUSY_JOB_STATES = ("running", "finishing")
BUSY_MACHINE_STATES = ("Run", "Jog", "Home", "Hold")
USER_AGENT = "ExtruXY-board-files/1"


class BoardFilesError(Exception):
    def __init__(self, code: str, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def check_name(name: str) -> str:
    name = (name or "").strip().lstrip("/")
    if not NAME_RE.match(name):
        raise BoardFilesError("bad_name", "Tên tệp chỉ gồm chữ, số, . _ - (tối đa 64 ký tự, không dấu cách).")
    return name


def parse_size(text) -> int | None:
    """'192.00 KB' -> 196608. Số nguyên thì giữ. Không đọc được -> None."""
    if isinstance(text, (int, float)):
        return int(text)
    m = SIZE_RE.match(str(text or ""))
    return int(float(m.group(1)) * _UNITS[m.group(2).upper()]) if m else None


# --- mạch ở đâu -----------------------------------------------------------------
def _board_host(svc) -> str:
    info = svc.connection_info()
    if not info["connected"]:
        raise BoardFilesError("not_connected", "Chưa nối mạch.", 409)
    if info["mode"] == "wifi" and info.get("host"):
        return info["host"]
    for line in svc.query("$System/IP"):            # chế độ USB: mạch in IP trần (WifiConfig.cpp:140-142)
        m = IP_RE.search(line)
        if m and m.group(1) != "0.0.0.0":
            return m.group(1)
    raise BoardFilesError("board_no_wifi", "Mạch chưa có Wi-Fi nên không đọc được bộ nhớ tệp. Bật Wi-Fi của mạch rồi thử lại.", 409)


def _http(url: str, data: bytes | None = None, headers: dict | None = None, timeout: float = HTTP_TIMEOUT_S) -> bytes:
    req = urlrequest.Request(url, data=data, headers={"User-Agent": USER_AGENT, **(headers or {})},
                             method="POST" if data is not None else "GET")
    try:
        with urlrequest.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urlerror.HTTPError as exc:
        if exc.code == 404:
            raise BoardFilesError("not_found", "Mạch không có tệp này.", 404) from exc
        raise BoardFilesError("board_http_error", f"Mạch trả lỗi HTTP {exc.code}.", 502) from exc
    except (urlerror.URLError, TimeoutError, OSError) as exc:
        raise BoardFilesError("board_unreachable", "Không gọi được máy chủ web của mạch (Wi-Fi?).", 502) from exc


def _listing(raw: bytes, host: str) -> dict:
    try:
        data = json.loads(raw.decode("utf-8", "replace"))
    except ValueError as exc:
        raise BoardFilesError("board_bad_reply", "Mạch trả danh sách tệp không đọc được.", 502) from exc
    status = str(data.get("status", "Ok"))
    if status.lower() not in ("ok", ""):
        raise BoardFilesError("board_refused", f"Mạch báo: {status}", 409)
    files = [{"name": f.get("name", ""), "size": int(f.get("size", -1))}
             for f in data.get("files", []) if isinstance(f, dict) and int(f.get("size", -1)) >= 0]
    total, used = parse_size(data.get("total")), parse_size(data.get("used"))
    return {"source": host, "files": sorted(files, key=lambda f: f["name"].lower()),
            "total": total, "used": used, "occupation": data.get("occupation")}


def _sim_listing(sim) -> dict:
    info = sim.fs_list()
    pct = round(info["used"] * 100 / info["total"]) if info["total"] else None
    return {"source": "sim", "files": sorted(info["files"], key=lambda f: f["name"].lower()),
            "total": info["total"], "used": info["used"], "occupation": pct}


def _require_idle(svc) -> None:
    snap = svc.snapshot()
    job = (snap.get("job") or {}).get("state")
    state = (snap.get("machine") or {}).get("state")
    if job in BUSY_JOB_STATES or snap.get("stopping") or state in BUSY_MACHINE_STATES:
        raise BoardFilesError("machine_busy", "Máy đang chạy: chỉ ghi / xóa tệp khi máy đứng yên.", 409)


# --- việc --------------------------------------------------------------------------
def list_files(svc) -> dict:
    sim = svc.sim_link()
    if sim is not None:
        return _sim_listing(sim)
    host = _board_host(svc)
    return _listing(_http(f"http://{host}/files?path=%2F"), host)


def read_file(svc, name: str) -> bytes:
    name = check_name(name)
    sim = svc.sim_link()
    if sim is not None:
        data = sim.fs_read(name)
        if data is None:
            raise BoardFilesError("not_found", "Mạch không có tệp này.", 404)
        return data
    return _http(f"http://{_board_host(svc)}/{quote(name)}")


def _multipart(name: str, data: bytes) -> tuple[bytes, str]:
    """Đúng dạng WebUI gửi (filetransport.js fileUpload): path, '<path><tên>S' = cỡ, 'myfile[]' = tệp."""
    boundary = "----extruxy" + uuid.uuid4().hex
    path = "/"
    parts = []
    for field, value in (("path", path), (f"{path}{name}S", str(len(data)))):
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"\r\n\r\n{value}\r\n'.encode())
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="myfile[]"; filename="{path}{name}"\r\n'
                 f"Content-Type: application/octet-stream\r\n\r\n".encode() + data + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def write_file(svc, name: str, data: bytes) -> dict:
    name = check_name(name)
    if not data:
        raise BoardFilesError("empty_file", "Tệp rỗng.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise BoardFilesError("too_large", "Tệp lớn hơn cả bộ nhớ tệp của mạch (192 KB).", 413)
    _require_idle(svc)
    sim = svc.sim_link()
    if sim is not None:
        if not sim.fs_write(name, data):
            raise BoardFilesError("no_space", "Mạch không đủ chỗ trống.", 507)
        return _sim_listing(sim)
    host = _board_host(svc)
    body, ctype = _multipart(name, data)
    listing = _listing(_http(f"http://{host}/files", body, {"Content-Type": ctype}, UPLOAD_TIMEOUT_S), host)
    if not any(f["name"] == name and f["size"] == len(data) for f in listing["files"]):
        raise BoardFilesError("upload_failed", "Mạch không nhận đủ tệp (thiếu chỗ trống hoặc đứt mạng).", 502)
    return listing


def _active_config(svc) -> str | None:
    try:
        return machine_config.config_filename(svc)
    except (machine_config.ConfigError, ServiceError):
        return None


def delete_file(svc, name: str) -> dict:
    name = check_name(name)
    _require_idle(svc)
    active = _active_config(svc)
    if active and active.lower() == name.lower():
        raise BoardFilesError("active_config", "Đây là tệp cấu hình mạch đang dùng: xóa thì mạch khởi động không có cấu hình.", 409)
    sim = svc.sim_link()
    if sim is not None:
        if not sim.fs_delete(name):
            raise BoardFilesError("not_found", "Mạch không có tệp này.", 404)
        return _sim_listing(sim)
    host = _board_host(svc)
    query = urlencode({"action": "delete", "filename": name, "path": "/"})
    listing = _listing(_http(f"http://{host}/files?{query}"), host)
    if any(f["name"] == name for f in listing["files"]):
        raise BoardFilesError("delete_failed", "Mạch chưa xóa được tệp.", 502)
    return listing
