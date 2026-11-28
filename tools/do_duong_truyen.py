r"""Đo đường truyền: tới mạch (USB / Wi-Fi telnet / máy giả) hoặc tới máy chủ qua tên miền (Cloudflare).

Chỉ gửi lệnh ĐỌC: `$G` (hỏi chế độ G-code, mạch trả `[GC:...]` rồi `ok`) và `?` (hỏi trạng thái, trả `<...>`).
Không lệnh nào làm máy chuyển động.

Chạy từ thư mục gốc dự án (Windows):
  backend\.venv\Scripts\python tools\do_duong_truyen.py --sim                 thử công cụ, không cần mạch
  backend\.venv\Scripts\python tools\do_duong_truyen.py --port COM5           USB (TẮT phần mềm trước: một cổng COM chỉ một chương trình mở được)
  backend\.venv\Scripts\python tools\do_duong_truyen.py --host 192.168.1.50   Wi-Fi telnet trong mạng nhà
  backend\.venv\Scripts\python tools\do_duong_truyen.py --url https://plotter.tenmien.com
                                                      chặng Cloudflare: máy này -> máy chủ (GET /api/status, không cần mạch)
Thêm `-n 1000` để đo nhiều lần hơn (mặc định 500 với mạch, 50 với --url).

In ra: số lần, thời gian đi-về giữa / 95 % / lâu nhất (ms), số lệnh mỗi giây, số lần hỏng (quá hạn).
"""
from __future__ import annotations

import argparse
import http.client
import math
import queue
import statistics
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.links.base import BaseLink  # noqa: E402

WAIT_S = 2.0                 # chờ một câu trả lời tối đa 2 s; quá thì tính là hỏng (mạch trả `ok` trong vài ms)
DRAIN_S = 0.3                # sau khi mở kết nối, bỏ lời chào / dòng cũ trong 0,3 s trước khi đo
USER_AGENT = "do-duong-truyen/1"


def stats(samples_s: list[float]) -> dict:
    """Giữa / 95 % / lâu nhất, đơn vị ms. Rỗng thì trả None cho mọi số."""
    if not samples_s:
        return {"n": 0, "median_ms": None, "p95_ms": None, "max_ms": None}
    ordered = sorted(samples_s)
    p95 = ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)]
    return {"n": len(ordered), "median_ms": statistics.median(ordered) * 1000,
            "p95_ms": p95 * 1000, "max_ms": ordered[-1] * 1000}


def _wait_line(lines: "queue.Queue[str]", accept, deadline: float) -> bool:
    while True:
        left = deadline - time.perf_counter()
        if left <= 0:
            return False
        try:
            line = lines.get(timeout=left)
        except queue.Empty:
            return False
        if accept(line):
            return True


def measure_link(link: BaseLink, n: int, wait_s: float = WAIT_S) -> dict:
    """Đo trên một kết nối ĐÃ MỞ: n lần `$G` (chờ `ok` / `error`) rồi n lần `?` (chờ `<...>`)."""
    lines: "queue.Queue[str]" = queue.Queue()
    link.add_listener(lambda line: lines.put(line.strip()))

    def drain() -> None:                      # bỏ dòng cũ (lời chào, báo cáo tự gửi) để không tính nhầm câu trả lời
        while True:
            try:
                lines.get_nowait()
            except queue.Empty:
                return

    time.sleep(DRAIN_S)

    def run(send, accept) -> dict:
        samples, fails = [], 0
        t_all = time.perf_counter()
        for _ in range(n):
            drain()
            t0 = time.perf_counter()
            send()
            if _wait_line(lines, accept, t0 + wait_s):
                samples.append(time.perf_counter() - t0)
            else:
                fails += 1
        elapsed = time.perf_counter() - t_all
        out = stats(samples)
        out.update(fails=fails, per_s=(len(samples) / elapsed) if elapsed > 0 else None)
        return out

    gcode = run(lambda: link.write_line("$G"), lambda l: l == "ok" or l.startswith("error"))
    status = run(lambda: link.write_realtime(b"?"), lambda l: l.startswith("<"))
    return {"$G": gcode, "?": status}


