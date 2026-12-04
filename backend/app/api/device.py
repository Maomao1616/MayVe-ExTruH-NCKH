"""Đường WebSocket cho thiết bị cầu nối ESP32-S3 (gói 5a, worklogs/P01-esp32-s3-cau-noi-27-11.md mục 3.1).

ESP gọi vào  wss://<tên miền>/api/device/ws  (qua Cloudflare, cùng tên miền với giao diện) và gửi tin đầu tiên
{"t": "hello", "id": ..., "key": ..., "ver": ..., "store": ...}. Chìa khóa so với dòng đầu của data/esp_key.txt
(bí mật riêng từng máy, không lên Git; cùng chuỗi nạp vào firmware/esp/bi_mat.h). Không có tệp chìa khóa thì từ chối mọi thiết bị.

WebSocket KHÔNG đi qua middleware "http" của main.py (Host / Origin / phiên quản lý): route này tự xác thực bằng chìa
khóa, không dùng cookie quản lý, và không mở gì cho khách. Mỗi lúc chỉ một ESP (phiên mới thay phiên cũ).
Nối ESP xong vẫn phải chọn "ESP32-S3" ở Cài đặt → Kết nối (MachineService.connect(mode="esp")) mới dùng.
"""
from __future__ import annotations

import asyncio
import json
import logging
import secrets
import time

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from .. import paths
from ..links.esp_link import HUB, DeviceSession

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api")

KEY_FILE = "esp_key.txt"     # data/esp_key.txt: một dòng, chuỗi ngẫu nhiên >= 16 ký tự
KEY_MIN_LEN = 16
HELLO_TIMEOUT_S = 5.0        # ESP phải chào trong 5 s sau khi mở kết nối
CLOSE_BAD_KEY = 4401         # mã đóng riêng (4000-4999 dành cho ứng dụng): sai / thiếu chìa khóa


def device_key() -> str | None:
    try:
        text = paths.data_file(KEY_FILE).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    key = (text.strip().splitlines() or [""])[0].strip()
    return key if len(key) >= KEY_MIN_LEN else None


def key_ok(given: object) -> bool:
    key = device_key()
    return key is not None and isinstance(given, str) and secrets.compare_digest(given.encode(), key.encode())


@router.websocket("/device/ws")
async def device_ws(ws: WebSocket) -> None:
    await ws.accept()
    try:
        hello = json.loads(await asyncio.wait_for(ws.receive_text(), HELLO_TIMEOUT_S))
    except (asyncio.TimeoutError, ValueError, WebSocketDisconnect):
        await _close(ws, CLOSE_BAD_KEY)
        return
    if not isinstance(hello, dict) or hello.get("t") != "hello" or not key_ok(hello.get("key")):
        await _close(ws, CLOSE_BAD_KEY)
        return

    loop = asyncio.get_running_loop()
    outbox: asyncio.Queue[str] = asyncio.Queue()

    def send(msg: dict) -> None:          # gọi từ luồng bất kỳ; giữ đúng thứ tự tin
        loop.call_soon_threadsafe(outbox.put_nowait, json.dumps(msg, separators=(",", ":")))

    public = {k: hello.get(k) for k in ("id", "ver", "store")}   # không giữ chìa khóa trong bộ nhớ phiên
    session = DeviceSession(send, public)
    HUB.attach(session)
    # 29/11: ghi mốc nối / rớt (ra data\server-loi.txt qua launcher) để đối chiếu log ESP `[ws] disconnected`.
    log.warning("%s ESP connected", time.strftime("%H:%M:%S"))
    close_code = None
    writer = asyncio.create_task(_writer(ws, outbox))
    try:
        await ws.send_text(json.dumps({"t": "welcome"}))
        while True:
            try:
                msg = json.loads(await ws.receive_text())
            except ValueError:
                continue                   # tin hỏng: bỏ qua, không cắt kết nối
            if isinstance(msg, dict):
                HUB.on_message(session, msg)
    except WebSocketDisconnect as exc:
        close_code = exc.code
    finally:
        writer.cancel()
        HUB.detach(session)
        log.warning("%s ESP disconnected code=%s", time.strftime("%H:%M:%S"), close_code)


async def _writer(ws: WebSocket, outbox: asyncio.Queue) -> None:
    try:
        while True:
            await ws.send_text(await outbox.get())
    except (WebSocketDisconnect, RuntimeError, asyncio.CancelledError):
        pass


async def _close(ws: WebSocket, code: int) -> None:
    try:
        await ws.close(code=code)
    except (RuntimeError, WebSocketDisconnect):    # ESP đã tự đóng trước khi chào xong (29/11: traceback trong server-loi.txt)
        pass


@router.get("/device")
def device_info() -> dict:
    """Quản lý xem ESP có đang nối không (Cài đặt → Kết nối). Không trả chìa khóa."""
    return {"connected": HUB.session is not None, "device": HUB.info(),
            "key_set": device_key() is not None}
