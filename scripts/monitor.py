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


def nonnegative_setting(name, default):
    try:
        value = int(os.getenv(name, ""))
    except ValueError:
        return default
    return value if value >= 0 else default


def disk_warning_mb():
    # Keep a buffer for media processing before the upload guard takes effect.
    floor = nonnegative_setting("DISK_MIN_FREE_MB", 256)
    requested = nonnegative_setting("MONITOR_DISK_WARN_MB", 384)
    return max(requested, floor + 128)


def storage_problem(data):
    """Return a safe diagnostic for /ready, whose top-level ok excludes disk."""
    checks = data.get("checks")
    free = data.get("disk_free_mb")
    if type(free) is not int or free < 0:
        return "Не вдалося визначити вільне місце для завантажень."
    if not isinstance(checks, dict) or checks.get("disk") not in ("ok", "low"):
        return f"Стан диска невідомий. Вільно {free} МБ."
    if checks["disk"] == "low":
        return f"Сервер повідомляє про брак місця. Вільно {free} МБ. Перевірте завантаження."
    threshold = disk_warning_mb()
    if free < threshold:
        return f"Залишилося {free} МБ на томі. Поріг попередження {threshold} МБ. Перевірте запас місця."
    return None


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
    slow_ms = nonnegative_setting("MONITOR_SLOW_MS", 2000)
    problems = []
    for path in ("/health", "/ready"):
        status, data, ms, err = fetch(base, path)
        if status != 200 or not isinstance(data, dict) or data.get("ok") is not True:
            problems.append(f"{path}: status={status} {err}".strip())
            continue
        if ms > slow_ms:
            problems.append(f"{path}: повільно, {ms} мс")
        if path == "/ready":
            problem = storage_problem(data)
            if problem:
                problems.append(problem)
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
