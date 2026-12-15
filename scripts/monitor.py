"""Зовнішній моніторинг Orysa: /health, /ready, вільний диск тому.

Запуск: ORYSA_BASE_URL=https://... python3 scripts/monitor.py
Код виходу 0 — усе гаразд, 1 — проблема (годиться для cron/GitHub Actions).
Лише стандартна бібліотека, жодних платних сервісів.
"""
import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

DISK_WARN_MB = int(os.getenv("MONITOR_DISK_WARN_MB", "200"))
SLOW_MS = int(os.getenv("MONITOR_SLOW_MS", "2000"))


def fetch(base: str, path: str):
    started = time.monotonic()
    try:
        with urlopen(base + path, timeout=10) as resp:
            status, raw = resp.status, resp.read()
    except HTTPError as exc:
        status, raw = exc.code, exc.read()
    except (URLError, OSError) as exc:
        return None, None, 0, str(exc)
    ms = int((time.monotonic() - started) * 1000)
    try:
        data = json.loads(raw)
    except ValueError:
        data = None
    return status, data, ms, ""


def check(base: str) -> list[str]:
    problems = []
    for path in ("/health", "/ready"):
        status, data, ms, err = fetch(base, path)
        if status != 200 or not isinstance(data, dict) or data.get("ok") is not True:
            problems.append(f"{path}: status={status} {err}".strip())
            continue
        if ms > SLOW_MS:
            problems.append(f"{path}: повільно, {ms} мс")
        if path == "/ready":
            free = data.get("disk_free_mb")
            if data.get("checks", {}).get("disk") != "ok":
                problems.append(f"диск майже заповнений: {free} МБ вільно")
            elif isinstance(free, int) and free < DISK_WARN_MB:
                problems.append(f"мало місця на томі: {free} МБ вільно")
    return problems


def main() -> int:
    base = os.getenv("ORYSA_BASE_URL", "").rstrip("/")
    if not base:
        print("Задайте ORYSA_BASE_URL", file=sys.stderr)
        return 2
    problems = check(base)
    for line in problems:
        print("::error::" + line)
    if not problems:
        print("OK " + base)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