def measure_url(base_url: str, n: int, wait_s: float = WAIT_S) -> dict:
    """GET <base>/api/status n lần trên MỘT kết nối giữ mở (như trình duyệt). Lần đầu (mở kết nối + TLS) tính riêng."""
    parts = urlsplit(base_url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(f"địa chỉ phải dạng http(s)://tên-miền: {base_url!r}")
    cls = http.client.HTTPSConnection if parts.scheme == "https" else http.client.HTTPConnection
    path = parts.path.rstrip("/") + "/api/status"
    conn, first_s, samples, fails, reconnects = None, None, [], 0, 0
    t_all = time.perf_counter()
    for i in range(n):
        t0 = time.perf_counter()
        try:
            if conn is None:
                conn = cls(parts.hostname, parts.port, timeout=wait_s)
                if i > 0:
                    reconnects += 1
            conn.request("GET", path, headers={"User-Agent": USER_AGENT, "Connection": "keep-alive"})
            resp = conn.getresponse()
            resp.read()
            if resp.status != 200:
                raise OSError(f"HTTP {resp.status}")
        except (OSError, http.client.HTTPException):
            fails += 1
            if conn is not None:
                conn.close()
            conn = None
            continue
        dt = time.perf_counter() - t0
        if first_s is None and i == 0:
            first_s = dt
        else:
            samples.append(dt)
    if conn is not None:
        conn.close()
    elapsed = time.perf_counter() - t_all
    out = stats(samples)
    out.update(fails=fails, reconnects=reconnects, first_ms=None if first_s is None else first_s * 1000,
               per_s=(len(samples) / elapsed) if elapsed > 0 else None)
    return out


def _fmt(x, unit="") -> str:
    return "-" if x is None else f"{x:.1f}{unit}"


def report(title: str, r: dict) -> str:
    rows = [f"{title}: {r['n']} lần đạt, hỏng {r['fails']}",
            f"  đi-về  giữa {_fmt(r['median_ms'], ' ms')}  95% {_fmt(r['p95_ms'], ' ms')}  lâu nhất {_fmt(r['max_ms'], ' ms')}",
            f"  {_fmt(r['per_s'])} lần/giây"]
    if "first_ms" in r:
        rows.append(f"  lần đầu (mở kết nối + TLS) {_fmt(r['first_ms'], ' ms')}, mở lại giữa chừng {r['reconnects']} lần")
    return "\n".join(rows)


def open_link(args) -> BaseLink:
    if args.sim:
        from app.links.sim_link import SimLink
        link = SimLink()
    elif args.port:
        from app.links.serial_link import SerialLink
        link = SerialLink(args.port, args.baud)
    else:
        from app.links.telnet_link import TelnetLink
        link = TelnetLink(args.host, args.tcp_port)
    link.open()
    return link


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Đo đường truyền (chỉ lệnh đọc).")
    where = ap.add_mutually_exclusive_group(required=True)
    where.add_argument("--sim", action="store_true", help="máy giả trong máy này")
    where.add_argument("--port", help="cổng USB, vd COM5")
    where.add_argument("--host", help="IP của mạch trong mạng Wi-Fi")
    where.add_argument("--url", help="địa chỉ web của máy chủ, vd https://plotter.tenmien.com")
    ap.add_argument("-n", type=int, default=None, help="số lần đo mỗi loại")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--tcp-port", type=int, default=23)
    args = ap.parse_args(argv)

    if args.url:
        n = args.n or 50
        print(report(f"GET /api/status qua {args.url}", measure_url(args.url, n)))
        return 0

    n = args.n or 500
    link = open_link(args)
    try:
        r = measure_link(link, n)
    finally:
        link.close()
    where_txt = "máy giả" if args.sim else (f"USB {args.port}" if args.port else f"telnet {args.host}:{args.tcp_port}")
    print(report(f"$G qua {where_txt}", r["$G"]))
    print(report(f"? qua {where_txt}", r["?"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
