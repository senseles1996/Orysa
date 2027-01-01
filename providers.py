"""Провайдери масштабу Orysa: підготовка без сервера й витрат.

Своє: 3D-людина, скіни, маркетплейс, стрічка.
Готове: доставка відео (Bunny), оригінали (R2), live (LiveKit).
Без env усе чесно вимкнено — локальний режим працює як раніше.
Секрети сюди не пишемо й назовні не віддаємо.
"""
from __future__ import annotations

import os
import re

import managed_turn
import media_bucket
import studio_films


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def video_provider(upload_dir=None) -> dict:
    """Bunny Stream для доставки, R2 для оригіналів (SCALE.md)."""
    if media_bucket.enabled_for_new():
        verified = studio_films.recently_verified(upload_dir)
        return {"delivery": "app", "originals": "railway-bucket", "ready": verified,
                "verification": "studio-archive" if verified else "pending"}
    bunny = bool(_env("BUNNY_STREAM_LIBRARY_ID")
                 and _env("BUNNY_STREAM_API_KEY"))
    r2 = bool(_env("R2_ACCOUNT_ID") and _env("R2_ACCESS_KEY_ID")
              and _env("R2_SECRET_ACCESS_KEY"))
    return {"delivery": "bunny" if bunny else "local",
            "originals": "r2" if r2 else "local",
            "ready": bunny and r2}


def turn_config() -> tuple[list[str], bytes] | None:
    """Accept a bounded list of coturn host URLs, never embedded credentials."""
    urls = [url.strip() for url in _env("TURN_URL").split(",")]
    secret = _env("TURN_SHARED_SECRET").encode("utf-8")
    if len(secret) < 32 or len(urls) > 4:
        return None
    for url in urls:
        match = re.fullmatch(
            r"(turns?):([A-Za-z0-9.-]{1,253})(?::([0-9]{1,5}))?"
            r"(?:[?]transport=(tcp|udp))?", url)
        if not match:
            return None
        scheme, host, port, transport = match.groups()
        if (any(not part or len(part) > 63 or part.startswith("-") or part.endswith("-")
                for part in host.split("."))
                or (port and not 1 <= int(port) <= 65535)
                or (scheme == "turns" and transport == "udp")):
            return None
    return urls, secret


def live_provider() -> dict:
    """LiveKit SFU для групових дзвінків/ефірів; mesh — фолбек."""
    ready = bool(_env("LIVEKIT_URL") and _env("LIVEKIT_API_KEY")
                 and _env("LIVEKIT_API_SECRET"))
    return {"transport": "livekit" if ready else "mesh",
            "ready": ready,
            "turn": turn_config() is not None or managed_turn.config() is not None}


def database_provider() -> dict:
    """SQLite зараз; Postgres лише за тригерами масштабу (DEPLOY.md)."""
    url = _env("DATABASE_URL")
    return {"engine": "postgres" if url.startswith(
        ("postgres://", "postgresql://")) else "sqlite",
        "ready": bool(url)}


def provider_status(upload_dir=None) -> dict:
    """Статус для /ready й власника: без секретів, лише готовність."""
    return {"video": video_provider(upload_dir), "live": live_provider(),
            "database": database_provider()}
