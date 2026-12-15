"""Провайдери масштабу Orysa: підготовка без сервера й витрат.

Своє: 3D-людина, скіни, маркетплейс, стрічка.
Готове: доставка відео (Bunny), оригінали (R2), live (LiveKit).
Без env усе чесно вимкнено — локальний режим працює як раніше.
Секрети сюди не пишемо й назовні не віддаємо.
"""
from __future__ import annotations

import os


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def video_provider() -> dict:
    """Bunny Stream для доставки, R2 для оригіналів (SCALE.md)."""
    bunny = bool(_env("BUNNY_STREAM_LIBRARY_ID")
                 and _env("BUNNY_STREAM_API_KEY"))
    r2 = bool(_env("R2_ACCOUNT_ID") and _env("R2_ACCESS_KEY_ID")
              and _env("R2_SECRET_ACCESS_KEY"))
    return {"delivery": "bunny" if bunny else "local",
            "originals": "r2" if r2 else "local",
            "ready": bunny and r2}


def live_provider() -> dict:
    """LiveKit SFU для групових дзвінків/ефірів; mesh — фолбек."""
    ready = bool(_env("LIVEKIT_URL") and _env("LIVEKIT_API_KEY")
                 and _env("LIVEKIT_API_SECRET"))
    return {"transport": "livekit" if ready else "mesh",
            "ready": ready,
            "turn": bool(_env("TURN_URL"))}


def database_provider() -> dict:
    """SQLite зараз; Postgres лише за тригерами масштабу (DEPLOY.md)."""
    url = _env("DATABASE_URL")
    return {"engine": "postgres" if url.startswith(
        ("postgres://", "postgresql://")) else "sqlite",
        "ready": bool(url)}


def provider_status() -> dict:
    """Статус для /ready й власника: без секретів, лише готовність."""
    return {"video": video_provider(), "live": live_provider(),
            "database": database_provider()}
