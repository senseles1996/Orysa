#!/usr/bin/env python3
"""Навантажувальний тест комунікаційних ендпоінтів Orysa (лише stdlib).

Імітує N одночасних клієнтів, що тримають keep-alive з'єднання й ходять на
ендпоінти, які навантажує дзвінок/ефір: /api/poll (бейджі + вхідні дзвінки),
/health та чат ефіру. Один сесійний cookie на всіх: вартість запиту та сама,
але кеші БД «теплі» — це оптимістична оцінка.

  python3 scripts/loadtest_comms.py --base http://127.0.0.1:8080 \\
      --clients 1000 --duration 30 --interval 5 --path /api/poll

--interval 5   як справжній клієнт (опитування раз на 5 с);
--interval 0   стрес: максимальна пропускна здатність.
Реєстрація тестового користувача: --register (потрібен дозвіл власника для
чужих серверів; не запускайте проти production без погодження).
"""
import argparse
import asyncio
import json
import random
import statistics
import time
import urllib.parse
import urllib.request


def register(base: str) -> str:
    name = "load" + str(random.randrange(10**9))
    data = urllib.parse.urlencode({
        "username": name, "display_name": name, "password": "loadtest-pass-1",
        "date_of_birth": "1990-01-01", "rules_accepted": "1"}).encode()

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    opener = urllib.request.build_opener(NoRedirect)
    try:
        opener.open(urllib.request.Request(base + "/register", data=data))
    except urllib.error.HTTPError as exc:
        cookies = exc.headers.get_all("Set-Cookie") or []
        if exc.code == 303 and cookies:
            return "; ".join(c.split(";")[0] for c in cookies)
        raise SystemExit(f"register failed: {exc.code}")
    raise SystemExit("register failed: no redirect")


async def one_request(reader, writer, host, path, cookie):
    writer.write((f"GET {path} HTTP/1.1\r\nHost: {host}\r\nCookie: {cookie}\r\n"
                  "Accept: application/json\r\n\r\n").encode())
    await writer.drain()
    head = await reader.readuntil(b"\r\n\r\n")
    status = int(head.split(b" ", 2)[1])
    length = 0
    for line in head.split(b"\r\n"):
        if line.lower().startswith(b"content-length:"):
            length = int(line.split(b":")[1])
    if length:
        await reader.readexactly(length)
    return status


async def client(idx, args, stats, stop_at, host, port):
    await asyncio.sleep(random.random() * min(args.interval or 1, 5))  # розсинхрон
    reader = writer = None
    while time.monotonic() < stop_at:
        started = time.monotonic()
        try:
            if writer is None:
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(host, port), 10)
            status = await asyncio.wait_for(
                one_request(reader, writer, host, args.path, args.cookie), 15)
            ms = (time.monotonic() - started) * 1000
            stats["lat"].append(ms)
            if status != 200:
                stats["errors"][status] = stats["errors"].get(status, 0) + 1
        except Exception as exc:  # таймаут, розрив, refused
            key = type(exc).__name__
            stats["errors"][key] = stats["errors"].get(key, 0) + 1
            if writer:
                writer.close()
            reader = writer = None
        if args.interval:
            await asyncio.sleep(max(0, args.interval - (time.monotonic() - started)))
    if writer:
        writer.close()


def percentile(values, p):
    if not values:
        return None
    values = sorted(values)
    return round(values[min(len(values) - 1, int(len(values) * p / 100))], 1)


async def run(args):
    url = urllib.parse.urlparse(args.base)
    host, port = url.hostname, url.port or (443 if url.scheme == "https" else 80)
    if url.scheme == "https":
        raise SystemExit("лише http: для https запускайте проти локального/приватного адресу")
    stats = {"lat": [], "errors": {}}
    stop_at = time.monotonic() + args.duration
    began = time.monotonic()
    await asyncio.gather(*(client(i, args, stats, stop_at, host, port)
                           for i in range(args.clients)))
    elapsed = time.monotonic() - began
    lat = stats["lat"]
    result = {
        "clients": args.clients, "path": args.path, "interval_s": args.interval,
        "seconds": round(elapsed, 1), "requests": len(lat),
        "rps": round(len(lat) / elapsed, 1),
        "p50_ms": percentile(lat, 50), "p95_ms": percentile(lat, 95),
        "p99_ms": percentile(lat, 99),
        "mean_ms": round(statistics.fmean(lat), 1) if lat else None,
        "errors": stats["errors"],
    }
    print(json.dumps(result, ensure_ascii=False))
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8080")
    ap.add_argument("--clients", type=int, default=100)
    ap.add_argument("--duration", type=float, default=20)
    ap.add_argument("--interval", type=float, default=5)
    ap.add_argument("--path", default="/api/poll")
    ap.add_argument("--cookie", default="")
    ap.add_argument("--register", action="store_true")
    args = ap.parse_args()
    if args.register:
        args.cookie = register(args.base)
    if args.path != "/health" and not args.cookie:
        raise SystemExit("потрібен --cookie або --register для цього шляху")
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
