#!/usr/bin/env python3
"""Orysa — MVP соціальної мережі на чистій стандартній бібліотеці Python.

Запуск:  python3 app.py
Змінні середовища:
    PORT            порт (типово 8000)
    HOST            адреса прив'язки (типово 0.0.0.0)
    DATABASE_PATH   шлях до SQLite-бази (типово ./social.db поруч із app.py)
    APP_NAME        назва мережі (типово Orysa) — єдине місце зміни назви
    APP_TAGLINE     теглайн під назвою
    COOKIE_SECURE   "1", щоб додавати прапорець Secure до cookie сесії (для HTTPS)
"""

from __future__ import annotations

import base64
import realtime
import gzip
import hashlib
import hmac
import html
import json
import os
import re
import secrets
import shutil
import signal
import sqlite3
import threading
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlencode, urlparse

import catalogs
import chat_spaces
import sealed_chat
import experiments
import migrations
import help_articles
import moderation
import i18n
import providers
import pricing
import reco
import runway
import model_studio
import webauthn

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"


_static_version_cache: tuple[float, str] = (0.0, "")


# Declare navigation before the first paint, even on a cold stylesheet cache.
# Only these exact bytes are allowed inline by the site CSP.
_NAV_CSS = "@view-transition{navigation:auto}"
_NAV_HASH = base64.b64encode(hashlib.sha256(_NAV_CSS.encode()).digest()).decode()

# Split UI assets by route. Only the shared navigation is loaded everywhere.
_TAB_MODULES = {
    "search": "clear-search", "people": "clear-search",
    "messages": "clear-chat", "chats": "clear-chat", "calls": "clear-chat",
    "model": "model-studio", "avatar": "clear-studio", "photo3d": "clear-studio",
    "marketplace": "clear-shop", "shop": "clear-shop",
    "settings": "clear-settings",
}
_TAB_FILES = tuple(f"{name}.{ext}" for name in
                   (*sorted(set(_TAB_MODULES.values())), "clear-feed", "clear-nav", "orysa-world", "orysa-ui", "sealed")
                   for ext in ("css", "js"))


def static_version() -> str:
    """Версія CSS/JS за mtime+розміром: новий деплой = новий URL,
    браузер не тримає застарілий файл із кешу. Кеш на 1 с: сторінка
    кличе це тричі, гарячий шлях не робить 12 stat на запит."""
    global _static_version_cache
    now = time.monotonic()
    if _static_version_cache[1] and now - _static_version_cache[0] < 1.0:
        return _static_version_cache[1]
    parts = []
    for name in ("styles.css", "app.js", "avatar3d.js", "face-morphs.js",
                 "world-profile.css", "world-profile.js", "world-closet.css",
                 "world-closet.js", "world-feed.css", "world-feed.js",
                 "world-loft.webp", "calls.js", "call-runway.js", "runway.css", "runway.js", "runway-3d.js", "model-export.js", "gesture.js", "portrait-scan.js", "mediapipe-face.js", "face-atlas.json", "pose-worker.js", "showroom.js", *_TAB_FILES):
        try:
            st = (STATIC_DIR / name).stat()
            parts.append(f"{st.st_mtime_ns:x}{st.st_size:x}")
        except OSError:
            parts.append("0")
    version = hashlib.sha256("-".join(parts).encode("ascii")).hexdigest()[:20]
    _static_version_cache = (now, version)
    return version


_media_probe_cache: dict[str, tuple[float, bool]] = {}


def _media_derived_exists(path: Path) -> bool:
    """Існування похідного медіа (постер/HLS) без stat на кожен рендер:
    _post_image питав is_file() до 3 разів на кожен відеодопис стрічки,
    на слабкому диску Railway це десятки системних викликів на сторінку.
    Позитивний результат кешуємо на 5 с, негативний — на 1 с (постер/HLS
    зʼявляються асинхронно після обробки, тож довгий негативний кеш
    ховав би їх); кеш обмежений, витісняється найстаріший запис — як
    кеші статики/gzip."""
    key = str(path)
    now = time.monotonic()
    hit = _media_probe_cache.get(key)
    if hit is not None and now - hit[0] < (5.0 if hit[1] else 1.0):
        return hit[1]
    exists = path.is_file()
    if key not in _media_probe_cache:
        while len(_media_probe_cache) >= 512:
            _media_probe_cache.pop(next(iter(_media_probe_cache)))
    _media_probe_cache[key] = (now, exists)
    return exists

# Єдине місце, де задається робоча назва мережі та теглайн.
# Orysa — назва, обрана Андрієм 2026-12-14 (раніше робоча ZHYVO);
# доступність домену й товарного знака ще належить перевірити.
APP_NAME = os.environ.get("APP_NAME", "Orysa")
# Версія збірки: Railway підставляє RAILWAY_GIT_* у середовище; APP_COMMIT_SHA
# — ручне перевизначення для інших хостингів.
BUILD_COMMIT_SHA = (os.environ.get("APP_COMMIT_SHA")
                    or os.environ.get("RAILWAY_GIT_COMMIT_SHA") or "unknown")
# GitHub Actions stamps the monotonically increasing build number in the image.
_build_file = BASE_DIR / "static" / "build-number.txt"
_build = _build_file.read_text(encoding="ascii").strip() if _build_file.is_file() else "0"
APP_VERSION = "1.1." + (_build if _build.isdecimal() else "0")
BUILD_INFO = {
    "version": APP_VERSION,
    "commit": BUILD_COMMIT_SHA,
    "commit_short": BUILD_COMMIT_SHA[:7],
    "branch": os.environ.get("RAILWAY_GIT_BRANCH", "unknown"),
    "deployment_id": os.environ.get("RAILWAY_DEPLOYMENT_ID", "unknown"),
}
APP_TAGLINE = os.environ.get("APP_TAGLINE", "Твоє життя. Твій образ. Твої люди.")

SESSION_COOKIE = "session"
SESSION_DAYS = 30
SESSION_IDLE_DAYS = 14  # сесія без активності довше — недійсна (S6)
MAX_BODY_BYTES = 64 * 1024
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_VIDEO_BYTES = 25 * 1024 * 1024
MAX_IMAGE_DIMENSION = 8000
MAX_IMAGE_PIXELS = 25_000_000
MEDIA_NAME_RE = re.compile(
    r"^[a-f0-9]{32}\.(png|jpg|gif|webp|mp4|webm|ogg|wav|m4a|mp3)$")
# Вкладення в особистих повідомленнях: фото — тим самим шляхом, що й
# медіа дописів (сигнатура + MAX_IMAGE_BYTES), документи/файли — лише
# білий список розширень із перевіркою сигнатури, ліміт як у голосових.
MAX_ATTACH_BYTES = 10 * 1024 * 1024
ATTACH_NAME_RE = re.compile(
    r"^[a-f0-9]{32}\.(png|jpg|gif|webp|pdf|txt|md|csv|rtf|doc|docx|xls|"
    r"xlsx|ppt|pptx|odt|ods|odp|zip)$")
ATTACH_IMAGE_EXTS = {"png", "jpg", "jpeg", "gif", "webp"}

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")
# Службові імена не можна зайняти реєстрацією (аудит S2): інакше хтось
# видаватиме себе за команду Orysa або займе ім'я власника.
REPORT_CATEGORIES = {
    # код: (підпис, пріоритет черги; більше = терміновіше)
    "csam": ("Сексуалізація неповнолітніх", 100),
    "groom": ("Грумінг", 95),
    "viol": ("Погрози/насильство", 90),
    "ncii": ("Інтим без згоди", 85),
    "dox": ("Доксинг", 80),
    "self": ("Самопошкодження", 75),
    "hate": ("Мова ворожнечі", 70),
    "bully": ("Цькування", 65),
    "scam": ("Шахрайство", 60),
    "sex": ("Сексуальний контент", 55),
    "danger": ("Небезпечні інструкції", 50),
    "imper": ("Імперсонація", 45),
    "copy": ("Авторські права", 40),
    "spam": ("Спам/накрутка", 30),
    "other": ("Інше", 10),
}
SEVERE_CATEGORIES = {"csam", "groom", "viol"}
REPORT_TARGET_TYPES = {"post", "user", "comment", "message", "story",
                       "group", "live"}

RESERVED_USERNAMES = {
    "admin", "administrator", "orysa", "zhyvo", "support", "help",
    "moderator", "mod", "system", "root", "official", "team", "staff",
    "security", "abuse", "postmaster", "webmaster", "noreply",
    "no_reply", "muse", "meta", "owner", "founder",
    "api", "health", "ready", "login", "register", "logout", "static",
    "media", "settings", "search", "www", "mail", "billing", "payments",
    "verify", "news", "blog", "dev", "beta", "plus", "shop", "live",
    "market", "marketplace", "people", "profile", "messages", "calls",
    "groups", "trending", "watch", "avatar", "wallet", "trust", "rules",
    "pricing", "feed", "notifications", "oembed", "admin_panel",
    "assistant",
}

# Офіційний ШІ-помічник Orysa: єдиний ШІ-акаунт, якому дозволено чат.
# Не людина, не веде приватних стосунків, не бере участі в економіці;
# дітям відповідає лише довідково (білий список тем довідки).
ASSISTANT_USERNAME = "orysa_assistant"
ASSISTANT_NAME = "Помічник Orysa"
ASSISTANT_DISCLOSURE = (
    "Офіційний ШІ-помічник Orysa. Я не людина: допомагаю з питаннями про "
    "застосунок, образи й безпеку. Не веду приватних стосунків і не маю "
    "доступу до грошей чи покупок.")
USERNAME_CHANGE_COOLDOWN_DAYS = 30
EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+"
                      r"(\.[A-Za-z0-9-]+)+$")
EMAIL_MAX = 254
VERIFY_TOKEN_HOURS = 24
RESET_TOKEN_HOURS = 1
HASHTAG_RE = re.compile(r"#([A-Za-zА-Яа-яЁёІіЇїЄєҐґ0-9_]{2,40})")
MENTION_RE = re.compile(r"(?<![\w@])@([A-Za-z0-9_]{3,30})")


def escape_like(text: str) -> str:
    """Екранує LIKE-вайлдкарди користувача (%, _) для ESCAPE '\\'."""
    return (text.replace("\\", "\\\\").replace("%", "\\%")
            .replace("_", "\\_"))


def like_pattern(text: str) -> str:
    return f"%{escape_like(text)}%"


def extract_mentions(body: str) -> list[str]:
    """Імена користувачів зі згадок @username (без дублів, нижній регістр)."""
    seen: list[str] = []
    for match in MENTION_RE.finditer(body or ""):
        name = match.group(1).lower()
        if name not in seen:
            seen.append(name)
    return seen[:10]


def extract_hashtags(body: str) -> list[str]:
    """Хештеги з тексту допису, у нижньому регістрі, без дублів."""
    seen: list[str] = []
    for match in HASHTAG_RE.finditer(body):
        tag = match.group(1).lower()
        if tag not in seen:
            seen.append(tag)
    return seen[:10]


# Теми з аліасами мовами світу: #dawn і #світанок — одна тема.
# Канонічний тег — український; дописи зберігають свій хештег як є,
# злиття відбувається на читанні (сторінка теми, тренди, підписка).
TOPIC_ALIASES: dict[str, tuple[str, ...]] = {
    "світанок": ("dawn", "amanecer", "aube", "alba", "świt", "şafak",
                 "fajar", "黎明", "夜明け", "새벽"),
    "образ": ("look", "outfit", "estilo", "style", "styl", "tarz"),
    "танець": ("dance", "baile", "danse", "tanz", "taniec", "dans"),
    "музика": ("music", "música", "musique", "musik", "muzyka", "müzik"),
    "мода": ("fashion", "moda", "mode", "modası"),
    "спорт": ("sport", "deporte", "esporte", "spor"),
    "їжа": ("food", "comida", "nourriture", "essen", "yemek"),
    "подорожі": ("travel", "viajes", "voyage", "reisen", "podróże",
                 "seyahat"),
    "кіно": ("cinema", "cine", "film", "filme"),
    "ігри": ("games", "gaming", "juegos", "jeux", "spiele", "gry",
             "oyun"),
    "природа": ("nature", "naturaleza", "natur", "doğa"),
    "місто": ("city", "ciudad", "ville", "stadt", "miasto", "şehir"),
    "родина": ("family", "familia", "famille", "familie", "rodzina",
               "aile"),
    "робота": ("work", "trabajo", "travail", "arbeit", "praca", "iş"),
    "навчання": ("study", "estudio", "étude", "lernen", "nauka",
                 "eğitim"),
    "гумор": ("humor", "humour", "witz", "mizah"),
    "кохання": ("love", "amor", "amour", "liebe", "miłość", "aşk"),
    "друзі": ("friends", "amigos", "amis", "freunde", "przyjaciele",
              "arkadaşlar"),
}
_TAG_TO_TOPIC = {alias: canonical
                 for canonical, aliases in TOPIC_ALIASES.items()
                 for alias in (canonical, *aliases)}


def canonical_tag(tag: str) -> str:
    """Канонічна тема для хештега-аліаса; звичайний тег — як є."""
    clean = (tag or "").lstrip("#").lower()
    return _TAG_TO_TOPIC.get(clean, clean)


def topic_tags(tag: str) -> tuple[str, ...]:
    """Усі хештеги теми: канонічний + аліаси (або лише сам тег)."""
    canonical = canonical_tag(tag)
    if canonical in TOPIC_ALIASES:
        return (canonical, *TOPIC_ALIASES[canonical])
    return (canonical,)


# Public ID для API v1: стабільний непрозорий ідентифікатор замість
# внутрішнього числового. Base62(id) + контрольна сума; зворотне
# перетворення перевіряє суму, підроблений ID не відкриє чужий запис.
_PUBLIC_ID_PREFIX = {"user": "usr", "post": "post", "comment": "cmt"}
_B62 = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def public_id(kind: str, row_id: int) -> str:
    prefix = _PUBLIC_ID_PREFIX[kind]
    n, encoded = int(row_id), ""
    while True:
        n, rem = divmod(n, 62)
        encoded = _B62[rem] + encoded
        if not n:
            break
    check = hashlib.sha256(
        f"orysa:{prefix}:{encoded}".encode()).hexdigest()[:4]
    return f"{prefix}_{encoded}{check}"


def parse_public_id(kind: str, value: str) -> int | None:
    """ID із public_id або звичайного числа; None — невалідний."""
    text = str(value or "").strip()
    if text.isdigit():
        return int(text)
    prefix = _PUBLIC_ID_PREFIX[kind] + "_"
    if not text.startswith(prefix) or len(text) <= len(prefix) + 4:
        return None
    encoded, check = text[len(prefix):-4], text[-4:]
    if any(ch not in _B62 for ch in encoded):
        return None
    expected = hashlib.sha256(
        f"orysa:{_PUBLIC_ID_PREFIX[kind]}:{encoded}".encode()
    ).hexdigest()[:4]
    if not hmac.compare_digest(check, expected):
        return None
    row_id = 0
    for ch in encoded:
        row_id = row_id * 62 + _B62.index(ch)
    return row_id or None
def inspect_image(data: bytes) -> tuple[str, str, int, int] | None:
    """Перевіряє зображення за сигнатурою, а не за розширенням/типом від клієнта.

    Повертає (розширення, content-type, ширина, висота) або None.
    Підтримуються PNG, JPEG, GIF і WebP; SVG свідомо ні (може містити скрипти).
    """
    import struct

    if len(data) < 24:
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        width, height = struct.unpack(">II", data[16:24])
        result = ("png", "image/png", width, height)
    elif data[:6] in (b"GIF87a", b"GIF89a"):
        width, height = struct.unpack("<HH", data[6:10])
        result = ("gif", "image/gif", width, height)
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        dims = _inspect_webp(data)
        if dims is None:
            return None
        result = ("webp", "image/webp", dims[0], dims[1])
    elif data[:2] == b"\xff\xd8":
        result = _inspect_jpeg(data)
        if result is None:
            return None
    else:
        return None
    _, _, width, height = result
    if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
        return None
    if width and height and width * height > MAX_IMAGE_PIXELS:
        return None
    if width <= 0 or height <= 0:
        return None
    return result


def _inspect_webp(data: bytes) -> tuple[int, int] | None:
    """Розміри WebP за підформатом: VP8X (розширений), VP8L (без втрат),
    VP8 (втратний). Невідомий/обрізаний заголовок — None (відхиляємо,
    як і інші формати без розмірів: захист від decompression bomb)."""
    if len(data) < 25:
        return None
    chunk = data[12:16]
    if chunk == b"VP8X" and len(data) >= 30:
        width = int.from_bytes(data[24:27], "little") + 1
        height = int.from_bytes(data[27:30], "little") + 1
        return width, height
    if chunk == b"VP8L":
        if data[20] != 0x2F:
            return None
        packed = int.from_bytes(data[21:25], "little")
        return (packed & 0x3FFF) + 1, ((packed >> 14) & 0x3FFF) + 1
    if chunk == b"VP8 " and len(data) >= 30:
        if data[23:26] != b"\x9d\x01\x2a":
            return None
        width = int.from_bytes(data[26:28], "little") & 0x3FFF
        height = int.from_bytes(data[28:30], "little") & 0x3FFF
        return width, height
    return None


def inspect_audio(payload: bytes) -> str | None:
    """Розширення аудіо за сигнатурою або None."""
    if len(payload) < 12:
        return None
    if payload[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    if payload[:4] == b"OggS":
        return "ogg"
    if payload[:4] == b"RIFF" and payload[8:12] == b"WAVE":
        return "wav"
    if payload[4:8] == b"ftyp":
        return "m4a"
    if payload[:3] == b"ID3" or payload[:2] in (b"\xff\xfb", b"\xff\xf3",
                                                b"\xff\xf2"):
        return "mp3"
    return None


def inspect_document(payload: bytes, extension: str) -> str | None:
    """Документ/файл вкладення за сигнатурою, а не за словом клієнта.

    Повертає нормалізоване розширення або None. Office Open XML і ODF —
    ZIP-контейнери; старий Office — OLE; текстові формати не мають
    містити NUL і мусять читатися як UTF-8. Виконуваних форматів у
    білому списку немає свідомо."""
    if len(payload) < 4:
        return None
    if extension == "pdf":
        return "pdf" if payload[:5] == b"%PDF-" else None
    if extension in ("docx", "xlsx", "pptx", "odt", "ods", "odp", "zip"):
        return extension if payload[:4] == b"PK\x03\x04" else None
    if extension in ("doc", "xls", "ppt"):
        ole = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
        return extension if payload[:8] == ole else None
    if extension == "rtf":
        return "rtf" if payload[:5] == b"{\\rtf" else None
    if extension in ("txt", "md", "csv"):
        head = payload[:8192]
        if b"\x00" in head:
            return None
        try:
            head.decode("utf-8")
        except UnicodeDecodeError:
            return None
        return extension
    return None


def inspect_video(data: bytes) -> tuple[str, str] | None:
    """Відео за сигнатурою: MP4 (ftyp) або WebM (EBML+DocType)."""
    if len(data) < 16:
        return None
    if data[4:8] == b"ftyp" and data[8:12] in (
            b"isom", b"iso2", b"avc1", b"mp41", b"mp42", b"M4V ", b"dash"):
        return ("mp4", "video/mp4")
    if data[:4] == b"\x1a\x45\xdf\xa3" and b"webm" in data[:64]:
        return ("webm", "video/webm")
    return None


def _strip_jpeg(data: bytes) -> bytes:
    """Вирізає APPn (EXIF/XMP/ICC) і COM сегменти JPEG; дані зображення цілі."""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return data
    out = bytearray(data[:2])
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            break
        marker = data[pos + 1]
        if marker == 0xDA:  # SOS: далі стиснені дані до кінця
            out += data[pos:]
            return bytes(out)
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            out += data[pos:pos + 2]
            pos += 2
            continue
        length = int.from_bytes(data[pos + 2:pos + 4], "big")
        if length < 2 or pos + 2 + length > len(data):
            break
        segment = data[pos:pos + 2 + length]
        # APP0 (JFIF) лишаємо, решту APPn і коментарі — геть (там EXIF/GPS).
        if not (0xE1 <= marker <= 0xEF or marker == 0xFE):
            out += segment
        pos += 2 + length
    out += data[pos:]
    return bytes(out)


def _strip_png(data: bytes) -> bytes:
    """Видаляє текстові/EXIF/час чанки PNG (tEXt, iTXt, zTXt, eXIf, tIME)."""
    if len(data) < 8 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return data
    drop = {b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"tIME"}
    out = bytearray(data[:8])
    pos = 8
    while pos + 8 <= len(data):
        length = int.from_bytes(data[pos:pos + 4], "big")
        kind = data[pos + 4:pos + 8]
        end = pos + 12 + length
        if end > len(data):
            break
        if kind not in drop:
            out += data[pos:end]
        pos = end
        if kind == b"IEND":
            break
    return bytes(out)


def _strip_gif(data: bytes) -> bytes:
    """Видаляє коментарні й застосункові розширення GIF (метадані/XMP)."""
    if len(data) < 13 or data[:6] not in (b"GIF87a", b"GIF89a"):
        return data
    packed = data[10]
    pos = 13
    if packed & 0x80:
        pos += 3 * (2 ** ((packed & 0x07) + 1))
    out = bytearray(data[:pos])

    def skip_sub_blocks(i: int) -> int:
        while i < len(data):
            size = data[i]
            i += 1
            if size == 0:
                return i
            i += size
        return i

    while pos < len(data):
        introducer = data[pos]
        if introducer == 0x3B:  # trailer
            out.append(introducer)
            break
        if introducer == 0x21:  # extension
            if pos + 2 > len(data):
                break
            label = data[pos + 1]
            end = skip_sub_blocks(pos + 2)
            # Graphic Control (0xF9) потрібен анімації; решта — метадані.
            if label == 0xF9:
                out += data[pos:end]
            pos = end
            continue
        if introducer == 0x2C:  # image descriptor
            if pos + 10 > len(data):
                break
            ipacked = data[pos + 9]
            end = pos + 10
            if ipacked & 0x80:
                end += 3 * (2 ** ((ipacked & 0x07) + 1))
            end += 1  # LZW minimum code size
            end = skip_sub_blocks(end)
            out += data[pos:end]
            pos = end
            continue
        break
    return bytes(out)


def _strip_webp(data: bytes) -> bytes:
    """Видаляє EXIF/XMP чанки WebP і чистить прапорці VP8X."""
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return data
    out = bytearray()
    pos = 12
    while pos + 8 <= len(data):
        kind = data[pos:pos + 4]
        length = int.from_bytes(data[pos + 4:pos + 8], "little")
        end = pos + 8 + length + (length % 2)
        if end > len(data):
            break
        chunk = bytearray(data[pos:end])
        if kind == b"VP8X" and length >= 1:
            chunk[8] &= ~0x0C  # прапорці EXIF (0x08) і XMP (0x04)
        if kind not in (b"EXIF", b"XMP "):
            out += chunk
        pos = end
    riff_size = 4 + len(out)
    return b"RIFF" + riff_size.to_bytes(4, "little") + b"WEBP" + bytes(out)


def _strip_mp4(data: bytes) -> bytes:
    """Видаляє udta/meta бокси MP4 (геолокація ©xyz, описи) на всіх рівнях."""
    drop = {b"udta", b"meta"}

    def walk(blob: bytes, depth: int) -> bytes:
        out = bytearray()
        pos = 0
        while pos + 8 <= len(blob):
            size = int.from_bytes(blob[pos:pos + 4], "big")
            kind = blob[pos + 4:pos + 8]
            header = 8
            if size == 1:
                if pos + 16 > len(blob):
                    break
                size = int.from_bytes(blob[pos + 8:pos + 16], "big")
                header = 16
            elif size == 0:
                size = len(blob) - pos
            if size < header or pos + size > len(blob):
                break
            box = blob[pos:pos + size]
            if kind in drop:
                pass
            elif kind in (b"moov", b"trak", b"mdia") and depth < 4:
                inner = walk(box[header:], depth + 1)
                out += (header + len(inner)).to_bytes(4, "big") + kind + inner
            else:
                out += box
            pos += size
        out += blob[pos:]
        return bytes(out)

    return walk(data, 0)


def _strip_webm(data: bytes) -> bytes:
    """Очищає вміст Tags, зберігаючи адреси в SeekHead та Cues."""
    segment, cluster, tags = 0x18538067, 0x1F43B675, 0x1254C367

    def elements(pos: int, limit: int):
        # Читаємо заголовки EBML. Ті ж байти в SeekID і кадрах є даними.
        while pos < limit:
            id_width = 9 - data[pos].bit_length()
            if id_width > 4 or pos + id_width >= limit:
                return
            kind = int.from_bytes(data[pos:pos + id_width], "big")
            pos += id_width
            width = 9 - data[pos].bit_length()
            if width > 8 or pos + width > limit:
                return
            mask = (1 << (7 * width)) - 1
            size = int.from_bytes(data[pos:pos + width], "big") & mask
            pos += width
            if size == mask:
                if kind == cluster:
                    # Потоковий Cluster без довжини: пропускаємо його блоки
                    # по одному аж до наступного елемента рівня Segment.
                    continue
                if kind != segment:
                    return
                size = limit - pos
            if size > limit - pos:
                return
            yield kind, pos, pos + size
            pos += size

    out = None
    for kind, start, stop in elements(0, len(data)):
        if kind != segment:
            continue
        for child, pos, end in elements(start, stop):
            if child != tags or end - pos < 2:
                continue
            # Один Void (0xEC) на всю довжину вмісту Tags. Значення VINT
            # з усіма одиницями зарезервоване для невідомої довжини.
            width = 1
            while end - pos - 1 - width >= (1 << (7 * width)) - 1:
                width += 1
            padding = end - pos - 1 - width
            if out is None:
                out = bytearray(data)
            out[pos] = 0xEC
            out[pos + 1:pos + 1 + width] = (
                (1 << (7 * width)) | padding).to_bytes(width, "big")
            out[pos + 1 + width:end] = bytes(padding)
    return bytes(out) if out is not None else data


def strip_media_metadata(data: bytes, extension: str) -> bytes:
    """Прибирає EXIF/GPS та інші метадані перед зберіганням медіа.

    Оригінали з телефона містять геолокацію й модель пристрою; публічно
    віддавати їх не можна (аудит безпеки S1). Невідомий/битий формат
    повертається як є — валідація сигнатури вже відбулася раніше.
    """
    try:
        if extension in ("jpg", "jpeg"):
            return _strip_jpeg(data)
        if extension == "png":
            return _strip_png(data)
        if extension == "gif":
            return _strip_gif(data)
        if extension == "webp":
            return _strip_webp(data)
        if extension == "mp4":
            return _strip_mp4(data)
        if extension == "webm":
            return _strip_webm(data)
    except Exception:
        return data
    return data


def _inspect_jpeg(data: bytes) -> tuple[str, str, int, int] | None:
    import struct

    pos = 2
    while pos + 9 < len(data):
        if data[pos] != 0xFF:
            return None
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        if pos + 4 > len(data):
            return None
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            return None
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0/SOF1/SOF2
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return ("jpg", "image/jpeg", width, height)
        if marker == 0xDA:  # початок сканування без SOF — некоректний файл
            return None
        pos += 2 + length
    return None


def parse_multipart(raw: bytes, boundary: str) -> tuple[dict, dict]:
    """Мінімальний multipart/form-data парсер: (поля, файли).

    Файли: {ім'я поля: (ім'я файлу від клієнта, content-type, байти)}.
    Ім'я файлу від клієнта ніколи не використовується для зберігання.
    """
    fields: dict[str, str] = {}
    files: dict[str, tuple[str, str, bytes]] = {}
    delimiter = b"--" + boundary.encode("utf-8", errors="ignore")
    for part in raw.split(delimiter):
        if part in (b"", b"--", b"--\r\n", b"\r\n"):
            continue
        if part.startswith(b"\r\n"):
            part = part[2:]
        if part.endswith(b"\r\n"):
            part = part[:-2]
        if part.endswith(b"--"):
            part = part[:-2]
            if part.endswith(b"\r\n"):
                part = part[:-2]
        header_blob, separator, payload = part.partition(b"\r\n\r\n")
        if not separator:
            continue
        headers: dict[str, str] = {}
        for line in header_blob.split(b"\r\n"):
            name, _, value = line.partition(b":")
            headers[name.strip().lower().decode("utf-8", errors="replace")] = \
                value.strip().decode("utf-8", errors="replace")
        disposition = headers.get("content-disposition", "")
        params = dict(re.findall(r'(\w+)="([^"]*)"', disposition))
        field_name = params.get("name")
        if not field_name:
            continue
        if "filename" in params:
            if params["filename"]:
                files[field_name] = (
                    params["filename"],
                    headers.get("content-type", "application/octet-stream"),
                    payload)
        else:
            fields[field_name] = payload.decode("utf-8", errors="replace")
    return fields, files


GROUP_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,39}$")
_TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "h", "ґ": "g", "д": "d", "е": "e",
    "є": "ye", "ж": "zh", "з": "z", "и": "y", "і": "i", "ї": "yi",
    "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p",
    "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "shch", "ь": "", "ю": "yu", "я": "ya",
    "ъ": "", "ы": "y", "э": "e", "ё": "yo",
}


def slugify(text: str) -> str:
    """Адреса спільноти з назви (українська транслітерація)."""
    lowered = text.strip().lower()
    transliterated = "".join(_TRANSLIT.get(ch, ch) for ch in lowered)
    slug = re.sub(r"[^a-z0-9]+", "-", transliterated).strip("-")
    return slug[:40].strip("-")


LIMITS = {
    "display_name": 50,
    "bio": 300,
    "password_min": 8,
    "password_max": 128,
    "post": 1000,
    "comment": 500,
    "message": 1000,
    "search": 100,
    "image_alt": 200,
    "group_name": 60,
    "group_description": 300,
}

# --------------------------------------------------------------------------
# 3D-аватар: каталог гардероба («речі / скіни / одяг»)
# Це єдине джерело дозволених значень: сервер валідує конфігурацію саме за ним,
# а сторінка «Гардероб» будує елементи керування з нього ж.
# --------------------------------------------------------------------------

# Кімнати-сцени (помічник №47): перші три безкоштовні всім,
# Mythic — лише нагорода сезону за активність.
ROOM_SCENES = [('dawn_studio', 'Світанкова студія', 'common'), ('warm_paper', 'Теплий папір', 'common'), ('plum_night', 'Сливова ніч', 'common'), ('wardrobe_room', 'Гардеробна', 'rare'), ('balcony', 'Балкон над містом', 'rare'), ('cafe', "Кав'ярня", 'rare'), ('library', 'Бібліотека', 'rare'), ('roof_garden', 'Сад на даху', 'epic'), ('beach_dawn', 'Пляж на світанку', 'epic'), ('mountain_terrace', 'Гірська тераса', 'epic'), ('ukrainian_house', 'Українська хата', 'epic'), ('japanese_garden', 'Японський сад', 'epic'), ('aurora_room', 'Північне сяйво', 'epic'), ('desert_oasis', 'Пустельний оазис', 'epic'), ('space_station', 'Космічна станція', 'legendary'), ('neon_tokyo', 'Неоновий Токіо', 'legendary'), ('castle_dawn', 'Замок на світанку', 'legendary'), ('underwater_dome', 'Підводний купол', 'legendary'), ('tournament_stage', 'Сцена турніру', 'legendary'), ('dawn_ring', 'Кільце світанку', 'mythic')]

AVATAR_OPTIONS: dict[str, list[tuple[str, str]]] = {
    "body": [("female", "Жіноче"), ("male", "Чоловіче")],
    "skin_tone": [
        ("#ffe0bd", "Дуже світлий"), ("#f1c27d", "Світлий"), ("#e0ac69", "Середній"),
        ("#c68642", "Смаглявий"), ("#b87a45", "Середньо-смаглявий"),
        ("#8d5524", "Темний"), ("#5c3a21", "Дуже темний"), ("#402a18", "Глибокий темний"),
    ],
    "hair_style": [
        ("short", "Коротке"), ("long", "Довге"), ("bun", "Пучок"),
        ("mohawk", "Ірокез"), ("bald", "Без волосся"),
        ("buzz", "Їжачок"), ("ponytail", "Хвіст"),
    ],
    "hair_color": [
        ("#1a1a1a", "Чорний"), ("#4a2c14", "Каштановий"), ("#8a5a2b", "Русий"),
        ("#d9b36c", "Блонд"), ("#b5522a", "Рудий"), ("#9aa0a6", "Сивий"),
        ("#3b6fd4", "Синій"), ("#d44a8a", "Рожевий"), ("#e8e0cc", "Платиновий"),
        ("#6b3fa0", "Фіолетовий"),
    ],
    # Колір очей (people-face P2): райдужка — окрема ознака живої людини;
    # значення — лише колір, застосовується до матеріалу Iris у бандлі.
    "eye_color": [
        ("#3b2314", "Карий"), ("#8a5a2b", "Горіховий"),
        ("#b07a2e", "Бурштиновий"), ("#4a6741", "Зелений"),
        ("#3f6d8e", "Синій"), ("#7a7f85", "Сірий"),
    ],
    "top": [
        ("tshirt", "Футболка"), ("hoodie", "Худі"), ("shirt", "Сорочка"),
        ("jacket", "Куртка"), ("sweater", "Светр"), ("blazer", "Піджак"),
        ("orysa_loop", "Футболка Orysa Loop"), ("orysa_pulse", "Худі Orysa Pulse"),
        ("orysa_grid", "Сорочка Orysa Grid"),
        *((key, ua) for key, ua, _, _ in model_studio.COATS),
    ],
    "top_color": [
        ("#ffffff", "Білий"), ("#22252a", "Чорний"), ("#d64545", "Червоний"),
        ("#f08c2e", "Помаранчевий"), ("#f2c94c", "Жовтий"), ("#3fae6a", "Зелений"),
        ("#3b6fd4", "Синій"), ("#7b5cd6", "Фіолетовий"), ("#d44a8a", "Рожевий"),
        ("#8a8f98", "Сірий"),
        ("#444550", "Графіт"), ("#aa93cd", "Лаванда"), ("#e7dac6", "Айворі"),
        ("#771e32", "Бордо"), ("#7894b9", "Блакитний"), ("#d2b89c", "Пісочний"),
    ],
    "bottoms": [
        ("jeans", "Джинси"), ("trousers", "Штани"), ("shorts", "Шорти"),
        ("skirt", "Спідниця"), ("cargo", "Карго"),
    ],
    "bottom_color": [
        ("#2e4a7a", "Джинсовий"), ("#22252a", "Чорний"), ("#6b7280", "Сірий"),
        ("#c2a878", "Бежевий"), ("#7a4a2e", "Коричневий"), ("#ffffff", "Білий"),
        ("#3fae6a", "Зелений"), ("#d64545", "Червоний"),
        ("#cd958d", "Пудра"), ("#59583e", "Оливковий"),
    ],
    "shoes": [
        ("sneakers", "Кросівки"), ("boots", "Черевики"), ("shoes", "Туфлі"),
        ("sandals", "Сандалі"), ("platform", "Платформа"),
    ],
    "shoe_color": [
        ("#ffffff", "Білий"), ("#22252a", "Чорний"), ("#d64545", "Червоний"),
        ("#3b6fd4", "Синій"), ("#8a5a2b", "Коричневий"), ("#f2c94c", "Жовтий"),
        ("#b099bb", "Бузковий"),
    ],
    "accessory": [
        ("none", "Без аксесуара"), ("glasses", "Окуляри"), ("sunglasses", "Сонцезахисні окуляри"),
        ("cap", "Кепка"), ("headphones", "Навушники"),
        ("backpack", "Рюкзак"), ("watch", "Годинник"),
    ],
    "pose": [
        ("idle", "Спокійна"), ("wave", "Махає рукою"),
        ("dance", "Танцює"), ("hero", "Геройська"),
        ("jump", "Стрибає від радості"), ("bow", "Вклоняється"),
    ] + [(d["id"], d["label"]) for d in catalogs.DANCES],
    "scene": [
        ("studio", "Студія"), ("sunset", "Захід сонця"),
        ("forest", "Ліс"), ("neon", "Неонове місто"),
        ("space", "Космос"),
    ] + [(r_id, label) for r_id, label, _ in ROOM_SCENES],
    "accessory_color": [
        ("#22252a", "Чорний"), ("#d64545", "Червоний"), ("#3b6fd4", "Синій"),
        ("#ffffff", "Білий"), ("#f2c94c", "Жовтий"), ("#3fae6a", "Зелений"),
    ],
}

AVATAR_LABELS = {
    "body": "Тіло",
    "skin_tone": "Тон шкіри",
    "hair_style": "Зачіска",
    "hair_color": "Колір волосся",
    "eye_color": "Колір очей",
    "top": "Верхній одяг",
    "top_color": "Колір верху",
    "bottoms": "Низ",
    "bottom_color": "Колір низу",
    "shoes": "Взуття",
    "shoe_color": "Колір взуття",
    "accessory": "Аксесуар",
    "accessory_color": "Колір аксесуара",
    "pose": "Поза та анімація",
    "scene": "Кімната / сцена",
}

DEFAULT_AVATAR = {
    "body": "male",
    "skin_tone": "#f1c27d",
    "hair_style": "short",
    "hair_color": "#4a2c14",
    "eye_color": "#3b2314",
    "top": "tshirt",
    "top_color": "#7b5cd6",
    "bottoms": "jeans",
    "bottom_color": "#22252a",
    "shoes": "sneakers",
    "shoe_color": "#ffffff",
    "accessory": "none",
    "accessory_color": "#22252a",
    "pose": "idle",
    "scene": "studio",
    # Форма обличчя (фото→3D на пристрої): лише числа 0.85–1.15,
    # жодного фото чи біометрії на сервері.
    "face_width": 1.0,
    "face_length": 1.0,
    "jaw_width": 1.0,
    "cheek_full": 1.0,
    # Статура (people-body P0): лише число 0.9–1.1, без ваги/зросту
    # цифрами в профілі — жодної стигми, нейтральна назва.
    "build": 1.0,
}

FACE_PARAMS = ("face_width", "face_length", "jaw_width", "cheek_full")
BODY_PARAMS = ("build",)
SHAPE_PARAMS = FACE_PARAMS + BODY_PARAMS


def clamp_face_param(value: object) -> float:
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 1.0
    return round(min(1.15, max(0.85, number)), 3)


def clamp_build_param(value: object) -> float:
    """Статура: кламп 0.9–1.1 (крок UI 0.01) — межі реалізму, у яких
    одяг (окремі GLB) ще сідає на тіло."""
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 1.0
    return round(min(1.1, max(0.9, number)), 3)


# Речі гардероба мають рідкість (як скіни в іграх). Кольори й тон шкіри —
# вільна кастомізація, вони не є речами інвентаря.
ITEM_FIELDS = ("hair_style", "top", "bottoms", "shoes", "accessory", "scene")
# The catalogue swatch travels with a newly tried piece. A runway look can
# override it. Browsing a garment already being worn preserves its custom dye.
GARMENT_COLORS = {
    "tshirt": "#ffffff", "hoodie": "#d2b89c", "shirt": "#7894b9", "jacket": "#22252a",
    "sweater": "#771e32", "blazer": "#444550", "orysa_loop": "#ffffff",
    "orysa_pulse": "#22252a", "orysa_grid": "#7894b9",
    **{key: color for key, _, _, color in model_studio.COATS},
    "jeans": "#2e4a7a", "trousers": "#6b7280", "shorts": "#c2a878", "skirt": "#cd958d",
    "cargo": "#59583e", "sneakers": "#ffffff", "boots": "#8a5a2b", "shoes": "#22252a",
    "sandals": "#8a5a2b", "platform": "#b099bb",
}
RARITY_LABELS = {
    "common": "Звичайна", "rare": "Рідкісна",
    "epic": "Епічна", "legendary": "Легендарна", "mythic": "Міфічна",
}
ITEM_RARITY: dict[str, dict[str, str]] = {
    "hair_style": {"short": "common", "bun": "common", "long": "rare",
                   "bald": "common", "mohawk": "epic", "buzz": "common",
                   "ponytail": "rare"},
    "top": {"tshirt": "common", "shirt": "common", "hoodie": "rare",
            "sweater": "rare", "jacket": "epic", "blazer": "epic",
            "orysa_loop": "common", "orysa_pulse": "common", "orysa_grid": "common",
            **{key: "common" for key, *_ in model_studio.COATS}},
    "bottoms": {"jeans": "common", "trousers": "common", "shorts": "rare",
                "skirt": "rare", "cargo": "rare"},
    "shoes": {"sneakers": "common", "sandals": "common", "shoes": "rare",
              "boots": "epic", "platform": "legendary"},
    "accessory": {"none": "common", "glasses": "rare", "cap": "rare",
                  "sunglasses": "epic", "headphones": "legendary",
                  "backpack": "epic", "watch": "rare"},
    "scene": {"studio": "common", "sunset": "rare", "forest": "rare",
              "neon": "epic", "space": "legendary",
              **{r_id: rarity for r_id, _, rarity in ROOM_SCENES}},
    "pet": {"cat": "rare", "dog": "rare", "fox": "epic",
            "dragon": "legendary", "phoenix": "mythic"},
    "car": {"city_car": "rare", "sport_car": "epic",
            "retro_car": "legendary", "hypercar": "mythic"},
}
MARKET_CATEGORIES = (
    ("all", "Усе"), ("items", "Речі"), ("rooms", "Кімнати"),
    ("pets", "Пітомці"), ("cars", "Авто"), ("exclusive", "Ексклюзив"),
)
# Базові 3D-речі (Hyper3D, рішення Андрія: прості речі — для всіх,
# красиві рідкісні — пізніше розіграш за активність або купівля).
# Моделі без текстур: колір дають матеріал і світанкове світло вітрини.
BASIC_3D_ITEMS = (
    ("room", "Кімната", "rooms", "item-room.glb", "#e8dcc8", "#ff9e7a"),
    ("sneakers", "Кросівки", "items", "item-sneakers.glb", "#f2f0ea", "#8b6ff0"),
    ("jacket", "Куртка", "items", "item-jacket.glb", "#5a6b8c", "#8b6ff0"),
    ("dress", "Сукня", "items", "item-dress.glb", "#c96f8a", "#ff9e7a"),
    ("puppy", "Цуценя", "pets", "item-puppy.glb", "#d9b48c", "#ff9e7a"),
    ("car", "Авто", "cars", "item-car.glb", "#7a86a8", "#8b6ff0"),
)
# Текстурування базових речей (dir-3d): акцент двотонового фарбування
# деталей і фініш матеріалу (fabric/fur/matte/gloss) за ключем речі;
# сама текстура — процедурна в бандлі, нових файлів немає.
BASIC_3D_FINISH = {
    "room": ("#b09a7a", "matte"),
    "sneakers": ("#d64545", "fabric"),
    "jacket": ("#2e3a52", "fabric"),
    "dress": ("#8e445e", "fabric"),
    "puppy": ("#8a5a2b", "fur"),
    "car": ("#22252a", "gloss"),
}
# 3D-речі марки Orysa (Hyper3D Rodin, рішення Андрія 2026-12-19):
# текстуровані моделі, оптимізовані зі збереженням текстур (~2–7 МБ).
# Переглядач НЕ замінює їхні матеріали процедурними — опція textured
# у mountItem3D. Ключі з префіксом brand-, щоб не перетинатися з
# базовими речами; окремий каталог, бо test_basic3d фіксує рівно 6
# базових позицій із бюджетом <700 КБ.
BRAND_3D_ITEMS = (
    ("brand-bomber", "Зелений бомбер", "brand-bomber.glb"),
    ("brand-cap", "Кепка з логотипом", "brand-cap.glb"),
    ("brand-cargo", "Карго-штани", "brand-cargo.glb"),
    ("brand-denim", "Джинсова куртка", "brand-denim.glb"),
    ("brand-dress", "Фіолетова сукня", "brand-dress.glb"),
    ("brand-leather", "Шкіряна куртка", "brand-leather.glb"),
    ("brand-sneakers", "Білі кросівки", "brand-sneakers.glb"),
    ("brand-sweater", "Кремовий светр", "brand-sweater.glb"),
    ("brand-tshirt", "Біла футболка", "brand-tshirt.glb"),
    ("brand-tracksuit", "Фіолетовий спортивний костюм", "brand-tracksuit.glb"),
)
# Цілісні 3D-фігури людей (Rodin, 2026-12-19): фігура й одяг — один меш,
# без рігу. Чесно: лише огляд у 3D-вітрині, переодягання недоступне.
BRAND_3D_FIGURES = (
    ("person-woman", "3D-фігура · молода дівчина", "person-woman.glb"),
    ("person-man", "3D-фігура · молодий хлопець", "person-man.glb"),
)


def brand_3d_payload() -> dict:
    """Payload вітрини для текстурованих моделей марки й фігур."""
    return {key: {"src": "/static/models/" + fname, "textured": True,
                  "label": label, "thumb": "/static/item-" + key + ".png"}
            for key, label, fname in BRAND_3D_ITEMS + BRAND_3D_FIGURES}
def market_category(field: str, rarity: str = "") -> str:
    if field == "scene":
        return "rooms"
    if field == "pet":
        return "pets"
    if field == "car":
        return "cars"
    return "items"
# Стартовий набір: усе звичайне — новий користувач одразу має вибір образу.
STARTER_ITEMS = [
    (field, value)
    for field in ITEM_FIELDS
    for value, rarity in ITEM_RARITY[field].items() if rarity == "common"
]

# Стартові образи на головній і в реєстрації. Клієнт передає тільки ключ.
STARTER_LOOKS = {
    "iris": {**DEFAULT_AVATAR, "body": "female", "hair_style": "bun",
             "hair_color": "#1a1a1a", "eye_color": "#4a6741", "top": "shirt"},
    "ocean": {**DEFAULT_AVATAR, "top_color": "#3b6fd4",
              "eye_color": "#3f6d8e", "bottom_color": "#2e4a7a"},
    "coral": {**DEFAULT_AVATAR, "body": "female", "hair_style": "short",
              "hair_color": "#b5522a", "skin_tone": "#e0ac69",
              "top_color": "#d44a8a", "bottom_color": "#ffffff"},
    "onyx": {**DEFAULT_AVATAR, "hair_style": "buzz", "hair_color": "#1a1a1a",
             "skin_tone": "#8d5524", "top": "shirt", "top_color": "#22252a",
             "bottoms": "trousers", "bottom_color": "#c2a878"},
}

# New sign-ups seed a private draft in the same catalogue as the studio.
# Old invitation URLs and older clients can still send one of the outfit keys.
STARTER_MODELS = {
    "iris": (8, "Iris"), "ocean": (14, "Alex"),
    "coral": (9, "May"), "onyx": (10, "Dan"),
}

# Реферальні набори (dir-growth P0-2): фіксований прозорий набір обом
# сторонам — жодної випадковості, жодних монет, жодного спаму контактам.
# Лише дорослі: для неповнолітніх економічних механік немає взагалі.
REFERRAL_SET = [("accessory", "glasses"), ("scene", "sunset")]
REFERRAL_REWARD_CAP = 20  # стеля винагород одному запрошувачу (антиферма)


def referral_code_for(conn: sqlite3.Connection, user_id: int) -> str:
    """Особистий код запрошення користувача; створюється на вимогу."""
    row = conn.execute(
        "SELECT code FROM referral_codes WHERE user_id = ?",
        (user_id,)).fetchone()
    if row:
        return row[0]
    code = "ORF-" + secrets.token_urlsafe(6).replace("-", "").replace("_", "")[:8].upper()
    conn.execute(
        "INSERT INTO referral_codes (user_id, code, created_at)"
        " VALUES (?, ?, ?)", (user_id, code, now_iso()))
    conn.commit()
    return code


# Шаблони слотів посадки 3D-продуктів брендів (помічник №15): скан/фото
# реального продукту «натягується» на базову геометрію слота, тож посадка
# на аватар і анімації гарантовані. fit — масштаб/зсув/поворот у межах
# шаблону; бренд не може вийти за безпечні межі.
SLOT_TEMPLATES: dict[str, dict] = {
    "sneakers": {"label": "Кросівки", "field": "shoes", "value": "sneakers",
                 "color_field": "shoe_color", "min_photos": 4,
                 "angles": ("фронт", "бік", "спина", "3/4"),
                 "fit": {"scale": 1.0, "offset_y": 0.0, "rotation_y": 0.0}},
    "boots": {"label": "Черевики", "field": "shoes", "value": "boots",
              "color_field": "shoe_color", "min_photos": 4,
              "angles": ("фронт", "бік", "спина", "3/4"),
              "fit": {"scale": 1.0, "offset_y": 0.0, "rotation_y": 0.0}},
    "hoodie": {"label": "Худі", "field": "top", "value": "hoodie",
               "color_field": "top_color", "min_photos": 4,
               "angles": ("фронт", "спина", "бік", "деталь логотипа"),
               "fit": {"scale": 1.0, "offset_y": 0.0, "rotation_y": 0.0}},
    "jacket": {"label": "Куртка", "field": "top", "value": "jacket",
               "color_field": "top_color", "min_photos": 4,
               "angles": ("фронт", "спина", "бік", "деталь логотипа"),
               "fit": {"scale": 1.0, "offset_y": 0.0, "rotation_y": 0.0}},
    "tshirt": {"label": "Футболка", "field": "top", "value": "tshirt",
               "color_field": "top_color", "min_photos": 3,
               "angles": ("фронт", "спина", "деталь принта"),
               "fit": {"scale": 1.0, "offset_y": 0.0, "rotation_y": 0.0}},
    "jeans": {"label": "Джинси", "field": "bottoms", "value": "jeans",
              "color_field": "bottom_color", "min_photos": 3,
              "angles": ("фронт", "спина", "бік"),
              "fit": {"scale": 1.0, "offset_y": 0.0, "rotation_y": 0.0}},
    "cap": {"label": "Кепка", "field": "accessory", "value": "cap",
            "color_field": "accessory_color", "min_photos": 3,
            "angles": ("фронт", "бік", "зверху"),
            "fit": {"scale": 1.0, "offset_y": 0.0, "rotation_y": 0.0}},
    "backpack": {"label": "Рюкзак", "field": "accessory", "value": "backpack",
                 "color_field": "accessory_color", "min_photos": 4,
                 "angles": ("спина", "фронт", "бік", "деталь логотипа"),
                 "fit": {"scale": 1.0, "offset_y": 0.0, "rotation_y": 0.0}},
    "watch": {"label": "Годинник", "field": "accessory", "value": "watch",
              "color_field": "accessory_color", "min_photos": 3,
              "angles": ("циферблат", "бік", "ремінець"),
              "fit": {"scale": 1.0, "offset_y": 0.0, "rotation_y": 0.0}},
}
# Бюджет якості скіна (AVATAR_3D.md): річ ≤250 КБ, текстури ≤1024².
SKIN_BUDGET = {"max_glb_kb": 250, "max_triangles": 15000,
               "max_texture_px": 1024, "min_photo_px": 800}


def validate_slot_fit(slot: str, data: object) -> dict | None:
    """Параметри посадки в безпечних межах шаблону слота або None."""
    template = SLOT_TEMPLATES.get(slot)
    if template is None:
        return None
    fit = dict(template["fit"])
    if data is None:
        return fit
    if not isinstance(data, dict):
        return None
    bounds = {"scale": (0.8, 1.25), "offset_y": (-0.15, 0.15),
              "rotation_y": (-180.0, 180.0)}
    for key, (low, high) in bounds.items():
        if key in data:
            try:
                value = float(data[key])
            except (TypeError, ValueError):
                return None
            if not low <= value <= high:
                return None
            fit[key] = value
    return fit


def product_photo_quality(slot: str, photos: list[dict]) -> dict:
    """Автоперевірки фото продукту перед ручною модерацією.

    photos: [{width, height, bytes}]. Повертає прозорий звіт: бренд бачить,
    чого бракує, а не глуху відмову.
    """
    template = SLOT_TEMPLATES[slot]
    checks = {
        "photo_count": len(photos),
        "min_photos": template["min_photos"],
        "enough_angles": len(photos) >= template["min_photos"],
        "all_large_enough": bool(photos) and all(
            max(p["width"], p["height"]) >= SKIN_BUDGET["min_photo_px"]
            for p in photos),
        "angles_required": list(template["angles"]),
    }
    checks["ready_for_review"] = checks["enough_angles"]
    checks["warnings"] = []
    if not checks["enough_angles"]:
        checks["warnings"].append(
            f"Потрібно щонайменше {template['min_photos']} фото: "
            + ", ".join(template["angles"]))
    if photos and not checks["all_large_enough"]:
        checks["warnings"].append(
            f"Фото менші за {SKIN_BUDGET['min_photo_px']} px по довгій "
            "стороні: логотип може «пливти» на 3D-моделі.")
    return checks


# Реакції-емодзі: одна на користувача й допис, перемикається/знімається.
REACTION_EMOJIS = {
    "❤️": "Люблю", "🔥": "Вогонь", "😂": "Смішно",
    "😮": "Вау", "😢": "Сумно", "👏": "Браво",
}


# Місії: прогрес рахується з реальної активності, нагорода — нагородний
# ящик із косметичною річчю. Жодного платного азарту: ящики не продаються,
# вміст і ймовірності прозорі й показані користувачу до відкриття.
MISSIONS = [
    {"key": "first_post", "title": "Перший допис",
     "description": "Опублікуйте свій перший допис", "target": 1, "metric": "posts"},
    {"key": "five_posts", "title": "Автор",
     "description": "Опублікуйте 5 дописів", "target": 5, "metric": "posts"},
    {"key": "first_comment", "title": "Розмова",
     "description": "Напишіть перший коментар", "target": 1, "metric": "comments"},
    {"key": "ten_comments", "title": "Душа компанії",
     "description": "Напишіть 10 коментарів", "target": 10, "metric": "comments"},
    {"key": "first_follower", "title": "Перший підписник",
     "description": "Отримайте першого підписника", "target": 1, "metric": "followers"},
    {"key": "ten_likes", "title": "Популярність",
     "description": "Зберіть 10 лайків на своїх дописах", "target": 10, "metric": "likes_received"},
    {"key": "first_message", "title": "Знайомство",
     "description": "Напишіть перше особисте повідомлення", "target": 1, "metric": "messages_sent"},
    {"key": "profile_bio", "title": "Про себе",
     "description": "Заповніть опис профілю", "target": 1, "metric": "has_bio"},
]
MISSION_BY_KEY = {m["key"]: m for m in MISSIONS}
# Ймовірності рідкості у ящику (показуються користувачу як є).
CRATE_ODDS = {"rare": 60, "epic": 30, "legendary": 10}
# Партнерські скоупи фази 3 (API_DESIGN §4.3): лише каталог/аналітика
# бренду, маркетплейс-читання й вебхуки. Скоупів на повідомлення, списки
# підписників чи дані неповнолітніх немає і не планується.
PARTNER_SCOPES = ("brand:catalog:read", "brand:catalog:write",
                  "brand:analytics:read", "marketplace:read",
                  "webhooks:manage")
MEDIA_UPLOAD_TTL_HOURS = 1


def mission_progress(conn: sqlite3.Connection, user_id: int) -> dict[str, int]:
    row = conn.execute(
        """
        SELECT
          (SELECT COUNT(*) FROM posts WHERE author_id = ?) AS posts,
          (SELECT COUNT(*) FROM comments WHERE author_id = ?) AS comments,
          (SELECT COUNT(*) FROM follows WHERE following_id = ?) AS followers,
          (SELECT COUNT(*) FROM likes l JOIN posts p ON p.id = l.post_id
           WHERE p.author_id = ?) AS likes_received,
          (SELECT COUNT(*) FROM messages WHERE sender_id = ?) AS messages_sent,
          (SELECT CASE WHEN bio <> '' THEN 1 ELSE 0 END
           FROM users WHERE id = ?) AS has_bio
        """,
        (user_id,) * 6).fetchone()
    return {key: row[key] for key in row.keys()}


def validate_avatar_config(data: object) -> dict | None:
    """Повертає очищену конфігурацію або None, якщо є недозволені значення."""
    if not isinstance(data, dict):
        return None
    config = dict(DEFAULT_AVATAR)
    for field, options in AVATAR_OPTIONS.items():
        if field not in data:
            continue
        value = data[field]
        allowed = {option_value for option_value, _ in options}
        if not isinstance(value, str) or value not in allowed:
            return None
        config[field] = value
    for field in FACE_PARAMS:
        if field in data:
            config[field] = clamp_face_param(data[field])
    for field in BODY_PARAMS:
        if field in data:
            config[field] = clamp_build_param(data[field])
    return config


def avatar_config_of(row: object) -> dict:
    """Конфігурація аватара з рядка користувача (або значень за замовчуванням)."""
    raw = None
    try:
        raw = row["avatar_config"]  # type: ignore[index]
    except (KeyError, IndexError, TypeError):
        raw = None
    if raw:
        try:
            parsed = json.loads(raw)
        except (ValueError, TypeError):
            parsed = None
        validated = validate_avatar_config(parsed) if parsed is not None else None
        if validated is not None:
            return validated
    return dict(DEFAULT_AVATAR)


# --------------------------------------------------------------------------
# База даних
# --------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
    display_name TEXT NOT NULL,
    bio TEXT NOT NULL DEFAULT '',
    password_hash TEXT NOT NULL,
    avatar_config TEXT NOT NULL DEFAULT '{}',
    age_band TEXT NOT NULL DEFAULT '13-15'
        CHECK (age_band IN ('13-15', '16-17', '18+')),
    is_private INTEGER NOT NULL DEFAULT 0,
    rules_accepted_at TEXT,
    banned_until TEXT,
    restricted_until TEXT,
    is_business INTEGER NOT NULL DEFAULT 0,
    business_verified INTEGER NOT NULL DEFAULT 0,
    business_name TEXT NOT NULL DEFAULT '',
    business_category TEXT NOT NULL DEFAULT '',
    totp_secret TEXT NOT NULL DEFAULT '',
    totp_enabled_at TEXT,
    totp_last_counter INTEGER NOT NULL DEFAULT -1,
    is_ai INTEGER NOT NULL DEFAULT 0,
    ai_owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    ai_disclosure TEXT NOT NULL DEFAULT '',
    ai_active INTEGER NOT NULL DEFAULT 1,
    city TEXT NOT NULL DEFAULT '',
    beta_tester INTEGER NOT NULL DEFAULT 0,
    beta_wave INTEGER,
    student_domain TEXT NOT NULL DEFAULT '',
    acquisition_source TEXT NOT NULL DEFAULT 'unknown',
    follower_count INTEGER NOT NULL DEFAULT 0,
    following_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS recovery_codes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    code_hash TEXT NOT NULL,
    used_at TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS passkeys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    credential_id TEXT NOT NULL UNIQUE,
    public_key_x TEXT NOT NULL,
    public_key_y TEXT NOT NULL,
    sign_count INTEGER NOT NULL DEFAULT 0,
    label TEXT NOT NULL DEFAULT '',
    transports TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    last_used_at TEXT
);
CREATE TABLE IF NOT EXISTS passkey_challenges (
    challenge_hash TEXT PRIMARY KEY,
    purpose TEXT NOT NULL CHECK (purpose IN ('register', 'login')),
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS city_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    organizer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    city TEXT NOT NULL,
    title TEXT NOT NULL,
    place TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    starts_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'cancelled')),
    price_coins INTEGER NOT NULL DEFAULT 0 CHECK (price_coins >= 0),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS city_event_rsvps (
    event_id INTEGER NOT NULL REFERENCES city_events(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (event_id, user_id)
);
CREATE TABLE IF NOT EXISTS ugc_submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    designer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    field TEXT NOT NULL,
    value TEXT NOT NULL,
    title TEXT NOT NULL,
    edition_size INTEGER NOT NULL CHECK (edition_size BETWEEN 1 AND 100000),
    price_coins INTEGER NOT NULL CHECK (price_coins > 0),
    royalty_percent INTEGER NOT NULL DEFAULT 5
        CHECK (royalty_percent BETWEEN 0 AND 30),
    rights_confirmed INTEGER NOT NULL DEFAULT 0,
    design_hash TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'rejected')),
    review_note TEXT NOT NULL DEFAULT '',
    edition_id INTEGER REFERENCES limited_editions(id),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS quiz_answers (
    day TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    correct INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    PRIMARY KEY (day, user_id)
);
CREATE TABLE IF NOT EXISTS dance_scores (
    day TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    score INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    PRIMARY KEY (day, user_id)
);
CREATE TABLE IF NOT EXISTS limited_editions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    creator_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    field TEXT NOT NULL,
    value TEXT NOT NULL,
    title TEXT NOT NULL,
    edition_size INTEGER NOT NULL CHECK (edition_size BETWEEN 1 AND 100000),
    minted INTEGER NOT NULL DEFAULT 0,
    price_coins INTEGER NOT NULL CHECK (price_coins > 0),
    royalty_percent INTEGER NOT NULL DEFAULT 5
        CHECK (royalty_percent BETWEEN 0 AND 30),
    creator_type TEXT NOT NULL DEFAULT 'brand'
        CHECK (creator_type IN ('brand', 'ugc')),
    limit_per_user INTEGER NOT NULL DEFAULT 1
        CHECK (limit_per_user BETWEEN 1 AND 10),
    resale_cooldown_hours INTEGER NOT NULL DEFAULT 24,
    group_id INTEGER REFERENCES groups(id) ON DELETE SET NULL,
    community_share_percent INTEGER NOT NULL DEFAULT 0
        CHECK (community_share_percent BETWEEN 0 AND 50),
    release_at TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS phygital_codes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    edition_id INTEGER NOT NULL REFERENCES limited_editions(id)
        ON DELETE CASCADE,
    code_hash TEXT NOT NULL UNIQUE,
    redeemed_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    redeemed_at TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS drop_waitlist (
    edition_id INTEGER NOT NULL REFERENCES limited_editions(id)
        ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (edition_id, user_id)
);
CREATE TABLE IF NOT EXISTS edition_watchlist (
    edition_id INTEGER NOT NULL REFERENCES limited_editions(id)
        ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    last_alert_at TEXT,
    created_at TEXT NOT NULL,
    PRIMARY KEY (edition_id, user_id)
);
CREATE TABLE IF NOT EXISTS edition_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    edition_id INTEGER NOT NULL REFERENCES limited_editions(id),
    serial INTEGER NOT NULL,
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    price_paid INTEGER NOT NULL DEFAULT 0,
    acquired_at TEXT NOT NULL,
    authenticity_hash TEXT NOT NULL DEFAULT '',
    UNIQUE (edition_id, serial)
);
CREATE INDEX IF NOT EXISTS idx_edition_items_owner
    ON edition_items(owner_id, acquired_at DESC);
CREATE TABLE IF NOT EXISTS ownership_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL REFERENCES edition_items(id) ON DELETE CASCADE,
    from_user_id INTEGER,
    to_user_id INTEGER NOT NULL,
    price_coins INTEGER NOT NULL DEFAULT 0,
    kind TEXT NOT NULL CHECK (kind IN ('mint', 'resale')),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS marketplace_listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL REFERENCES edition_items(id) ON DELETE CASCADE,
    seller_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    price_coins INTEGER NOT NULL CHECK (price_coins > 0),
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'sold', 'cancelled')),
    created_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_listing_active_item
    ON marketplace_listings(item_id) WHERE status = 'active';
CREATE INDEX IF NOT EXISTS idx_listings_active_recent
    ON marketplace_listings(id DESC) WHERE status = 'active';
CREATE TABLE IF NOT EXISTS marketplace_offers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL REFERENCES marketplace_listings(id)
        ON DELETE CASCADE,
    buyer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    price_coins INTEGER NOT NULL CHECK (price_coins > 0),
    counter_price INTEGER,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'countered', 'accepted',
                          'declined', 'withdrawn', 'expired')),
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_offer_open_buyer
    ON marketplace_offers(listing_id, buyer_id)
    WHERE status IN ('pending', 'countered');
CREATE INDEX IF NOT EXISTS idx_offers_buyer
    ON marketplace_offers(buyer_id, status);
CREATE INDEX IF NOT EXISTS idx_offers_listing
    ON marketplace_offers(listing_id, status);
CREATE TABLE IF NOT EXISTS product_submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    slot TEXT NOT NULL,
    color TEXT NOT NULL DEFAULT '#22252a',
    status TEXT NOT NULL DEFAULT 'in_review'
        CHECK (status IN ('needs_photos', 'in_review', 'approved',
                          'rejected', 'published')),
    photos_json TEXT NOT NULL DEFAULT '[]',
    quality_json TEXT NOT NULL DEFAULT '{}',
    fit_json TEXT NOT NULL DEFAULT '{}',
    edition_size INTEGER NOT NULL DEFAULT 100
        CHECK (edition_size BETWEEN 1 AND 100000),
    price_coins INTEGER NOT NULL DEFAULT 100 CHECK (price_coins > 0),
    rights_confirmed INTEGER NOT NULL DEFAULT 0,
    review_note TEXT NOT NULL DEFAULT '',
    edition_id INTEGER REFERENCES limited_editions(id),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS subscriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan TEXT NOT NULL DEFAULT 'orysa_plus',
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'cancelled')),
    price_coins INTEGER NOT NULL DEFAULT 0,
    started_at TEXT NOT NULL,
    renews_at TEXT,
    cancelled_at TEXT
);
CREATE TABLE IF NOT EXISTS season_passes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    season_key TEXT NOT NULL,
    track TEXT NOT NULL DEFAULT 'premium',
    price_coins INTEGER NOT NULL DEFAULT 0,
    purchased_at TEXT NOT NULL,
    expires_at TEXT,
    UNIQUE (user_id, season_key)
);
CREATE TABLE IF NOT EXISTS gift_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    recipient_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    gift_key TEXT NOT NULL,
    coins INTEGER NOT NULL,
    author_share INTEGER NOT NULL,
    platform_share INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS post_impressions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    mode TEXT NOT NULL DEFAULT 'foryou',
    position INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_impressions_post
    ON post_impressions(post_id);
CREATE INDEX IF NOT EXISTS idx_impressions_user_time
    ON post_impressions(user_id, created_at, post_id);
CREATE TABLE IF NOT EXISTS user_interests (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL DEFAULT 'tag',
    key TEXT NOT NULL,
    weight REAL NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, kind, key)
);
CREATE TABLE IF NOT EXISTS post_completions (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    fraction REAL NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, post_id)
);
CREATE TABLE IF NOT EXISTS strikes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    report_id INTEGER,
    moderator_id INTEGER,
    created_at TEXT NOT NULL,
    expires_at TEXT
);
CREATE TABLE IF NOT EXISTS appeals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    strike_id INTEGER,
    body TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'upheld', 'overturned')),
    created_at TEXT NOT NULL,
    resolved_at TEXT
);
CREATE TABLE IF NOT EXISTS moderation_evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER,
    target_type TEXT NOT NULL,
    target_id INTEGER NOT NULL,
    snapshot TEXT NOT NULL DEFAULT '',
    media_name TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS follow_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    requester_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    target_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    UNIQUE (requester_id, target_id)
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    csrf_token TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL DEFAULT '',
    user_agent TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    author_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body TEXT NOT NULL DEFAULT '',
    image_name TEXT,
    image_alt TEXT NOT NULL DEFAULT '',
    media_kind TEXT NOT NULL DEFAULT 'image',
    media_width INTEGER NOT NULL DEFAULT 0,
    media_height INTEGER NOT NULL DEFAULT 0,
    group_id INTEGER REFERENCES groups(id) ON DELETE SET NULL,
    repost_of_id INTEGER,
    duet_of_id INTEGER,
    duets_allowed INTEGER NOT NULL DEFAULT 1,
    audience TEXT NOT NULL DEFAULT 'public'
        CHECK (audience IN ('public', 'close')),
    held INTEGER NOT NULL DEFAULT 0,
    held_reason TEXT NOT NULL DEFAULT '',
    edit_graph TEXT NOT NULL DEFAULT '{}',
    captions TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'published'
        CHECK (status IN ('draft', 'scheduled', 'published')),
    publish_at TEXT,
    pinned INTEGER NOT NULL DEFAULT 0,
    ai_generated INTEGER NOT NULL DEFAULT 0,
    like_count INTEGER NOT NULL DEFAULT 0,
    comment_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS likes (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, post_id)
);
CREATE TABLE IF NOT EXISTS post_reactions (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    emoji TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, post_id)
);
CREATE INDEX IF NOT EXISTS idx_post_reactions_post
    ON post_reactions(post_id, emoji);
CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    author_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    parent_id INTEGER REFERENCES comments(id) ON DELETE CASCADE,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS follows (
    follower_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    following_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (follower_id, following_id),
    CHECK (follower_id <> following_id)
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    recipient_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body TEXT NOT NULL DEFAULT '',
    voice_name TEXT,
    voice_seconds INTEGER NOT NULL DEFAULT 0,
    attach_name TEXT,
    attach_kind TEXT,
    attach_label TEXT,
    attach_size INTEGER NOT NULL DEFAULT 0,
    world_share INTEGER NOT NULL DEFAULT 0,
    reply_to_id INTEGER REFERENCES messages(id) ON DELETE SET NULL,
    pinned INTEGER NOT NULL DEFAULT 0,
    edited_at TEXT,
    created_at TEXT NOT NULL,
    read_at TEXT,
    CHECK (sender_id <> recipient_id)
);
-- A receipt survives deleting a message, so an old retry cannot restore it.
CREATE TABLE IF NOT EXISTS message_requests (
    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    scope TEXT NOT NULL,
    client_id TEXT NOT NULL,
    fingerprint TEXT,
    scheduled INTEGER NOT NULL DEFAULT 0,
    message_id INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (sender_id, scope, client_id)
);
-- Keep only the last revision per changed message. No old text is retained.
CREATE TABLE IF NOT EXISTS dm_changes (
    revision INTEGER PRIMARY KEY AUTOINCREMENT,
    low_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    high_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message_id INTEGER NOT NULL UNIQUE
);
CREATE INDEX IF NOT EXISTS idx_dm_changes_pair ON dm_changes(low_id, high_id, revision);
CREATE TABLE IF NOT EXISTS scheduled_dms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    recipient_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body TEXT NOT NULL,
    reply_to_id INTEGER REFERENCES messages(id) ON DELETE SET NULL,
    silent INTEGER NOT NULL,
    send_at TEXT NOT NULL,
    failed INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_dm_due ON scheduled_dms(failed,send_at);
CREATE INDEX IF NOT EXISTS idx_dm_sender ON scheduled_dms(sender_id,recipient_id,send_at);
CREATE TABLE IF NOT EXISTS message_saves (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message_id INTEGER NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    PRIMARY KEY(user_id, message_id)
);
CREATE TABLE IF NOT EXISTS message_reactions (
    message_id INTEGER NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    emoji TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (message_id, user_id)
);
CREATE TABLE IF NOT EXISTS typing_state (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    partner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, partner_id)
);
CREATE INDEX IF NOT EXISTS idx_messages_pair
    ON messages(sender_id, recipient_id, id DESC);
CREATE INDEX IF NOT EXISTS idx_messages_inbox_received ON messages(recipient_id,id);
CREATE INDEX IF NOT EXISTS idx_messages_inbox_sent ON messages(sender_id,id);
CREATE INDEX IF NOT EXISTS idx_changes_low ON dm_changes(low_id,revision);
CREATE INDEX IF NOT EXISTS idx_changes_high ON dm_changes(high_id,revision);
CREATE INDEX IF NOT EXISTS idx_messages_unread
    ON messages(recipient_id, read_at);
CREATE TABLE IF NOT EXISTS chat_groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_group_members (
    chat_id INTEGER NOT NULL REFERENCES chat_groups(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role TEXT NOT NULL DEFAULT 'member' CHECK (role IN ('owner', 'member')),
    last_read_message_id INTEGER NOT NULL DEFAULT 0,
    joined_at TEXT NOT NULL,
    PRIMARY KEY (chat_id, user_id)
);
CREATE TABLE IF NOT EXISTS chat_group_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL REFERENCES chat_groups(id) ON DELETE CASCADE,
    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sealed_rooms (
    id TEXT PRIMARY KEY,
    first_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    second_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    first_key TEXT, second_key TEXT, updated_at TEXT NOT NULL,
    CHECK(first_id < second_id), UNIQUE(first_id,second_id)
);
CREATE INDEX IF NOT EXISTS sealed_peer ON sealed_rooms(second_id,first_id);
CREATE TABLE IF NOT EXISTS sealed_packets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room TEXT NOT NULL REFERENCES sealed_rooms(id) ON DELETE CASCADE,
    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    nonce TEXT NOT NULL, packet TEXT NOT NULL, created_at TEXT NOT NULL,
    UNIQUE(room,sender_id,nonce)
);
CREATE INDEX IF NOT EXISTS sealed_stream ON sealed_packets(room,id);
CREATE TABLE IF NOT EXISTS sealed_reads (
    room TEXT NOT NULL REFERENCES sealed_rooms(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    seen INTEGER NOT NULL,
    PRIMARY KEY(room,user_id)
);
CREATE TABLE IF NOT EXISTS chat_topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL REFERENCES chat_groups(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    closed INTEGER NOT NULL DEFAULT 0,
    UNIQUE(chat_id,title)
);
CREATE TABLE IF NOT EXISTS topic_reads (
    topic_id INTEGER NOT NULL REFERENCES chat_topics(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    seen INTEGER NOT NULL,
    PRIMARY KEY(topic_id,user_id)
);
CREATE TABLE IF NOT EXISTS chat_commands (
    chat_id INTEGER NOT NULL REFERENCES chat_groups(id) ON DELETE CASCADE,
    command TEXT NOT NULL,
    label TEXT NOT NULL,
    response TEXT NOT NULL,
    PRIMARY KEY(chat_id,command)
);
CREATE TABLE IF NOT EXISTS chat_bot_keys (
    digest TEXT PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    command TEXT NOT NULL,
    UNIQUE(chat_id, command),
    FOREIGN KEY(chat_id,command) REFERENCES chat_commands(chat_id,command) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS chat_bot_events (
    ticket TEXT PRIMARY KEY,
    digest TEXT NOT NULL REFERENCES chat_bot_keys(digest) ON DELETE CASCADE,
    message_id INTEGER NOT NULL UNIQUE REFERENCES chat_group_messages(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS bot_pending ON chat_bot_events(digest,message_id);
CREATE TABLE IF NOT EXISTS group_reactions (
    message_id INTEGER NOT NULL REFERENCES chat_group_messages(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    emoji TEXT NOT NULL,
    PRIMARY KEY (message_id,user_id)
);
CREATE TABLE IF NOT EXISTS group_saves (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message_id INTEGER NOT NULL REFERENCES chat_group_messages(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id,message_id)
);
CREATE INDEX IF NOT EXISTS idx_sealed_reads_owner ON sealed_reads(user_id,seen);
CREATE INDEX IF NOT EXISTS idx_topic_reads_owner ON topic_reads(user_id,seen);
CREATE INDEX IF NOT EXISTS idx_chat_group_messages_chat
    ON chat_group_messages(chat_id, id);
CREATE INDEX IF NOT EXISTS idx_chat_group_members_user
    ON chat_group_members(user_id, chat_id);
CREATE INDEX IF NOT EXISTS idx_typing_updated
    ON typing_state(updated_at);
CREATE TABLE IF NOT EXISTS api_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    token_hash TEXT NOT NULL UNIQUE,
    scope TEXT NOT NULL DEFAULT 'read' CHECK (scope IN ('read', 'write')),
    last_used_at TEXT,
    expires_at TEXT,
    revoked_at TEXT,
    family_id TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL DEFAULT 'access' CHECK (kind IN ('access', 'refresh')),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS webhooks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    secret TEXT NOT NULL,
    events TEXT NOT NULL DEFAULT 'edition.sale',
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS partner_keys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    key_hash TEXT NOT NULL UNIQUE,
    key_prefix TEXT NOT NULL DEFAULT '',
    scopes TEXT NOT NULL DEFAULT 'brand:catalog:read',
    last_used_at TEXT,
    expires_at TEXT,
    revoked_at TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_partner_keys_user
    ON partner_keys(user_id, revoked_at);
CREATE TABLE IF NOT EXISTS media_uploads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    upload_id TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('image', 'video')),
    declared_size INTEGER NOT NULL DEFAULT 0,
    size INTEGER NOT NULL DEFAULT 0,
    media_name TEXT,
    media_width INTEGER NOT NULL DEFAULT 0,
    media_height INTEGER NOT NULL DEFAULT 0,
    sha256 TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'initiated'
        CHECK (status IN ('initiated', 'uploaded', 'consumed', 'expired')),
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    completed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_media_uploads_user
    ON media_uploads(user_id, status);
CREATE TABLE IF NOT EXISTS webhook_outbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    webhook_id INTEGER NOT NULL REFERENCES webhooks(id) ON DELETE CASCADE,
    event TEXT NOT NULL,
    payload TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'sent', 'dead')),
    attempts INTEGER NOT NULL DEFAULT 0,
    next_attempt_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    sent_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_webhook_outbox_due
    ON webhook_outbox(status, next_attempt_at);
CREATE TABLE IF NOT EXISTS analytics_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    event TEXT NOT NULL,
    props_json TEXT NOT NULL DEFAULT '{}',
    dedupe_key TEXT UNIQUE,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_analytics_event_time
    ON analytics_events(event, created_at);
CREATE TABLE IF NOT EXISTS marketing_spend (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents >= 0),
    period_start TEXT NOT NULL,
    period_end TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_marketing_spend_period
    ON marketing_spend(period_start, period_end, channel);
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    actor_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('like', 'comment', 'follow', 'message', 'mention', 'repost', 'gift', 'duet', 'collab', 'watch', 'offer', 'referral')),
    post_id INTEGER REFERENCES posts(id) ON DELETE CASCADE,
    message_id INTEGER REFERENCES messages(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    read_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_notifications_user
    ON notifications(user_id, id DESC);
CREATE TABLE IF NOT EXISTS inventory (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    field TEXT NOT NULL,
    value TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'starter',
    acquired_at TEXT NOT NULL,
    PRIMARY KEY (user_id, field, value)
);
CREATE TABLE IF NOT EXISTS mission_claims (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    mission_key TEXT NOT NULL,
    claimed_at TEXT NOT NULL,
    PRIMARY KEY (user_id, mission_key)
);
CREATE TABLE IF NOT EXISTS crates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    source TEXT NOT NULL,
    created_at TEXT NOT NULL,
    opened_at TEXT,
    reward_field TEXT,
    reward_value TEXT,
    reward_rarity TEXT
);
CREATE INDEX IF NOT EXISTS idx_crates_user ON crates(user_id, opened_at);
CREATE TABLE IF NOT EXISTS blocks (
    blocker_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    blocked_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (blocker_id, blocked_id),
    CHECK (blocker_id <> blocked_id)
);
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reporter_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    target_type TEXT NOT NULL,
    target_id INTEGER NOT NULL,
    category TEXT NOT NULL DEFAULT 'other',
    priority INTEGER NOT NULL DEFAULT 10,
    reason TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'resolved')),
    snapshot TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    resolved_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_reports_status ON reports(status, id DESC);
CREATE TABLE IF NOT EXISTS tag_follows (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tag TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, tag)
);
CREATE TABLE IF NOT EXISTS post_tags (
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    tag TEXT NOT NULL,
    PRIMARY KEY (post_id, tag)
);
CREATE INDEX IF NOT EXISTS idx_post_tags_tag ON post_tags(tag, post_id DESC);
CREATE TABLE IF NOT EXISTS profile_models (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    settings TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK (revision > 0)
);
CREATE TABLE IF NOT EXISTS world_choices (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    item TEXT NOT NULL CHECK (item IN ('coat','like','bookmark')),
    value INTEGER NOT NULL CHECK (value BETWEEN 0 AND 3),
    PRIMARY KEY (user_id,item)
);
CREATE TABLE IF NOT EXISTS user_prefs (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    notify_likes INTEGER NOT NULL DEFAULT 1,
    notify_comments INTEGER NOT NULL DEFAULT 1,
    notify_follows INTEGER NOT NULL DEFAULT 1,
    notify_messages INTEGER NOT NULL DEFAULT 1,
    notify_mentions INTEGER NOT NULL DEFAULT 1,
    time_reminder_minutes INTEGER NOT NULL DEFAULT 0,
    personalization INTEGER NOT NULL DEFAULT 1,
    onboarded INTEGER NOT NULL DEFAULT 0,
    language TEXT NOT NULL DEFAULT 'uk',
    quiet_start INTEGER NOT NULL DEFAULT 22,
    quiet_end INTEGER NOT NULL DEFAULT 8,
    tz_offset_minutes INTEGER NOT NULL DEFAULT 0,
    push_social INTEGER NOT NULL DEFAULT 0,
    push_daily_cap INTEGER NOT NULL DEFAULT 20
);
CREATE TABLE IF NOT EXISTS feed_less (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    author_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, author_id)
);
CREATE TABLE IF NOT EXISTS polls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL UNIQUE REFERENCES posts(id) ON DELETE CASCADE,
    question TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS poll_options (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    poll_id INTEGER NOT NULL REFERENCES polls(id) ON DELETE CASCADE,
    label TEXT NOT NULL,
    position INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS poll_votes (
    poll_id INTEGER NOT NULL REFERENCES polls(id) ON DELETE CASCADE,
    option_id INTEGER NOT NULL REFERENCES poll_options(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (poll_id, user_id)
);
CREATE TABLE IF NOT EXISTS group_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    created_by INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL DEFAULT 'meetup' CHECK (kind IN ('meetup', 'contest')),
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    starts_at TEXT NOT NULL,
    ends_at TEXT,
    status TEXT NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'finished')),
    winner_entry_id INTEGER,
    finalized_at TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS event_rsvps (
    event_id INTEGER NOT NULL REFERENCES group_events(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (event_id, user_id)
);
CREATE TABLE IF NOT EXISTS contest_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id INTEGER NOT NULL REFERENCES group_events(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    avatar_config TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (event_id, user_id)
);
CREATE TABLE IF NOT EXISTS contest_votes (
    entry_id INTEGER NOT NULL REFERENCES contest_entries(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (entry_id, user_id)
);
CREATE TABLE IF NOT EXISTS idempotency_keys (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    key TEXT NOT NULL,
    response TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, key)
);
CREATE TABLE IF NOT EXISTS group_channels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'chat' CHECK (kind IN ('chat','announce','looks')),
    created_by INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    price_coins INTEGER NOT NULL DEFAULT 0 CHECK (price_coins >= 0),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS channel_access (
    channel_id INTEGER NOT NULL REFERENCES group_channels(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    price_coins INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (channel_id, user_id)
);
CREATE TABLE IF NOT EXISTS platform_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stream TEXT NOT NULL,
    amount_coins INTEGER NOT NULL,
    payer_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    recipient_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    ref_id INTEGER,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_platform_ledger_stream
    ON platform_ledger(stream, id DESC);
CREATE TABLE IF NOT EXISTS event_tickets (
    event_id INTEGER NOT NULL REFERENCES city_events(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    price_coins INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (event_id, user_id)
);
CREATE TABLE IF NOT EXISTS channel_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_id INTEGER NOT NULL REFERENCES group_channels(id) ON DELETE CASCADE,
    author_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS game_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day TEXT NOT NULL,
    theme TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    avatar_config TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (day, user_id)
);
CREATE TABLE IF NOT EXISTS game_votes (
    day TEXT NOT NULL,
    entry_id INTEGER NOT NULL REFERENCES game_entries(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (day, user_id)
);
CREATE TABLE IF NOT EXISTS gifts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    recipient_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    field TEXT NOT NULL,
    value TEXT NOT NULL,
    message TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS gift_tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    field TEXT NOT NULL,
    value TEXT NOT NULL,
    message TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    claimed_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    claimed_at TEXT,
    returned_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_gift_tickets_sender
    ON gift_tickets(sender_id, claimed_at, returned_at);
CREATE TABLE IF NOT EXISTS stories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body TEXT NOT NULL DEFAULT '',
    image_name TEXT,
    media_kind TEXT NOT NULL DEFAULT 'image',
    media_width INTEGER NOT NULL DEFAULT 0,
    media_height INTEGER NOT NULL DEFAULT 0,
    audience TEXT NOT NULL DEFAULT 'public'
        CHECK (audience IN ('public', 'close')),
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_stories_user ON stories(user_id, expires_at);
CREATE TABLE IF NOT EXISTS wallets (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    balance INTEGER NOT NULL DEFAULT 0 CHECK (balance >= 0)
);
CREATE TABLE IF NOT EXISTS coin_transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    amount INTEGER NOT NULL,
    reason TEXT NOT NULL,
    ref_id INTEGER,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_coin_tx_user
    ON coin_transactions(user_id, created_at);
CREATE TABLE IF NOT EXISTS animated_gifts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    recipient_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    gift_key TEXT NOT NULL,
    message TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_animated_gifts_recipient
    ON animated_gifts(recipient_id, id DESC);
CREATE TABLE IF NOT EXISTS live_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    host_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL DEFAULT '',
    is_ai INTEGER NOT NULL DEFAULT 0,
    started_at TEXT NOT NULL,
    ended_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_live_active ON live_sessions(ended_at, id DESC);
CREATE TABLE IF NOT EXISTS live_chat (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    live_id INTEGER NOT NULL REFERENCES live_sessions(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS webrtc_signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    recipient_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('offer', 'answer', 'ice')),
    payload TEXT NOT NULL,
    call_id INTEGER REFERENCES calls(id) ON DELETE CASCADE,
    group_call_id INTEGER REFERENCES group_call_rooms(id)
        ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    delivered_at TEXT
);
CREATE TABLE IF NOT EXISTS calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    caller_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    callee_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    mode TEXT NOT NULL DEFAULT 'audio'
        CHECK (mode IN ('audio', 'video', 'avatar')),
    status TEXT NOT NULL DEFAULT 'ringing'
        CHECK (status IN ('ringing','accepted','declined','ended','missed')),
    created_at TEXT NOT NULL,
    answered_at TEXT,
    ended_at TEXT,
    CHECK (caller_id <> callee_id)
);
CREATE INDEX IF NOT EXISTS idx_calls_callee
    ON calls(callee_id, status, id DESC);
CREATE INDEX IF NOT EXISTS idx_calls_caller
    ON calls(caller_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_webrtc_recipient
    ON webrtc_signals(recipient_id, delivered_at, id);
CREATE INDEX IF NOT EXISTS idx_users_followers
    ON users(follower_count DESC, id DESC);
CREATE TABLE IF NOT EXISTS group_call_rooms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    channel_id INTEGER NOT NULL REFERENCES group_channels(id)
        ON DELETE CASCADE,
    host_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    mode TEXT NOT NULL DEFAULT 'audio'
        CHECK (mode IN ('audio', 'video', 'avatar')),
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'ended')),
    max_participants INTEGER NOT NULL DEFAULT 8
        CHECK (max_participants BETWEEN 2 AND 8),
    created_at TEXT NOT NULL,
    ended_at TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_group_call_one_active
    ON group_call_rooms(channel_id) WHERE status = 'active';
CREATE INDEX IF NOT EXISTS idx_group_call_host
    ON group_call_rooms(host_id, created_at DESC);
CREATE TABLE IF NOT EXISTS group_call_participants (
    room_id INTEGER NOT NULL REFERENCES group_call_rooms(id)
        ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    mode TEXT NOT NULL DEFAULT 'audio'
        CHECK (mode IN ('audio', 'video', 'avatar')),
    muted INTEGER NOT NULL DEFAULT 0,
    moderator_muted INTEGER NOT NULL DEFAULT 0,
    joined_at TEXT NOT NULL,
    left_at TEXT,
    kicked_at TEXT,
    PRIMARY KEY (room_id, user_id)
);
CREATE INDEX IF NOT EXISTS idx_group_call_participants_active
    ON group_call_participants(room_id, left_at, kicked_at);
CREATE TABLE IF NOT EXISTS bookmarks (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, post_id)
);
CREATE INDEX IF NOT EXISTS idx_bookmarks_user ON bookmarks(user_id, created_at DESC);
CREATE TABLE IF NOT EXISTS groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL COLLATE NOCASE UNIQUE,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    privacy TEXT NOT NULL DEFAULT 'public'
        CHECK (privacy IN ('public', 'private')),
    rules TEXT NOT NULL DEFAULT '',
    language TEXT NOT NULL DEFAULT '',
    city TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL DEFAULT 'community'
        CHECK (kind IN ('community', 'campus')),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS group_members (
    group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role TEXT NOT NULL DEFAULT 'member'
        CHECK (role IN ('owner', 'moderator', 'member')),
    joined_at TEXT NOT NULL,
    PRIMARY KEY (group_id, user_id)
);
CREATE TABLE IF NOT EXISTS group_join_requests (
    group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (group_id, user_id)
);
CREATE INDEX IF NOT EXISTS idx_group_members_user ON group_members(user_id);
CREATE TABLE IF NOT EXISTS auth_tokens (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    purpose TEXT NOT NULL CHECK (purpose IN ('verify_email', 'reset_password')),
    email TEXT NOT NULL DEFAULT '',
    expires_at TEXT NOT NULL,
    used_at TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_auth_tokens_user
    ON auth_tokens(user_id, purpose, used_at);
CREATE TABLE IF NOT EXISTS mail_outbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipient TEXT NOT NULL,
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'sent', 'failed')),
    created_at TEXT NOT NULL,
    sent_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_mail_outbox_status ON mail_outbox(status, id);
CREATE INDEX IF NOT EXISTS idx_posts_created ON posts(created_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS idx_posts_author ON posts(author_id, id DESC);
CREATE INDEX IF NOT EXISTS idx_posts_group ON posts(group_id, id DESC);
CREATE INDEX IF NOT EXISTS idx_posts_group_created
    ON posts(group_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_posts_quality
    ON posts((like_count + comment_count * 2) DESC, id DESC);
CREATE INDEX IF NOT EXISTS idx_likes_post ON likes(post_id);
CREATE INDEX IF NOT EXISTS idx_follows_following ON follows(following_id);
CREATE INDEX IF NOT EXISTS idx_inventory_user ON inventory(user_id);
CREATE INDEX IF NOT EXISTS idx_stories_expires ON stories(expires_at);
CREATE INDEX IF NOT EXISTS idx_comments_post ON comments(post_id, id);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_blocks_blocked
    ON blocks(blocked_id, blocker_id);
CREATE INDEX IF NOT EXISTS idx_posts_scheduled
    ON posts(status, publish_at);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_user ON audit_log(user_id, id DESC);
CREATE TABLE IF NOT EXISTS media_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER REFERENCES posts(id) ON DELETE CASCADE,
    source_name TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'video',
    status TEXT NOT NULL DEFAULT 'queued',
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS support_tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    priority TEXT NOT NULL DEFAULT 'P2' CHECK (priority IN ('P0','P1','P2','P3')),
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS push_subscriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    endpoint TEXT NOT NULL UNIQUE,
    p256dh TEXT NOT NULL DEFAULT '',
    auth TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_push_sub_user ON push_subscriptions(user_id);
CREATE TABLE IF NOT EXISTS push_outbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'sent', 'failed')),
    created_at TEXT NOT NULL,
    sent_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_push_outbox_status ON push_outbox(status, id);
CREATE TABLE IF NOT EXISTS post_views (
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    viewer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    viewed_on TEXT NOT NULL,
    PRIMARY KEY (post_id, viewer_id, viewed_on)
);
CREATE INDEX IF NOT EXISTS idx_post_views_post ON post_views(post_id);
CREATE TABLE IF NOT EXISTS beta_invites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code_hash TEXT NOT NULL UNIQUE,
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    wave INTEGER NOT NULL DEFAULT 1 CHECK (wave BETWEEN 0 AND 3),
    max_uses INTEGER NOT NULL DEFAULT 1 CHECK (max_uses BETWEEN 1 AND 100),
    uses INTEGER NOT NULL DEFAULT 0,
    expires_at TEXT,
    revoked_at TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS referral_codes (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    code TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS referrals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    referrer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    referred_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    rewarded INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS beta_applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT '',
    device TEXT NOT NULL DEFAULT '',
    interest TEXT NOT NULL DEFAULT 'look'
        CHECK (interest IN ('look','video','design','brand','community')),
    note TEXT NOT NULL DEFAULT '',
    contact TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'new'
        CHECK (status IN ('new','invited','declined')),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS beta_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL DEFAULT 'idea'
        CHECK (kind IN ('bug','idea','friction','survey')),
    rating INTEGER CHECK (rating BETWEEN 1 AND 5),
    body TEXT NOT NULL,
    page TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'new'
        CHECK (status IN ('new','planned','done','declined')),
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_beta_feedback_status
    ON beta_feedback(status, id DESC);
CREATE TABLE IF NOT EXISTS experiment_assignments (
    experiment TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    variant TEXT NOT NULL CHECK (variant IN ('a', 'b')),
    assigned_at TEXT NOT NULL,
    PRIMARY KEY (experiment, user_id)
);
CREATE TABLE IF NOT EXISTS close_friends (
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    friend_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (owner_id, friend_id),
    CHECK (owner_id <> friend_id)
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


_wal_ready: set = set()
_wal_lock = threading.Lock()


def connect(db_path: str) -> sqlite3.Connection:
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    # journal_mode=WAL на кожному підключенні коштує мілісекунди й
    # бере write-lock; режим зберігається у файлі бази, тож у межах
    # процесу ставимо його один раз на шлях.
    if db_path not in _wal_ready:
        with _wal_lock:
            if db_path not in _wal_ready:
                conn.execute("PRAGMA journal_mode = WAL")
                _wal_ready.add(db_path)
    conn.execute("PRAGMA busy_timeout = 5000")
    # Продуктивність етап 2: NORMAL безпечний у WAL (втрата лише
    # останніх транзакцій при втраті живлення ОС, не пошкодження),
    # більший кеш сторінок і тимчасові таблиці в пам'яті.
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA cache_size = -4000")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute("PRAGMA mmap_size = 16777216")
    # Unicode-нижній регістр для пошуку всіма мовами (LIKE у SQLite
    # ігнорує регістр лише для ASCII).
    conn.create_function(
        "ulower", 1, lambda v: str(v).lower() if v is not None else None)
    return conn


class immediate:
    """BEGIN IMMEDIATE: серіалізує письменників, щоб перевірка+запис були
    атомарними проти паралельних запитів (гонки економіки/токенів)."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def __enter__(self) -> sqlite3.Connection:
        self.conn.execute("BEGIN IMMEDIATE")
        return self.conn

    def __exit__(self, exc_type, exc, tb) -> bool:
        if exc_type is None:
            self.conn.commit()
        else:
            self.conn.rollback()
        return False


ASSISTANT_TOPICS = (
    (("привіт", "вітаю", "hello", "hi", "добрий"),
     "Привіт! Я офіційний ШІ-помічник Orysa. Можу підказати про дописи, "
     "аватар і гардероб, місії й монети, магазин і маркетплейс, безпеку "
     "та налаштування. Просто напишіть, що шукаєте."),
    (("нік", "username", "ім'я користувача", "змінити ім"),
     "Нік змінюється в «Налаштування» → «Нік (username)»: новий нік "
     "3–30 символів (латиниця, цифри, _), зміна — раз на 30 днів. "
     "Старий нік одразу звільняється."),
    (("парол", "password", "забув", "віднов"),
     "Пароль змінюється в «Налаштування» → «Email і пароль». Якщо ви "
     "втратили доступ і email не підтверджено, напишіть у підтримку "
     "через сторінку /help — оператор допоможе вручну."),
    (("безпек", "скарж", "скарг", "report", "блок", "шахрай", "правил"),
     "Безпека: кнопка «Скарга» є на дописах, профілях і повідомленнях. "
     "Заблокувати людину можна в її профілі — блок одразу припиняє "
     "спілкування. Правила спільноти — на сторінці /rules."),
    (("допис", "пост", "опублікув", "створити", "post"),
     "Допис створюється кнопкою «+» внизу або у стрічці: текст, фото "
     "чи відео. Чернетки й заплановані дописи — на сторінці /drafts."),
    (("аватар", "образ", "3d", "3д", "вигляд", "look"),
     "У профілі відкрийте «3D-студія» для обкладинки й рухів моделі. "
     "У «Примірці» можна змінити одяг, зачіску та кімнату аватара. "
     "Образ із фото (18+) доступний на /photo3d. Фото "
     "обробляється лише на вашому пристрої й нікуди не надсилається."),
    (("гардероб", "одяг", "речі", "скін", "wardrobe"),
     "У профілі відкрийте «Гардероб». Виберіть річ, "
     "приміряйте її та збережіть образ. Нові речі шукайте у магазині."),
    (("монет", "coins", "зароб", "баланс", "гаманець"),
     "Монети заробляються активністю: місії, дописи, турніри образів. "
     "Баланс і історія — у «Гаманці» (/wallet). Монети не купуються "
     "за випадковість: жодного платного гемблінгу в Orysa немає."),
    (("місі", "ящик", "скринь", "crate", "завданн"),
     "Місії дня й тижня — на сторінці /missions. За виконані місії "
     "даються ящики з косметикою; вміст і шанси (60/30/10) відкриті "
     "заздалегідь, ящики лише за активність, не за гроші."),
    (("магазин", "купити", "shop", "цін", "price"),
     "Магазин і маркетплейс — одна вітрина: кнопка «Приміряти» показує "
     "річ на вашому аватарі до покупки. Ціни прозорі, тиражі видань "
     "відкриті, таймерів тиску немає."),
    (("подарун", "gift", "подарувати"),
     "Подарунок надсилається зі сторінки автора або з його профілю "
     "за два дотики. Автори отримують 70% вартості подарунків — "
     "це відкрито на сторінці /pricing."),
    (("підписк", "orysa+", "плюс", "premium"),
     "Orysa+ — підписка з додатковою косметикою й бейджем; скасування "
     "в один дотик у налаштуваннях, без прихованих умов. Ціни за "
     "країнами — на /pricing."),
    (("спільнот", "груп", "community", "group"),
     "Спільноти — у розділі «Люди» та на головній рейці. У спільнотах "
     "є сцени аватарів, канали й турніри образів. Приватні спільноти "
     "видимі лише учасникам."),
    (("ефір", "стрім", "live", "трансляц"),
     "Ефіри — вкладка Live. Ведучий показує свій аватар, глядачі "
     "пишуть у чат і дарують подарунки. ШІ-ефіри завжди позначені "
     "міткою ШІ."),
    (("дзвін", "дзвон", "call", "відеодзвін"),
     "Дзвінки доступні взаємним підписникам: голос, відео або режим "
     "аватара. Історія дзвінків — на сторінці /calls."),
    (("налаштуван", "settings", "тема", "мов", "language"),
     "Налаштування — у профілі: мова (40 мов), тема, сповіщення, "
     "тихі години, приватність, сесії пристроїв і двофакторний захист."),
    (("допомог", "help", "підтримк", "питання", "що ти вмієш"),
     "Я відповідаю на питання про Orysa: дописи, аватар, гардероб, "
     "місії й монети, магазин, спільноти, ефіри, дзвінки, безпеку й "
     "налаштування. Повна довідка — на сторінці /help."),
)


def assistant_reply(body: str, age_band: str) -> str:
    """Локальна відповідь ШІ-помічника: лише білий список тем Orysa.

    Жодних зовнішніх API, жодних приватних стосунків чи порад фахівця.
    Неповнолітнім — лише довідковий режим за тими самими темами довідки.
    """
    text = (body or "").lower()
    for keywords, answer in ASSISTANT_TOPICS:
        if any(word in text for word in keywords):
            return answer
    if age_band != "18+":
        return ("Я — офіційний ШІ-помічник Orysa і відповідаю лише на "
                "питання про застосунок. Оберіть тему: дописи, аватар, "
                "гардероб, місії, магазин, безпека або налаштування. "
                "Повна довідка — /help.")
    return ("Можу допомогти лише з питаннями про Orysa. Спробуйте: "
            "«як змінити нік», «як заробити монети», «як приміряти річ», "
            "«як поскаржитися». Повна довідка — на сторінці /help.")


def ensure_ai_assistant(db_path: str) -> None:
    """Створює офіційний акаунт ШІ-помічника, якщо його ще немає.

    Акаунт системний: пароль — випадковий хеш (вхід неможливий),
    власника-людини немає, в економіці й підписках не бере участі.
    """
    try:
        with connect(db_path) as conn:
            row = conn.execute(
                "SELECT id FROM users WHERE username = ?",
                (ASSISTANT_USERNAME,)).fetchone()
            if row is not None:
                conn.execute(
                    "UPDATE users SET is_ai = 1, is_assistant = 1,"
                    " ai_active = 1 WHERE id = ?", (row["id"],))
                conn.commit()
                return
            conn.execute(
                "INSERT INTO users (username, display_name, bio,"
                " password_hash, age_band, is_private, rules_accepted_at,"
                " is_ai, is_assistant, ai_disclosure, created_at)"
                " VALUES (?, ?, ?, ?, '18+', 0, ?, 1, 1, ?, ?)",
                (ASSISTANT_USERNAME, ASSISTANT_NAME,
                 "Офіційний ШІ-помічник Orysa. Не людина.",
                 hash_password(secrets.token_urlsafe(48)),
                 now_iso(), ASSISTANT_DISCLOSURE, now_iso()))
            conn.commit()
    except sqlite3.Error:
        pass


def init_db(db_path: str) -> None:
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)
        # Міграція для баз, створених до появи 3D-аватара.
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
        if "avatar_config" not in columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN avatar_config TEXT NOT NULL DEFAULT '{}'")
            conn.commit()
        if "is_admin" not in columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN is_admin INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        if "email" not in columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN email TEXT NOT NULL DEFAULT ''")
            conn.commit()
        if "email_verified_at" not in columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN email_verified_at TEXT")
            conn.commit()
        beta_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(beta_applications)")}
        if "contact" not in beta_columns:
            conn.execute(
                "ALTER TABLE beta_applications ADD COLUMN contact"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        coin_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(coin_transactions)")}
        if "ref_id" not in coin_columns:
            conn.execute(
                "ALTER TABLE coin_transactions ADD COLUMN ref_id INTEGER")
            conn.commit()
        session_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(sessions)")}
        if "last_seen_at" not in session_columns:
            conn.execute(
                "ALTER TABLE sessions ADD COLUMN last_seen_at"
                " TEXT NOT NULL DEFAULT ''")
            conn.execute(
                "UPDATE sessions SET last_seen_at = created_at"
                " WHERE last_seen_at = ''")
            conn.commit()
        if "user_agent" not in session_columns:
            conn.execute(
                "ALTER TABLE sessions ADD COLUMN user_agent"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        post_columns = {row["name"]
                        for row in conn.execute("PRAGMA table_info(posts)")}
        if "image_name" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN image_name TEXT")
            conn.commit()
        pref_columns = {row[1] for row in conn.execute(
            "PRAGMA table_info(user_prefs)")}
        if "language" not in pref_columns:
            conn.execute("ALTER TABLE user_prefs ADD COLUMN language"
                         " TEXT NOT NULL DEFAULT 'uk'")
            conn.commit()
        if "notify_mentions" not in pref_columns:
            conn.execute("ALTER TABLE user_prefs ADD COLUMN notify_mentions"
                         " INTEGER NOT NULL DEFAULT 1")
            conn.commit()
        notif_sql = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table'"
            " AND name = 'notifications'").fetchone()
        if notif_sql and "'referral'" not in notif_sql[0]:
            conn.executescript("""
                ALTER TABLE notifications RENAME TO notifications_old;
                CREATE TABLE notifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    actor_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    kind TEXT NOT NULL CHECK (kind IN
                        ('like', 'comment', 'follow', 'message', 'mention', 'repost', 'gift', 'duet', 'collab', 'watch', 'offer', 'referral')),
                    post_id INTEGER REFERENCES posts(id) ON DELETE CASCADE,
                    message_id INTEGER REFERENCES messages(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL,
                    read_at TEXT
                );
                INSERT INTO notifications SELECT * FROM notifications_old;
                DROP TABLE notifications_old;
                CREATE INDEX IF NOT EXISTS idx_notifications_user
                    ON notifications(user_id, id DESC);
            """)
            conn.commit()
        if "onboarded" not in pref_columns:
            conn.execute("ALTER TABLE user_prefs ADD COLUMN onboarded"
                         " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        if "media_kind" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN media_kind"
                         " TEXT NOT NULL DEFAULT 'image'")
            conn.commit()
        for column in ("media_width", "media_height"):
            if column not in post_columns:
                conn.execute(f"ALTER TABLE posts ADD COLUMN {column}"
                             " INTEGER NOT NULL DEFAULT 0")
                conn.commit()
        story_columns = {row["name"] for row in
                         conn.execute("PRAGMA table_info(stories)")}
        for column in ("media_width", "media_height"):
            if story_columns and column not in story_columns:
                conn.execute(f"ALTER TABLE stories ADD COLUMN {column}"
                             " INTEGER NOT NULL DEFAULT 0")
                conn.commit()
        if "repost_of_id" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN repost_of_id INTEGER")
            conn.commit()
        if "group_id" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN group_id INTEGER"
                " REFERENCES groups(id) ON DELETE SET NULL")
            conn.commit()
        if "duet_of_id" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN duet_of_id INTEGER")
            conn.commit()
        if "duets_allowed" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN duets_allowed"
                " INTEGER NOT NULL DEFAULT 1")
            conn.commit()
        if "captions" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN captions"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        if "held" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN held"
                " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        if "held_reason" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN held_reason"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        if "edit_graph" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN edit_graph"
                " TEXT NOT NULL DEFAULT '{}'")
            conn.commit()
        if "captions_en" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN captions_en"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        conn.execute(
            "CREATE TABLE IF NOT EXISTS edit_templates ("
            " id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,"
            " name TEXT NOT NULL, graph TEXT NOT NULL DEFAULT '{}',"
            " created_at TEXT NOT NULL)")
        template_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(edit_templates)")}
        for column, ddl in (("is_public", "INTEGER NOT NULL DEFAULT 0"),
                            ("uses", "INTEGER NOT NULL DEFAULT 0")):
            if template_columns and column not in template_columns:
                conn.execute(
                    f"ALTER TABLE edit_templates ADD COLUMN {column} {ddl}")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS trend_aggregates ("
            " tag TEXT PRIMARY KEY, uses INTEGER NOT NULL DEFAULT 0,"
            " people INTEGER NOT NULL DEFAULT 0,"
            " commenters INTEGER NOT NULL DEFAULT 0,"
            " savers INTEGER NOT NULL DEFAULT 0,"
            " score INTEGER NOT NULL DEFAULT 0,"
            " computed_at TEXT NOT NULL)")
        conn.commit()
        conn.execute(
            "CREATE TABLE IF NOT EXISTS saved_looks ("
            " id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,"
            " name TEXT NOT NULL, config TEXT NOT NULL DEFAULT '{}',"
            " is_public INTEGER NOT NULL DEFAULT 0,"
            " uses INTEGER NOT NULL DEFAULT 0,"
            " created_at TEXT NOT NULL)")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_saved_looks_user"
            " ON saved_looks(user_id)")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_saved_looks_public"
            " ON saved_looks(is_public, uses)")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS post_collaborators ("
            " post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,"
            " user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,"
            " invited_by INTEGER NOT NULL,"
            " status TEXT NOT NULL DEFAULT 'invited'"
            " CHECK (status IN ('invited', 'accepted')),"
            " created_at TEXT NOT NULL, responded_at TEXT,"
            " PRIMARY KEY (post_id, user_id))")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_post_collaborators_user"
            " ON post_collaborators(user_id, status)")
        conn.commit()
        edition_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(limited_editions)")}
        for column, ddl in (
                ("creator_type", "TEXT NOT NULL DEFAULT 'brand'"),
                ("limit_per_user", "INTEGER NOT NULL DEFAULT 1"),
                ("resale_cooldown_hours",
                 "INTEGER NOT NULL DEFAULT 24"),
                ("group_id", "INTEGER"),
                ("community_share_percent",
                 "INTEGER NOT NULL DEFAULT 0"),
                ("release_at", "TEXT")):
            if edition_columns and column not in edition_columns:
                conn.execute(
                    f"ALTER TABLE limited_editions ADD COLUMN {column}"
                    f" {ddl}")
        conn.commit()
        item_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(edition_items)")}
        if item_columns and "authenticity_hash" not in item_columns:
            conn.execute(
                "ALTER TABLE edition_items ADD COLUMN authenticity_hash"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        pref_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(user_prefs)")}
        for column, ddl in (
                ("quiet_start", "INTEGER NOT NULL DEFAULT 22"),
                ("quiet_end", "INTEGER NOT NULL DEFAULT 8"),
                ("tz_offset_minutes", "INTEGER NOT NULL DEFAULT 0"),
                ("push_social", "INTEGER NOT NULL DEFAULT 0"),
                ("push_daily_cap", "INTEGER NOT NULL DEFAULT 20")):
            if column not in pref_columns:
                conn.execute(
                    f"ALTER TABLE user_prefs ADD COLUMN {column} {ddl}")
        conn.commit()
        if "personalization" not in pref_columns:
            conn.execute(
                "ALTER TABLE user_prefs ADD COLUMN personalization"
                " INTEGER NOT NULL DEFAULT 1")
            conn.commit()
        report_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(reports)")}
        if "snapshot" not in report_columns:
            conn.execute(
                "ALTER TABLE reports ADD COLUMN snapshot"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        if "category" not in report_columns:
            conn.execute(
                "ALTER TABLE reports ADD COLUMN category"
                " TEXT NOT NULL DEFAULT 'other'")
            conn.execute(
                "ALTER TABLE reports ADD COLUMN priority"
                " INTEGER NOT NULL DEFAULT 10")
            conn.commit()
        for column, ddl in (
                ("status", "TEXT NOT NULL DEFAULT 'published'"),
                ("publish_at", "TEXT"),
                ("pinned", "INTEGER NOT NULL DEFAULT 0")):
            if column not in post_columns:
                conn.execute(
                    f"ALTER TABLE posts ADD COLUMN {column} {ddl}")
        conn.commit()
        if "audience" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN audience"
                " TEXT NOT NULL DEFAULT 'public'")
            conn.commit()
        if "ai_generated" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN ai_generated"
                " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        token_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(api_tokens)")}
        for column, ddl in (
                ("family_id", "TEXT NOT NULL DEFAULT ''"),
                ("kind", "TEXT NOT NULL DEFAULT 'access'")):
            if token_columns and column not in token_columns:
                conn.execute(
                    f"ALTER TABLE api_tokens ADD COLUMN {column} {ddl}")
        conn.commit()
        live_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(live_sessions)")}
        if live_columns and "is_ai" not in live_columns:
            conn.execute(
                "ALTER TABLE live_sessions ADD COLUMN is_ai"
                " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        user_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(users)")}
        for column, ddl in (
                ("age_band", "TEXT NOT NULL DEFAULT '13-15'"),
                ("is_private", "INTEGER NOT NULL DEFAULT 0"),
                ("rules_accepted_at", "TEXT"),
                ("banned_until", "TEXT"),
                ("restricted_until", "TEXT"),
                ("is_business", "INTEGER NOT NULL DEFAULT 0"),
                ("business_verified", "INTEGER NOT NULL DEFAULT 0"),
                ("business_name", "TEXT NOT NULL DEFAULT ''"),
                ("business_category", "TEXT NOT NULL DEFAULT ''"),
                ("totp_secret", "TEXT NOT NULL DEFAULT ''"),
                ("totp_enabled_at", "TEXT"),
                ("totp_last_counter", "INTEGER NOT NULL DEFAULT -1"),
                ("is_ai", "INTEGER NOT NULL DEFAULT 0"),
                ("ai_owner_id", "INTEGER"),
                ("ai_disclosure", "TEXT NOT NULL DEFAULT ''"),
                ("ai_active", "INTEGER NOT NULL DEFAULT 1"),
                ("city", "TEXT NOT NULL DEFAULT ''"),
                ("beta_tester", "INTEGER NOT NULL DEFAULT 0"),
                ("beta_wave", "INTEGER"),
                ("student_domain", "TEXT NOT NULL DEFAULT ''"),
                ("acquisition_source",
                 "TEXT NOT NULL DEFAULT 'unknown'"),
                ("is_assistant", "INTEGER NOT NULL DEFAULT 0"),
                ("username_changed_at", "TEXT")):
            if column not in user_columns:
                conn.execute(
                    f"ALTER TABLE users ADD COLUMN {column} {ddl}")
        conn.commit()
        message_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(messages)")}
        for table, additions in {
            "messages": {"quote_text": "TEXT"},
            "scheduled_dms": {"quote_text": "TEXT"},
            "chat_groups": {"revision": "INTEGER NOT NULL DEFAULT 0", "kind": "TEXT NOT NULL DEFAULT 'group'"},
            "chat_group_messages": {
                "topic_id": "INTEGER NOT NULL DEFAULT 0", "bot_label": "TEXT",
                "reply_to_id": "INTEGER REFERENCES chat_group_messages(id) ON DELETE SET NULL",
                "quote_text": "TEXT", "edited_at": "TEXT", "pinned": "INTEGER NOT NULL DEFAULT 0"},
        }.items():
            existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
            for name, kind in additions.items():
                if name not in existing:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_topic_messages ON chat_group_messages(chat_id,topic_id,id)")
        conn.commit()
        if message_columns and "edited_at" not in message_columns:
            conn.execute("ALTER TABLE messages ADD COLUMN edited_at TEXT")
            conn.commit()
        if message_columns and "reply_to_id" not in message_columns:
            conn.execute(
                "ALTER TABLE messages ADD COLUMN reply_to_id INTEGER")
            conn.commit()
        for table in ("messages", "scheduled_dms", "chat_group_messages"):
            conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_quote ON {table}(reply_to_id)"
                         " WHERE reply_to_id IS NOT NULL")
        if message_columns and "world_share" not in message_columns:
            conn.execute("ALTER TABLE messages ADD COLUMN world_share INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        if message_columns and "pinned" not in message_columns:
            conn.execute(
                "ALTER TABLE messages ADD COLUMN pinned"
                " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_messages_pinned"
            " ON messages(sender_id, recipient_id) WHERE pinned = 1")
        conn.commit()
        if "voice_name" not in message_columns:
            conn.execute("ALTER TABLE messages ADD COLUMN voice_name TEXT")
            conn.execute(
                "ALTER TABLE messages ADD COLUMN voice_seconds"
                " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        if message_columns and "attach_name" not in message_columns:
            conn.execute("ALTER TABLE messages ADD COLUMN attach_name TEXT")
            conn.execute("ALTER TABLE messages ADD COLUMN attach_kind TEXT")
            conn.execute("ALTER TABLE messages ADD COLUMN attach_label TEXT")
            conn.execute(
                "ALTER TABLE messages ADD COLUMN attach_size"
                " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        event_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(group_events)")}
        for column, ddl in (
                ("ends_at", "TEXT"),
                ("status", "TEXT NOT NULL DEFAULT 'open'"),
                ("winner_entry_id", "INTEGER"),
                ("finalized_at", "TEXT")):
            if event_columns and column not in event_columns:
                conn.execute(
                    f"ALTER TABLE group_events ADD COLUMN {column} {ddl}")
        conn.commit()
        counter_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(posts)")}
        if "like_count" not in counter_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN like_count"
                " INTEGER NOT NULL DEFAULT 0")
            conn.execute(
                "ALTER TABLE posts ADD COLUMN comment_count"
                " INTEGER NOT NULL DEFAULT 0")
            conn.execute(
                "UPDATE posts SET like_count = (SELECT COUNT(*) FROM likes"
                " WHERE likes.post_id = posts.id), comment_count ="
                " (SELECT COUNT(*) FROM comments"
                " WHERE comments.post_id = posts.id)")
            conn.commit()
        user_counter_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(users)")}
        if "follower_count" not in user_counter_columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN follower_count"
                " INTEGER NOT NULL DEFAULT 0")
            conn.execute(
                "ALTER TABLE users ADD COLUMN following_count"
                " INTEGER NOT NULL DEFAULT 0")
            conn.execute(
                "UPDATE users SET follower_count = (SELECT COUNT(*)"
                " FROM follows WHERE follows.following_id = users.id),"
                " following_count = (SELECT COUNT(*) FROM follows"
                " WHERE follows.follower_id = users.id)")
            conn.commit()
        conn.executescript("""
            CREATE TRIGGER IF NOT EXISTS trg_likes_insert
            AFTER INSERT ON likes BEGIN
                UPDATE posts SET like_count = like_count + 1
                WHERE id = NEW.post_id;
            END;
            CREATE TRIGGER IF NOT EXISTS trg_likes_delete
            AFTER DELETE ON likes BEGIN
                UPDATE posts SET like_count = MAX(like_count - 1, 0)
                WHERE id = OLD.post_id;
            END;
            CREATE TRIGGER IF NOT EXISTS trg_comments_insert
            AFTER INSERT ON comments BEGIN
                UPDATE posts SET comment_count = comment_count + 1
                WHERE id = NEW.post_id;
            END;
            CREATE TRIGGER IF NOT EXISTS trg_comments_delete
            AFTER DELETE ON comments BEGIN
                UPDATE posts SET comment_count = MAX(comment_count - 1, 0)
                WHERE id = OLD.post_id;
            END;
            CREATE TRIGGER IF NOT EXISTS trg_follows_insert
            AFTER INSERT ON follows BEGIN
                UPDATE users SET follower_count = follower_count + 1
                WHERE id = NEW.following_id;
                UPDATE users SET following_count = following_count + 1
                WHERE id = NEW.follower_id;
            END;
            CREATE TRIGGER IF NOT EXISTS trg_follows_delete
            AFTER DELETE ON follows BEGIN
                UPDATE users SET follower_count = MAX(follower_count - 1, 0)
                WHERE id = OLD.following_id;
                UPDATE users SET following_count = MAX(following_count - 1, 0)
                WHERE id = OLD.follower_id;
            END;
        """)
        conn.commit()
        group_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(groups)")}
        for column, ddl in (
                ("privacy", "TEXT NOT NULL DEFAULT 'public'"),
                ("rules", "TEXT NOT NULL DEFAULT ''"),
                ("language", "TEXT NOT NULL DEFAULT ''"),
                ("city", "TEXT NOT NULL DEFAULT ''"),
                ("category", "TEXT NOT NULL DEFAULT ''"),
                ("kind", "TEXT NOT NULL DEFAULT 'community'")):
            if group_columns and column not in group_columns:
                conn.execute(
                    f"ALTER TABLE groups ADD COLUMN {column} {ddl}")
        conn.commit()
        signal_cols = {row["name"] for row in conn.execute(
            "PRAGMA table_info(webrtc_signals)")}
        if signal_cols and "call_id" not in signal_cols:
            conn.execute(
                "ALTER TABLE webrtc_signals ADD COLUMN call_id INTEGER")
            conn.commit()
        signal_cols = {row["name"] for row in conn.execute(
            "PRAGMA table_info(webrtc_signals)")}
        if signal_cols and "group_call_id" not in signal_cols:
            conn.execute(
                "ALTER TABLE webrtc_signals"
                " ADD COLUMN group_call_id INTEGER")
            conn.commit()
        for table in ("group_channels", "city_events"):
            cols = {row["name"] for row in conn.execute(
                f"PRAGMA table_info({table})")}
            if cols and "price_coins" not in cols:
                conn.execute(
                    f"ALTER TABLE {table} ADD COLUMN price_coins"
                    " INTEGER NOT NULL DEFAULT 0")
        conn.commit()
        member_sql = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table'"
            " AND name = 'group_members'").fetchone()
        if member_sql and "'moderator'" not in member_sql[0]:
            conn.executescript("""
                ALTER TABLE group_members RENAME TO group_members_old;
                CREATE TABLE group_members (
                    group_id INTEGER NOT NULL REFERENCES groups(id)
                        ON DELETE CASCADE,
                    user_id INTEGER NOT NULL REFERENCES users(id)
                        ON DELETE CASCADE,
                    role TEXT NOT NULL DEFAULT 'member'
                        CHECK (role IN ('owner', 'moderator', 'member')),
                    joined_at TEXT NOT NULL,
                    PRIMARY KEY (group_id, user_id)
                );
                INSERT INTO group_members SELECT * FROM group_members_old;
                DROP TABLE group_members_old;
                CREATE INDEX IF NOT EXISTS idx_group_members_user
                    ON group_members(user_id);
            """)
            conn.commit()
        comment_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(comments)")}
        if comment_columns and "parent_id" not in comment_columns:
            conn.execute(
                "ALTER TABLE comments ADD COLUMN parent_id INTEGER"
                " REFERENCES comments(id) ON DELETE CASCADE")
            conn.commit()
        story_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(stories)")}
        if "audience" not in story_columns:
            conn.execute(
                "ALTER TABLE stories ADD COLUMN audience"
                " TEXT NOT NULL DEFAULT 'public'")
            conn.commit()
        if "image_alt" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN image_alt TEXT NOT NULL DEFAULT ''")
            conn.commit()
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email"
            " ON users(email COLLATE NOCASE) WHERE email <> ''")
        conn.commit()
        # S2: ADMIN_USERNAMES більше НЕ видає права автоматично (гонка:
        # хто першим займе ім'я власника, отримав би модерацію). Імена зі
        # змінної лише резервуються від реєстрації; права видає й
        # відкликає оператор сервера: scripts/admin.py grant|revoke.
        # Бутстрап власника: акаунт, зареєстрований до ввімкнення
        # invite-режиму, не пройшов bootstrap-шлях реєстрації й лишився
        # без is_admin — у базі тоді немає жодного оператора, тож нікому
        # створити перший інвайт і бета фактично замкнена. Вихід — лише
        # за явним рішенням оператора сервера (як ALLOW_OPEN_BOOTSTRAP
        # у реєстрації): ORYSA_BOOTSTRAP_OWNER=1 в середовищі + старт.
        # Тоді, якщо адміна немає взагалі, права дістає найперший
        # реальний акаунт (власник інсталяції, найменший id). Без змінної
        # або за наявного адміна тут нічого не відбувається; подальші
        # grant/revoke — лише scripts/admin.py.
        if os.environ.get("ORYSA_BOOTSTRAP_OWNER") == "1" and not (
                conn.execute(
                    "SELECT 1 FROM users WHERE is_admin = 1").fetchone()):
            owner_row = conn.execute(
                "SELECT id FROM users WHERE is_assistant = 0"
                " ORDER BY id LIMIT 1").fetchone()
            if owner_row is not None:
                conn.execute(
                    "UPDATE users SET is_admin = 1, beta_tester = 1"
                    " WHERE id = ?", (owner_row["id"],))
                try:
                    conn.execute(
                        "INSERT INTO audit_log (user_id, action, detail,"
                        " created_at) VALUES (?, 'admin_grant', ?, ?)",
                        (owner_row["id"], "operator:bootstrap-no-admin",
                         now_iso()))
                except sqlite3.Error:
                    pass
        conn.commit()
        for post in conn.execute(
                "SELECT id, body FROM posts WHERE id NOT IN"
                " (SELECT post_id FROM post_tags)").fetchall():
            for tag in extract_hashtags(post["body"]):
                conn.execute(
                    "INSERT OR IGNORE INTO post_tags (post_id, tag) VALUES (?, ?)",
                    (post["id"], tag))
        conn.commit()
        # Бекфіл інвентаря: стартовий набір усім + поточний образ кожного,
        # щоб ніхто не втратив уже вдягнені речі.
        users = conn.execute("SELECT id, avatar_config FROM users").fetchall()
        for user in users:
            grant_items(conn, user["id"], STARTER_ITEMS, "starter")
            config = avatar_config_of(user)
            grant_items(conn, user["id"],
                        [(f, config[f]) for f in ITEM_FIELDS], "starter")
        conn.commit()
    try:
        with connect(db_path) as conn:
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_notifications_unread"
                " ON notifications(user_id) WHERE read_at IS NULL")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_comments_post_created"
                " ON comments(post_id, created_at, id)")
            for ddl in (
                "CREATE INDEX IF NOT EXISTS idx_channel_messages"
                " ON channel_messages(channel_id, id)",
                "CREATE INDEX IF NOT EXISTS idx_live_chat"
                " ON live_chat(live_id, id)",
                "CREATE INDEX IF NOT EXISTS idx_group_channels_group"
                " ON group_channels(group_id)",
                "CREATE INDEX IF NOT EXISTS idx_group_events_group"
                " ON group_events(group_id)",
                "CREATE INDEX IF NOT EXISTS idx_offers_sweep"
                " ON marketplace_offers(status, expires_at)",
                "CREATE INDEX IF NOT EXISTS idx_editions_creator"
                " ON limited_editions(creator_id)",
            ):
                conn.execute(ddl)
            conn.commit()
    except sqlite3.Error:
        pass
    # FTS5 для пошуку дописів (замість повного скану LIKE).
    try:
        with connect(db_path) as conn:
            conn.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS posts_fts"
                " USING fts5(body, content='posts', content_rowid='id',"
                " tokenize='unicode61')")
            conn.execute(
                "CREATE TRIGGER IF NOT EXISTS posts_fts_insert"
                " AFTER INSERT ON posts BEGIN"
                " INSERT INTO posts_fts(rowid, body)"
                " VALUES (new.id, new.body); END")
            conn.execute(
                "CREATE TRIGGER IF NOT EXISTS posts_fts_delete"
                " AFTER DELETE ON posts BEGIN"
                " INSERT INTO posts_fts(posts_fts, rowid, body)"
                " VALUES ('delete', old.id, old.body); END")
            conn.execute(
                "CREATE TRIGGER IF NOT EXISTS posts_fts_update"
                " AFTER UPDATE OF body ON posts BEGIN"
                " INSERT INTO posts_fts(posts_fts, rowid, body)"
                " VALUES ('delete', old.id, old.body);"
                " INSERT INTO posts_fts(rowid, body)"
                " VALUES (new.id, new.body); END")
            conn.execute(
                "INSERT INTO posts_fts(posts_fts) VALUES ('rebuild')")
            conn.commit()
    except sqlite3.Error:
        pass
    ensure_ai_assistant(db_path)
    # Версійні міграції (migrations.py): ідемпотентно при кожному старті.
    try:
        with connect(db_path) as conn:
            migrations.apply_migrations(conn)
    except sqlite3.Error:
        pass
    # Статистика планувальника: без ANALYZE стрічка сортує всі дописи
    # (beta-perf P0-1: 68-86 мс -> 0,11 мс на 50k дописів).
    try:
        with connect(db_path) as conn:
            conn.execute("ANALYZE")
            conn.commit()
    except sqlite3.Error:
        pass
    # Прибирання простроченого при старті (історії, сесії, токени, листи).
    try:
        upload_dir = os.environ.get(
            "UPLOAD_DIR",
            str(Path(db_path).expanduser().parent / "uploads"))
        cleanup_expired(db_path, upload_dir)
    except Exception:
        pass


def scrub_mail_tokens(conn: sqlite3.Connection,
                      token: str | None = None) -> int:
    """Прибирає живі токени з тіл листів mail_outbox (QA P1.7).

    Без token — усі листи, старші за добу або вже надіслані; з token —
    саме цей токен одразу після використання."""
    if token:
        rows = conn.execute(
            "SELECT id, body FROM mail_outbox WHERE body LIKE ?",
            (f"%{token}%",)).fetchall()
    else:
        cutoff = (datetime.now(timezone.utc)
                  - timedelta(days=1)).isoformat(timespec="seconds")
        rows = conn.execute(
            "SELECT id, body FROM mail_outbox"
            " WHERE created_at < ? OR status = 'sent'", (cutoff,)).fetchall()
    scrubbed = 0
    for row in rows:
        body = re.sub(r"token=[A-Za-z0-9_\-]+", "token=[видалено]",
                      row["body"])
        if body != row["body"]:
            conn.execute("UPDATE mail_outbox SET body = ? WHERE id = ?",
                         (body, row["id"]))
            scrubbed += 1
    return scrubbed


BIDI_CONTROLS = dict.fromkeys(
    list(range(0x202A, 0x202F)) + list(range(0x2066, 0x206A)))


def strip_bidi(text: str) -> str:
    """Bidi-override в іменах — візуальний спуфінг; зрізаємо контролі."""
    return text.translate(BIDI_CONTROLS)


QUARANTINE_TTL_DAYS = 90


def erase_media_family(upload_dir: str, image_name: str | None) -> None:
    """Стирає все сімейство медіа: оригінал + похідні + HLS-каталог."""
    if not image_name or not MEDIA_NAME_RE.fullmatch(image_name):
        return
    upload = Path(upload_dir)
    stem = image_name[:32]
    (upload / image_name).unlink(missing_ok=True)
    for suffix in ("-270p.mp4", "-480p.mp4", "-720p.mp4",
                   "-av1.webm", ".poster.jpg"):
        (upload / f"{stem}{suffix}").unlink(missing_ok=True)
    hls_dir = upload / f"{stem}-hls"
    if hls_dir.is_dir():
        shutil.rmtree(hls_dir, ignore_errors=True)


def cleanup_expired(db_path: str, upload_dir: str) -> dict:
    """Прибирає прострочене: історії (+файли), сесії, токени, сигнали."""
    counts = {"stories": 0, "sessions": 0, "auth_tokens": 0,
              "signals": 0, "impressions": 0, "quarantine": 0}
    now = now_iso()
    with connect(db_path) as conn:
        expired = conn.execute(
            "SELECT id, image_name FROM stories WHERE expires_at <= ?",
            (now,)).fetchall()
        with conn:
            for story in expired:
                conn.execute("DELETE FROM stories WHERE id = ?",
                             (story["id"],))
                # Те саме сімейне стирання, що й ручне видалення:
                # похідні відео-історій не лишаються сиротами.
                erase_media_family(upload_dir, story["image_name"])
            counts["stories"] = len(expired)
            counts["sessions"] = conn.execute(
                "DELETE FROM sessions WHERE expires_at <= ?",
                (now,)).rowcount
            counts["auth_tokens"] = conn.execute(
                "DELETE FROM auth_tokens"
                " WHERE used_at IS NOT NULL OR expires_at <= ?",
                (now,)).rowcount
            signal_cutoff = (datetime.now(timezone.utc)
                             - timedelta(days=1)).isoformat(
                                 timespec="seconds")
            counts["signals"] = conn.execute(
                "DELETE FROM webrtc_signals WHERE delivered_at IS NOT NULL"
                " AND delivered_at < ?", (signal_cutoff,)).rowcount
            # Ретеншн показів: reco дивиться 7 днів, 30 — із запасом.
            impression_cutoff = (datetime.now(timezone.utc)
                                 - timedelta(days=30)).isoformat(
                                     timespec="seconds")
            counts["impressions"] = conn.execute(
                "DELETE FROM post_impressions WHERE created_at < ?",
                (impression_cutoff,)).rowcount
            scrub_mail_tokens(conn)
    # TTL карантину доказів: старіші за 90 днів файли стираються
    # (обидві історичні локації), щоб докази не жили вічно.
    cutoff = time.time() - QUARANTINE_TTL_DAYS * 86400
    for qdir in (Path(upload_dir) / "quarantine",
                 Path(upload_dir).parent / "quarantine-evidence"):
        if qdir.is_dir():
            for f in qdir.iterdir():
                try:
                    if f.is_file() and f.stat().st_mtime < cutoff:
                        f.unlink()
                        counts["quarantine"] += 1
                except OSError:
                    pass
    return counts


def grant_items(conn: sqlite3.Connection, user_id: int,
                items: list[tuple[str, str]], source: str) -> list[tuple[str, str]]:
    """Видає речі; повертає лише щойно отримані (не дублі)."""
    granted = []
    for field, value in items:
        if field not in ITEM_RARITY or value not in ITEM_RARITY[field]:
            continue
        cursor = conn.execute(
            "INSERT OR IGNORE INTO inventory"
            " (user_id, field, value, source, acquired_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, field, value, source, now_iso()))
        if cursor.rowcount:
            granted.append((field, value))
    return granted


SHOP_PRICES = {"rare": 100, "epic": 300, "legendary": 800}
# Каталог анімованих подарунків (60, помічник №48): ціна лише в
# зароблених монетах, автор отримує 70% — видно до надсилання.
GIFT_CATALOG = catalogs.GIFT_CATALOG
COIN_REWARDS = {"post": 5, "comment": 2, "mission": 50, "season": 100,
                "game": 5}
# Монетизаційна готовність (тестовий режим, лише зароблені монети):
# реальні платежі підключаються лише після юридичної особи/податків.
PLUS_PRICE_COINS = 500          # Orysa+ на 30 днів (тест)
COINS_PER_USD = 100            # прозорий орієнтир: 500 монет ≈ $4.99


def coins_usd(coins: int) -> str:
    """Ціна поруч із монетами: ніколи лише монети (чесність №85)."""
    return f"≈ ${coins / COINS_PER_USD:.2f}"
SEASON_PASS_PRICE_COINS = 300   # чесний сезонний пропуск (тест)
CREATOR_SHARE_PERCENT = 70      # автор отримує 70%, платформа 30%
PRICE_REFERENCE_USD = {"orysa_plus_month": 4.99, "season_pass": 7.99}


def experiment_variant(experiment: str, user_id: int,
                       variants: tuple = ("a", "b")) -> str:
    """Стабільне A/B-призначення за хешем (без трекінгу третіх сторін)."""
    digest = hashlib.sha256(f"{experiment}:{user_id}".encode()).digest()
    return variants[digest[0] % len(variants)]


def experiment_assign(conn: sqlite3.Connection, user, key: str) -> str | None:
    """Стабільне призначення з реєстру №66; None = поза експериментом.

    Неповнолітні й ШІ-персонажі ніколи не потрапляють в економічні
    експерименти; призначення фіксується один раз.
    """
    entry = experiments.REGISTRY.get(key)
    if entry is None or user is None or user["is_ai"]:
        return None
    if entry[4] and user["age_band"] != "18+":
        return None
    variant = experiment_variant(key, user["id"])
    with conn:
        conn.execute(
            "INSERT OR IGNORE INTO experiment_assignments"
            " (experiment, user_id, variant, assigned_at) VALUES (?, ?, ?, ?)",
            (key, user["id"], variant, now_iso()))
    row = conn.execute(
        "SELECT variant FROM experiment_assignments"
        " WHERE experiment = ? AND user_id = ?",
        (key, user["id"])).fetchone()
    return row[0] if row else variant
COIN_DAILY_CAPS = {"post": 25, "comment": 20, "game": 10}


def coin_balance(conn: sqlite3.Connection, user_id: int) -> int:
    row = conn.execute("SELECT balance FROM wallets WHERE user_id = ?",
                       (user_id,)).fetchone()
    return row[0] if row else 0


def fee_share(price: int, percent: int) -> int:
    """Комісія/роялті у відсотках від ціни: округлення ВНИЗ.

    Єдине правило округлення грошей (dir-money P0-2): відсоткові
    відрахування платформі й третім особам округлюються вниз, а весь
    залишок дістається отримувачу (автору/продавцю/власнику), тож
    сума часток завжди дорівнює ціні — жодна монета не губиться
    й не створюється округленням.
    """
    return price * percent // 100


def recipient_split(price: int, commission_percent: int) -> tuple[int, int]:
    """(частка отримувача, комісія) — отримувач тримає залишок."""
    platform_share = fee_share(price, commission_percent)
    return price - platform_share, platform_share


def creator_share(price: int, percent: int = CREATOR_SHARE_PERCENT) -> int:
    """Частка автора у відсотках, округлена ВГОРУ на його користь
    (тотожно recipient_split(price, 100 - percent)[0])."""
    return -(-price * percent // 100)


def pay_split(conn: sqlite3.Connection, buyer_id: int, recipient_id: int,
              price: int, stream: str, ref_id: int,
              commission_percent: int = 10) -> tuple[int, int]:
    """Атомарна оплата з комісією платформи (№69): 90% отримувачу.

    Викликати всередині immediate(conn). Повертає
    (частка отримувача, комісія платформи); комісія пишеться в
    platform_ledger, рух монет — у coin_transactions обох сторін.
    Округлення на користь отримувача.
    """
    recipient = conn.execute(
        "SELECT age_band, is_ai FROM users WHERE id = ?",
        (recipient_id,)).fetchone()
    if recipient is None or recipient["age_band"] != "18+" \
            or recipient["is_ai"]:
        raise _RaceLost
    recipient_share, platform_share = recipient_split(
        price, commission_percent)
    cursor = conn.execute(
        "UPDATE wallets SET balance = balance - ?"
        " WHERE user_id = ? AND balance >= ?",
        (price, buyer_id, price))
    if cursor.rowcount != 1:
        raise _RaceLost
    conn.execute(
        "INSERT INTO coin_transactions (user_id, amount, reason, ref_id,"
        " created_at) VALUES (?, ?, ?, ?, ?)",
        (buyer_id, -price, stream, ref_id, now_iso()))
    if recipient_share:
        conn.execute(
            "INSERT INTO wallets (user_id, balance) VALUES (?, ?)"
            " ON CONFLICT(user_id) DO UPDATE SET"
            " balance = balance + excluded.balance",
            (recipient_id, recipient_share))
        conn.execute(
            "INSERT INTO coin_transactions (user_id, amount, reason,"
            " ref_id, created_at) VALUES (?, ?, ?, ?, ?)",
            (recipient_id, recipient_share, f"{stream}_income",
             ref_id, now_iso()))
    conn.execute(
        "INSERT INTO platform_ledger (stream, amount_coins, payer_id,"
        " recipient_id, ref_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (f"{stream}_platform", platform_share, buyer_id, recipient_id,
         ref_id, now_iso()))
    return recipient_share, platform_share


def earn_coins(conn: sqlite3.Connection, user_id: int, reason: str,
               ref_id: int | None = None) -> int:
    """Нараховує монети за активність із денним лімітом проти фарму.

    Економіка лише 18+ і не ШІ (max2-sec P1): діти монет не заробляють.
    """
    row = conn.execute(
        "SELECT age_band, is_ai FROM users WHERE id = ?",
        (user_id,)).fetchone()
    if row is None or row["age_band"] != "18+" or row["is_ai"]:
        return 0
    amount = COIN_REWARDS[reason]
    cap = COIN_DAILY_CAPS.get(reason)
    if cap is not None:
        today = now_iso()[:10]
        earned_today = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM coin_transactions"
            " WHERE user_id = ? AND reason = ? AND amount > 0"
            " AND substr(created_at, 1, 10) = ?",
            (user_id, reason, today)).fetchone()[0]
        amount = min(amount, max(0, cap - earned_today))
        if amount <= 0:
            return 0
    conn.execute(
        "INSERT INTO wallets (user_id, balance) VALUES (?, ?)"
        " ON CONFLICT(user_id) DO UPDATE SET balance = balance + excluded.balance",
        (user_id, amount))
    conn.execute(
        "INSERT INTO coin_transactions"
        " (user_id, amount, reason, ref_id, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (user_id, amount, reason, ref_id, now_iso()))
    return amount


ANALYTICS_EVENTS = {
    "account_created", "age_gate_passed", "avatar_created",
    "look_changed", "onboarding_step", "post_created",
    "post_impression", "video_completion", "meaningful_action",
    "feed_less", "feed_more", "item_tried", "item_acquired",
    "item_equipped", "marketplace_listing", "marketplace_sale",
    "gift_sent", "subscription_started", "subscription_cancelled",
    "report_filed", "moderation_action", "session_start",
    "session_end", "satisfaction_prompt",
}


def record_event(conn: sqlite3.Connection, user_id: int | None,
                 event: str, props: dict | None = None,
                 dedupe_key: str | None = None) -> None:
    """Подія аналітики першої сторони (помічник №17).

    Лише категорії/бакети, жодного вмісту. Неповнолітніх не профілюємо:
    для них події не пишуться взагалі. Дедуплікація — за dedupe_key.
    """
    if event not in ANALYTICS_EVENTS:
        return
    if user_id is not None:
        row = conn.execute(
            "SELECT age_band, is_admin FROM users WHERE id = ?",
            (user_id,)).fetchone()
        if row is None or row["age_band"] != "18+" or row["is_admin"]:
            return
    safe_props = {
        str(k)[:40]: (v if isinstance(v, (int, float, bool))
                      else str(v)[:60])
        for k, v in (props or {}).items()}
    conn.execute(
        "INSERT OR IGNORE INTO analytics_events"
        " (user_id, event, props_json, dedupe_key, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (user_id, event, json.dumps(safe_props), dedupe_key, now_iso()))


def clawback_coins(conn: sqlite3.Connection, user_id: int, reason: str,
                   ref_id: int) -> int:
    """Відкочує монети за видалений допис/коментар (анти-фарм QA P1.5).

    Повертає суму відкату; баланс не йде нижче нуля, повторний відкат
    того самого об'єкта неможливий (маркер reason+'_delete')."""
    row = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM coin_transactions"
        " WHERE user_id = ? AND reason = ? AND ref_id = ? AND amount > 0",
        (user_id, reason, ref_id)).fetchone()
    earned = row[0] if row else 0
    if not earned:
        return 0
    already = conn.execute(
        "SELECT 1 FROM coin_transactions WHERE user_id = ?"
        " AND reason = ? AND ref_id = ?",
        (user_id, f"{reason}_delete", ref_id)).fetchone()
    if already:
        return 0
    balance = coin_balance(conn, user_id)
    amount = min(earned, balance)
    if amount > 0:
        conn.execute(
            "UPDATE wallets SET balance = balance - ? WHERE user_id = ?",
            (amount, user_id))
    conn.execute(
        "INSERT INTO coin_transactions"
        " (user_id, amount, reason, ref_id, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (user_id, -amount, f"{reason}_delete", ref_id, now_iso()))
    return amount


def reconcile_resale(conn: sqlite3.Connection, sale) -> None:
    """Reconcile the seller's wearable rights inside the ownership transfer."""
    uid, field, value = sale["seller_id"], sale["field"], sale["value"]
    if conn.execute(
            "SELECT 1 FROM edition_items i JOIN limited_editions e ON e.id = i.edition_id"
            " WHERE i.owner_id = ? AND e.field = ? AND e.value = ? LIMIT 1",
            (uid, field, value)).fetchone():
        return
    # grant_items uses INSERT OR IGNORE. An older shop, gift or starter
    # entitlement for this design survives the sale of its numbered copy.
    removed = conn.execute(
        "DELETE FROM inventory WHERE user_id = ? AND field = ? AND value = ?"
        " AND source IN ('limited_edition', 'marketplace', 'phygital')",
        (uid, field, value))
    if not removed.rowcount or field not in ITEM_FIELDS:
        return
    reset_equipped_item(conn, uid, field, value)


def reset_equipped_item(conn: sqlite3.Connection, uid: int, field: str, value: str) -> None:
    """Use the latest outfit, not the snapshot from before the write lock."""
    row = conn.execute("SELECT avatar_config FROM users WHERE id = ?", (uid,)).fetchone()
    config = avatar_config_of(row)
    if config.get(field) == value:
        config[field] = DEFAULT_AVATAR[field]
        conn.execute("UPDATE users SET avatar_config = ? WHERE id = ?",
                     (json.dumps(config), uid))


def owned_items(conn: sqlite3.Connection, user_id: int) -> set[tuple[str, str]]:
    rows = conn.execute(
        "SELECT field, value FROM inventory WHERE user_id = ?", (user_id,)
    ).fetchall()
    return {(row[0], row[1]) for row in rows}


# --------------------------------------------------------------------------
# Паролі та сесії
# --------------------------------------------------------------------------

def _pbkdf2_iterations() -> int:
    try:
        return max(1000, int(os.environ.get("PBKDF2_ITERATIONS", "310000")))
    except ValueError:
        return 310000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    iterations = _pbkdf2_iterations()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations_s, salt_hex, digest_hex = stored.split("$", 3)
        iterations = int(iterations_s)
        if algorithm != "pbkdf2_sha256" or not 1 <= iterations <= 2_000_000:
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex),
            iterations)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate.hex(), digest_hex)


_DUMMY_HASH: str | None = None


def _dummy_password_hash() -> str:
    """Хеш для неіснуючого користувача: вхід завжди рахує PBKDF2,
    щоб час відповіді не видавав існування акаунта (аудит S5)."""
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = hash_password(secrets.token_urlsafe(32))
    return _DUMMY_HASH


def totp_secret_new() -> str:
    """Base32-секрет TOTP (RFC 6238), 160 біт."""
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


def totp_code_at(secret: str, counter: int) -> str:
    key = base64.b32decode(secret + "=" * (-len(secret) % 8))
    digest = hmac.new(key, counter.to_bytes(8, "big"),
                      hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = int.from_bytes(digest[offset:offset + 4], "big") & 0x7FFFFFFF
    return f"{value % 1_000_000:06d}"


def totp_verify(secret: str, code: str, last_counter: int = -1,
                at_time: float | None = None) -> int | None:
    """Перевірка коду з вікном ±1 крок і захистом від повторного використання.

    Повертає лічильник прийнятого коду (зберегти як last_counter) або None.
    """
    code = re.sub(r"\s", "", str(code or ""))
    if not secret or not re.fullmatch(r"\d{6}", code):
        return None
    counter = int((at_time if at_time is not None else time.time()) // 30)
    for candidate in (counter - 1, counter, counter + 1):
        if candidate <= last_counter:
            continue
        if hmac.compare_digest(totp_code_at(secret, candidate), code):
            return candidate
    return None


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(conn: sqlite3.Connection, user_id: int,
                   user_agent: str = "") -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)
    conn.execute(
        "INSERT INTO sessions (token_hash, user_id, csrf_token, expires_at,"
        " created_at, last_seen_at, user_agent) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (_token_hash(token), user_id, csrf_token,
         expires.isoformat(timespec="seconds"), now_iso(), now_iso(),
         user_agent[:200]),
    )
    conn.commit()
    return token, csrf_token


# -- Web Push (VAPID, ES256 на чистій стандартній бібліотеці) ---------------

_P256_P = 0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFF
_P256_A = _P256_P - 3
_P256_B = 0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B
_P256_G = (
    0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
    0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5)
_P256_N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551


def _p256_add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    x1, y1 = p1
    x2, y2 = p2
    if x1 == x2 and (y1 + y2) % _P256_P == 0:
        return None
    if p1 == p2:
        slope = (3 * x1 * x1 + _P256_A) * pow(2 * y1, -1, _P256_P) % _P256_P
    else:
        slope = (y2 - y1) * pow(x2 - x1, -1, _P256_P) % _P256_P
    x3 = (slope * slope - x1 - x2) % _P256_P
    y3 = (slope * (x1 - x3) - y1) % _P256_P
    return x3, y3


def _p256_mul(k: int, point=_P256_G):
    result = None
    addend = point
    while k:
        if k & 1:
            result = _p256_add(result, addend)
        addend = _p256_add(addend, addend)
        k >>= 1
    return result


def vapid_public_key(private_key: bytes) -> bytes:
    """Некомпресована точка P-256 (65 байт) з приватного ключа (32 байти)."""
    x, y = _p256_mul(int.from_bytes(private_key, "big") % _P256_N)
    return b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")


def _b64url(data: bytes) -> str:
    import base64
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def vapid_jwt(audience: str, subject: str, private_key: bytes,
              expires_in: int = 12 * 3600) -> str:
    """VAPID JWT (ES256) для Web Push tickle-повідомлень."""
    header = _b64url(json.dumps(
        {"typ": "JWT", "alg": "ES256"}, separators=(",", ":")).encode())
    payload = _b64url(json.dumps(
        {"aud": audience, "exp": int(time.time()) + expires_in,
         "sub": subject}, separators=(",", ":")).encode())
    signing_input = f"{header}.{payload}".encode()
    digest = hashlib.sha256(signing_input).digest()
    z = int.from_bytes(digest, "big")
    d = int.from_bytes(private_key, "big") % _P256_N
    while True:
        k = secrets.randbelow(_P256_N - 1) + 1
        r = _p256_mul(k)[0] % _P256_N
        if r == 0:
            continue
        sig_s = (pow(k, -1, _P256_N) * (z + r * d)) % _P256_N
        if sig_s == 0:
            continue
        if sig_s > _P256_N // 2:
            sig_s = _P256_N - sig_s
        break
    signature = r.to_bytes(32, "big") + sig_s.to_bytes(32, "big")
    return f"{header}.{payload}.{_b64url(signature)}"


def ecdsa_p256_verify(public_key: bytes, message: bytes,
                      signature: bytes) -> bool:
    if len(public_key) != 65 or public_key[0] != 4 or len(signature) != 64:
        return False
    x = int.from_bytes(public_key[1:33], "big")
    y = int.from_bytes(public_key[33:65], "big")
    if (y * y - (x * x * x + _P256_A * x + _P256_B)) % _P256_P != 0:
        return False
    r = int.from_bytes(signature[:32], "big")
    sig_s = int.from_bytes(signature[32:], "big")
    if not (1 <= r < _P256_N and 1 <= sig_s < _P256_N):
        return False
    z = int.from_bytes(hashlib.sha256(message).digest(), "big")
    w = pow(sig_s, -1, _P256_N)
    point = _p256_add(_p256_mul(z * w % _P256_N),
                      _p256_mul(r * w % _P256_N, (x, y)))
    return point is not None and point[0] % _P256_N == r


def normalize_email(value: object) -> str:
    return str(value or "").strip().lower()


def is_valid_email(email: str) -> bool:
    return bool(email) and len(email) <= EMAIL_MAX and bool(EMAIL_RE.fullmatch(email))


def queue_mail(conn: sqlite3.Connection, recipient: str, subject: str,
               body: str) -> None:
    """Ставить лист у чергу. Зовнішнє надсилання (SMTP) підключається окремо
    й лише з дозволу власника; доти листи чесно чекають у mail_outbox."""
    conn.execute(
        "INSERT INTO mail_outbox (recipient, subject, body, created_at)"
        " VALUES (?, ?, ?, ?)", (recipient, subject, body, now_iso()))


def issue_auth_token(conn: sqlite3.Connection, user_id: int, purpose: str,
                     email: str) -> str:
    """Одноразовий токен: у базі лише хеш, попередні того ж призначення гаснуть."""
    conn.execute(
        "UPDATE auth_tokens SET used_at = ? WHERE user_id = ? AND purpose = ?"
        " AND used_at IS NULL", (now_iso(), user_id, purpose))
    token = secrets.token_urlsafe(32)
    hours = VERIFY_TOKEN_HOURS if purpose == "verify_email" else RESET_TOKEN_HOURS
    expires = datetime.now(timezone.utc) + timedelta(hours=hours)
    conn.execute(
        "INSERT INTO auth_tokens (token_hash, user_id, purpose, email,"
        " expires_at, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (_token_hash(token), user_id, purpose, email,
         expires.isoformat(timespec="seconds"), now_iso()))
    return token


def queue_verification_mail(conn: sqlite3.Connection, user_id: int,
                            email: str) -> None:
    token = issue_auth_token(conn, user_id, "verify_email", email)
    queue_mail(
        conn, email, f"Підтвердіть email у {APP_NAME}",
        f"Вітаємо у {APP_NAME}!\n\nПідтвердіть цю адресу, відкривши посилання "
        f"(дійсне {VERIFY_TOKEN_HOURS} год):\n/verify-email?token={token}\n\n"
        "Якщо ви не створювали акаунт, просто проігноруйте цей лист.")


def queue_reset_mail(conn: sqlite3.Connection, user_id: int, email: str) -> None:
    token = issue_auth_token(conn, user_id, "reset_password", email)
    queue_mail(
        conn, email, f"Скидання пароля у {APP_NAME}",
        f"Ви запросили скидання пароля у {APP_NAME}.\n\nВідкрийте посилання "
        f"(дійсне {RESET_TOKEN_HOURS} год, одноразове):\n"
        f"/reset-password?token={token}\n\n"
        "Якщо це були не ви, проігноруйте лист — пароль не зміниться.")


def find_auth_token(conn: sqlite3.Connection, token: str,
                    purpose: str) -> sqlite3.Row | None:
    if not token:
        return None
    return conn.execute(
        "SELECT * FROM auth_tokens WHERE token_hash = ? AND purpose = ?"
        " AND used_at IS NULL AND expires_at > ?",
        (_token_hash(token), purpose, now_iso())).fetchone()


# --------------------------------------------------------------------------
# Допоміжні функції відображення
# --------------------------------------------------------------------------

COUNTS = f"""
    SELECT (SELECT count(*) FROM messages m JOIN users u ON u.id=m.sender_id
              WHERE m.recipient_id=:uid AND m.read_at IS NULL AND {chat_spaces.CONTACT})
           + coalesce((SELECT sum({chat_spaces.GROUP_UNREAD}) FROM chat_group_members me WHERE me.user_id=:uid),0)
           + CASE WHEN :secrets THEN coalesce((SELECT sum({chat_spaces.SECRET_UNREAD}) {chat_spaces.SECRET_CONTACTS}),0) ELSE 0 END AS m,
           (SELECT count(*) FROM notifications n WHERE n.user_id=:uid AND n.read_at IS NULL
              AND NOT EXISTS (SELECT 1 FROM blocks b WHERE
                (b.blocker_id=:uid AND b.blocked_id=n.actor_id) OR
                (b.blocker_id=n.actor_id AND b.blocked_id=:uid))) AS n,
           (SELECT count(*) FROM notifications n JOIN messages m ON m.id=n.message_id
              JOIN users u ON u.id=m.sender_id
              WHERE n.user_id=:uid AND n.read_at IS NULL AND n.kind='message'
                AND m.recipient_id=:uid AND m.read_at IS NULL AND {chat_spaces.CONTACT}) AS duplicate,
           coalesce((SELECT time_reminder_minutes FROM user_prefs WHERE user_id=:uid),0) AS reminder
"""


def chat_counts(conn, user):
    secret = user["age_band"] == "18+" and "session_last_seen" in user.keys()
    return conn.execute(COUNTS, {"uid": user["id"], "secrets": secret}).fetchone()


def chat_preview(body: str) -> str:
    """Never expose spoilers in the inbox, saved archive, pinned bar or a quote."""
    visible = re.sub(r"\|\|(.+?)\|\|", "•••", body or "", flags=re.S)
    return re.sub(r"(\*\*|__|\+\+|~~|\x60|>>)(.+?)\1", r"\2", visible, flags=re.S)


def quoted_part(data, original):
    text = str(data.get("quote_text") or "").strip()
    if text and len(text) <= 240 and original and text in chat_preview(original["body"]):
        return text
    return None


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


# Власна SVG-іконографія (аудит №73 P0.2): лінія 1.8, 24×24.
# Емодзі — лише контент користувачів і реакції-обличчя, не іконки UI.
_ICON_PATHS = {
    "heart": '<path d="M12 20.5C7 16.5 3.5 13.2 3.5 9.6 3.5 6.9 5.6 5 8 5c1.7 0 3.2.9 4 2.2C12.8 5.9 14.3 5 16 5c2.4 0 4.5 1.9 4.5 4.6 0 3.6-3.5 6.9-8.5 10.9Z"/>',
    "comment": '<path d="M21 11.5a8.5 8.5 0 0 1-8.5 8.5c-1.5 0-3-.4-4.2-1.1L3 20l1.1-5.3A8.5 8.5 0 1 1 21 11.5Z"/>',
    "gift": '<rect x="3.5" y="8" width="17" height="4" rx="1"/><path d="M5.5 12v8.5h13V12M12 8v12.5M12 8s-4.5.2-4.5-2.3C7.5 3.6 10 3 11 4.4 11.8 5.5 12 8 12 8Zm0 0s4.5.2 4.5-2.3C16.5 3.6 14 3 13 4.4 12.2 5.5 12 8 12 8Z"/>',
    "share": '<path d="M12 3.5v12M7.5 7.5 12 3l4.5 4.5M5 12.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-7.5"/>',
    "bookmark": '<path d="M6.5 3.5h11V21L12 16.8 6.5 21Z"/>',
    "repost": '<path d="M7 7h10l-3-3M17 17H7l3 3"/><path d="M17 7v6M7 17v-6"/>',
    "trash": '<path d="M4 7h16M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13M10 11v5M14 11v5"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    "coin": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/>',
    "smile": '<circle cx="12" cy="12" r="9"/><path d="M8.5 14.5c1 1.4 2.2 2 3.5 2s2.5-.6 3.5-2"/><circle cx="9" cy="10" r="1" fill="currentColor" stroke="none"/><circle cx="15" cy="10" r="1" fill="currentColor" stroke="none"/>',
    "mic": '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"/>',
    "clip": '<path d="m20 12.5-8.6 8.6a5 5 0 0 1-7-7L13 5.5a3.3 3.3 0 0 1 4.7 4.7l-8.2 8.2a1.7 1.7 0 0 1-2.4-2.4l7.4-7.4"/>',
    "camera": '<path d="M4 8h3l2-2.5h6L17 8h3a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1Z"/><circle cx="12" cy="13.5" r="3.5"/>',
    "play": '<circle cx="12" cy="12" r="9"/><path d="m10 8.5 6 3.5-6 3.5Z"/>',
    "users": '<circle cx="9" cy="8" r="3.2"/><path d="M3.5 19c.6-3 2.8-4.5 5.5-4.5S13.9 16 14.5 19"/><circle cx="17" cy="9" r="2.4"/><path d="M16.5 14.6c2.2.2 3.6 1.6 4 4"/>',
    "person": '<circle cx="12" cy="8" r="3.6"/><path d="M5 20c.8-3.6 3.6-5.4 7-5.4s6.2 1.8 7 5.4"/>',
    "bag": '<path d="M5 8h14l-1.2 12.5H6.2Z"/><path d="M8.5 10V6.5a3.5 3.5 0 0 1 7 0V10"/>',
    "shirt": '<path d="m8.5 4-5 3 2 4 2.5-1v10h8V10l2.5 1 2-4-5-3a3.5 3.5 0 0 1-7 0Z"/>',
    "sparkles": '<path d="M12 3.5 13.8 9 19 10.5l-5.2 1.7L12 18l-1.8-5.8L5 10.5 10.2 9Z"/><path d="M18.5 15.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8Z"/>',
    "check": '<path d="m4.5 12.5 5 5 10-11"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "dots": '<circle cx="5" cy="12" r="1.6" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.6" fill="currentColor" stroke="none"/><circle cx="19" cy="12" r="1.6" fill="currentColor" stroke="none"/>',
    "hanger": '<path d="M12 8a2.2 2.2 0 1 1 2.2-2.2c0 1.5-2.2 1.7-2.2 3.2"/><path d="M12 11 3.5 17.5a1 1 0 0 0 .6 1.8h15.8a1 1 0 0 0 .6-1.8Z"/>',
    "shoe": '<path d="M3 16.5c4 0 6.5-1 8.5-3.5l2 2c2 1.5 4.5 1.5 7.5 1.5v3.5H3Z"/><path d="M3 20h18"/>',
    "glasses": '<circle cx="6.5" cy="14" r="3.5"/><circle cx="17.5" cy="14" r="3.5"/><path d="M10 14h4M3 14 4.5 8M21 14l-1.5-6"/>',
    "hair": '<path d="M6 20V10a6 6 0 0 1 12 0v10M6 14c2-2 4-3 6-3s4 1 6 3"/>',
    "home": '<path d="m4 11 8-7 8 7"/><path d="M6 9.5V20h12V9.5"/><path d="M10 20v-5h4v5"/>',
    "bolt": '<path d="M13 2.5 4.5 13.5H11L9.5 21.5 19 10h-6.5Z"/>',
    "ring": '<circle cx="12" cy="12" r="8.5"/><circle cx="18.2" cy="5.8" r="2" fill="#FF9E7A" stroke="none"/>',
    "paw": '<circle cx="7" cy="8" r="2"/><circle cx="12" cy="5.5" r="2"/><circle cx="17" cy="8" r="2"/><path d="M12 11c3.2 0 5.5 2.4 5.5 5 0 1.9-1.4 3-3.2 3-1 0-1.5-.4-2.3-.4s-1.3.4-2.3.4c-1.8 0-3.2-1.1-3.2-3 0-2.6 2.3-5 5.5-5Z"/>',
    "building": '<path d="M5 21V5a1 1 0 0 1 1-1h8a1 1 0 0 1 1 1v16M15 9h3a1 1 0 0 1 1 1v11M3 21h18"/><path d="M8 8h2M8 12h2M8 16h2M12 8h.01M12 12h.01M12 16h.01"/>',
    "cap": '<path d="m12 4 10 4.5L12 13 2 8.5Z"/><path d="M6 10.8V16c0 1.7 2.7 3 6 3s6-1.3 6-3v-5.2M22 8.5V15"/>',
    "car": '<path d="m4 16 1.6-5.2A2 2 0 0 1 7.5 9.5h9a2 2 0 0 1 1.9 1.3L20 16"/><path d="M3.5 16h17v4h-2.2M3.5 20h2.2"/><circle cx="7.5" cy="18" r="2"/><circle cx="16.5" cy="18" r="2"/><path d="M9.5 18h5"/>',
    "trophy": '<path d="M7 4h10v5a5 5 0 0 1-10 0Z"/><path d="M7 5H4a3 3 0 0 0 3 4M17 5h3a3 3 0 0 1-3 4M12 14v3M8.5 20.5h7M10 17h4l.7 3.5H9.3Z"/>',
    "phone": '<path d="M5 4h4l1.5 4.5L8 10a12 12 0 0 0 6 6l1.5-2.5L20 15v4a2 2 0 0 1-2.2 2A16.5 16.5 0 0 1 3 6.2 2 2 0 0 1 5 4Z"/>',
    "chart": '<path d="M4 20V4M4 20h16"/><path d="M8 16v-5M12 16V8M16 16v-8"/>',
    "lock": '<rect x="5" y="10.5" width="14" height="9.5" rx="2"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/><circle cx="12" cy="15.2" r="1.4" fill="currentColor" stroke="none"/>',
    "eye": '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="3"/>',
    "target": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r="1.2" fill="currentColor" stroke="none"/>',
    "leaf": '<path d="M5 19C5 11 10 5.5 19 5c.5 9-5 14-13 14"/><path d="M5 19c2-5 5.5-8.5 10-10.5"/>',
    "bell": '<path d="M6 16v-5a6 6 0 0 1 12 0v5l1.5 3h-15Z"/><path d="M10 21a2.2 2.2 0 0 0 4 0"/>',
    "gear": '<circle cx="12" cy="12" r="3.2"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1"/>',
    "wallet": '<rect x="3" y="6" width="18" height="13" rx="2.5"/><path d="M3 10h18M16.5 15h.01"/>',
    "trend": '<path d="m3.5 17 5.5-5.5 3.5 3.5 7-7"/><path d="M15 8h4.5v4.5"/>',
    "video": '<rect x="3" y="6" width="13" height="12" rx="2"/><path d="m16 10.5 5-3v9l-5-3"/>',
    "key": '<circle cx="8" cy="15" r="4.5"/><path d="m11.2 11.8 8.3-8.3M17 6l2.5 2.5M14 9l2 2"/>',
    "moon": '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5Z"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M18.4 5.6 17 7M7 17l-1.4 1.4"/>',
    "monitor": '<rect x="3" y="4.5" width="18" height="12" rx="2"/><path d="M9 20.5h6M12 16.5v4"/>',
    "palette": '<circle cx="12" cy="12" r="8.5"/><circle cx="8.5" cy="10" r="1.2" fill="currentColor" stroke="none"/><circle cx="12" cy="7.5" r="1.2" fill="currentColor" stroke="none"/><circle cx="15.5" cy="10" r="1.2" fill="currentColor" stroke="none"/><path d="M12 20.5c4.5 0 8.5-3.8 8.5-8.5"/>',
    "shield": '<path d="M12 3.5 5 6v5.5c0 4.5 3 7.7 7 9 4-1.3 7-4.5 7-9V6Z"/><path d="m9 11.8 2.2 2.2L15.5 9.7"/>',
    "pin": '<path d="M12 21s-6.5-5.3-6.5-10.5a6.5 6.5 0 0 1 13 0C18.5 15.7 12 21 12 21Z"/><circle cx="12" cy="10.5" r="2.3"/>',
    "globe": '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.5 2.3 3.7 5.2 3.7 8.5s-1.2 6.2-3.7 8.5c-2.5-2.3-3.7-5.2-3.7-8.5s1.2-6.2 3.7-8.5Z"/>',
    "doc": '<path d="M7 3.5h7L19 8v12.5H7Z"/><path d="M14 3.5V8h5M10 13h5M10 17h5"/>',
    "pen": '<path d="m14.5 4.5 5 5L8 21H3v-5Z"/><path d="m12.5 6.5 5 5"/>',
    "star": '<path d="m12 3.5 2.6 5.4 5.9.8-4.3 4.1 1 5.9-5.2-2.8-5.2 2.8 1-5.9L3.5 9.7l5.9-.8Z"/>',
    "flame": '<path d="M12 21c-4 0-6.5-2.6-6.5-6.2 0-2.5 1.4-4.4 2.8-6.2.4 1.2 1.1 2.1 2.1 2.7C10 8.6 10.8 5.4 13.5 3c-.3 3 .8 4.7 2 6.6 1.1 1.7 2 3.2 2 5.2C17.5 18.4 15.5 21 12 21Z"/>',
    "crown": '<path d="m3.5 8 4.5 3.5L12 5l4 6.5L20.5 8l-1.7 10H5.2Z"/><path d="M5.5 21h13"/>',
    "send": '<path d="m21 3-7 18-3.6-7.4L3 10l18-7ZM10.4 13.6 21 3"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "sunrise": '<path d="M6 17a6 6 0 0 1 12 0"/><path d="M12 5V2.5M4.5 10 2.8 8.3M19.5 10l1.7-1.7M3 20.5h18M6 17h12"/>',
    "mute": '<path d="M4 10v4h3.5L12 18V6l-4.5 4Z"/><path d="m16 9.5 5 5M21 9.5l-5 5"/>',
    "ban": '<circle cx="12" cy="12" r="8.5"/><path d="m6 6 12 12"/>',
    "warn": '<path d="M12 4 2.8 20h18.4Z"/><path d="M12 10v4.5M12 17.2h.01"/>',
    "flask": '<path d="M10 3.5h4M10.5 3.5v5L5 18a2 2 0 0 0 1.8 3h10.4A2 2 0 0 0 19 18l-5.5-9.5v-5"/><path d="M7.5 14.5h9"/>',
}


def icon(name: str, cls: str = "icon") -> str:
    """SVG-іконка Orysa замість емодзі в інтерфейсі."""
    return (f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" '
            f'fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round">'
            f'{_ICON_PATHS[name]}</svg>')


def linkify_hashtags(body: str) -> str:
    """Екранує текст; #теги та @згадки стають посиланнями."""
    linked = HASHTAG_RE.sub(
        lambda m: f'<a href="/tags/{quote(m.group(1).lower())}">#{esc(m.group(1))}</a>',
        esc(body))
    return MENTION_RE.sub(
        lambda m: (f'<a class="mention" href="/profile/{quote(m.group(1).lower())}">'
                   f'@{esc(m.group(1))}</a>'),
        linked)


def format_date(iso_value: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_value)
    except (ValueError, TypeError):
        return ""
    return dt.strftime("%d.%m.%Y")


def format_datetime(iso_value: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_value)
    except (ValueError, TypeError):
        return ""
    return dt.strftime("%d.%m.%Y о %H:%M")


def relative_time(iso_value: str, lang: str = "uk") -> str:
    try:
        dt = datetime.fromisoformat(iso_value)
    except (ValueError, TypeError):
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    seconds = max(0, (datetime.now(timezone.utc) - dt).total_seconds())
    minute, hour, day = ("хв", "год", "дн") if lang == "uk" else ("min", "h", "d")
    if seconds < 3600:
        return f"{max(1, int(seconds // 60))} {minute}"
    if seconds < 86400:
        return f"{int(seconds // 3600)} {hour}"
    if seconds < 604800:
        return f"{int(seconds // 86400)} {day}"
    return dt.strftime("%d.%m.%Y")


def initials(display_name: str, username: str) -> str:
    source = (display_name or username or "?").strip()
    parts = [p for p in re.split(r"\s+", source) if p]
    letters = "".join(p[0] for p in parts[:2]).upper()
    return letters or "?"


def avatar_hue(username: str) -> int:
    return int(hashlib.sha256(username.lower().encode("utf-8")).hexdigest()[:4], 16) % 360


def plural_uk(count: int, forms: tuple[str, str, str]) -> str:
    """Українські форми множини через CLDR-двигун i18n."""
    category = i18n.plural_category("uk", count)
    return {"one": forms[0], "few": forms[1]}.get(category, forms[2])


# --------------------------------------------------------------------------
# Обмеження частоти запитів (rate limiting)
# --------------------------------------------------------------------------

def safe_local_url(url: str, fallback: str = "/") -> str:
    """Лише локальні шляхи: жодних //, /\\, схем і керуючих символів."""
    if not url or not url.startswith("/"):
        return fallback
    if url.startswith("//") or url.startswith("/\\"):
        return fallback
    if "\\" in url or any(ord(ch) < 0x20 for ch in url):
        return fallback
    parsed = urlparse(url)
    if parsed.scheme or parsed.netloc:
        return fallback
    return url


class _BadRequest(Exception):
    """Некоректний запит (400), напр. малформований Content-Length."""


class _TooLarge(Exception):
    """Тіло запиту завелике (413)."""


class _InsufficientLookBalance(Exception):
    """Roll back the checkout key so the buyer can retry after funding."""


class _RaceLost(Exception):
    """Паралельний запит встиг першим; операцію треба відхилити."""


class _IdemConflict(Exception):
    """A checkout key was already used for a different or unknown basket."""


class _IdemReplay(Exception):
    """Той самий грошовий POST уже виконано; повтор без списання."""


class RateLimiter:
    """Ковзне вікно в пам'яті процесу: захист від перебору паролів і спаму.

    Для одного процесу цього досить; за кількох воркерів/реплік ліміти
    доведеться винести у спільне сховище (Redis тощо).
    """

    def __init__(self) -> None:
        self._events: dict[str, deque] = {}
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window_seconds: float,
              now: float | None = None) -> tuple[bool, int]:
        """(дозволено, секунд до повторної спроби). Подія записується лише
        коли запит дозволено, щоб заблоковані спроби не подовжували бан."""
        moment = time.monotonic() if now is None else now
        with self._lock:
            bucket = self._events.setdefault(key, deque())
            cutoff = moment - window_seconds
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(bucket[0] + window_seconds - moment) + 1)
                return False, retry_after
            bucket.append(moment)
            return True, 0

    def reset(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._events.clear()


def _env_int(name: str, default: int) -> int:
    try:
        return max(1, int(os.environ.get(name, str(default))))
    except ValueError:
        return default


# (ліміт, вікно в секундах); перевизначаються змінними середовища.
def default_rate_limits() -> dict[str, tuple[int, float]]:
    return {
        "login": (_env_int("RATE_LIMIT_LOGIN", 10), 300),        # на IP+username
        "login_ip": (_env_int("RATE_LIMIT_LOGIN_IP", 60), 300),  # на IP
        "register": (_env_int("RATE_LIMIT_REGISTER", 20), 3600),  # на IP
        "username_check": (60, 3600),  # на IP, жива перевірка імені
        "write": (_env_int("RATE_LIMIT_WRITE", 120), 60),        # на користувача
        "password_reset": (_env_int("RATE_LIMIT_PASSWORD_RESET", 5), 3600),  # на IP
    }


# --------------------------------------------------------------------------
# HTTP-обробник
# --------------------------------------------------------------------------

CAPTION_TIME_RE = re.compile(
    r"^\[(\d{1,2}):([0-5]\d)(?:\s*-\s*(\d{1,2}):([0-5]\d))?\]\s*(.*)$")


def captions_to_vtt(text: str) -> str:
    """Підписи автора → WebVTT.

    Рядки виду ``[mm:ss] текст`` або ``[mm:ss-mm:ss] текст`` стають
    окремими репліками; кінець без явного часу — початок наступної
    або +4 секунди. Без таймкодів — одна репліка, як раніше.
    """
    cues: list[tuple[float, float | None, str]] = []
    plain: list[str] = []
    for line in (text or "").splitlines():
        match = CAPTION_TIME_RE.match(line.strip())
        if match:
            start = int(match.group(1)) * 60 + int(match.group(2))
            end = (int(match.group(3)) * 60 + int(match.group(4))
                   if match.group(3) else None)
            cues.append((float(start), float(end) if end else None,
                         match.group(5).replace("-->", "->")))
        elif line.strip():
            if cues:
                start, end, body = cues[-1]
                cues[-1] = (start, end, body + "\n" +
                            line.strip().replace("-->", "->"))
            else:
                plain.append(line.strip().replace("-->", "->"))
    if not cues:
        body = "\n".join(plain)
        return ("WEBVTT\n\n00:00:00.000 --> 00:10:00.000\n"
                + body + "\n") if body else "WEBVTT\n"

    def stamp(seconds: float) -> str:
        seconds = max(0.0, seconds)
        return (f"{int(seconds // 3600):02d}:"
                f"{int(seconds // 60) % 60:02d}:{seconds % 60:06.3f}")

    out = ["WEBVTT", ""]
    cues.sort(key=lambda c: c[0])
    for i, (start, end, body) in enumerate(cues):
        if end is None or end <= start:
            end = cues[i + 1][0] if i + 1 < len(cues) else start + 4
        if end <= start:
            end = start + 1
        out += [f"{stamp(start)} --> {stamp(end)}", body, ""]
    return "\n".join(out)


class SocialHandler(BaseHTTPRequestHandler):
    server_version = "Orysa/0.1"
    protocol_version = "HTTP/1.1"  # keep-alive
    # Nagle + delayed ACK додавали ~40 мс до кожного keep-alive запиту
    # (полінг 46 мс замість 4 мс на $5 сервері) — вимикаємо.
    disable_nagle_algorithm = True
    # Таймаут сокета: повільні клієнти (slowloris) не тримають потік вічно.
    timeout = 30
    db_path: str = str(BASE_DIR / "social.db")
    upload_dir: str = str(BASE_DIR / "uploads")
    rate_limiter = RateLimiter()
    rate_limits = default_rate_limits()
    # Кеш статики в пам'яті: шлях -> (mtime_ns, розмір, etag, байти).
    # Інвалідація за mtime+розміром, тож деплой нового файлу підхоплюється.
    _static_cache: dict[str, tuple[int, int, str, bytes]] = {}
    _gzip_cache: dict[str, bytes] = {}
    _static_lock = threading.Lock()

    # -- інфраструктура ----------------------------------------------------

    def log_message(self, fmt: str, *args: object) -> None:  # тихіший лог
        if os.environ.get("DEBUG"):
            super().log_message(fmt, *args)

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_HEAD(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        # PUT/DELETE існують лише в API v1 (ідемпотентна семантика
        # PUT/DELETE замість toggle-ендпоінтів вебу, API_DESIGN §5).
        if urlparse(self.path).path.startswith("/api/v1/"):
            self._dispatch("PUT")
        else:
            self._method_not_allowed()

    def do_DELETE(self) -> None:
        if urlparse(self.path).path.startswith("/api/v1/"):
            self._dispatch("DELETE")
        else:
            self._method_not_allowed()

    def _method_not_allowed(self) -> None:
        self._send_html(
            "<!DOCTYPE html><html lang=\"uk\"><meta charset=\"utf-8\">"
            "<title>405</title><h1>Метод не підтримується</h1>",
            HTTPStatus.METHOD_NOT_ALLOWED,
            [("Allow", "GET, HEAD, POST, PUT, DELETE")])

    do_PATCH = do_OPTIONS = do_TRACE = _method_not_allowed

    def _dispatch(self, method: str) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        self.query = parse_qs(parsed.query)
        try:
            self._route(method, path)
            if os.environ.get("ORYSA_JSON_LOG"):
                print(json.dumps({"method": method, "path": path}),
                      flush=True)
        except _BadRequest:
            try:
                self._error("Некоректний запит.", HTTPStatus.BAD_REQUEST)
            except Exception:
                pass
        except _TooLarge:
            try:
                self._error("Запит завеликий.",
                            HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            except Exception:
                pass
        except (BrokenPipeError, TimeoutError, ConnectionResetError):
            pass
        except Exception:  # не показуємо користувачу внутрішні деталі
            import traceback

            traceback.print_exc()
            try:
                self._send_html(self._page("Помилка", "<h1>Щось пішло не так</h1>"
                                               "<p>Спробуйте ще раз трохи пізніше.</p>"
                                               '<p><a class="btn btn-primary" href="">'
                                               "Спробувати ще раз</a> "
                                               '<a class="btn" href="/">На головну</a></p>'),
                                HTTPStatus.INTERNAL_SERVER_ERROR)
            except Exception:
                try:  # рендер впав — чесна мінімальна 500, не обрив
                    self._send_html(
                        "<!DOCTYPE html><html lang=\"uk\"><meta charset=\"utf-8\">"
                        "<title>Помилка</title><h1>Щось пішло не так</h1>"
                        "<p>Спробуйте ще раз трохи пізніше.</p>",
                        HTTPStatus.INTERNAL_SERVER_ERROR)
                except Exception:
                    pass

    def _route(self, method: str, path: str) -> None:
        routes_get = {
            "/": self.page_feed,
            "/login": self.page_login,
            "/register": self.page_register,
            "/people": self.page_people,
            "/groups": self.page_groups,
            "/city": self.page_city,
            "/messages": self.page_messages,
            "/notifications": self.page_notifications,
            "/watch": self.page_watch,
            "/collections": self.page_collections,
            "/missions": self.page_missions,
            "/moderation": self.page_moderation,
            "/search": self.page_search,
            "/trending": self.page_trending,
            "/settings": self.page_settings,
            "/welcome": self.page_welcome,
            "/saved": self.page_saved,
            "/drafts": self.page_drafts,
            "/analytics": self.page_analytics,
            "/owner/metrics": self.page_owner_metrics,
            "/owner/finance": self.page_owner_finance,
            "/owner/experiments": self.page_owner_experiments,
            "/wallet": self.page_wallet,
            "/rules": self.page_rules,
            "/beta": self.page_beta,
            "/referrals": self.page_referrals,
            "/trust": self.page_trust,
            "/help": self.page_help,
            "/pricing": self.page_pricing,
            "/marketplace": self.page_marketplace,
            "/designer": self.page_designer,
            "/brand/products": self.page_brand_products,
            "/brand": self.page_brand_cabinet,
            "/brand/report.json": self.api_brand_report,
            "/registry": self.page_registry,
            "/push/vapid-public-key": self.api_vapid_public_key,
            "/shop": self.page_shop,
            "/shop/runway": self.page_runway,
            "/live": self.page_live_list,
            "/live/signal": self.api_live_signal_poll,
            "/calls/incoming": self.api_calls_incoming,
            "/api/poll": self.api_poll,
            "/api/events": self.api_events,
            "/calls/signal": self.api_call_signal_poll,
            "/offline": self.page_offline,
            "/forgot-password": self.page_forgot_password,
            "/reset-password": self.page_reset_password,
            "/verify-email": self.page_verify_email,
            "/season": self.page_season,
            "/me": self.page_my_profile,
            "/model": self.page_model,
            "/avatar": self.page_avatar,
            "/tryon": self.page_tryon,
            "/photo3d": self.page_photo3d,
            "/games": self.page_games,
            "/studio": self.page_studio,
            "/looks": self.page_looks,
            "/ai": self.page_ai_characters,
            "/migrate": self.page_migrate,
            "/health": self.health,
            "/version": self.version,
            "/ready": self.ready,
            "/oembed": self.api_oembed,
            "/api/feed": self.api_feed,
            "/api/v1/feed": self.api_v1_feed,
            "/api/v1/me": self.api_v1_me,
            "/api/v1/notifications": self.api_v1_notifications,
            "/api/v1/search": self.api_v1_search,
            "/api/v1/trends": self.api_v1_trends,
            "/api/v1/communities": self.api_v1_communities,
            "/api/v1/config": self.api_v1_config,
            "/api/v1/catalog/avatar": self.api_v1_catalog_avatar,
            "/api/v1/catalog/gifts": self.api_v1_catalog_gifts,
            "/api/v1/me/wallet": self.api_v1_wallet,
            "/api/v1/me/bookmarks": self.api_v1_bookmarks,
            "/api/v1/brands/me/analytics": self.api_v1_brand_analytics,
            "/api/v1/brands/me/products": self.api_v1_brand_products,
            "/api/search/suggest": self.api_search_suggest,
            "/api/username-available": self.api_username_available,
            "/feed.xml": self.page_rss,
            "/api/users": self.api_users,
        }
        if method == "GET" and path in routes_get:
            routes_get[path]()
            return
        if (method, path) in (("GET", "/api/v1/bot/updates"), ("POST", "/api/v1/bot/reply")):
            return self.group_bot_api(method == "POST")
        if method == "GET" and path == "/sw.js":
            self.serve_static("sw.js")
            return
        if method == "GET" and path.startswith("/static/"):
            self.serve_static(path[len("/static/"):])
            return
        if method == "GET" and path.startswith("/media/"):
            self.serve_media(path[len("/media/"):])
            return
        m = re.fullmatch(r"/help/([a-z0-9-]+)", path)
        if method == "GET" and m:
            self.page_help_article(m.group(1))
            return
        if method == "POST" and path == "/help/contact":
            self.action_help_contact()
            return
        if method == "POST" and path == "/owner/marketing-spend":
            self.action_marketing_spend()
            return
        if method == "POST" and path == "/beta/apply":
            self.action_beta_apply()
            return
        if method == "POST" and path in (
                "/beta/invites", "/beta/redeem", "/beta/feedback",
                "/beta/invites/revoke", "/beta/applications/status"):
            {"invites": self.action_beta_create_invite,
             "redeem": self.action_beta_redeem,
             "revoke": self.action_beta_revoke_invite,
             "status": self.action_beta_application_status,
             "feedback": self.action_beta_feedback}[path.rsplit("/", 1)[1]]()
            return
        m = re.fullmatch(r"/gift/([A-Za-z0-9_-]{20,80})", path)
        if method == "GET" and m:
            self.page_gift_ticket(m.group(1))
            return
        m = re.fullmatch(r"/looks/(\d+)", path)
        if method == "GET" and m:
            self.page_look(int(m.group(1)))
            return
        if method == "GET" and path == "/calls":
            self.page_calls_history()
            return
        m = re.fullmatch(r"/calls/(\d+)", path)
        if method == "GET" and m:
            self.api_call_status(int(m.group(1)))
            return
        m = re.fullmatch(r"/calls/([^/]+)", path)
        if method == "GET" and m:
            self.page_call(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/live/([^/]+)", path)
        if method == "GET" and m:
            self.page_live_room(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/stories/([^/]+)", path)
        if method == "GET" and m:
            self.page_stories(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/theme/(dark|light|system|[a-z]+)", path)
        if method == "GET" and m:
            self.action_theme(m.group(1))
            return
        m = re.fullmatch(r"/language/([A-Za-z-]{2,10})", path)
        if method == "GET" and m:
            self.action_language_cookie(m.group(1))
            return
        m = re.fullmatch(r"/api/v1/users/([^/]+)/posts", path)
        if method == "GET" and m:
            self.api_v1_user_posts(unquote(m.group(1)).lower())
            return
        m = re.fullmatch(r"/api/v1/users/([^/]+)", path)
        if method == "GET" and m:
            self.api_v1_user(unquote(m.group(1)).lower())
            return
        m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)", path)
        if method == "GET" and m:
            self.api_v1_post(parse_public_id("post", m.group(1)) or 0)
            return
        m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)/comments", path)
        if method == "GET" and m:
            self.api_v1_comments(parse_public_id("post", m.group(1)) or 0)
            return
        m = re.fullmatch(r"/api/v1/communities/([^/]+)", path)
        if method == "GET" and m:
            self.api_v1_community(unquote(m.group(1)).lower())
            return
        m = re.fullmatch(r"/api/v1/media/uploads/([a-f0-9]{32})", path)
        if method == "GET" and m:
            self.api_v1_media_status(m.group(1))
            return
        m = re.fullmatch(r"/groups/([^/]+)/channels/(\d+)/call", path)
        if method == "GET" and m:
            self.page_group_call(
                unquote(m.group(1)).lower(), int(m.group(2)))
            return
        m = re.fullmatch(r"/group-calls/(\d+)", path)
        if method == "GET" and m:
            self.api_group_call_state(int(m.group(1)))
            return
        m = re.fullmatch(r"/group-calls/(\d+)/signal", path)
        if method == "GET" and m:
            self.api_group_call_signal_poll(int(m.group(1)))
            return
        m = re.fullmatch(r"/groups/([^/]+)/channels/(\d+)", path)
        if method == "GET" and m:
            self.page_group_channel(unquote(m.group(1)).lower(), int(m.group(2)))
            return
        m = re.fullmatch(r"/groups/([^/]+)", path)
        if method == "GET" and m:
            self.page_group(unquote(m.group(1)).lower())
            return
        m = re.fullmatch(r"/u/([^/]+)", path)
        if method == "GET" and m:
            self._redirect(f"/profile/{quote(unquote(m.group(1)).lower())}")
            return
        m = re.fullmatch(r"/card/([^/]+)\.svg", path)
        if method == "GET" and m:
            return self.outfit_card_svg(unquote(m.group(1)))
        m = re.fullmatch(r"/card/([^/]+)", path)
        if method == "GET" and m:
            return self.page_outfit_card(unquote(m.group(1)))
        m = re.fullmatch(r"/profile/([^/]+)", path)
        if method == "GET" and m:
            self.page_profile(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/tags/([^/]+)", path)
        if method == "GET" and m:
            self.page_tag(unquote(m.group(1)).lower())
            return
        m = re.fullmatch(r"/posts/(\d+)/comments", path)
        if method == "GET" and m:
            self.page_post_comments(int(m.group(1)))
            return
        m = re.fullmatch(r"/posts/(\d+)/captions\.vtt", path)
        if method == "GET" and m:
            self.serve_captions(int(m.group(1)))
            return
        m = re.fullmatch(r"/voice/(\d+)", path)
        if method == "GET" and m:
            self.serve_voice(int(m.group(1)))
            return
        m = re.fullmatch(r"/attach/(\d+)", path)
        if method == "GET" and m:
            self.serve_attach(int(m.group(1)))
            return
        m = re.fullmatch(r"/chats/(\d+)", path)
        if method == "GET" and m:
            self.page_group_chat(int(m.group(1)))
            return
        m = re.fullmatch(r"/messages/([a-zA-Z0-9_]{3,30})/secret(/state)?", path)
        if method == "GET" and m:
            return self.secret_conversation(m[1].lower(), "state" if m[2] else "page")
        if method == "GET" and path == "/messages/saved/all":
            return self.page_saved_messages()
        m = re.fullmatch(r"/messages/([^/]+)/scheduled", path)
        if method == "GET" and m:
            return self.scheduled_messages(unquote(m.group(1)).lower())
        m = re.fullmatch(r"/messages/([^/]+)/poll", path)
        if method == "GET" and m:
            self.api_message_poll(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/messages/([^/]+)", path)
        if method == "GET" and m:
            self.page_conversation(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/api/avatar/([^/]+)", path)
        if method == "GET" and m:
            self.api_avatar(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/brand/products/(\d+)/preview", path)
        if method == "GET" and m:
            self.api_product_preview(int(m.group(1)))
            return
        m = re.fullmatch(r"/verify/item/(\d+)", path)
        if method == "GET" and m:
            self.page_verify_item(int(m.group(1)))
            return
        m = re.fullmatch(r"/profile/([^/]+)/feed\.xml", path)
        if method == "GET" and m:
            self.page_rss(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/tags/([^/]+)/feed\.xml", path)
        if method == "GET" and m:
            self.page_rss(tag=unquote(m.group(1)).lower())
            return

        if method == "POST":
            m = re.fullmatch(r"/tags/([^/]+)/follow", path)
            if m:
                return self.action_follow_tag(unquote(m.group(1)).lower())
            m = re.fullmatch(r"/people/starter-pack/(creators|video|communities)", path)
            if m:
                return self.action_starter_pack(m.group(1))
            if path == "/register":
                return self.action_register()
            if path == "/login":
                return self.action_login()
            if path == "/login/passkey/options":
                return self.action_passkey_login_options()
            if path == "/login/passkey":
                return self.action_passkey_login()
            if path == "/settings/passkeys/options":
                return self.action_passkey_register_options()
            if path == "/settings/passkeys/register":
                return self.action_passkey_register()
            m = re.fullmatch(r"/settings/passkeys/(\d+)/delete", path)
            if m:
                return self.action_passkey_delete(int(m.group(1)))
            if path == "/forgot-password":
                return self.action_forgot_password()
            if path == "/reset-password":
                return self.action_reset_password()
            if path == "/settings/username":
                return self.action_change_username()
            if path == "/settings/email":
                return self.action_change_email()
            if path == "/settings/email/resend":
                return self.action_resend_verification()
            if path == "/settings/password":
                return self.action_change_password()
            if path == "/settings/2fa/setup":
                return self.action_2fa_setup()
            if path == "/settings/2fa/confirm":
                return self.action_2fa_confirm()
            if path == "/settings/2fa/disable":
                return self.action_2fa_disable()
            if path == "/settings/api-tokens":
                return self.action_create_api_token()
            m = re.fullmatch(r"/settings/api-tokens/(\d+)/revoke", path)
            if m:
                return self.action_revoke_api_token(int(m.group(1)))
            if path == "/stories":
                return self.action_create_story()
            m = re.fullmatch(r"/stories/(\d+)/delete", path)
            if m:
                return self.action_delete_story(int(m.group(1)))
            m = re.fullmatch(r"/users/([^/]+)/gift", path)
            if m:
                return self.action_send_animated_gift(unquote(m.group(1)))
            if path == "/api/v1/auth/token":
                return self.api_auth_token()
            if path == "/api/v1/auth/refresh":
                return self.api_auth_refresh()
            if path == "/api/v1/auth/revoke":
                return self.api_auth_revoke()
            if path == "/settings/webhooks":
                return self.action_create_webhook()
            m = re.fullmatch(r"/settings/webhooks/(\d+)/delete", path)
            if m:
                return self.action_delete_webhook(int(m.group(1)))
            if path == "/migrate/preview":
                return self.action_migrate_preview()
            if path == "/migrate/import":
                return self.action_migrate_import()
            if path == "/ai/create":
                return self.action_create_ai_character()
            m = re.fullmatch(r"/ai/(\d+)/(post|live|toggle)", path)
            if m:
                return self.action_ai_character(int(m.group(1)), m.group(2))
            if path == "/calls":
                return self.action_start_call()
            m = re.fullmatch(r"/calls/(\d+)/(accept|decline|end|signal)", path)
            if m:
                return self.action_call(int(m.group(1)), m.group(2))
            m = re.fullmatch(
                r"/groups/([^/]+)/channels/(\d+)/call/start", path)
            if m:
                return self.action_group_call_start(
                    unquote(m.group(1)).lower(), int(m.group(2)))
            m = re.fullmatch(
                r"/group-calls/(\d+)/(join|leave|end|signal|mute|moderate)",
                path)
            if m:
                return self.action_group_call(
                    int(m.group(1)), m.group(2))
            if path == "/live/start":
                return self.action_live_start()
            if path == "/live/stop":
                return self.action_live_stop()
            m = re.fullmatch(r"/live/(\d+)/chat", path)
            if m:
                return self.action_live_chat(int(m.group(1)))
            m = re.fullmatch(r"/live/(\d+)/token", path)
            if m:
                return self.action_live_token(int(m.group(1)))
            if path == "/live/signal":
                return self.action_live_signal_send()
            if path == "/model/save":
                return self.action_model_save()
            if path == "/world/choice":
                return self.action_world_choice()
            if path == "/shop/checkout":
                return self.action_runway_checkout()
            if path == "/shop/buy":
                return self.action_buy_item()
            if path == "/gifts":
                return self.action_send_gift()
            if path == "/gift-link":
                return self.action_create_gift_link()
            m = re.fullmatch(r"/gift/([A-Za-z0-9_-]{20,80})/(claim|cancel)",
                             path)
            if m:
                return self.action_gift_ticket(m.group(1), m.group(2))
            if path == "/designer/submit":
                return self.action_designer_submit()
            m = re.fullmatch(r"/designer/review/(\d+)/(approve|reject)", path)
            if m:
                return self.action_designer_review(int(m.group(1)), m.group(2))
            if path == "/settings/city":
                return self.action_set_city()
            if path == "/settings/age":
                return self.action_confirm_age()
            if path == "/settings/student":
                return self.action_student_badge()
            if path == "/city/events":
                return self.action_create_city_event()
            m = re.fullmatch(r"/city/events/(\d+)/rsvp", path)
            if m:
                return self.action_city_event_rsvp(int(m.group(1)))
            m = re.fullmatch(r"/city/events/(\d+)/ticket", path)
            if m:
                return self.action_buy_event_ticket(int(m.group(1)))
            m = re.fullmatch(r"/groups/([^/]+)/channels/(\d+)/buy", path)
            if m:
                return self.action_buy_channel(
                    unquote(m.group(1)).lower(), int(m.group(2)))
            if path == "/settings/language":
                return self.action_set_language()
            if path == "/welcome/finish":
                return self.action_finish_welcome()
            if path == "/marketplace/editions":
                return self.action_create_edition()
            m = re.fullmatch(r"/marketplace/editions/(\d+)/buy", path)
            if m:
                return self.action_buy_edition(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/editions/(\d+)/waitlist", path)
            if m:
                return self.action_drop_waitlist(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/editions/(\d+)/watch", path)
            if m:
                return self.action_watch_edition(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/items/(\d+)/list", path)
            if m:
                return self.action_list_item(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/listings/(\d+)/buy", path)
            if m:
                return self.action_buy_listing(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/listings/(\d+)/cancel", path)
            if m:
                return self.action_cancel_listing(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/listings/(\d+)/offer", path)
            if m:
                return self.action_make_offer(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/offers/(\d+)/(accept|decline|withdraw|counter)", path)
            if m:
                return self.action_offer_decide(int(m.group(1)), m.group(2))
            if path == "/plus/subscribe":
                return self.action_plus_subscribe()
            if path == "/plus/cancel":
                return self.action_plus_cancel()
            if path == "/season/pass":
                return self.action_season_pass()
            if path == "/settings/business":
                return self.action_business_settings()
            if path == "/brand/products":
                return self.action_submit_product()
            if path == "/brand/partner-keys":
                return self.action_create_partner_key()
            m = re.fullmatch(r"/brand/partner-keys/(\d+)/revoke", path)
            if m:
                return self.action_revoke_partner_key(int(m.group(1)))
            m = re.fullmatch(r"/brand/editions/(\d+)/codes", path)
            if m:
                return self.action_generate_codes(int(m.group(1)))
            if path == "/phygital/redeem":
                return self.action_redeem_phygital()
            m = re.fullmatch(r"/brand/products/(\d+)/review", path)
            if m:
                return self.action_review_product(int(m.group(1)))
            m = re.fullmatch(
                r"/marketplace/items/(\d+)/authenticity/rotate", path)
            if m:
                return self.action_rotate_authenticity(int(m.group(1)))
            m = re.fullmatch(r"/verify/item/(\d+)", path)
            if m:
                return self.action_verify_item(int(m.group(1)))
            if path == "/settings/privacy":
                return self.action_privacy_settings()
            if path == "/push/subscribe":
                return self.action_push_subscribe()
            if path == "/push/unsubscribe":
                return self.action_push_unsubscribe()
            if path == "/settings/sessions/revoke-others":
                return self.action_revoke_other_sessions()
            if path == "/settings/export":
                return self.action_export_data()
            if path == "/settings/delete-account":
                return self.action_delete_account()
            if path == "/logout":
                return self.action_logout()
            if path == "/posts":
                return self.action_create_post()
            if path == "/groups":
                return self.action_create_group()
            m = re.fullmatch(r"/groups/([^/]+)/channels", path)
            if m:
                return self.action_create_channel(unquote(m.group(1)).lower())
            m = re.fullmatch(r"/groups/([^/]+)/channels/(\d+)/messages", path)
            if m:
                return self.action_channel_message(
                    unquote(m.group(1)).lower(), int(m.group(2)))
            m = re.fullmatch(r"/groups/([^/]+)/events", path)
            if m:
                return self.action_create_event(unquote(m.group(1)).lower())
            m = re.fullmatch(r"/events/(\d+)/(rsvp|enter)", path)
            if m:
                return self.action_event_participate(
                    int(m.group(1)), m.group(2))
            m = re.fullmatch(r"/contest-entries/(\d+)/vote", path)
            if m:
                return self.action_contest_vote(int(m.group(1)))
            m = re.fullmatch(r"/groups/([^/]+)/settings", path)
            if m:
                return self.action_group_settings(
                    unquote(m.group(1)).lower())
            m = re.fullmatch(
                r"/groups/([^/]+)/requests/(\d+)/(approve|reject)", path)
            if m:
                return self.action_group_request(
                    unquote(m.group(1)).lower(), int(m.group(2)),
                    m.group(3))
            m = re.fullmatch(
                r"/groups/([^/]+)/members/([^/]+)/(promote|demote|remove)",
                path)
            if m:
                return self.action_group_member_role(
                    unquote(m.group(1)).lower(), unquote(m.group(2)),
                    m.group(3))
            m = re.fullmatch(r"/groups/([^/]+)/(join|leave|delete)", path)
            if m:
                return self.action_group_membership(
                    unquote(m.group(1)).lower(), m.group(2))
            if path == "/profile/edit":
                return self.action_edit_profile()
            if path == "/photo3d":
                return self.action_photo3d()
            if path in ("/avatar/save", "/api/avatar"):
                return self.action_save_avatar()
            m = re.fullmatch(r"/posts/(\d+)/delete", path)
            if m:
                return self.action_delete_post(int(m.group(1)))
            m = re.fullmatch(r"/posts/(\d+)/publish", path)
            if m:
                return self.action_publish_post(int(m.group(1)))
            m = re.fullmatch(r"/posts/(\d+)/pin", path)
            if m:
                return self.action_pin_post(int(m.group(1)))
            m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)/like", path)
            if m:
                return self.api_v1_like(parse_public_id("post", m.group(1)) or 0)
            if path == "/api/v1/posts":
                return self.api_v1_create_post()
            if path == "/api/v1/media/uploads":
                return self.api_v1_media_init()
            if path == "/api/v1/brands/me/products":
                return self.api_v1_brand_create_product()
            m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)/comments", path)
            if m:
                return self.api_v1_create_comment(
                    parse_public_id("post", m.group(1)) or 0)
            m = re.fullmatch(r"/api/v1/users/([^/]+)/follow", path)
            if m:
                return self.api_v1_follow(unquote(m.group(1)).lower())
            m = re.fullmatch(r"/posts/(\d+)/like", path)
            if m:
                return self.action_toggle_like(int(m.group(1)))
            m = re.fullmatch(r"/posts/(\d+)/reactions", path)
            if m:
                return self.action_toggle_reaction(int(m.group(1)))
            m = re.fullmatch(r"/posts/(\d+)/poll/vote", path)
            if m:
                return self.action_poll_vote(int(m.group(1)))
            m = re.fullmatch(r"/posts/(\d+)/bookmark", path)
            if m:
                return self.action_toggle_bookmark(int(m.group(1)))
            m = re.fullmatch(r"/posts/(\d+)/comments", path)
            if m:
                return self.action_create_comment(int(m.group(1)))
            m = re.fullmatch(r"/comments/(\d+)/delete", path)
            if m:
                return self.action_delete_comment(int(m.group(1)))
            m = re.fullmatch(r"/messages/([a-zA-Z0-9_]{3,30})/secret", path)
            if m:
                return self.secret_conversation(m[1].lower(), "write")
            if path == "/chats":
                return self.action_create_group_chat()
            m = re.fullmatch(r"/chats/(\d{1,18})/(topics|status|commands|connect|disconnect)", path)
            if m:
                return self.configure_group(int(m[1]), m[2])
            m = re.fullmatch(r"/chats/(\d+)/messages", path)
            if m:
                return self.action_send_group_message(int(m.group(1)))
            m = re.fullmatch(r"/chats/(\d+)/members", path)
            if m:
                return self.action_add_chat_member(int(m.group(1)))
            m = re.fullmatch(r"/chats/(\d+)/leave", path)
            if m:
                return self.action_leave_group_chat(int(m.group(1)))
            m = re.fullmatch(r"/chats/(\d+)/messages/(\d+)/(edit|delete|save|pin|react)", path)
            if m:
                return self.change_group_message(int(m.group(1)), int(m.group(2)), m.group(3))
            m = re.fullmatch(r"/messages/([^/]+)/scheduled/(\d+)/cancel", path)
            if m:
                return self.scheduled_messages(unquote(m.group(1)).lower(), int(m.group(2)))
            m = re.fullmatch(r"/messages/([^/]+)/typing", path)
            if m:
                return self.action_typing(unquote(m.group(1)).lower())
            m = re.fullmatch(r"/messages/([^/]+)/(\d+)/(edit|delete|save)", path)
            if m:
                return self.action_change_message(
                    unquote(m.group(1)).lower(), int(m.group(2)), m.group(3))
            m = re.fullmatch(r"/messages/([^/]+)/(\d+)/pin", path)
            if m:
                return self.action_pin_message(
                    unquote(m.group(1)).lower(), int(m.group(2)))
            m = re.fullmatch(r"/messages/([^/]+)/(\d+)/react", path)
            if m:
                return self.action_react_message(
                    unquote(m.group(1)).lower(), int(m.group(2)))
            m = re.fullmatch(r"/messages/([^/]+)/voice", path)
            if m:
                return self.action_send_voice(unquote(m.group(1)))
            m = re.fullmatch(r"/messages/([^/]+)/attach", path)
            if m:
                return self.action_send_attach(unquote(m.group(1)))
            m = re.fullmatch(r"/messages/([^/]+)", path)
            if m:
                return self.action_send_message(unquote(m.group(1)))
            m = re.fullmatch(r"/missions/([a-z_]+)/claim", path)
            if m:
                return self.action_claim_mission(m.group(1))
            if path == "/season/claim":
                return self.action_claim_season()
            if path == "/settings":
                return self.action_save_settings()
            m = re.fullmatch(r"/posts/(\d+)/show-less", path)
            if m:
                return self.action_show_less(int(m.group(1)))
            if path == "/crates/open":
                return self.action_open_crate()
            m = re.fullmatch(r"/follow-requests/(\d+)/(approve|reject)", path)
            if m:
                return self.action_follow_request(
                    int(m.group(1)), m.group(2))
            m = re.fullmatch(r"/close-friends/([^/]+)/toggle", path)
            if m:
                return self.action_toggle_close_friend(unquote(m.group(1)))
            m = re.fullmatch(r"/users/([^/]+)/block", path)
            if m:
                return self.action_toggle_block(unquote(m.group(1)))
            m = re.fullmatch(r"/studio/edit/(\d+)", path)
            if m:
                return self.action_studio_edit(int(m.group(1)))
            m = re.fullmatch(r"/studio/template/apply/(\d+)", path)
            if m:
                return self.action_studio_template_apply(int(m.group(1)))
            m = re.fullmatch(r"/studio/template/(\d+)/publish", path)
            if m:
                return self.action_studio_template_publish(int(m.group(1)))
            if path == "/looks/save":
                return self.action_look_save()
            m = re.fullmatch(r"/looks/(\d+)/(apply|publish|delete|buy)", path)
            if m:
                return self.action_look(int(m.group(1)), m.group(2))
            m = re.fullmatch(
                r"/posts/(\d+)/collab/(invite|accept|decline|leave|remove)",
                path)
            if m:
                return self.action_collab(int(m.group(1)), m.group(2))
            if path == "/games/quiz":
                return self.action_game_quiz()
            if path == "/games/dance":
                return self.action_game_dance()
            if path == "/games/enter":
                return self.action_game_enter()
            m = re.fullmatch(r"/games/vote/(\d+)", path)
            if m:
                return self.action_game_vote(int(m.group(1)))
            m = re.fullmatch(
                r"/report/(post|user|comment|message|story|group|live)/(\d+)",
                path)
            if m:
                return self.action_report(m.group(1), int(m.group(2)))
            m = re.fullmatch(r"/posts/(\d+)/completion", path)
            if m:
                return self.action_completion(int(m.group(1)))
            if path == "/settings/interests/reset":
                return self.action_reset_interests()
            if path == "/appeals":
                return self.action_create_appeal()
            m = re.fullmatch(r"/moderation/appeals/(\d+)/(uphold|overturn)", path)
            if m:
                return self.action_moderate_appeal(int(m.group(1)), m.group(2))
            m = re.fullmatch(
                r"/moderation/reports/(\d+)/(resolve|delete-post|warn|"
                r"restrict|ban7|ban30|ban-permanent)", path)
            if m:
                return self.action_moderate(int(m.group(1)), m.group(2))
            m = re.fullmatch(r"/users/([^/]+)/follow", path)
            if m:
                return self.action_toggle_follow(unquote(m.group(1)))

        if method in ("PUT", "DELETE"):
            if method == "PUT":
                m = re.fullmatch(
                    r"/api/v1/media/uploads/([a-f0-9]{32})/content", path)
                if m:
                    return self.api_v1_media_content(m.group(1))
            m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)/like", path)
            if m:
                return self.api_v1_set_like(
                    parse_public_id("post", m.group(1)) or 0,
                    method == "PUT")
            m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)/bookmark", path)
            if m:
                return self.api_v1_set_bookmark(
                    parse_public_id("post", m.group(1)) or 0,
                    method == "PUT")
            m = re.fullmatch(r"/api/v1/users/([^/]+)/follow", path)
            if m:
                return self.api_v1_set_follow(
                    unquote(m.group(1)).lower(), method == "PUT")
            if method == "DELETE":
                m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)", path)
                if m:
                    return self.api_v1_delete_post(
                        parse_public_id("post", m.group(1)) or 0)
                m = re.fullmatch(r"/api/v1/comments/([A-Za-z0-9_]+)", path)
                if m:
                    return self.api_v1_delete_comment(
                        parse_public_id("comment", m.group(1)) or 0)
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Маршрут не знайдено")

        self._send_html(
            self._page("Сторінку не знайдено",
                       "<h1>Сторінку не знайдено</h1><p><a href=\"/\">Повернутися до стрічки</a></p>"),
            HTTPStatus.NOT_FOUND,
        )

    # -- запит/відповідь ----------------------------------------------------

    def _content_length(self, maximum: int) -> int:
        raw = self.headers.get("Content-Length")
        if raw is None:
            if (self.headers.get("Transfer-Encoding") or "").lower() not in (
                    "", "identity"):
                raise _BadRequest("chunked_not_supported")
            return 0
        try:
            length = int(raw.strip())
        except (ValueError, AttributeError):
            raise _BadRequest("bad_content_length")
        if length < 0:
            raise _BadRequest("negative_content_length")
        if length > maximum:
            raise _TooLarge("too_large")
        return length

    def _read_exactly(self, length: int) -> bytes:
        chunks = []
        remaining = length
        while remaining > 0:
            chunk = self.rfile.read(min(remaining, 65536))
            if not chunk:
                raise _BadRequest("truncated_body")
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)

    def _read_body(self) -> dict:
        length = self._content_length(MAX_BODY_BYTES)
        raw = self._read_exactly(length) if length else b""
        content_type = (self.headers.get("Content-Type") or "").split(";")[0].strip()
        if content_type == "application/json" and raw:
            try:
                data = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                return {}
            return data if isinstance(data, dict) else {}
        parsed = parse_qs(raw.decode("utf-8", errors="replace"))
        return {key: values[0] for key, values in parsed.items()}

    def _wants_json(self) -> bool:
        accept = self.headers.get("Accept") or ""
        return "application/json" in accept or self.headers.get("X-Requested-With") == "fetch"

    def _security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Permissions-Policy",
            "camera=(self), microphone=(self), geolocation=()")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        if os.environ.get("COOKIE_SECURE") == "1":
            self.send_header(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains")
        self.send_header(
            "Content-Security-Policy",
            # blob: потрібен GLTFLoader для вбудованих текстур власних
            # glTF-моделей; зовнішні джерела й далі заборонені.
            "default-src 'self'; img-src 'self' data: blob:; "
            f"media-src 'self' blob:; style-src 'self' 'sha256-{_NAV_HASH}'; "
            "script-src 'self' 'wasm-unsafe-eval' 'inline-speculation-rules'; "
            f"connect-src 'self' blob:{self._livekit_csp()}; "
            "worker-src 'self'; manifest-src 'self'; base-uri 'self'; "
            "object-src 'none'; frame-src 'none'; "
            "frame-ancestors 'none'; form-action 'self'",
        )

    @staticmethod
    def _livekit_csp() -> str:
        """Дозволяє браузеру з'єднатися лише з нашим проєктом LiveKit."""
        url = os.environ.get("LIVEKIT_URL", "").strip()
        host = urlparse(url).hostname if url else None
        if not host or not re.fullmatch(r"[A-Za-z0-9.-]+", host):
            return ""
        return f" wss://{host} https://{host}"

    def _accepts_gzip(self) -> bool:
        # Чесні переговори кодування: "gzip;q=0" — відмова, а не згода;
        # "*" дозволяє, явний gzip має пріоритет над зірочкою.
        header = self.headers.get("Accept-Encoding") or ""
        quality: dict[str, float] = {}
        for part in header.split(","):
            bits = [b.strip() for b in part.split(";")]
            if not bits or not bits[0]:
                continue
            q = 1.0
            for param in bits[1:]:
                if param.startswith("q="):
                    try:
                        q = float(param[2:])
                    except ValueError:
                        q = 0.0
            quality[bits[0].lower()] = q
        if "gzip" in quality:
            return quality["gzip"] > 0
        return quality.get("*", 0) > 0

    def _send_bytes(self, body: bytes, content_type: str, status: int = 200,
                    extra_headers: list[tuple[str, str]] | None = None,
                    gzip_key: str | None = None) -> None:
        headers = list(extra_headers or [])
        # HTML/JSON майже завжди персональні (сесія, приватність,
        # неповнолітні): без явного Cache-Control браузер і спільні
        # проксі могли б кешувати їх евристично. Статика й медіа
        # передають власний заголовок і сюди не потрапляють.
        if (content_type.split(";")[0] in ("text/html", "application/json")
                and not any(k.lower() == "cache-control"
                            for k, _ in headers)):
            headers.append(("Cache-Control", "private, no-store"))
        if (len(body) > 512
                and self._accepts_gzip()
                and content_type.split(";")[0] in (
                    "text/html", "text/css", "application/json",
                    "application/javascript", "text/javascript",
                    "model/gltf-binary", "image/svg+xml")
                and not any(k.lower() == "content-encoding"
                            for k, _ in headers)):
            # Великі тіла (бандл аватара, CSS) стискаємо один раз:
            # gzip на кожен запит — чистий CPU без користі.
            if len(body) > 10240:
                # Статика передає ETag: не хешуємо сотні КБ на кожен запит.
                key = gzip_key or hashlib.blake2b(
                    body, digest_size=16).hexdigest()
                with self._static_lock:
                    packed = self._gzip_cache.get(key)
                if packed is None:
                    packed = gzip.compress(body, compresslevel=6)
                    with self._static_lock:
                        # Витісняємо лише найстаріший запис (порядок
                        # вставлення dict), а не весь кеш: clear() на
                        # кожному 33-му ключі давав сплески повторного
                        # gzip великих бандлів на слабкому CPU Railway.
                        while len(self._gzip_cache) >= 32:
                            self._gzip_cache.pop(next(iter(self._gzip_cache)))
                        self._gzip_cache[key] = packed
                body = packed
            else:
                body = gzip.compress(body, compresslevel=6)
            headers.append(("Content-Encoding", "gzip"))
            headers.append(("Vary", "Accept-Encoding"))
            # ETag стисненого варіанта відрізняється від identity.
            headers = [(k, v[:-1] + '-gz"' if k == "ETag"
                        and v.startswith('"') and v.endswith('"') else v)
                       for k, v in headers]
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self._security_headers()
        for key, value in headers:
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_html(self, body: str, status: int = 200,
                   extra_headers: list[tuple[str, str]] | None = None) -> None:
        self._send_bytes(body.encode("utf-8"), "text/html; charset=utf-8", status, extra_headers)

    def _send_json(self, payload: dict, status: int = 200,
                   extra_headers: list[tuple[str, str]] | None = None) -> None:
        self._send_bytes(json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                         "application/json; charset=utf-8", status, extra_headers)

    def _redirect(self, location: str,
                  extra_headers: list[tuple[str, str]] | None = None) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self._security_headers()
        for key, value in extra_headers or []:
            self.send_header(key, value)
        self.end_headers()

    def _back(self, fallback: str = "/") -> None:
        referer = self.headers.get("Referer") or ""
        parsed = urlparse(referer)
        # Повертаємось лише на локальний шлях, ніколи на зовнішній URL:
        # /\evil.com і //evil.com браузер може трактувати як чужий хост.
        candidate = parsed.path
        if parsed.query:
            candidate = f"{candidate}?{parsed.query}"
        location = safe_local_url(candidate, fallback) \
            if not parsed.netloc else fallback
        self._redirect(location or fallback)

    def _error(self, message: str, status: int,
               extra_headers: list[tuple[str, str]] | None = None) -> None:
        lang = self._language()
        message = i18n.phrase(message, lang)
        if self._wants_json():
            self._send_json({"ok": False, "error": message}, status, extra_headers)
        else:
            title = i18n.phrase("Помилка", lang)
            back = i18n.phrase("До стрічки", lang)
            self._send_html(self._page(title, f"<h1>{esc(title)}</h1><p>{esc(message)}</p>"
                                                  f"<p><a href=\"/\">{esc(back)}</a></p>"),
                            status, extra_headers)

    def _client_ip(self) -> str:
        # X-Forwarded-For довіряємо лише за явним прапорцем: інакше клієнт
        # міг би підробити IP й обійти ліміти.
        if os.environ.get("TRUST_PROXY") == "1":
            forwarded = self.headers.get("X-Forwarded-For") or ""
            if forwarded:
                return forwarded.split(",")[-1].strip()  # проксі дописує реальний IP у кінець
        return self.client_address[0] if self.client_address else "unknown"

    def _rate_limited(self, bucket: str, key: str) -> bool:
        """True, якщо запит треба відхилити (відповідь 429 уже надіслано)."""
        limit, window = self.rate_limits[bucket]
        allowed, retry_after = self.rate_limiter.allow(f"{bucket}:{key}", limit, window)
        if allowed:
            return False
        self._error("Забагато спроб. Зачекайте трохи й спробуйте ще раз.",
                    HTTPStatus.TOO_MANY_REQUESTS,
                    [("Retry-After", str(retry_after))])
        return True

    # -- сесія / користувач --------------------------------------------------

    def _session_cookie_value(self) -> str | None:
        raw = self.headers.get("Cookie") or ""
        cookie = SimpleCookie()
        try:
            cookie.load(raw)
        except Exception:
            return None
        morsel = cookie.get(SESSION_COOKIE)
        return morsel.value if morsel else None

    def current_user(self, conn: sqlite3.Connection) -> sqlite3.Row | None:
        token = self._session_cookie_value()
        if not token:
            return self._api_token_user(conn) or self._partner_key_user(conn)
        idle_limit = (datetime.now(timezone.utc)
                      - timedelta(days=SESSION_IDLE_DAYS)).isoformat(
                          timespec="seconds")
        row = conn.execute(
            "SELECT u.*, s.csrf_token AS csrf_token,"
            " s.last_seen_at AS session_last_seen FROM sessions s"
            " JOIN users u ON u.id = s.user_id"
            " WHERE s.token_hash = ? AND s.expires_at > ?"
            " AND (s.last_seen_at = '' OR s.last_seen_at > ?)",
            (_token_hash(token), now_iso(), idle_limit),
        ).fetchone()
        if row is None:
            row = self._api_token_user(conn) or self._partner_key_user(conn)
        if row is not None and "session_last_seen" in row.keys():
            # Оновлюємо активність не частіше разу на годину.
            touch_limit = (datetime.now(timezone.utc)
                           - timedelta(hours=1)).isoformat(timespec="seconds")
            if (row["session_last_seen"] or "") < touch_limit:
                try:
                    with conn:
                        conn.execute(
                            "UPDATE sessions SET last_seen_at = ?"
                            " WHERE token_hash = ?",
                            (now_iso(), _token_hash(token)))
                except sqlite3.Error:
                    pass
        return row

    def _api_token_user(self, conn: sqlite3.Connection):
        """Bearer API-токен: лише хеш у базі, відкликання й термін дії."""
        header = self.headers.get("Authorization") or ""
        if not header.startswith("Bearer "):
            return None
        token = header[len("Bearer "):].strip()
        if not token.startswith("orysa_"):
            return None
        row = conn.execute(
            "SELECT u.*, '' AS csrf_token, '' AS session_last_seen,"
            " t.scope AS api_scope, t.id AS api_token_id, t.kind AS api_kind"
            " FROM api_tokens t JOIN users u ON u.id = t.user_id"
            " WHERE t.token_hash = ? AND t.revoked_at IS NULL"
            " AND (t.expires_at IS NULL OR t.expires_at > ?)",
            (_token_hash(token), now_iso())).fetchone()
        if row is None or row["api_kind"] != "access":
            return None
        if row["banned_until"] and row["banned_until"] > now_iso():
            return None  # бан діє і на API-токени
        # Write-ендпоінти з read-токеном заборонені; CSRF для Bearer не
        # потрібен (немає cookie), але scope перевіряємо тут.
        if self.command == "POST" and row["api_scope"] != "write":
            return None
        # Bearer allowlist (audit-sec5 P1): токен не читає веб-акаунт і
        # не керує passkey/містом/економікою; лише API та публікації.
        path = urlparse(self.path).path
        if self.command in ("GET", "HEAD"):
            if not path.startswith("/api/"):
                return None
        elif not (path.startswith("/api/")
                  or re.fullmatch(r"/posts(/\d+/(like|comments))?", path)):
            return None
        try:
            with conn:
                conn.execute(
                    "UPDATE api_tokens SET last_used_at = ? WHERE id = ?"
                    " AND (last_used_at IS NULL OR last_used_at < ?)",
                    (now_iso(), row["api_token_id"],
                     (datetime.now(timezone.utc)
                      - timedelta(hours=1)).isoformat(timespec="seconds")))
        except sqlite3.Error:
            pass
        return row

    def _partner_key_user(self, conn: sqlite3.Connection):
        """Партнерський ключ бренду (фаза 3): хеш у базі, скоупи на ключі.

        Ключ діє лише на /api/v1/brands/me/*, лише для дорослого
        бізнес-акаунта; ротація — відкликанням старого й створенням
        нового (кілька активних дозволено), секрети повторно не
        показуються."""
        header = self.headers.get("Authorization") or ""
        if not header.startswith("Bearer "):
            return None
        token = header[len("Bearer "):].strip()
        if not token.startswith("ory_pk_live_"):
            return None
        path = urlparse(self.path).path
        if not path.startswith("/api/v1/brands/me"):
            return None
        row = conn.execute(
            "SELECT u.*, '' AS csrf_token, '' AS session_last_seen,"
            " k.id AS api_token_id, k.id AS partner_key_id,"
            " k.scopes AS partner_scopes"
            " FROM partner_keys k JOIN users u ON u.id = k.user_id"
            " WHERE k.key_hash = ? AND k.revoked_at IS NULL"
            " AND (k.expires_at IS NULL OR k.expires_at > ?)"
            " AND u.is_business = 1 AND u.age_band = '18+'",
            (_token_hash(token), now_iso())).fetchone()
        if row is None:
            return None
        if row["banned_until"] and row["banned_until"] > now_iso():
            return None
        try:
            with conn:
                conn.execute(
                    "UPDATE partner_keys SET last_used_at = ? WHERE id = ?"
                    " AND (last_used_at IS NULL OR last_used_at < ?)",
                    (now_iso(), row["partner_key_id"],
                     (datetime.now(timezone.utc)
                      - timedelta(hours=1)).isoformat(timespec="seconds")))
        except sqlite3.Error:
            pass
        return row

    def _partner_scope_ok(self, user, needed: str) -> bool:
        """Сесійний власник бренду має всі скоупи свого кабінету;
        партнерський ключ — лише перелічені в ньому."""
        if "partner_key_id" not in user.keys() or not user["partner_key_id"]:
            return bool(user["is_business"])
        return needed in (user["partner_scopes"] or "").split(",")

    def _cookie_header(self, token: str, max_age: int) -> tuple[str, str]:
        parts = [f"{SESSION_COOKIE}={token}", "Path=/", f"Max-Age={max_age}",
                 "HttpOnly", "SameSite=Lax"]
        if os.environ.get("COOKIE_SECURE") == "1":
            parts.append("Secure")
        return ("Set-Cookie", "; ".join(parts))

    def _require_user(self, conn: sqlite3.Connection) -> sqlite3.Row | None:
        user = self.current_user(conn)
        if user is None:
            if self._wants_json():
                self._send_json({"ok": False, "error": "Потрібно увійти до акаунта."},
                                HTTPStatus.UNAUTHORIZED)
            else:
                self._redirect("/login")
            return None
        return user

    def _check_csrf(self, user: sqlite3.Row, data: dict) -> bool:
        # Обхід лише коли автентифікація справді за API-токеном (рядок
        # із _api_token_user), а не коли клієнт просто додав заголовок
        # Authorization поверх cookie-сесії.
        if "partner_key_id" in user.keys() and user["partner_key_id"]:
            return True  # партнерський ключ — не ambient-авторитет
        if "api_token_id" in user.keys() and user["api_token_id"]:
            return True  # токен не є ambient-авторитетом, як cookie
        supplied = str(data.get("csrf_token") or self.headers.get("X-CSRF-Token") or "")
        if supplied and hmac.compare_digest(supplied, user["csrf_token"]):
            return True
        self._error("Сесія застаріла. Оновіть сторінку й спробуйте ще раз.", HTTPStatus.FORBIDDEN)
        return False

    # -- спільна розмітка ----------------------------------------------------

    def _language(self, user: sqlite3.Row | None = None) -> str:
        """Мова інтерфейсу: налаштування користувача > cookie > браузер."""
        if user is not None:
            cached = getattr(self, "_lang_memo", None)
            if cached is not None and cached[0] == user["id"]:
                return cached[1]
            try:
                with connect(self.db_path) as conn:
                    row = conn.execute(
                        "SELECT language FROM user_prefs WHERE user_id = ?",
                        (user["id"],)).fetchone()
                if row is not None and i18n.is_supported(row["language"]):
                    lang = i18n.normalize(row["language"])
                    self._lang_memo = (user["id"], lang)
                    return lang
            except sqlite3.Error:
                pass
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie") or "")
        except Exception:
            cookie = SimpleCookie()
        morsel = cookie.get("lang")
        if morsel is not None and i18n.is_supported(morsel.value):
            return i18n.normalize(morsel.value)
        return i18n.negotiate(self.headers.get("Accept-Language"))

    def _t(self, key: str, lang: str) -> str:
        return esc(i18n.translate(key, lang))

    def _p(self, text: str) -> str:
        """Підпис екрана мовою глядача (cookie/браузер; pref ставить cookie)."""
        lang = getattr(self, "lang", None) or self._language()
        return esc(i18n.phrase(text, lang))

    def _day1_hint(self, lang: str) -> str:
        """Ідея дня з контенту першого дня (№63), ротація за датою."""
        ideas = catalogs.DAY1_IDEAS
        uk, en = ideas[datetime.now(timezone.utc).toordinal() % len(ideas)]
        return esc(uk if lang == "uk" else en)

    def _tr(self, key: str, viewer: sqlite3.Row | None = None) -> str:
        """Переклад мовою глядача (з кешем на запит)."""
        cache = getattr(self, "_lang_cache", None)
        cache_key = viewer["id"] if viewer is not None else 0
        if cache is None or cache[0] != cache_key:
            lang = self._language(viewer)
            self._lang_cache = (cache_key, lang)
        else:
            lang = cache[1]
        return self._t(key, lang)

    def _page(self, title: str, content: str, user: sqlite3.Row | None = None,
              body_class: str = "") -> str:
        lang = self._language(user)
        self.lang = lang
        title = i18n.phrase(title, lang)
        t = lambda key: self._t(key, lang)  # noqa: E731
        if user is not None:
            unread, unread_notif, reminder = self._header_state(user)
            badge = (f' <span class="badge" aria-hidden="true">{unread}</span>'
                     if unread else "")
            notif_badge = (f' <span class="badge" aria-hidden="true">'
                           f'{unread_notif}</span>' if unread_notif else "")
            notif_label = t("notifications") + (
                f" ({unread_notif})" if unread_notif else "")
            chats_label = t("chats") + (f" ({unread})" if unread else "")
            nav = (f'<a href="/notifications" aria-label="{notif_label}">'
                   f'{icon("bell")}{notif_badge}</a>')
            csrf_meta = f'<meta name="csrf-token" content="{esc(user["csrf_token"])}">'
            if self.server.wakeups.enabled:
                csrf_meta += '<meta name="orysa-events" content="/api/events">'
            if reminder:
                csrf_meta += (f'<meta name="time-reminder" '
                              f'content="{reminder}">')
        else:
            nav = (f'<a href="/login">{t("login")}</a>'
                   f'<a href="/register" class="nav-cta">{t("register")}</a>')
            csrf_meta = ""

        current_path = urlparse(getattr(self, "path", "/")).path
        section = current_path.strip("/").split("/", 1)[0]
        profile_url = f'/profile/{quote(user["username"])}' if user is not None else "/login"
        search_title = "Пошук" if lang == "uk" else t("search")
        # Make the same four destinations available on first paint and without JS.
        # Do not mark a parent tab as the exact page while visiting a child.
        if section in {"people", "profile", "trending", "groups", "shop", "marketplace",
                       "city", "games", "designer", "registry", "ai"}:
            parent = "/search"
        elif section in {"messages", "chats", "calls"}:
            parent = "/messages"
        elif section in {"model", "avatar", "photo3d", "tryon", "looks", "settings", "wallet", "saved",
                         "collections", "missions", "referrals", "analytics", "season", "brand"}:
            parent = profile_url if user is not None else ""
        elif section in {"watch", "posts", "tags", "live", "studio", "drafts", "notifications"}:
            parent = "/"
        else:
            parent = ""
        if section == "profile" and current_path.lower() == profile_url.lower():
            current_path = parent = profile_url

        def tab(href: str, symbol: str, label: str, aria: str = "", count: str = "") -> str:
            active = (' aria-current="page"' if current_path == href else
                      ' aria-current="location"' if parent == href else "")
            spoken = f' aria-label="{aria}"' if aria else ""
            return (f'<a href="{href}"{active}{spoken}><span class="bn-icon" aria-hidden="true">'
                    f'{icon(symbol)}{count}</span><span>{label}</span></a>')

        tabs = tab("/", "home", t("feed")) + tab("/search", "search", search_title)
        if user is not None:
            tabs += tab("/messages", "comment", t("chats"), chats_label, badge)
            tabs += tab(profile_url, "person", t("profile"))
        else:
            tabs += tab("/register", "plus", "Реєстрація" if lang == "uk" else t("register"), t("register"))
            tabs += tab("/login", "person", t("login"))
        guest_attr = ' data-guest="true"' if user is None else ""
        bottom_nav = (f'<nav class="bottom-nav" aria-label="{t("bottom_nav")}"{guest_attr}'
                      f' data-people-label="{t("people")}">{tabs}</nav>')
        # Always give a useful way out of secondary views, even on a direct link.
        parent_link = ""
        if current_path in {"/settings", "/groups", "/notifications", "/saved", "/wallet",
                            "/live", "/trending", "/collections", "/missions", "/referrals",
                            "/drafts", "/studio", "/looks", "/shop", "/marketplace"}:
            destination = {"/drafts": "/studio", "/looks": "/me?tab=wardrobe"}.get(current_path, parent)
            if destination:
                parent_link = (f'<a class="section-back" href="{destination}" aria-label="{t("back")}">'
                               '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m14 5-7 7 7 7"/></svg></a>')
        if current_path == "/notifications" and user is not None:
            nav = (f'<a href="/settings#notifications" aria-label="{t("settings")}">'
                   f'{icon("gear")}</a>')
        def mark_current(markup: str, count: int = 0) -> str:
            pattern = re.compile(
                r'<a href="' + re.escape(current_path) + r'"(?![^>]*aria-current)')
            return pattern.sub(
                lambda m: f'<a href="{esc(current_path)}" aria-current="page"',
                markup, count=count)
        content = i18n.localize_text_nodes(
            i18n.localize_attrs(content, lang), lang)
        nav = i18n.localize_text_nodes(
            i18n.localize_attrs(mark_current(nav), lang), lang)
        if 'aria-current="page"' not in nav + bottom_nav:
            content = mark_current(content, count=1)
        # theme-color поважає явний вибір теми: світла тема на темній
        # ОС не повинна мати сливовий хром браузера навколо паперу.
        theme = self._theme()
        if theme == "light":
            theme_color_meta = '<meta name="theme-color" content="#FAF6F0">'
        elif theme == "dark":
            theme_color_meta = '<meta name="theme-color" content="#12101A">'
        else:
            theme_color_meta = (
                '<meta name="theme-color" media="(prefers-color-scheme: dark)"'
                ' content="#12101A">\n'
                '<meta name="theme-color" media="(prefers-color-scheme: light)"'
                ' content="#FAF6F0">')
        assets = {"world-profile": ("world-profile", "world-closet", "model-studio"),
                  "watch-page": ("world-feed",),
                  "call-page": ("call-fullscreen",)}.get(body_class, ())
        module = "clear-feed" if current_path == "/" and user is not None else _TAB_MODULES.get(section)
        assets = ("clear-nav", *assets) + ((module,) if module else ())
        query = getattr(self, "query", {})
        if current_path == "/" and (query.get("world") == ["sofia"] or
                                     (not user and not {"before", "page", "feed"} & query.keys())):
            assets += ("orysa-world",)
            choices = {}
            if user:
                with connect(self.db_path) as conn:
                    choices = dict(conn.execute("SELECT item,value FROM world_choices WHERE user_id=?",
                                                (user["id"],)))
            # Only locally reviewed campaign renders are served. Client sessions
            # never start paid jobs or reach the media providers directly.
            clips = ""
            for scene, file in (("feed", "sofia-feed.mp4"), ("show", "ss27-motion.mp4")):
                clip = STATIC_DIR / file
                if clip.is_file():
                    clips += f' data-{scene}="/static/{file}?rev={clip.stat().st_mtime_ns}"'
            csrf_meta += (f'<meta name="orysa-world" content="{esc(json.dumps(choices))}"{clips}>'
                          '<link rel="preload" as="image" href="/static/sofia-feed.webp">')
        assets += ("orysa-ui",)
        css = "".join(f'<link rel="stylesheet" href="/static/{name}.css?v={static_version()}">' for name in assets)
        js = "".join(f'<script src="/static/{name}.js?v={static_version()}" defer></script>' for name in assets)
        return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{i18n.direction(lang)}" data-theme="{self._theme()}">
<head>
<meta charset="utf-8">
<style>{_NAV_CSS}</style>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, interactive-widget=resizes-content">
{theme_color_meta}
<meta name="description" content="{esc(t("tagline"))}">
<meta property="og:site_name" content="{esc(APP_NAME)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(title)} · {esc(APP_NAME)}">
<meta property="og:description" content="{esc(t("tagline"))}">
<meta name="twitter:card" content="summary">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="{esc(APP_NAME)}">
<title>{esc(title)} · {esc(APP_NAME)}</title>
{csrf_meta}
<meta name="orysa-version" content="{APP_VERSION}">
<link rel="manifest" href="/static/manifest.json">
<link rel="icon" type="image/png" href="/static/icon-192.png">
<link rel="apple-touch-icon" href="/static/icon-192.png">
<script type="speculationrules">{{"prefetch":[{{"where":{{"and":[{{"href_matches":["/profile/*","/groups/*","/tags/*","/people","/marketplace","/shop","/live","/trending"]}},{{"not":{{"selector_matches":".pager a"}}}}]}},"eagerness":"moderate"}}]}}</script>
<link rel="stylesheet" href="/static/styles.css?v={static_version()}">{css}
<link rel="preload" as="script" href="/static/app.js?v={static_version()}">
</head>
<body{(' class=\"' + body_class + '\"') if body_class else ''}>
<a class="skip-link" href="#main">{t("skip_to_content")}</a>
<header class="topbar">
  {parent_link}<a class="logo" href="/" aria-label="{esc(APP_NAME)}"><svg viewBox="0 0 32 32" aria-hidden="true"><defs><linearGradient id="dawn" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8B6FF0"/><stop offset=".55" stop-color="#E86AA8"/><stop offset="1" stop-color="#FF9E7A"/></linearGradient></defs><circle cx="16" cy="16" r="12.5" fill="none" stroke="url(#dawn)" stroke-width="3.4"/><circle cx="25.5" cy="7.5" r="3.2" fill="#FF9E7A"/></svg>orysa</a>
  <nav class="nav" aria-label="{t("main_nav")}">{nav}</nav>
</header>
<div id="live-region" class="visually-hidden" aria-live="polite"></div>
<main class="container" id="main" tabindex="-1">
{content}
</main>
<footer class="footer">{esc(APP_NAME)} · {t("tagline")} ·
<a href="/trust">{self._p('Довіра')}</a> · <a href="/rules">{self._p('Правила')}</a> ·
<a href="/pricing">{self._p('Ціни')}</a> · <a href="/beta">{self._p('Бета')}</a> · <a href="/referrals">{self._p('Запрошення')}</a></footer>
{bottom_nav}
<script src="/static/app.js?v={static_version()}" defer></script>{js}
</body>
</html>"""

    def _avatar(self, display_name: str, username: str, size: str = "") -> str:
        hue = avatar_hue(username)
        cls = f"avatar {size}".strip()
        return (f'<span class="{cls}" data-hue="{hue}" aria-hidden="true">'
                f"{esc(initials(display_name, username))}</span>")

    @staticmethod
    def _public_portraits(conn, people):
        """Only return catalogue numbers for already visible public profiles.
        A private draft, custom face or local GLB is never a discovery image.
        """
        if not people:
            return {}
        names = {p["username"] for p in people}
        marks = ",".join("?" for _ in names)
        rows = conn.execute(
            f"SELECT u.username, m.settings FROM profile_models m JOIN users u ON u.id=m.user_id "
            f"WHERE u.is_private=0 AND u.age_band='18+' AND u.username IN ({marks})",
            tuple(names))
        portraits = {}
        for row in rows:
            settings = model_studio.read_settings(row["settings"])
            if (settings and settings["active"]
                    and "features" not in settings and not settings["tone"]):
                portraits[row["username"]] = settings["model"]
        return portraits

    def _mini_avatar(self, row: object, size: str = "") -> str:
        """Show initials. Outfit data is used only by the wardrobe search filter."""
        config = avatar_config_of(row)
        cls = f"avatar-mini {size}".strip()
        try:
            name = row["display_name"] or row["username"]
        except (KeyError, IndexError, TypeError):
            name = ""
        ini = initials(name, "") if name else ""
        return (f'<canvas class="{cls}" width="96" height="96" '
                f'data-avatar-mini="{esc(json.dumps(config))}" '
                f'data-initials="{esc(ini)}" aria-hidden="true"></canvas>')

    def _follow_button(self, viewer: sqlite3.Row | None, target: sqlite3.Row,
                       is_following: bool) -> str:
        if viewer is None:
            return (f'<a class="btn btn-secondary" href="/login">'
                    f'{self._tr("follow")}</a>')
        if viewer["id"] == target["id"]:
            return ""
        label = self._tr("following_btn", viewer) if is_following else self._tr("follow", viewer)
        cls = "btn btn-secondary" if is_following else "btn btn-primary"
        return (f'<button type="button" class="{cls}" data-follow="{esc(target["username"])}" '
                f'data-following="{"1" if is_following else "0"}">{label}</button>')

    @staticmethod
    def _avatar_description(config: dict) -> str:
        parts = []
        for field in ("hair_style", "top", "bottoms", "shoes", "accessory",
                      "pose", "scene"):
            value = config.get(field)
            if value and value != "none":
                parts.append(f"{AVATAR_LABELS.get(field, field)}: {value}")
        return "3D-аватар: " + (", ".join(parts) if parts else "базовий образ")

    def _transcript_block(self, post: sqlite3.Row) -> str:
        try:
            captions = post["captions"]
        except (KeyError, IndexError):
            captions = ""
        if not captions:
            return ""
        return (f'<details class="transcript"><summary>{self._p('Транскрипт')}</summary>'
                f'<p dir="auto">{esc(captions)}</p></details>')

    def page_post_comments(self, post_id: int) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            posts, _ = self._posts_by_ids(
                conn, viewer["id"] if viewer else None, [post_id])
            if not posts:
                return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
            viewer_id = viewer["id"] if viewer else 0
            # Найновіші 500 у хронологічному порядку — той самий
            # підзапит, що й у каналі спільноти: прямий ASC LIMIT 500
            # назавжди заморожував сторінку на перших 500 коментарях
            # і нові не зʼявлялися ніколи. Відповідь завжди новіша
            # за корінь, тож корінь у вибірці ⇒ відповідь теж у ній.
            rows = conn.execute(
                """
                SELECT * FROM (
                    SELECT c.*, u.username, u.display_name,
                           u.avatar_config, u.is_ai
                    FROM comments c JOIN users u ON u.id = c.author_id
                    WHERE c.post_id = ?
                      AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                          (b.blocker_id = ? AND b.blocked_id = c.author_id)
                          OR (b.blocker_id = c.author_id
                              AND b.blocked_id = ?))
                    ORDER BY c.id DESC LIMIT 500
                ) ORDER BY id ASC
                """, (post_id, viewer_id, viewer_id)).fetchall()
        def comment_html(r, depth=0):
            reply_form = ""
            if viewer is not None:
                reply_form = f"""
                <details class="reply-box"><summary>{self._p('Відповісти')}</summary>
                  <form method="post" action="/posts/{post_id}/comments"
                        class="comment-form">
                    <input type="hidden" name="csrf_token"
                           value="{esc(viewer['csrf_token'])}">
                    <input type="hidden" name="parent_id" value="{r['id']}">
                    <input type="text" name="body"
                           maxlength="{LIMITS['comment']}" required
                           placeholder="Ваша відповідь"
                           aria-label="Текст відповіді">
                    <button type="submit" class="btn btn-secondary">
                      Надіслати</button>
                  </form>
                </details>"""
            report_form = ""
            if viewer is not None and viewer["id"] != r["author_id"]:
                report_form = self._report_form(
                    viewer, "comment", r["id"], "Поскаржитися на коментар")
            return (
                f'<div class="comment" data-depth="{depth}"><div class="comment-body">'
                f'<a class="author-name" href="/profile/{quote(r["username"])}">'
                f'{esc(r["display_name"])}</a> '
                f'<span class="muted">@{esc(r["username"])} · '
                f'{esc(format_datetime(r["created_at"]))}</span>'
                f'<p dir="auto">{linkify_hashtags(r["body"])}</p>'
                f'{reply_form}{report_form}</div></div>')
        roots = [r for r in rows if not r["parent_id"]]
        replies: dict[int, list] = {}
        for r in rows:
            if r["parent_id"]:
                replies.setdefault(r["parent_id"], []).append(r)
        items = "".join(
            comment_html(root) + "".join(
                comment_html(reply, 1)
                for reply in replies.get(root["id"], []))
            for root in roots)
        content = (f"<h1>{self._p('Коментарі')}</h1>"
                   f'<section class="card"><div class="comments">'
                   f'{items or "<p class=\"muted\">Коментарів ще немає.</p>"}'
                   f"</div></section>"
                   f'<p><a href="/">{self._p('← До стрічки')}</a></p>')
        self._send_html(self._page("Коментарі", content, viewer))

    def serve_captions(self, post_id: int) -> None:
        lang = (self.query.get("lang") or [""])[0]
        column = "captions_en" if lang == "en" else "captions"
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is not None:
                if self._post_visible(conn, viewer["id"], post_id) is None:
                    return self._error("Субтитри не знайдено.",
                                       HTTPStatus.NOT_FOUND)
            row = conn.execute(
                f"SELECT p.{column} AS text FROM posts p"
                " JOIN users u ON u.id = p.author_id WHERE p.id = ?"
                + ("" if viewer is not None else
                   " AND p.status = 'published' AND p.held = 0"
                   " AND p.audience = 'public' AND u.is_private = 0"
                   " AND u.age_band = '18+' AND p.group_id IS NULL"),
                (post_id,)).fetchone()
        if row is None or not row["text"]:
            return self._error("Субтитри не знайдено.", HTTPStatus.NOT_FOUND)
        vtt = captions_to_vtt(row["text"])
        self._send_bytes(vtt.encode(), "text/vtt; charset=utf-8")

    def _why_block(self, post: sqlite3.Row) -> str:
        reasons = getattr(self, "_why", {}).get(post["id"]) or []
        if not reasons:
            return ""
        items = "".join(f"<li>{esc(reason)}</li>" for reason in reasons)
        return (f'<details class="why"><summary>{self._p('Чому я це бачу?')}</summary>'
                f'<ul>{items}</ul></details>')

    def _ai_badge(self, row) -> str:
        try:
            is_ai = row["author_is_ai"]
        except (KeyError, IndexError):
            try:
                is_ai = row["is_ai"]
            except (KeyError, IndexError):
                is_ai = 0
        if not is_ai:
            return ""
        label = "ШІ" if self._language() == "uk" else "AI"
        return (f' <span class="badge badge-ai" title="{self._p("Штучний інтелект, не реальна людина")}">'
                f'{label}</span>')

    def _post_card(self, post: sqlite3.Row, comments: list[sqlite3.Row],
                   viewer: sqlite3.Row | None) -> str:
        lang = self._language(viewer)
        liked = bool(post["liked_by_me"])
        try:
            saved = bool(post["saved_by_me"])
        except (KeyError, IndexError):
            saved = False
        bookmark_button = ""
        if viewer is not None:
            bookmark_button = (
                f'<button type="button" class="like-btn bookmark-btn" '
                f'data-bookmark="{post["id"]}" '
                f'aria-pressed="{"true" if saved else "false"}" '
                f'aria-label="{self._tr("unsave_post", viewer) if saved else self._tr("save_post", viewer)}">'
                f'<span data-bookmark-icon>{icon("bookmark")}</span></button>')
        if viewer is not None:
            like_button = (
                f'<button type="button" class="like-btn{" liked" if liked else ""}" '
                f'data-like="{post["id"]}" aria-pressed="{"true" if liked else "false"}" '
                f'aria-label="{self._tr("like", viewer)}">'
                f'<span data-like-icon>{icon("heart")}</span>'
                f'<span data-like-count>{post["like_count"]}</span></button>'
            )
            comment_form = f"""
            <form method="post" action="/posts/{post["id"]}/comments" class="comment-form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              {self._mini_avatar(viewer, "avatar-mini-sm")}
              <input type="text" name="body" maxlength="{LIMITS["comment"]}" required
                     placeholder="{self._tr("write_comment", viewer)}" aria-label="{self._tr("comment_text", viewer)}">
              <button type="submit" class="btn btn-secondary btn-send"
                      aria-label="{self._tr("send", viewer)}">{icon("send")}</button>
            </form>"""
        else:
            like_button = (f'<a class="like-btn" href="/login" '
                           f'aria-label="{self._tr("like")}"><span>{icon("heart")}</span>'
                           f'<span>{post["like_count"]}</span></a>')
            comment_form = (f'<p class="muted"><a href="/login">'
                            f'{self._tr("login")}</a> — {self._tr("login_to_comment")}</p>')

        delete_post = ""
        if viewer is not None and viewer["id"] == post["author_id"]:
            delete_post = f"""
            <form method="post" action="/posts/{post["id"]}/delete" class="inline-form"
                  data-confirm="{self._tr("confirm_delete_post", viewer)}">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="icon-btn" title="{self._tr("delete_post", viewer)}"
                      aria-label="{self._tr("delete_post", viewer)}">{icon("trash")}</button>
            </form>"""

        comment_items = []
        for comment in comments:
            delete_comment = ""
            if viewer is not None and viewer["id"] == comment["author_id"]:
                delete_comment = f"""
                <form method="post" action="/comments/{comment["id"]}/delete" class="inline-form"
                      data-confirm="{self._tr("confirm_delete_comment", viewer)}">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="icon-btn" title="{self._tr("delete_comment", viewer)}"
                          aria-label="{self._tr("delete_comment", viewer)}">{icon("trash")}</button>
                </form>"""
            comment_items.append(f"""
            <div class="comment">
              {self._mini_avatar(comment, "avatar-mini-sm")}
              <div class="comment-body">
                <a class="author-name" href="/profile/{quote(comment["username"])}">{esc(comment["display_name"])}</a>{self._ai_badge(comment)}
                <span class="muted">@{esc(comment["username"])} · {esc(relative_time(comment["created_at"], lang))}</span>
                <p>{linkify_hashtags(comment["body"])}</p>
                {f'<a class="muted" href="/posts/{post["id"]}/comments">{self._p("↩ Відповісти")}</a>' if viewer is not None else ""}
              </div>{delete_comment}
            </div>""")

        return f"""
        <article class="card post" id="post-{post["id"]}">
          <div class="post-head">
            {self._mini_avatar(post)}
            <div class="post-meta">
              <a class="author-name" href="/profile/{quote(post["username"])}">{esc(post["display_name"])}</a>{self._ai_badge(post)}
              <span class="muted">@{esc(post["username"])} · {esc(relative_time(post["created_at"], lang))}</span>
              {self._group_chip(post)}
              {self._collab_block(viewer, post)}
            </div>
            {delete_post}
          </div>
          {self._why_block(post)}
          {'<p class="ai-label">Створено за допомогою ШІ</p>' if post["ai_generated"] else ""}
          {f'<p class="post-body" dir="auto">{linkify_hashtags(post["body"])}</p>' if post["body"] else ""}
          {self._transcript_block(post)}
          {self._repost_embed(post)}
          {self._group_media_login(post, viewer) or self._duet_pair(post)}
          {self._poll_block(viewer, post)}
          <div class="post-actions">{like_button}
            <a class="like-btn" href="/posts/{post["id"]}/comments"
               aria-label="{self._tr("comments", viewer)}"><span>{icon("comment")}</span><span data-comment-count>{post["comment_count"]}</span></a>
            <a class="like-btn" href="/profile/{quote(post["username"])}#gifts"
               aria-label="{self._p('Подарувати')}"><span>{icon("gift")}</span></a>
            {self._reaction_bar(viewer, post)}
            <details class="share-menu"><summary aria-label="{self._p('Поділитися')}">{icon("share")}</summary>
              <div class="share-menu-body">
              {bookmark_button}
              {self._repost_form(viewer, post)}
              {self._duet_form(viewer, post)}
              <a href="https://t.me/share/url?url={quote('/profile/' + post["username"], safe='')}&text={quote(post["body"][:200], safe='')}" target="_blank" rel="noopener">Telegram</a>
              <a href="https://twitter.com/intent/tweet?text={quote(post["body"][:200], safe='')}" target="_blank" rel="noopener">X</a>
              <a href="https://wa.me/?text={quote(post["body"][:200], safe='')}" target="_blank" rel="noopener">WhatsApp</a>
              <a href="/card/{quote(post["username"])}">Картка образу</a>
              {self._report_controls(viewer, post)}
              </div>
            </details>
          </div>
          <div class="comments">{''.join(comment_items)}
            {f'<p><a href="/posts/{post["id"]}/comments">Показати всі коментарі ({post["comment_count"]})</a></p>' if post["comment_count"] > len(comments) else ""}
          </div>
          {comment_form}
        </article>"""

    def _poll_block(self, viewer: sqlite3.Row | None,
                    post: sqlite3.Row) -> str:
        poll = getattr(self, "_polls", {}).get(post["id"])
        if not poll:
            return ""
        total = poll["total"]
        options = []
        for option in poll["options"]:
            percent = round(option["votes"] * 100 / total) if total else 0
            mine = poll["my_vote"] == option["id"]
            if viewer is not None:
                control = f"""
                <form method="post" action="/posts/{post["id"]}/poll/vote"
                      class="poll-option-form">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <input type="hidden" name="option_id" value="{option["id"]}">
                  <button type="submit" class="poll-option{" mine" if mine else ""}"
                          aria-pressed="{"true" if mine else "false"}">
                    <span class="poll-bar" aria-hidden="true" data-pct="{percent}"></span>
                    <span class="poll-label">{esc(option["label"])}{" ✓" if mine else ""}</span>
                    <span class="poll-percent">{percent}%</span>
                  </button>
                </form>"""
            else:
                control = f"""
                <div class="poll-option">
                  <span class="poll-bar" aria-hidden="true" data-pct="{percent}"></span>
                  <span class="poll-label">{esc(option["label"])}</span>
                  <span class="poll-percent">{percent}%</span>
                </div>"""
            options.append(control)
        votes_word = plural_uk(total, ("голос", "голоси", "голосів"))
        return f"""
          <div class="poll" role="group" aria-label="{self._tr("poll", viewer)}">
            <p class="poll-question">{icon("chart")} {esc(poll["question"])}</p>
            {''.join(options)}
            <p class="muted">{total} {votes_word}</p>
          </div>"""

    def _repost_embed(self, post: sqlite3.Row) -> str:
        try:
            repost_of = post["repost_of_id"]
        except (KeyError, IndexError):
            return ""
        if not repost_of:
            return ""
        if not post["orig_username"]:
            return (f'<div class="repost-embed muted">'
                    f'{self._tr("original_deleted")}</div>')
        image = ""
        if post["orig_image_name"] and post["orig_media_kind"] == "video":
            image = self._post_image({
                "id": repost_of, "username": post["orig_username"],
                "image_name": post["orig_image_name"], "image_alt": post["orig_image_alt"],
                "media_kind": "video", "edit_graph": post["orig_edit_graph"],
                "captions": post["orig_captions"], "captions_en": post["orig_captions_en"],
            })
        elif post["orig_image_name"]:
            image = (f'<img class="post-image" src="/media/'
                     f'{esc(post["orig_image_name"])}" '
                     f'alt="{esc(post["orig_image_alt"] or "Фото з оригінального допису")}"'
                     f'{self._dims_attr(post, "orig_")} '
                     f'loading="lazy" decoding="async">')
        return f"""
          <div class="repost-embed">
            <p class="muted">{icon("repost")} {self._tr("original")}:
              <a class="author-name" href="/profile/{quote(post["orig_username"])}">{esc(post["orig_display_name"])}</a>
              <span>@{esc(post["orig_username"])}</span></p>
            {f'<p class="post-body">{linkify_hashtags(post["orig_body"])}</p>' if post["orig_body"] else ""}
            {image}
          </div>"""

    def _repost_form(self, viewer: sqlite3.Row | None,
                     post: sqlite3.Row) -> str:
        if viewer is None:
            return ""
        return f"""
            <details class="post-menu">
              <summary>{icon("repost")} {self._tr("share_post", viewer)}</summary>
              <div class="post-menu-body">
                <form method="post" action="/posts" class="form">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <input type="hidden" name="repost_of" value="{post["id"]}">
                  <label>{self._tr("your_comment", viewer)} <span class="muted">({self._tr("optional", viewer)})</span>
                    <textarea name="body" rows="2" maxlength="{LIMITS["post"]}"
                              placeholder="{self._tr("what_think", viewer)}"></textarea>
                  </label>
                  <button type="submit" class="btn btn-primary">{self._tr("share", viewer)}</button>
                </form>
              </div>
            </details>"""

    def _group_media_login(self, post: sqlite3.Row, viewer: sqlite3.Row | None) -> str:
        # Public group text is visible to guests. serve_media requires a session
        # for group uploads, so don't emit thumbnails or broken media URLs.
        if viewer is not None or not post["image_name"] or not post["group_id"]:
            return ""
        return (f'<a class="post-unavailable group-media-login" href="/login">'
                f'{icon("camera")}{self._p("Увійдіть, щоб переглянути медіа спільноти")}</a>')

    def _duet_pair(self, post: sqlite3.Row) -> str:
        """Відео дуєту поруч з оригіналом; звичайний допис — просто медіа."""
        try:
            duet_of = post["duet_of_id"]
        except (KeyError, IndexError):
            duet_of = None
        if not duet_of:
            return self._post_image(post)
        own = self._post_image(post)
        if post["duet_image_name"] and MEDIA_NAME_RE.fullmatch(
                post["duet_image_name"]):
            original = (
                f'<figure class="duet-side">'
                f'<video class="post-image post-video" controls '
                f'preload="none" src="/media/{post["duet_image_name"]}" '
                f'aria-label="{esc(post["duet_image_alt"] or "Оригінальне відео")}"></video>'
                f'<figcaption class="muted">{icon("video")} '
                f'<a href="/profile/{quote(post["duet_username"] or "")}">'
                f'@{esc(post["duet_username"] or "")}</a></figcaption></figure>')
        else:
            original = ('<figure class="duet-side"><p class="muted">'
                        'Оригінальне відео видалено.</p></figure>')
        return (f'<div class="duet-pair"><figure class="duet-side">{own}'
                f'<figcaption class="muted">@{esc(post["username"])}'
                f'</figcaption></figure>{original}</div>')

    def _duet_form(self, viewer: sqlite3.Row | None,
                   post: sqlite3.Row) -> str:
        if viewer is None:
            return ""
        try:
            if post["media_kind"] != "video" or not post["duets_allowed"]:
                return ""
        except (KeyError, IndexError):
            return ""
        return f"""
            <details class="post-menu">
              <summary>{icon("play")} {self._p('Дуєт')}</summary>
              <div class="post-menu-body">
                <form method="post" action="/posts" class="form"
                      enctype="multipart/form-data">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <input type="hidden" name="duet_of" value="{post["id"]}">
                  <label>Ваше відео поруч з оригіналом
                    <input type="file" name="image" required
                           accept="video/mp4,video/webm">
                  </label>
                  <label>Підпис <span class="muted">(необов'язково)</span>
                    <textarea name="body" rows="2" maxlength="{LIMITS["post"]}"
                              placeholder="Ваш дуєт…"></textarea>
                  </label>
                  <button type="submit" class="btn btn-primary">{self._p('Опублікувати дуєт')}</button>
                </form>
              </div>
            </details>"""

    def _group_chip(self, post: sqlite3.Row) -> str:
        try:
            slug, name = post["group_slug"], post["group_name"]
        except (KeyError, IndexError):
            return ""
        if not slug:
            return ""
        return (f'<a class="chip group-chip" href="/groups/{quote(slug)}">'
                f'{icon("users")} {esc(name)}</a>')

    EDIT_FILTERS = {"none", "dawn", "plum", "warm", "mono"}
    EDIT_SPEEDS = {0.5, 0.75, 1.0, 1.25, 1.5, 2.0}

    @classmethod
    def _edit_graph(cls, post) -> dict:
        try:
            graph = json.loads(post["edit_graph"] or "{}")
        except (KeyError, IndexError, ValueError, TypeError):
            graph = {}
        if not isinstance(graph, dict):
            graph = {}
        def num(key):
            try:
                return max(0.0, min(3600.0, float(graph.get(key) or 0)))
            except (TypeError, ValueError):
                return 0.0
        speed = graph.get("speed")
        return {
            "trim_start": num("trim_start"), "trim_end": num("trim_end"),
            "cover_at": num("cover_at"),
            "speed": speed if speed in cls.EDIT_SPEEDS else 1.0,
            "filter": graph.get("filter") if graph.get("filter") in cls.EDIT_FILTERS else "none",
            "avatar_overlay": bool(graph.get("avatar_overlay")),
            "overlay_pos": graph.get("overlay_pos") if graph.get("overlay_pos") in {"bl","br","tl","tr"} else "br",
            "text_overlay": str(graph.get("text_overlay") or "")[:80],
            "ai_label": bool(graph.get("ai_label")),
        }

    @staticmethod
    def _dims_attr(row, prefix: str = "") -> str:
        """width/height для <img>: браузер резервує пропорції до
        завантаження (CLS=0), старі записи без розмірів — без атрибутів."""
        try:
            width = int(row[f"{prefix}media_width"] or 0)
            height = int(row[f"{prefix}media_height"] or 0)
        except (KeyError, IndexError, TypeError, ValueError):
            return ""
        if width <= 0 or height <= 0:
            return ""
        return f' width="{width}" height="{height}"'

    def _photo_available(self, name: str) -> bool:
        """A missing upload cannot serve as a feed image or profile cover."""
        return bool(name and MEDIA_NAME_RE.fullmatch(name)
                    and _media_derived_exists(Path(self.upload_dir) / name))

    def _post_image(self, post: sqlite3.Row, autoplay: bool = False) -> str:
        try:
            image_name = post["image_name"]
            image_alt = post["image_alt"]
        except (KeyError, IndexError):
            return ""
        if not image_name or not MEDIA_NAME_RE.fullmatch(image_name):
            return ""
        try:
            media_kind = post["media_kind"]
        except (KeyError, IndexError):
            media_kind = "image"
        if media_kind == "video":
            # preload="none" і поза Watch: стрічка/профіль/пошук із
            # багатьма відеодописами не мають тягнути метадані кожного
            # відео до взаємодії — як дует-оригінал, історії й голосові.
            attrs = ('controls muted loop playsinline preload="none"'
                     ' data-autoplay-video'
                     if autoplay else 'controls preload="none"')
            try:
                captions = post["captions"]
            except (KeyError, IndexError):
                captions = ""
            track = (f'<track kind="captions" src="/posts/{post["id"]}'
                     f'/captions.vtt" label="Субтитри" default>'
                     if captions else "")
            try:
                captions_en = post["captions_en"]
            except (KeyError, IndexError):
                captions_en = ""
            if captions_en:
                track += (f'<track kind="captions" srclang="en" '
                          f'src="/posts/{post["id"]}/captions.vtt?lang=en" '
                          f'label="English">')
            stem = image_name.rsplit(".", 1)[0]
            upload = Path(self.upload_dir)
            poster = (f' poster="/media/{stem}.poster.jpg"'
                      if _media_derived_exists(
                          upload / f"{stem}.poster.jpg") else "")
            hls_name = ("master.m3u8"
                        if _media_derived_exists(
                            upload / f"{stem}-hls" / "master.m3u8")
                        else "index.m3u8")
            hls = (f' data-hls="/media/{stem}-hls/{hls_name}"'
                   if _media_derived_exists(
                       upload / f"{stem}-hls" / hls_name)
                   else "")
            graph = self._edit_graph(post)
            edit_attrs = ""
            if graph["cover_at"] and not autoplay:
                edit_attrs += f' data-cover-at="{graph["cover_at"]}"'
            if graph["trim_start"]:
                edit_attrs += f' data-trim-start="{graph["trim_start"]}"'
            if graph["trim_end"]:
                edit_attrs += f' data-trim-end="{graph["trim_end"]}"'
            if graph["speed"] != 1.0:
                edit_attrs += f' data-speed="{graph["speed"]}"'
            filter_cls = (f' filter-{graph["filter"]}'
                          if graph["filter"] != "none" else "")
            video = (f'<video class="post-image post-video{filter_cls}" '
                    f'src="/media/{image_name}" {attrs}{poster}{hls}{edit_attrs} '
                    f'aria-label="{esc(image_alt or "Відео у дописі")}">'
                    f'{track}</video>')
            overlays = ""
            if graph["avatar_overlay"]:
                try:
                    author = esc(post["username"])
                except (KeyError, IndexError):
                    author = ""
                overlays += (f'<span class="video-avatar-overlay pos-{graph["overlay_pos"]}" '
                             f'aria-hidden="true">@{author}</span>')
            if graph["text_overlay"]:
                overlays += (f'<span class="video-text-overlay">'
                             f'{esc(graph["text_overlay"])}</span>')
            if overlays:
                return f'<span class="video-wrap">{video}{overlays}</span>'
            return video
        if not self._photo_available(image_name):
            return (f'<span class="post-unavailable">{icon("camera")}'
                    f'{self._p("Зображення недоступне")}</span>')
        return (f'<img class="post-image" src="/media/{image_name}" '
                f'alt="{esc(image_alt)}"{self._dims_attr(post)} '
                'loading="lazy" decoding="async">')

    def _profile_safety_controls(self, viewer: sqlite3.Row | None,
                                 profile: sqlite3.Row, is_own: bool) -> str:
        if viewer is None or is_own:
            return ""
        blocked = bool(profile["i_blocked"])
        label = self._tr("unblock", viewer) if blocked else self._tr("block", viewer)
        return f"""
            <form method="post" action="/users/{quote(profile["username"])}/block"
                  class="inline-form"
                  data-confirm="{label} @{esc(profile["username"])}?">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-secondary">{label}</button>
            </form>
            <details class="post-menu">
              <summary>{self._tr("report", viewer)}</summary>
              <div class="post-menu-body">
                <form method="post" action="/report/user/{profile["id"]}" class="form">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  {'<select name="category" aria-label="Категорія скарги">' + ''.join(f'<option value="{code}">{label}</option>' for code, (label, _p) in REPORT_CATEGORIES.items()) + '</select>'}<input type="text" name="reason" maxlength="300" required
                         placeholder="{self._tr("report_reason", viewer)}" aria-label="{self._tr("report_reason", viewer)}">
                  <button type="submit" class="btn btn-secondary">{self._tr("send_report", viewer)}</button>
                </form>
              </div>
            </details>"""

    def _report_form(self, viewer, target_type: str, target_id: int,
                     label: str = "Поскаржитися") -> str:
        """Форма скарги з категорією для будь-якого типу контенту."""
        if viewer is None:
            return ""
        options = "".join(
            f'<option value="{code}">{text}</option>'
            for code, (text, _pr) in REPORT_CATEGORIES.items())
        return f"""
            <details class="post-menu"><summary>{icon("shield")} {esc(label)}</summary>
              <form method="post" action="/report/{target_type}/{target_id}" class="form">
                <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                <select name="category" aria-label="Категорія скарги">{options}</select>
                <input type="text" name="reason" maxlength="300" required
                       placeholder="{self._tr("report_reason", viewer)}"
                       aria-label="{self._tr("report_reason", viewer)}">
                <button type="submit" class="btn btn-secondary">{self._tr("send_report", viewer)}</button>
              </form>
            </details>"""

    def _report_controls(self, viewer: sqlite3.Row | None,
                         post: sqlite3.Row) -> str:
        if viewer is None or viewer["id"] == post["author_id"]:
            return ""
        return f"""
            <details class="post-menu">
              <summary>{icon("dots")} {self._tr("post_actions", viewer)}</summary>
              <div class="post-menu-body">
                <form method="post" action="/report/post/{post["id"]}" class="form">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  {'<select name="category" aria-label="Категорія скарги">' + ''.join(f'<option value="{code}">{label}</option>' for code, (label, _p) in REPORT_CATEGORIES.items()) + '</select>'}<input type="text" name="reason" maxlength="300" required
                         placeholder="{self._tr("report_reason", viewer)}" aria-label="{self._tr("report_reason", viewer)}">
                  <button type="submit" class="btn btn-secondary">{self._tr("report", viewer)}</button>
                </form>
                <form method="post" action="/posts/{post["id"]}/show-less">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="btn btn-secondary">
                    {self._tr("show_less", viewer)}</button>
                </form>
                <form method="post" action="/users/{quote(post["username"])}/block"
                      data-confirm="Заблокувати @{esc(post["username"])}?">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="btn btn-secondary">{self._tr("block_author", viewer)}</button>
                </form>
              </div>
            </details>"""

    def _fetch_posts(self, conn: sqlite3.Connection, viewer_id: int | None,
                     author_id: int | None = None, limit: int = 50,
                     offset: int = 0, mode: str = "latest",
                     group_id: int | None = None,
                     before_id: int | None = None) -> tuple[list, dict]:
        """Дописи стрічки. mode: latest | following | foryou (ранжування).

        Ранжування «Для вас» прозоре: лайки й коментарі, бонус за підписку
        та свіжість. Користувач завжди може перемкнутися на хронологію
        або лише підписки — контроль лишається за ним.
        """
        self._publish_due(conn)
        conditions: list[str] = [
            "(p.status = 'published' OR p.author_id = ?)",
            "(p.audience = 'public' OR p.author_id = ?"
            " OR EXISTS(SELECT 1 FROM close_friends cf"
            " WHERE cf.owner_id = p.author_id AND cf.friend_id = ?))",
            "(p.held = 0 OR p.author_id = ?)",
            "(u.is_private = 0 OR p.author_id = ?"
            " OR EXISTS(SELECT 1 FROM follows pf"
            " WHERE pf.follower_id = ? AND pf.following_id = p.author_id))",
            # Приватна група: допис бачать лише учасники (audit-sec7 P0).
            "(p.group_id IS NULL OR p.author_id = ? OR EXISTS("
            "SELECT 1 FROM groups gg WHERE gg.id = p.group_id AND"
            " (gg.privacy = 'public' OR EXISTS(SELECT 1 FROM group_members gm"
            "  WHERE gm.group_id = gg.id AND gm.user_id = ?))))",
            "(p.author_id = ? OR u.age_band = '18+'"
            " OR EXISTS(SELECT 1 FROM users v WHERE v.id = ?"
            "  AND v.age_band != '18+'))"]
        params: list = [viewer_id or 0] * 13
        if viewer_id:
            conditions.append(
                "NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                " (b.blocker_id = ? AND b.blocked_id = p.author_id)"
                " OR (b.blocker_id = p.author_id AND b.blocked_id = ?))")
            params.extend([viewer_id, viewer_id])
        if before_id is not None:
            conditions.append("p.id < ?")
            params.append(before_id)
        if author_id is not None:
            conditions.append(
                "(p.author_id = ? OR p.id IN"
                " (SELECT pc.post_id FROM post_collaborators pc"
                "  WHERE pc.user_id = ? AND pc.status = 'accepted'))")
            params.extend([author_id, author_id])
        if group_id is not None:
            conditions.append("p.group_id = ?")
            params.append(group_id)
        if mode == "foryou" and viewer_id:
            conditions.append(
                "NOT EXISTS(SELECT 1 FROM feed_less fl"
                " WHERE fl.user_id = ? AND fl.author_id = p.author_id)")
            params.append(viewer_id)
        if mode == "following" and viewer_id:
            conditions.append(
                "(p.author_id = ? OR EXISTS(SELECT 1 FROM follows f"
                " WHERE f.follower_id = ? AND f.following_id = p.author_id)"
                " OR EXISTS(SELECT 1 FROM post_collaborators pc"
                " JOIN follows cf ON cf.follower_id = ?"
                " AND cf.following_id = pc.user_id"
                " WHERE pc.post_id = p.id AND pc.status = 'accepted'))")
            params.extend([viewer_id, viewer_id, viewer_id])
        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        # «Для вас»: вікно свіжих кандидатів за індексом, скоринг — у
        # Python (reco.py), а не score по всій таблиці на кожен запит.
        order = ("ORDER BY p.pinned DESC, p.created_at DESC, p.id DESC"
                 if author_id is not None else
                 "ORDER BY p.created_at DESC, p.id DESC")
        fetch_limit = limit
        if mode == "foryou" and viewer_id and author_id is None \
                and group_id is None:
            fetch_limit = min(200, (limit + offset) * 4)
        base_params = list(params)
        params.extend([fetch_limit, 0 if fetch_limit != limit else offset])
        # Count the same visible posts as the profile gallery, before LIMIT.
        # Avoid both a separate, less restrictive query and a count on feed requests.
        count_sql = "COUNT(*) OVER () AS profile_total," if author_id is not None else ""
        select_sql = f"""
            SELECT {count_sql} p.*, u.username, u.display_name, u.avatar_config, u.is_ai AS author_is_ai,
                   g.slug AS group_slug, g.name AS group_name,
                   EXISTS(SELECT 1 FROM likes l WHERE l.post_id = p.id AND l.user_id = ?)
                       AS liked_by_me,
                   EXISTS(SELECT 1 FROM follows f
                          WHERE f.follower_id = ? AND f.following_id = p.author_id)
                       AS author_followed,
                   EXISTS(SELECT 1 FROM bookmarks bm
                          WHERE bm.post_id = p.id AND bm.user_id = ?)
                       AS saved_by_me,
                   op.body AS orig_body, op.image_name AS orig_image_name,
                   op.image_alt AS orig_image_alt,
                   op.media_kind AS orig_media_kind, op.edit_graph AS orig_edit_graph,
                   (op.captions != '') AS orig_captions, (op.captions_en != '') AS orig_captions_en,
                   op.media_width AS orig_media_width,
                   op.media_height AS orig_media_height,
                   ou.username AS orig_username,
                   ou.display_name AS orig_display_name,
                   dp.image_name AS duet_image_name,
                   dp.image_alt AS duet_image_alt,
                   du.username AS duet_username,
                   du.display_name AS duet_display_name
            FROM posts p JOIN users u ON u.id = p.author_id
            LEFT JOIN groups g ON g.id = p.group_id
            LEFT JOIN posts op ON op.id = p.repost_of_id
            LEFT JOIN users ou ON ou.id = op.author_id
            LEFT JOIN posts dp ON dp.id = p.duet_of_id
            LEFT JOIN users du ON du.id = dp.author_id
            {where}
            {{order}}
            LIMIT ? OFFSET ?
            """
        posts = conn.execute(
            select_sql.format(order=order), params).fetchall()
        if mode == "foryou" and viewer_id and author_id is None \
                and group_id is None:
            # Квоти кандидатів (№83): свіжі + якісні за 7 днів, щоб
            # добрий учорашній допис не губився поза вікном свіжих.
            quality = conn.execute(
                select_sql.format(
                    order="ORDER BY (p.like_count + p.comment_count * 2)"
                          " DESC, p.id DESC"),
                base_params + [50, 0]).fetchall()
            seen_ids = {p["id"] for p in posts}
            posts = list(posts) + [p for p in quality
                                   if p["id"] not in seen_ids]
        self._why = {}
        if mode == "foryou" and viewer_id and author_id is None \
                and group_id is None:
            posts = self._rank_foryou(conn, posts, viewer_id, limit, offset)
        comments_by_post: dict[int, list] = {p["id"]: [] for p in posts}
        if posts:
            placeholders = ",".join("?" for _ in posts)
            rows = conn.execute(
                f"""
                SELECT * FROM (
                    SELECT c.*, u.username, u.display_name, u.avatar_config, u.is_ai,
                           ROW_NUMBER() OVER (
                               PARTITION BY c.post_id ORDER BY c.id DESC
                           ) AS rn
                    FROM comments c JOIN users u ON u.id = c.author_id
                    WHERE c.post_id IN ({placeholders})
                      AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                          (b.blocker_id = ? AND b.blocked_id = c.author_id)
                          OR (b.blocker_id = c.author_id AND b.blocked_id = ?))
                ) WHERE rn <= 3 ORDER BY post_id, id ASC
                """,
                [p["id"] for p in posts] + [viewer_id or 0, viewer_id or 0],
            ).fetchall()
            for row in rows:
                comments_by_post[row["post_id"]].append(row)
        posts = self._hide_blocked_embeds(conn, posts, viewer_id)
        self._record_views(conn, posts, viewer_id)
        self._polls = self._attach_polls(conn, posts, viewer_id)
        self._reactions = self._attach_reactions(conn, posts, viewer_id)
        self._collaborators = self._attach_collaborators(
            conn, posts, viewer_id)
        return posts, comments_by_post

    def _attach_collaborators(self, conn, posts, viewer_id):
        result = {p["id"]: [] for p in posts}
        if not posts:
            return result
        placeholders = ",".join("?" for _ in posts)
        rows = conn.execute(
            "SELECT pc.post_id, pc.user_id, pc.status, u.username,"
            " u.display_name FROM post_collaborators pc"
            " JOIN users u ON u.id = pc.user_id"
            f" WHERE pc.post_id IN ({placeholders})"
            " AND (pc.status = 'accepted' OR pc.user_id = ?"
            " OR EXISTS(SELECT 1 FROM posts pp WHERE pp.id = pc.post_id"
            " AND pp.author_id = ?))"
            " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
            " (b.blocker_id = ? AND b.blocked_id = pc.user_id)"
            " OR (b.blocker_id = pc.user_id AND b.blocked_id = ?))"
            " ORDER BY pc.created_at, pc.user_id",
            [p["id"] for p in posts] + [viewer_id or 0] * 4).fetchall()
        for row in rows:
            result[row["post_id"]].append(row)
        return result

    def _rank_foryou(self, conn: sqlite3.Connection, posts: list,
                     viewer_id: int, limit: int, offset: int) -> list:
        """Етап 1 рекомендацій: прозорий скоринг + MMR (reco.py).

        Оптимізуємо задоволеність (збереження/додивлення/підписки),
        не час у застосунку. Неповнолітнім — без поведінкового профілю.
        """
        if not posts:
            return posts
        viewer = conn.execute(
            "SELECT age_band FROM users WHERE id = ?",
            (viewer_id,)).fetchone()
        personalization = conn.execute(
            "SELECT personalization FROM user_prefs WHERE user_id = ?",
            (viewer_id,)).fetchone()
        use_profile = (viewer is not None and viewer["age_band"] == "18+"
                       and (personalization is None
                            or personalization[0]))
        profile = reco.UserProfile()
        if use_profile:
            now = datetime.now(timezone.utc)
            for row in conn.execute(
                    "SELECT kind, key, weight, updated_at"
                    " FROM user_interests WHERE user_id = ?",
                    (viewer_id,)):
                try:
                    updated = datetime.fromisoformat(row["updated_at"])
                    days = max(0.0, (now - updated).total_seconds() / 86400)
                except ValueError:
                    days = 0.0
                weight = reco.decay(row["weight"], days)
                if row["kind"] == "tag":
                    profile.tag_weights[row["key"]] = weight
                elif row["kind"] == "style":
                    profile.style_weights[row["key"]] = weight
        profile.followed_authors = {row[0] for row in conn.execute(
            "SELECT following_id FROM follows WHERE follower_id = ?",
            (viewer_id,))}
        profile.close_friends = {row[0] for row in conn.execute(
            "SELECT friend_id FROM close_friends WHERE owner_id = ?",
            (viewer_id,))}
        # №83: бачене за 7 днів не повторюємо, крім підписок/збережених/
        # власних; якщо свіжих кандидатів замало — чесно показуємо решту.
        seen_ids = {row[0] for row in conn.execute(
            "SELECT DISTINCT post_id FROM post_impressions"
            " WHERE user_id = ? AND created_at"
            " >= date('now', '-7 days')", (viewer_id,))}
        unseen = [post for post in posts
                  if post["id"] not in seen_ids
                  or post["author_id"] == viewer_id
                  or post["author_followed"] or post["saved_by_me"]]
        if len(unseen) >= limit:
            posts = unseen
        ids = [post["id"] for post in posts]
        placeholders = ",".join("?" for _ in ids)
        tags_by_post: dict[int, set] = {pid: set() for pid in ids}
        for row in conn.execute(
                f"SELECT post_id, tag FROM post_tags"
                f" WHERE post_id IN ({placeholders})", ids):
            tags_by_post[row["post_id"]].add(row["tag"])
        saves = {row["post_id"]: row["c"] for row in conn.execute(
            f"SELECT post_id, COUNT(*) AS c FROM bookmarks"
            f" WHERE post_id IN ({placeholders}) GROUP BY post_id", ids)}
        impressions = {row["post_id"]: row["c"] for row in conn.execute(
            f"SELECT post_id, COUNT(*) AS c FROM post_impressions"
            f" WHERE post_id IN ({placeholders}) GROUP BY post_id", ids)}
        completions = {row["post_id"]: row["a"] for row in conn.execute(
            f"SELECT post_id, AVG(fraction) AS a FROM post_completions"
            f" WHERE post_id IN ({placeholders}) GROUP BY post_id", ids)}
        author_ids = list({post["author_id"] for post in posts})
        followers = {row["following_id"]: row["c"] for row in conn.execute(
            "SELECT following_id, COUNT(*) AS c FROM follows"
            f" WHERE following_id IN ({','.join('?' for _ in author_ids)})"
            " GROUP BY following_id", author_ids)}
        now = datetime.now(timezone.utc)
        by_id = {}
        reco_posts = []
        for post in posts:
            by_id[post["id"]] = post
            try:
                created = datetime.fromisoformat(post["created_at"])
                age_hours = max(
                    0.0, (now - created).total_seconds() / 3600)
            except ValueError:
                age_hours = 72.0
            reco_posts.append(reco.Post(
                id=post["id"], author_id=post["author_id"],
                age_hours=age_hours, tags=tags_by_post[post["id"]],
                likes=post["like_count"], comments=post["comment_count"],
                saves=saves.get(post["id"], 0),
                impressions=impressions.get(post["id"], 0),
                completion=completions.get(post["id"], 0.0) or 0.0,
                author_followers=followers.get(post["author_id"], 0)))
        ranked = reco.rank(profile, reco_posts,
                           limit=min(len(reco_posts), offset + limit),
                           seen_ids=seen_ids)
        page = ranked[offset:offset + limit]
        self._why = {post.id: reasons for post, _score, reasons in page}
        # Покази — не критичні: GET стрічки ніколи не чекає write-lock
        # і не падає на піку. Зайнята база — показ просто пропускаємо.
        try:
            stamp = now_iso()
            conn.execute("PRAGMA busy_timeout = 50")
            try:
                with conn:
                    conn.executemany(
                    "INSERT INTO post_impressions"
                    " (user_id, post_id, mode, position, created_at)"
                    " VALUES (?, ?, 'foryou', ?, ?)",
                    [(viewer_id, post.id, position, stamp)
                     for position, (post, _s, _r) in enumerate(page)
                     if post.author_id != viewer_id])
            finally:
                conn.execute("PRAGMA busy_timeout = 5000")
        except sqlite3.Error:
            pass
        return [by_id[post.id] for post, _s, _r in page]

    def _learn_interests(self, conn: sqlite3.Connection, user_id: int,
                         post_id: int, weight: float) -> None:
        """Сигнал інтересу за тегами допису (не для неповнолітніх)."""
        viewer = conn.execute(
            "SELECT age_band FROM users WHERE id = ?", (user_id,)).fetchone()
        if viewer is None or viewer["age_band"] != "18+":
            return
        pref = conn.execute(
            "SELECT personalization FROM user_prefs WHERE user_id = ?",
            (user_id,)).fetchone()
        if pref is not None and not pref[0]:
            return
        tags = [row["tag"] for row in conn.execute(
            "SELECT tag FROM post_tags WHERE post_id = ?", (post_id,))]
        stamp = now_iso()
        conn.executemany(
            "INSERT INTO user_interests (user_id, kind, key, weight,"
            " updated_at) VALUES (?, 'tag', ?, ?, ?)"
            " ON CONFLICT(user_id, kind, key) DO UPDATE SET"
            " weight = MIN(5.0, weight + excluded.weight),"
            " updated_at = excluded.updated_at",
            [(user_id, tag, weight, stamp) for tag in tags])

    def _record_views(self, conn: sqlite3.Connection, posts: list,
                      viewer_id: int | None) -> None:
        """Перегляд = показ у стрічці; один на глядача/допис/день,
        власні дописи не рахуються."""
        if not viewer_id or not posts:
            return
        today = now_iso()[:10]
        rows = [(post["id"], viewer_id, today) for post in posts
                if post["author_id"] != viewer_id]
        if not rows:
            return
        try:
            conn.execute("PRAGMA busy_timeout = 50")
            try:
                with conn:
                    conn.executemany(
                    "INSERT OR IGNORE INTO post_views"
                    " (post_id, viewer_id, viewed_on) VALUES (?, ?, ?)",
                    rows)
            finally:
                conn.execute("PRAGMA busy_timeout = 5000")
        except sqlite3.Error:
            pass

    def _hide_blocked_embeds(self, conn: sqlite3.Connection,
                             posts: list, viewer_id: int | None) -> list:
        """Перевірити всі оригінали ще раз перед показом, одним запитом."""
        ids = {p[field] for p in posts for field in ("repost_of_id", "duet_of_id")
               if p[field] is not None}
        if not ids:
            return posts
        if viewer_id:
            originals = self._visible_posts(conn, viewer_id, ids)
        else:
            marks = ",".join("?" for _ in ids)
            originals = conn.execute(
                f"""SELECT p.id, p.status, p.held, p.audience, p.group_id
                    FROM posts p JOIN users u ON u.id = p.author_id
                    WHERE p.id IN ({marks}) AND u.is_private = 0
                      AND u.age_band = '18+'""", tuple(ids))
        visible = {row["id"] for row in originals
                   if row["status"] == "published" and not row["held"]
                   and row["audience"] == "public" and row["group_id"] is None}
        if visible == ids:
            return posts
        result = []
        for post in posts:
            post = dict(post)
            if post["repost_of_id"] and post["repost_of_id"] not in visible:
                for key in ("orig_body", "orig_image_name", "orig_image_alt",
                            "orig_media_width", "orig_media_height", "orig_media_kind",
                            "orig_edit_graph", "orig_captions", "orig_captions_en",
                            "orig_username", "orig_display_name"):
                    post[key] = None
            if post["duet_of_id"] and post["duet_of_id"] not in visible:
                for key in ("duet_image_name", "duet_image_alt",
                            "duet_username", "duet_display_name"):
                    post[key] = None
            result.append(post)
        return result

    def _attach_reactions(self, conn: sqlite3.Connection, posts: list,
                          viewer_id: int | None) -> dict:
        if not posts:
            return {}
        ids = [p["id"] for p in posts]
        placeholders = ",".join("?" for _ in ids)
        result: dict[int, dict] = {
            pid: {"counts": {}, "mine": None} for pid in ids}
        for row in conn.execute(
                f"SELECT post_id, emoji, COUNT(*) AS c FROM post_reactions"
                f" WHERE post_id IN ({placeholders})"
                f" GROUP BY post_id, emoji", ids):
            result[row["post_id"]]["counts"][row["emoji"]] = row["c"]
        if viewer_id:
            for row in conn.execute(
                    f"SELECT post_id, emoji FROM post_reactions"
                    f" WHERE post_id IN ({placeholders}) AND user_id = ?",
                    ids + [viewer_id]):
                result[row["post_id"]]["mine"] = row["emoji"]
        return result

    def _reaction_bar(self, viewer: sqlite3.Row | None,
                      post: sqlite3.Row) -> str:
        data = getattr(self, "_reactions", {}).get(post["id"])
        if data is None:
            return ""
        buttons = []
        for emoji, label in REACTION_EMOJIS.items():
            count = data["counts"].get(emoji, 0)
            mine = data["mine"] == emoji
            if viewer is not None:
                buttons.append(
                    f'<button type="button" class="reaction-btn'
                    f'{" mine" if mine else ""}" '
                    f'data-reaction="{post["id"]}" data-emoji="{emoji}" '
                    f'aria-pressed="{"true" if mine else "false"}" '
                    f'aria-label="{esc(label)}">'
                    f'{emoji}<span data-reaction-count>'
                    f'{count if count else ""}</span></button>')
            elif count:
                buttons.append(
                    f'<span class="reaction-btn">{emoji} {count}</span>')
        total = sum(data["counts"].values())
        summary = icon("smile") + (f'<span>{total}</span>' if total else "")
        return (f'<details class="reaction-menu"><summary '
                f'aria-label="{self._p("Реакції")}">{summary}</summary>'
                f'<div class="reaction-bar" role="group" '
                f'aria-label="{self._p("Реакції")}">{"".join(buttons)}</div></details>')

    def _attach_polls(self, conn: sqlite3.Connection, posts: list,
                      viewer_id: int | None) -> dict:
        """Опитування для набору дописів: {post_id: {...}} одним запитом."""
        if not posts:
            return {}
        ids = [p["id"] for p in posts]
        placeholders = ",".join("?" for _ in ids)
        polls: dict[int, dict] = {}
        for row in conn.execute(
                f"SELECT * FROM polls WHERE post_id IN ({placeholders})",
                ids).fetchall():
            polls[row["post_id"]] = {"id": row["id"],
                                     "question": row["question"],
                                     "options": [], "total": 0, "my_vote": None}
        if not polls:
            return polls
        poll_ids = [p["id"] for p in polls.values()]
        ph = ",".join("?" for _ in poll_ids)
        by_poll = {p["id"]: p for p in polls.values()}
        for row in conn.execute(
                f"""
                SELECT o.*, (SELECT COUNT(*) FROM poll_votes v
                             WHERE v.option_id = o.id) AS votes
                FROM poll_options o WHERE o.poll_id IN ({ph})
                ORDER BY o.position
                """, poll_ids).fetchall():
            poll = by_poll[row["poll_id"]]
            poll["options"].append({"id": row["id"], "label": row["label"],
                                    "votes": row["votes"]})
            poll["total"] += row["votes"]
        if viewer_id:
            for row in conn.execute(
                    f"SELECT poll_id, option_id FROM poll_votes"
                    f" WHERE poll_id IN ({ph}) AND user_id = ?",
                    poll_ids + [viewer_id]).fetchall():
                by_poll[row["poll_id"]]["my_vote"] = row["option_id"]
        return polls

    def _page_number(self) -> int:
        try:
            return max(1, min(1000, int(self.query.get("page", ["1"])[0])))
        except (ValueError, TypeError):
            return 1

    # -- сторінки ------------------------------------------------------------

    def health(self) -> None:
        """Healthcheck для оркестратора: процес живий і база відповідає."""
        try:
            with connect(self.db_path) as conn:
                conn.execute("SELECT 1").fetchone()
            db_ok = True
        except sqlite3.Error:
            db_ok = False
        self._send_json(
            {"ok": db_ok, "app": APP_NAME, "db": "ok" if db_ok else "error",
             "commit": BUILD_INFO["commit_short"]},
            HTTPStatus.OK if db_ok else HTTPStatus.SERVICE_UNAVAILABLE)

    def version(self) -> None:
        """Яка збірка зараз працює: SHA коміту, гілка, деплой."""
        self._send_json({"app": APP_NAME, **BUILD_INFO})

    def _disk_free_mb(self) -> int | None:
        try:
            return shutil.disk_usage(self.upload_dir).free // (1024 * 1024)
        except OSError:
            return None

    def _media_guard(self, conn, user, incoming_bytes: int) -> str | None:
        """Захист тому бети: вільний диск і квота медіа користувача.

        DISK_MIN_FREE_MB (типово 256): нижче — нові завантаження
        відхиляються, щоб SQLite не впала від повного диска.
        USER_MEDIA_QUOTA_MB (типово 0 = без ліміту): сума файлів
        дописів/історій/голосових користувача."""
        free_mb = self._disk_free_mb()
        min_free = _env_int("DISK_MIN_FREE_MB", 256)
        if free_mb is not None and free_mb < min_free:
            return ("На сервері закінчується місце. Завантаження "
                    "тимчасово недоступні, команда вже знає.")
        try:
            quota_mb = max(0, int(os.environ.get("USER_MEDIA_QUOTA_MB", "0")))
        except ValueError:
            quota_mb = 0
        if quota_mb > 0:
            names = [r[0] for r in conn.execute(
                "SELECT image_name FROM posts WHERE author_id = ?"
                " AND image_name IS NOT NULL"
                " UNION ALL SELECT image_name FROM stories"
                " WHERE user_id = ? AND image_name IS NOT NULL"
                " UNION ALL SELECT voice_name FROM messages"
                " WHERE sender_id = ? AND voice_name IS NOT NULL"
                " UNION ALL SELECT attach_name FROM messages"
                " WHERE sender_id = ? AND attach_name IS NOT NULL",
                (user["id"], user["id"], user["id"],
                 user["id"])).fetchall()]
            used = 0
            upload_dir = Path(self.upload_dir)
            for name in names:
                if name and (MEDIA_NAME_RE.fullmatch(name)
                             or ATTACH_NAME_RE.fullmatch(name)):
                    try:
                        used += (upload_dir / name).stat().st_size
                    except OSError:
                        pass
            if used + incoming_bytes > quota_mb * 1024 * 1024:
                return (f"Досягнуто ліміту медіа ({quota_mb} МБ). "
                        "Видаліть старі дописи або зверніться в підтримку.")
        return None

    def ready(self) -> None:
        """Readiness для балансувальника: БД читається й пишеться,
        каталог медіа доступний. На відміну від /health (liveness),
        невдача тут знімає вузол із ротації, а не перезапускає його."""
        checks = {}
        try:
            with connect(self.db_path) as conn:
                conn.execute("SELECT 1 FROM users LIMIT 1").fetchone()
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("ROLLBACK")
            checks["db"] = "ok"
        except sqlite3.Error:
            checks["db"] = "error"
        checks["uploads"] = ("ok" if Path(self.upload_dir).is_dir()
                             and os.access(self.upload_dir, os.W_OK)
                             else "error")
        free_mb = self._disk_free_mb()
        min_free = _env_int("DISK_MIN_FREE_MB", 256)
        checks["disk"] = ("ok" if free_mb is not None
                          and free_mb >= min_free else "low")
        ok = checks["db"] == "ok" and checks["uploads"] == "ok"
        self._send_json({"ok": ok, "app": APP_NAME, "checks": checks,
                         "disk_free_mb": free_mb,
                         "providers": providers.provider_status()},
                        HTTPStatus.OK if ok
                        else HTTPStatus.SERVICE_UNAVAILABLE)

    def api_oembed(self) -> None:
        """oEmbed (відкритий стандарт): зовнішні сайти вбудовують картку
        публічного дорослого профілю/допису без ключів і витрат.
        Приватні й неповнолітні ніколи не віддаються."""
        url = (self.query.get("url", [""])[0] or "").strip()
        path = urlparse(url).path if "://" in url else url
        m = re.fullmatch(r"/profile/([A-Za-z0-9_.-]+)", path)
        mp = re.fullmatch(r"/posts/(\d+)", path)
        with connect(self.db_path) as conn:
            if m:
                row = conn.execute(
                    "SELECT username, display_name FROM users"
                    " WHERE username = ? COLLATE NOCASE"
                    " AND is_private = 0 AND age_band = '18+'",
                    (m.group(1),)).fetchone()
                if row is None:
                    return self._error("Не знайдено.", HTTPStatus.NOT_FOUND)
                title = f"{row['display_name']} (@{row['username']}) · Orysa"
                author, author_url = row["display_name"], f"/profile/{row['username']}"
            elif mp:
                row = conn.execute(
                    "SELECT p.body, u.username, u.display_name FROM posts p"
                    " JOIN users u ON u.id = p.author_id"
                    " WHERE p.id = ? AND p.status = 'published'"
                    " AND p.held = 0 AND p.audience = 'public'"
                    " AND u.is_private = 0 AND u.age_band = '18+'"
                    " AND (p.group_id IS NULL OR EXISTS("
                    "SELECT 1 FROM groups gg WHERE gg.id = p.group_id"
                    " AND gg.privacy = 'public'))"
                    " AND (u.banned_until IS NULL OR u.banned_until <= ?)",
                    (int(mp.group(1)), now_iso())).fetchone()
                if row is None:
                    return self._error("Не знайдено.", HTTPStatus.NOT_FOUND)
                title = (row["body"] or "Допис в Orysa")[:120]
                author = row["display_name"]
                author_url = f"/profile/{row['username']}"
            else:
                return self._error("Непідтримуваний URL.",
                                   HTTPStatus.BAD_REQUEST)
        self._send_json({
            "version": "1.0", "type": "link", "title": title,
            "author_name": author, "author_url": author_url,
            "provider_name": APP_NAME, "provider_url": "/",
            "cache_age": 3600})

    def serve_static(self, name: str) -> None:
        if name in ("sofia-feed.mp4", "ss27-motion.mp4"):
            clip = STATIC_DIR / name
            if not clip.is_file():
                return self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
            return self._serve_range(clip, "video/mp4", "public, max-age=3600")
        # лише ім'я файлу або models/<ім'я>.glb, без переходів каталогами
        if name.startswith("models/") and name.endswith(".glb"):
            target = STATIC_DIR / "models" / Path(name).name
        elif name.startswith("fonts/") and name.endswith(".woff2"):
            target = STATIC_DIR / "fonts" / Path(name).name
        else:
            target = STATIC_DIR / Path(name).name
        if not target.is_file():
            self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
            return
        content_type = {
            ".css": "text/css; charset=utf-8",
            ".js": "text/javascript; charset=utf-8",
            ".json": "application/manifest+json; charset=utf-8",
            ".png": "image/png",
            ".webp": "image/webp",
            ".svg": "image/svg+xml",
            ".glb": "model/gltf-binary",
            ".txt": "text/plain; charset=utf-8",
            ".wasm": "application/wasm",
            ".woff2": "font/woff2",
        }.get(target.suffix, "application/octet-stream")
        stat = target.stat()
        cache_key = str(target)
        with self._static_lock:
            cached = self._static_cache.get(cache_key)
            if cached and cached[0] == stat.st_mtime_ns \
                    and cached[1] == stat.st_size:
                _, _, etag, data = cached
            else:
                data = target.read_bytes()
                etag = '"' + hashlib.sha256(data).hexdigest()[:32] + '"'
                # Обмеження кешу: статика невелика, але моделі .glb
                # не тримаємо всі в пам'яті процесу.
                if len(data) <= 2 * 1024 * 1024:
                    # Як у gzip-кеші: витіснення найстарішого замість
                    # повного clear(), щоб не перечитувати й не
                    # перехешовувати всю статику одним запитом.
                    while len(self._static_cache) >= 64:
                        self._static_cache.pop(
                            next(iter(self._static_cache)))
                    self._static_cache[cache_key] = (
                        stat.st_mtime_ns, stat.st_size, etag, data)
        # Версіонований URL (?v=mtime+розмір) ніколи не змінює вміст:
        # immutable на рік. Моделі .glb без версії — доба + SWR, щоб
        # повторні візити не качали мегабайти, а оновлення підхоплювалось.
        if self.query.get("v", [""])[0] == static_version():
            cache_control = "public, max-age=31536000, immutable"
        elif target.suffix == ".glb":
            cache_control = ("public, max-age=86400, "
                             "stale-while-revalidate=604800")
        else:
            cache_control = ("public, max-age=3600, "
                             "stale-while-revalidate=86400")
        # Клієнт міг зберегти ETag gzip-варіанта (-gz): обидва валідні.
        if self.headers.get("If-None-Match") in (etag, etag[:-1] + '-gz"'):
            self.send_response(HTTPStatus.NOT_MODIFIED)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", cache_control)
            self._security_headers()
            self.end_headers()
            return
        self._send_bytes(data, content_type,
                         extra_headers=[("Cache-Control", cache_control),
                                        ("ETag", etag)],
                         gzip_key=etag)

    def serve_media(self, name: str) -> None:
        # Лише наші згенеровані імена: жодних шляхів від клієнта.
        hls = re.fullmatch(
            r"([a-f0-9]{32})-hls/(index\.m3u8|master\.m3u8|"
            r"\d{2,4}p\.m3u8|seg\d{3}\.ts|"
            r"seg\d{2,4}-\d{3}\.ts)", name)
        derived = re.fullmatch(
            r"[a-f0-9]{32}(-(270|480|720)p\.mp4|-av1\.webm|"
            r"\.poster\.jpg)", name)
        if not (MEDIA_NAME_RE.fullmatch(name) or hls or derived):
            return self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
        # Голосові DM ніколи не віддаються через /media: лише авторизований
        # serve_voice учасникам розмови (beta-sec P1-1).
        if Path(name).suffix in (".ogg", ".wav", ".m4a", ".mp3"):
            return self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
        # Видимість батьківського об'єкта: held/close/приватний автор/
        # прострочена історія не віддаються чужим за прямим посиланням.
        stem = name[:32]
        with connect(self.db_path) as conn:
            # Голосове DM (включно webm/m4a) — лише через serve_voice.
            if conn.execute(
                    "SELECT 1 FROM messages WHERE voice_name = ? LIMIT 1",
                    (name,)).fetchone() is not None:
                return self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
            viewer = self.current_user(conn)
            post = conn.execute(
                "SELECT p.author_id, p.audience, p.held, p.status,"
                " p.group_id, u.is_private, u.age_band FROM posts p"
                " JOIN users u ON u.id = p.author_id"
                " WHERE substr(p.image_name, 1, 32) = ? LIMIT 1",
                (stem,)).fetchone()
            story = None
            if post is None:
                story = conn.execute(
                    "SELECT s.user_id AS author_id, s.audience,"
                    " s.expires_at, u.is_private, u.age_band"
                    " FROM stories s JOIN users u ON u.id = s.user_id"
                    " WHERE substr(s.image_name, 1, 32) = ? LIMIT 1",
                    (stem,)).fetchone()
            owner = post or story
            media_sensitive = bool(owner is not None and (
                owner["age_band"] != "18+" or owner["is_private"]
                or owner["audience"] == "close"))
            if owner is None:
                # Orphan-файл без батьківського допису/історії
                # (видалений контент, голосове, фото продукту):
                # fail-closed, пряме посилання нічого не віддає.
                return self._error("Файл не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            if owner is not None:
                vid = viewer["id"] if viewer is not None else None
                is_owner = vid == owner["author_id"]
                is_admin = bool(viewer is not None and viewer["is_admin"])
                if not (is_owner or is_admin):
                    denied = False
                    if post is not None and (post["held"]
                                             or post["status"] != "published"):
                        denied = True
                    if story is not None and story["expires_at"] <= now_iso():
                        denied = True
                    if owner["audience"] == "close":
                        denied = denied or vid is None or conn.execute(
                            "SELECT 1 FROM close_friends"
                            " WHERE owner_id = ? AND friend_id = ?",
                            (owner["author_id"], vid)).fetchone() is None
                    if owner["is_private"]:
                        denied = denied or vid is None or conn.execute(
                            "SELECT 1 FROM follows WHERE follower_id = ?"
                            " AND following_id = ?",
                            (vid, owner["author_id"])).fetchone() is None
                    # Медіа приватної/платної групи — лише учасникам.
                    if post is not None and post["group_id"] is not None:
                        denied = denied or vid is None or conn.execute(
                            "SELECT 1 FROM groups g WHERE g.id = ?"
                            " AND (g.privacy = 'public' OR EXISTS("
                            " SELECT 1 FROM group_members gm"
                            " WHERE gm.group_id = g.id"
                            " AND gm.user_id = ?))",
                            (post["group_id"], vid)).fetchone() is None
                    # Блок — межа доступу і для медіа.
                    if vid is not None and conn.execute(
                            "SELECT 1 FROM blocks WHERE"
                            " (blocker_id = ? AND blocked_id = ?)"
                            " OR (blocker_id = ? AND blocked_id = ?)",
                            (vid, owner["author_id"],
                             owner["author_id"], vid)).fetchone():
                        denied = True
                    # Медіа неповнолітніх — не гостям і не дорослим чужим.
                    if owner["age_band"] != "18+" and (
                            viewer is None or viewer["age_band"] == "18+"):
                        denied = True
                    if denied:
                        return self._error("Файл не знайдено.",
                                           HTTPStatus.NOT_FOUND)
        target = Path(self.upload_dir) / name
        if not target.is_file():
            return self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
        content_type = {".png": "image/png", ".jpg": "image/jpeg",
                        ".gif": "image/gif", ".webp": "image/webp",
                        ".mp4": "video/mp4", ".webm": "video/webm",
                        ".ogg": "audio/ogg", ".wav": "audio/wav",
                        ".m4a": "audio/mp4",
                        ".mp3": "audio/mpeg", ".m3u8": "application/vnd.apple.mpegurl",
                        ".ts": "video/mp2t"}.get(
                            target.suffix, "application/octet-stream")
        # Не читаємо весь файл у пам'ять заради Range: велике відео
        # віддаємо лише потрібним зрізом через seek.
        # private, не public: серед медіа є голосові DM, історії й
        # дописи близьких друзів — спільні проксі не мають їх зберігати.
        # Браузер власника кешує так само довго (immutable).
        media_cache = ("private, no-store" if media_sensitive else
                       "private, max-age=31536000, immutable")
        return self._serve_range(target, content_type, media_cache)

    def _serve_range(self, target: Path, content_type: str, media_cache: str) -> None:
        size = target.stat().st_size
        headers = [("Cache-Control", media_cache),
                   ("Content-Disposition", "inline"),
                   ("Accept-Ranges", "bytes")]
        range_header = self.headers.get("Range") or ""
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", range_header.strip())
        if match and (match.group(1) or match.group(2)):
            start = int(match.group(1)) if match.group(1) else 0
            end = int(match.group(2)) if match.group(2) else size - 1
            if not match.group(1) and match.group(2):
                start = max(0, size - int(match.group(2)))
                end = size - 1
            if start > end or start >= size:
                return self._send_bytes(
                    b"", content_type, HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE,
                    headers + [("Content-Range", f"bytes */{size}")])
            end = min(end, size - 1)
            headers.append(("Content-Range",
                            f"bytes {start}-{end}/{size}"))
            return self._send_file_slice(
                target, start, end - start + 1, content_type,
                HTTPStatus.PARTIAL_CONTENT, headers)
        # Великі файли (відео) віддаємо потоком шматками, а не цілком
        # у пам'ять: клієнт міг попросити Range на весь файл.
        self._send_file_slice(target, 0, size, content_type,
                              HTTPStatus.OK, headers)

    def _send_file_slice(self, target: Path, start: int, length: int,
                         content_type: str, status: int,
                         headers: list[tuple[str, str]]) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(length))
        self._security_headers()
        for key, value in headers:
            self.send_header(key, value)
        self.end_headers()
        if self.command == "HEAD":
            return
        remaining = length
        with target.open("rb") as fh:
            fh.seek(start)
            while remaining > 0:
                chunk = fh.read(min(65536, remaining))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    return
                remaining -= len(chunk)

    def page_offline(self) -> None:
        content = """
        <section class="card empty">
          <h1>Ви офлайн</h1>
          <p>Orysa не може з'єднатися з мережею. Перевірте інтернет і
             спробуйте ще раз — ваші дані на місці.</p>
          <p><a class="btn btn-primary" href="/">Спробувати знову</a></p>
        </section>"""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
        self._send_html(self._page("Офлайн", content, viewer))


    @staticmethod
    def _suggested_groups(conn, viewer, limit: int):
        """Однакові межі видимості добірок на старті й у стрічці."""
        vid = viewer["id"] if viewer else 0
        return conn.execute(
            "SELECT g.slug, g.name,"
            " (SELECT COUNT(*) FROM group_members gm"
            "  WHERE gm.group_id = g.id) AS member_count"
            " FROM groups g JOIN users o ON o.id = g.owner_id"
            " WHERE g.privacy = 'public' AND o.age_band = ?"
            " AND NOT EXISTS (SELECT 1 FROM blocks b WHERE"
            " (b.blocker_id = ? AND b.blocked_id = o.id)"
            " OR (b.blocker_id = o.id AND b.blocked_id = ?))"
            " ORDER BY member_count DESC, g.id DESC LIMIT ?",
            (viewer["age_band"] if viewer else "18+", vid, vid, limit)
        ).fetchall()

    def _home_rails(self, conn, viewer) -> str:
        """Горизонтальні рейки головної: багато речей скролити вбік.

        Безпека: live і маркетплейс — лише дорослому глядачеві;
        спільноти — лише публічні; тренди — агрегат без людей.
        """
        adult = viewer is not None and viewer["age_band"] == "18+"
        rails = []
        lang = self._language(viewer)
        tags = self._trending_tags(conn, limit=12)
        if tags:
            chips = "".join(
                f'<a class="rail-chip" href="/tags/{quote(t["tag"])}">'
                f'<strong>#{esc(t["tag"])}</strong>'
                f'<span>{t["people"]} '
                f'{esc(i18n.plural_word(lang, t["people"], "people"))}'
                f'</span></a>' for t in tags)
            rails.append(
                f'<section class="h-rail-wrap" aria-label="Тренди">'
                f'<div class="h-rail-head"><h2>{self._p("Тренди тижня")}</h2>'
                f'<a href="/trending">{self._p("Усі")}</a></div>'
                f'<div class="h-rail">{chips}</div></section>')
        groups = self._suggested_groups(conn, viewer, 12)
        if groups:
            cards = "".join(
                f'<a class="rail-card" href="/groups/{quote(g["slug"])}">'
                f'<span class="rail-card-icon">{icon("users")}</span>'
                f'<strong>{esc(g["name"])}</strong>'
                f'<span>{g["member_count"]} '
                f'{esc(i18n.plural_word(lang, g["member_count"], "members"))}'
                f'</span></a>' for g in groups)
            rails.append(
                f'<section class="h-rail-wrap" aria-label="Спільноти">'
                f'<div class="h-rail-head"><h2>{self._p("Спільноти")}</h2>'
                f'<a href="/groups">{self._p("Усі")}</a></div>'
                f'<div class="h-rail">{cards}</div></section>')
        if adult:
            live = conn.execute(
                "SELECT ls.id, ls.title, u.username, u.display_name,"
                " u.avatar_config, u.is_ai FROM live_sessions ls"
                " JOIN users u ON u.id = ls.host_id"
                " WHERE ls.ended_at IS NULL AND u.age_band = '18+'"
                " AND u.is_private = 0"
                " AND NOT EXISTS(SELECT 1 FROM blocks b"
                "  WHERE (b.blocker_id = ? AND b.blocked_id = u.id)"
                "     OR (b.blocker_id = u.id AND b.blocked_id = ?))"
                " ORDER BY ls.id DESC LIMIT 12",
                (viewer["id"], viewer["id"])).fetchall()
            if live:
                cards = "".join(
                    f'<a class="rail-card rail-live" href="/live/{r["id"]}">'
                    f'{self._mini_avatar(r)}'
                    f'<span class="live-badge">LIVE</span>'
                    f'<strong>{esc(r["title"] or r["display_name"])}</strong>'
                    f'<span>@{esc(r["username"])}'
                    f'{" · ШІ" if r["is_ai"] else ""}</span></a>'
                    for r in live)
                rails.append(
                    f'<section class="h-rail-wrap" aria-label="Live">'
                    f'<div class="h-rail-head"><h2>Live</h2>'
                    f'<a href="/live">{self._p("Усі")}</a></div>'
                    f'<div class="h-rail">{cards}</div></section>')
            items = conn.execute(
                "SELECT e.id, e.title, e.field, e.value, e.price_coins"
                " FROM limited_editions e"
                " WHERE e.minted < e.edition_size"
                " ORDER BY e.id DESC LIMIT 12").fetchall()
            if items:
                cards = "".join(
                    f'<a class="rail-card rail-item" href="/marketplace">'
                    f'<span class="rail-card-icon">{icon("sparkles")}</span>'
                    f'<strong>{esc(r["title"])}</strong>'
                    f'<span>{icon("coin", "icon")} {r["price_coins"]}</span></a>'
                    for r in items)
                rails.append(
                    f'<section class="h-rail-wrap" aria-label="Маркетплейс">'
                    f'<div class="h-rail-head">'
                    f'<h2>{self._p("Нові речі")}</h2>'
                    f'<a href="/marketplace">{self._p("Усі")}</a></div>'
                    f'<div class="h-rail">{cards}</div></section>')
        return "".join(rails)

    def _starter_looks(self, lang: str, selected: str, *, preview: bool = False) -> str:
        """Вибір без WebGL і JS. Великі портрети й мініатюри мають однаковий URL."""
        options = []
        for legacy, (number, name) in STARTER_MODELS.items():
            key = f"model-{number}"
            src = f"/static/runway-{number}.webp?v={static_version()}"
            checked = " checked" if selected in (key, legacy) else ""
            portrait = (f'<img class="hero-poster" src="{src}" alt="" '
                        'width="432" height="540">' if preview else "")
            options.append(
                f'<label title="{name}"><input type="radio" name="starter_look" '
                f'value="{key}" aria-label="{name}"{checked}>'
                f'<img class="starter-thumb" src="{src}" alt="" width="44" height="44">'
                f'{portrait}</label>')
        return (f'<fieldset class="starter-looks"><legend>{esc(i18n.phrase("Обери 3D-аватар", lang))}</legend>'
                f'{"".join(options)}</fieldset>')

    def page_feed(self) -> None:
        feed_mode = self.query.get("feed", ["all"])[0]
        if feed_mode not in ("all", "following", "foryou"):
            feed_mode = "all"
        page = self._page_number()
        per_page = 20
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if feed_mode == "following" and viewer is None:
                return self._redirect("/login")
            mode = {"all": "latest", "following": "following",
                    "foryou": "foryou"}[feed_mode]
            before_raw = self.query.get("before", [""])[0]
            before_id = int(before_raw) if before_raw.isdigit() else None
            posts, comments = self._fetch_posts(
                conn, viewer["id"] if viewer else None,
                limit=per_page + 1,
                offset=0 if before_id else (page - 1) * per_page,
                mode=mode, before_id=before_id)
            _vid = viewer["id"] if viewer else 0
            story_authors = conn.execute(
                """
                SELECT u.username, u.display_name, u.avatar_config,
                       COUNT(s.id) AS story_count
                FROM stories s JOIN users u ON u.id = s.user_id
                WHERE s.expires_at > ?
                  AND (s.user_id = ?
                       OR (s.audience = 'public' AND u.is_private = 0
                           AND u.age_band = '18+')
                       OR (s.audience = 'public' AND ? != 0
                           AND (u.age_band = '18+') = (
                             SELECT age_band = '18+' FROM users
                             WHERE id = ?)
                           AND u.age_band != '18+')
                       OR (EXISTS(SELECT 1 FROM close_friends cf
                                 WHERE cf.owner_id = s.user_id
                                   AND cf.friend_id = ?)
                           AND ? != 0
                           AND (u.age_band = '18+') = (
                             SELECT age_band = '18+' FROM users
                             WHERE id = ?)))
                  AND NOT EXISTS(SELECT 1 FROM blocks b
                                 WHERE (b.blocker_id = ? AND b.blocked_id = u.id)
                                    OR (b.blocker_id = u.id AND b.blocked_id = ?))
                GROUP BY u.id ORDER BY MAX(s.created_at) DESC LIMIT 30
                """, (now_iso(), _vid, _vid, _vid, _vid, _vid, _vid,
                      _vid, _vid)).fetchall()
            hero_people = []
            if page == 1:
                vis_sql, vis_params = self._people_visibility(viewer)
                hero_people = conn.execute(
                    f"""
                    SELECT u.id, u.username, u.display_name, u.bio,
                           u.avatar_config, u.is_ai,
                           u.follower_count AS follower_count,
                           EXISTS(SELECT 1 FROM follows f
                                  WHERE f.follower_id = ?
                                    AND f.following_id = u.id)
                               AS is_following
                    FROM users u
                    WHERE u.id <> ?
                      AND {vis_sql}
                    ORDER BY follower_count DESC, u.id DESC
                    LIMIT 8
                    """, (_vid, _vid, *vis_params)).fetchall()
            portraits = self._public_portraits(conn, hero_people)
            rails = self._home_rails(conn, viewer) if page == 1 else ""
        has_next = len(posts) > per_page
        posts = posts[:per_page]
        lang = self._language(viewer)
        t = lambda key: self._t(key, lang)  # noqa: E731
        if viewer is not None:
            composer = f"""
            <details class="card composer composer-collapsed">
              <summary class="composer-open">{self._mini_avatar(viewer, "avatar-mini-sm")}
                <span class="composer-prompt">{t("whats_new")}?</span>
                {icon("camera", "icon composer-cam")}</summary>
              <p class="muted composer-hint">{self._p('Ідея дня')}:
                {self._day1_hint(lang)}</p>
              <div class="composer-row">
                {self._mini_avatar(viewer)}
                <form method="post" action="/posts" class="composer-form"
                      enctype="multipart/form-data">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <textarea name="body" rows="3" maxlength="{LIMITS["post"]}"
                            placeholder="{t("whats_new")}, {esc(viewer["display_name"])}?"
                            aria-label="{t("post_text")}" data-counter="post-counter"></textarea>
                  <div class="composer-media">
                    <label class="btn btn-secondary file-btn">{t("photo_video")}
                      <input type="file" name="image" accept="image/png,image/jpeg,image/gif,image/webp,video/mp4,video/webm"
                             data-image-preview="composer-preview">
                    </label>
                    <input type="text" name="image_alt" maxlength="{LIMITS["image_alt"]}"
                           placeholder="{t("image_alt_placeholder")}"
                           aria-label="{t("image_alt_label")}">
                  </div>
                  <img id="composer-preview" class="composer-preview" alt="" hidden>
                  <details class="poll-composer">
                    <summary>{t("add_poll")}</summary>
                    <input type="text" name="poll_question" maxlength="200"
                           placeholder="{t("poll_question")}" aria-label="{t("poll_question")}">
                    <input type="text" name="poll_option_1" maxlength="80"
                           placeholder="{t("poll_option")} 1" aria-label="{t("poll_option")} 1">
                    <input type="text" name="poll_option_2" maxlength="80"
                           placeholder="{t("poll_option")} 2" aria-label="{t("poll_option")} 2">
                    <input type="text" name="poll_option_3" maxlength="80"
                           placeholder="{t("poll_option")} 3 ({t("optional")})" aria-label="{t("poll_option")} 3">
                    <input type="text" name="poll_option_4" maxlength="80"
                           placeholder="{t("poll_option")} 4 ({t("optional")})" aria-label="{t("poll_option")} 4">
                  </details>
                  <details class="composer-more">
                    <summary>{self._p('Ще можливості')}</summary>
                  <label class="checkbox-row">
                    <input type="checkbox" name="duets_allowed" value="1" checked>
                    Дозволити дуети з моїм відео
                  </label>
                  <label>Субтитри / транскрипт відео
                    <textarea name="captions" rows="2" maxlength="4000"
                              placeholder="Текстова розшифровка мовлення у відео"></textarea>
                  </label>
                  <label>Коли публікувати
                    <select name="status">
                      <option value="published">Зараз</option>
                      <option value="draft">Чернетка</option>
                      <option value="scheduled">За розкладом</option>
                    </select>
                  </label>
                  <label>Час публікації (для розкладу)
                    <input type="datetime-local" name="publish_at">
                  </label>
                  <label>Аудиторія
                    <select name="audience">
                      <option value="public">Для всіх</option>
                      <option value="close">Лише близькі друзі</option>
                    </select>
                  </label>
                  </details>
                  <div class="composer-actions">
                    <span class="muted" id="post-counter">0 / {LIMITS["post"]}</span>
                    <button type="submit" class="btn btn-primary">{t("publish")}</button>
                  </div>
                </form>
              </div>
            </details>"""
            heading = f'<h1 class="visually-hidden">{t("feed")}</h1>'
        else:
            composer = f"""
            <form class="card hero" method="get" action="/register">
              <h1>{t("welcome_to")} {esc(APP_NAME)}</h1>
              <p class="tagline">{t("tagline")}</p>
              {self._starter_looks(lang, "iris", preview=True)}
              <div class="starter-actions">
                <button class="btn btn-primary btn-hero" type="submit">{t("create_account")}</button>
                <a href="/login">{t("login")}</a>
              </div>
            </form>"""
            heading = f"<h2>{t('latest_posts')}</h2>" if posts else ""
        cards = [self._post_card(p, comments[p["id"]], viewer) for p in posts]
        if not cards:
            cards = ['<section class="card empty empty-state">'
                     f'<span class="empty-ring" aria-hidden="true">{icon("ring", "icon empty-icon")}</span>'
                     f'<p class="empty-title">{t("feed_empty")}</p>'
                     f'<p class="muted">{self._p("Ідея дня")}: '
                     f'{self._day1_hint(lang)}</p>'
                     '<p><a class="btn btn-primary" href="/people">'
                     'Знайти людей</a></p></section>']
        tabs = ""
        if viewer is not None:
            def tab(value: str, label: str) -> str:
                cls = "chip selected" if feed_mode == value else "chip"
                current = ' aria-current="page"' if feed_mode == value else ""
                return (f'<a class="{cls}" href="/?feed={value}"{current}>'
                        f'{label}</a>')
            tabs = ('<nav class="feed-tabs" aria-label="Feed mode">'
                    + tab("foryou", t("for_you")) + tab("all", t("latest"))
                    + tab("following", t("following_tab"))
                    + f'<a class="chip chip-watch" href="/watch">{icon("play")} {"Відео" if lang == "uk" else "Watch"}</a></nav>')
        pager = '<nav class="pager" aria-label="Сторінки стрічки">'
        if page > 1:
            pager += f'<a class="btn btn-secondary" href="/?feed={feed_mode}&page={page - 1}">{t("newer")}</a>'
        if has_next:
            pager += (f'<a class="btn btn-secondary" data-infinite-next '
                      f'href="/?feed={feed_mode}&page={page + 1}">{t("older")}</a>')
        pager += "</nav>"
        story_items = "".join(
            f'<a class="story-ring" href="/stories/{quote(a["username"])}">'
            f'{self._mini_avatar(a)}<span>{esc(a["display_name"])}</span></a>'
            for a in story_authors)
        stories_row = ""
        if viewer is not None:
            stories_row = f"""
        <section class="card stories-row" aria-label="{t("stories")}">
          <div class="stories-list">
            <form method="post" action="/stories" enctype="multipart/form-data"
                  class="story-add">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <label class="story-ring story-add-label">
                <span class="story-face">{self._mini_avatar(viewer)}
                  <span class="story-plus" aria-hidden="true">{icon("plus")}</span></span>
                <span>{t("your_story")}</span>
                <input type="file" name="image" required
                       accept="image/png,image/jpeg,image/gif,image/webp,video/mp4,video/webm"
                       data-autosubmit-form>
              </label>
            </form>
            {story_items}
          </div>
        </section>"""
        elif story_items:
            stories_row = (f'<section class="card stories-row" aria-label="{t("stories")}">'
                           f'<div class="stories-list">{story_items}</div></section>')
        hero_people_html = ""
        if hero_people:
            hp_cards = ""
            for p in hero_people:
                bio_html = (f'<span class="person-bio">{esc(p["bio"])}</span>'
                            if p["bio"] else "")
                hp_cards += (
                    f'<article class="hero-person">'
                    f'<a class="hero-person-photo hue-{sum(p["username"].encode()) % 6}"'
                    f' href="/profile/{quote(p["username"])}"'
                    f' aria-label="{esc(p["display_name"])}">'
                    f'<canvas width="432" height="540"'
                    f' data-studio-preview="{portraits.get(p["username"], 0)}"'
                    f' data-initials="{esc(initials(p["display_name"], p["username"]))}"'
                    f' aria-hidden="true"></canvas>'
                    f'<span class="person-overlay">'
                    f'<span class="author-name">{esc(p["display_name"])}</span>'
                    f'{self._ai_badge(p)}'
                    f'<span class="person-sub">@{esc(p["username"])} · '
                    f'{p["follower_count"]} '
                    f'{esc(i18n.plural_word(lang, p["follower_count"], "followers"))}</span>'
                    f'{bio_html}</span></a>'
                    f'{self._follow_button(viewer, p, bool(p["is_following"]))}'
                    f'</article>')
            hero_people_html = (
                f'<section class="hero-people" aria-label="{self._p("Люди")}">'
                f'<div class="hero-people-head"><h2>{self._p("Люди")}</h2>'
                f'<a href="/people">{self._p("Усі")}</a></div>'
                f'<div class="hero-people-rail">{hp_cards}</div></section>')
        if viewer:
            body = heading + hero_people_html + tabs + stories_row + rails + composer
        else:
            # Після першого допису — люди й добірки. Без дописів починаємо з людей.
            body = composer + stories_row + heading
            cards.insert(1 if posts else 0, hero_people_html + rails)
        self._send_html(self._page(i18n.translate("feed", lang),
                                   body + "".join(cards) + pager, viewer))

    def _auth_page(self, mode: str, error: str = "", values: dict | None = None) -> str:
        values = values or {}
        lang = self._language()
        t = lambda key: self._t(key, lang)  # noqa: E731
        error_html = f'<p class="alert" role="alert" id="form-error" tabindex="-1">{esc(error)}</p>' if error else ""
        starter = ""
        if mode == "register":
            title = i18n.translate("sign_up_title", lang)
            heading, action, submit = t("create_account"), "/register", t("register")
            acquisition_source = pricing.normalize_acquisition_source(
                values.get("acquisition_source")
                or self.query.get("source", [""])[0]
                or self.query.get("utm_source", [""])[0])
            ref_code = (values.get("ref")
                        or self.query.get("ref", [""])[0]).strip()[:32]
            selected = values.get("starter_look", self.query.get("starter_look", [""])[0])
            starter = self._starter_looks(lang, selected)
            extra_fields = f"""
              <input type="hidden" name="acquisition_source"
                     value="{esc(acquisition_source)}">
              <input type="hidden" name="ref" value="{esc(ref_code)}">
              <label>{t("display_name_label")}
                <input type="text" name="display_name" maxlength="{LIMITS["display_name"]}" required
                       value="{esc(values.get("display_name", ""))}" autocomplete="name">
              </label>
              <label>Email <span class="muted">({t("email_optional")})</span>
                <input type="email" name="email" maxlength="{EMAIL_MAX}"
                       value="{esc(values.get("email", ""))}" autocomplete="email" autocapitalize="none" spellcheck="false">
              </label>
              <label>Дата народження
                <input type="date" name="date_of_birth" required
                       autocomplete="bday">
                <span class="field-hint">Лише щоб визначити вікову групу й захистити дітей. Сама дата не зберігається.</span>
              </label>
              {"""<label>Код запрошення закритої бети
                <input type="password" name="invite_code" maxlength="256"
                       autocomplete="off" autocapitalize="none"
                       spellcheck="false" placeholder="ORYSA-…">
                <span class="muted">Перший акаунт власника: сюди код bootstrap із сервера.
                Немає коду? <a href="/beta">Заявка на участь</a></span>
              </label>""" if os.environ.get("REGISTRATION_MODE", "").strip().lower() == "invite" else ""}
              <label class="checkbox-row">
                <input type="checkbox" name="rules_accepted" value="1" required>
                Я приймаю <a href="/rules" target="_blank" rel="noopener">{self._p('правила спільноти')}</a>
              </label>"""
            switch = (f'<p class="muted">{t("have_account")} '
                      f'<a href="/login">{t("login")}</a></p>')
        else:
            title = i18n.translate("sign_in_title", lang)
            heading, action, submit = t("login"), "/login", t("login")
            extra_fields = ""
            switch = (f'<p class="muted"><a href="/forgot-password">'
                      f'{t("forgot_password")}</a></p>'
                      f'<p class="muted">{t("no_account")} '
                      f'<a href="/register">{t("register")}</a></p>')
        content = f"""
        <section class="card auth-card">
          <h1>{heading}</h1>
          {error_html}
          <form method="post" action="{action}" class="form">
            {starter}
            <label>{t("username") if mode == "register" else t("username_or_email")}
              <input type="text" name="username" required
                     maxlength="{30 if mode == "register" else EMAIL_MAX}"
                     {('pattern="[A-Za-z0-9_]{3,30}" title="3–30 символів: латинські літери, цифри або _"' if mode == "register" else "")}
                     value="{esc(values.get("username", ""))}" autocomplete="username" autocapitalize="none" spellcheck="false">
              {"""<span class="field-hint">3–30 символів: латинські літери, цифри або _</span>""" if mode == "register" else ""}
            </label>
            <label>{t("password")}
              <input type="password" name="password" required
                     minlength="{LIMITS["password_min"]}" maxlength="{LIMITS["password_max"]}"
                     autocomplete="{"new-password" if mode == "register" else "current-password"}">
              {f'<span class="field-hint">Щонайменше {LIMITS["password_min"]} символів</span>' if mode == "register" else ""}
            </label>
            {extra_fields}
            {"""<label>Код 2FA <span class="muted">(якщо увімкнено)</span>
              <input type="text" name="totp_code" maxlength="20"
                     inputmode="numeric" autocomplete="one-time-code">
            </label>""" if mode == "login" else ""}
            <button type="submit" class="btn btn-primary btn-block" data-testid="auth-submit">{submit}</button>
          </form>
          {"""<button type="button" id="passkey-login" data-testid="passkey-login"
              class="btn btn-secondary btn-block">Увійти passkey (Face ID / відбиток)</button>
          <p id="passkey-status" class="muted" role="status"></p>
          <script src="/static/passkeys.js" defer></script>""" if mode == "login" else ""}
          {switch}
        </section>"""
        return self._page(title, content)

    def page_login(self) -> None:
        with connect(self.db_path) as conn:
            if self.current_user(conn) is not None:
                return self._redirect("/")
        self._send_html(self._auth_page("login"))

    def page_register(self) -> None:
        with connect(self.db_path) as conn:
            if self.current_user(conn) is not None:
                return self._redirect("/")
        self._send_html(self._auth_page("register"))

    def page_forgot_password(self, message: str = "") -> None:
        notice = f'<p class="alert" role="status">{esc(message)}</p>' if message else ""
        content = f"""
        <section class="card auth-card">
          <h1>{self._p('Відновлення пароля')}</h1>
          {notice}
          {"""<p class="muted">У закритій беті пошта ще не підключена, тож
             лист не прийде. Напишіть команді бети з того самого каналу,
             куди отримали запрошення, — скинемо пароль вручну після
             перевірки, що це ви.</p>"""
            if not os.environ.get("RESEND_API_KEY") else
            """<p class="muted">Вкажіть підтверджений email вашого акаунта —
             надішлемо одноразове посилання для нового пароля.</p>"""}
          <form method="post" action="/forgot-password" class="form">
            <label>Email
              <input type="email" name="email" maxlength="{EMAIL_MAX}" required
                     autocomplete="email" autocapitalize="none" spellcheck="false">
            </label>
            <button type="submit" class="btn btn-primary btn-block">
              Надіслати посилання</button>
          </form>
          <p class="muted"><a href="/login">{self._p('Повернутися до входу')}</a></p>
        </section>"""
        self._send_html(self._page("Відновлення пароля", content))

    def page_reset_password(self, error: str = "") -> None:
        token = self.query.get("token", [""])[0]
        with connect(self.db_path) as conn:
            valid = find_auth_token(conn, token, "reset_password") is not None
        if not valid:
            content = ('<section class="card auth-card"><h1>Посилання недійсне</h1>'
                       '<p>Воно могло застаріти або вже було використане.</p>'
                       '<p><a class="btn btn-primary" href="/forgot-password">'
                       'Запросити нове</a></p></section>')
            return self._send_html(self._page("Скидання пароля", content),
                                   HTTPStatus.BAD_REQUEST)
        error_html = f'<p class="alert" role="alert" id="form-error" tabindex="-1">{esc(error)}</p>' if error else ""
        content = f"""
        <section class="card auth-card">
          <h1>{self._p('Новий пароль')}</h1>
          {error_html}
          <form method="post" action="/reset-password" class="form">
            <input type="hidden" name="token" value="{esc(token)}">
            <label>Новий пароль
              <input type="password" name="password" required
                     minlength="{LIMITS["password_min"]}"
                     maxlength="{LIMITS["password_max"]}"
                     autocomplete="new-password">
            </label>
            <button type="submit" class="btn btn-primary btn-block">
              Зберегти пароль</button>
          </form>
        </section>"""
        self._send_html(self._page("Скидання пароля", content))

    def page_verify_email(self) -> None:
        token = self.query.get("token", [""])[0]
        with connect(self.db_path) as conn:
            row = find_auth_token(conn, token, "verify_email")
            if row is not None:
                try:
                    with immediate(conn):
                        cursor = conn.execute(
                            "UPDATE auth_tokens SET used_at = ?"
                            " WHERE token_hash = ? AND used_at IS NULL"
                            " AND expires_at > ?",
                            (now_iso(), row["token_hash"], now_iso()))
                        if cursor.rowcount != 1:
                            raise _RaceLost
                        conn.execute(
                            "UPDATE users SET email_verified_at = ?"
                            " WHERE id = ? AND email = ?",
                            (now_iso(), row["user_id"], row["email"]))
                        scrub_mail_tokens(conn, token)
                except _RaceLost:
                    row = None
        if row is None:
            content = ('<section class="card auth-card"><h1>Посилання недійсне</h1>'
                       '<p>Воно могло застаріти або вже було використане. '
                       'Новий лист можна запросити в налаштуваннях.</p>'
                       '<p><a class="btn btn-primary" href="/settings">'
                       'До налаштувань</a></p></section>')
            return self._send_html(self._page("Підтвердження email", content),
                                   HTTPStatus.BAD_REQUEST)
        content = ('<section class="card auth-card"><h1>Email підтверджено ✓</h1>'
                   '<p>Тепер цю адресу можна використовувати для входу '
                   'та відновлення пароля.</p>'
                   '<p><a class="btn btn-primary" href="/">До стрічки</a></p></section>')
        self._send_html(self._page("Підтвердження email", content))

    def page_watch(self) -> None:
        """Вертикальна повноекранна стрічка: один допис — один екран, свайп."""
        mode = self.query.get("mode", ["foryou"])[0]
        if mode not in ("foryou", "following", "latest"):
            mode = "foryou"
        page = self._page_number()
        per_page = 10
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if mode == "following" and viewer is None:
                return self._redirect("/login")
            posts, comments = self._fetch_posts(
                conn, viewer["id"] if viewer else None,
                limit=per_page + 1, offset=(page - 1) * per_page, mode=mode)
            # A visible post (e.g. in a shared group) does not by itself
            # grant access to the author's room. Use the profile's own gate.
            authors = sorted({row["author_id"] for row in posts[:per_page]})
            rooms = set()
            if authors:
                marks = ",".join("?" for _ in authors)
                profiles = conn.execute(
                    f"SELECT id, is_private, age_band FROM users WHERE id IN ({marks})",
                    authors).fetchall()
                rooms = {row["id"] for row in profiles
                         if self._profile_full_visible(conn, viewer, row)}
        has_next = len(posts) > per_page
        posts = posts[:per_page]

        def tab(value: str, label: str) -> str:
            cls = "chip selected" if mode == value else "chip"
            current = ' aria-current="page"' if mode == value else ""
            return f'<a class="{cls}" href="/watch?mode={value}"{current}>{label}</a>'

        lang = self._language(viewer)
        t = lambda key: self._t(key, lang)  # noqa: E731
        uk = lang == "uk"
        tabs = ('<nav class="feed-tabs watch-tabs" aria-label="'
                + ("Стрічка" if uk else "Feed mode") + '">'
                + tab("foryou", t("for_you"))
                + (tab("following", "Підписки" if uk else t("following_tab")) if viewer else "")
                + tab("latest", "Нові" if uk else t("latest")) + "</nav>")
        compose = (f'<a class="watch-compose" href="/#compose" aria-label="'
                   f'{"Створити допис" if uk else "Create post"}">{icon("plus")}</a>'
                   if viewer else "")
        slides = []
        for post in posts:
            hue = avatar_hue(post["username"])
            liked = bool(post["liked_by_me"])
            if viewer is not None:
                like_button = (
                    f'<button type="button" class="rail-btn{" liked" if liked else ""}" '
                    f'data-like="{post["id"]}" aria-pressed="{"true" if liked else "false"}" '
                    f'aria-label="{t("like")}"><span data-like-icon>{icon("heart")}</span>'
                    f'<span data-like-count>{post["like_count"]}</span></button>')
            else:
                like_button = (f'<a class="rail-btn" href="/login" aria-label="{t("like")}">'
                               f'<span>{icon("heart")}</span><span>{post["like_count"]}</span></a>')
            profile = "/profile/" + quote(post["username"])
            permalink = f'/posts/{post["id"]}/comments'
            name = esc(post["display_name"] or post["username"])
            world, gift, portrait, backdrop = "", "", "", ""
            media = self._group_media_login(post, viewer) or self._post_image(post, autoplay=True)
            caption = post["body"]
            source = ""
            # _fetch_posts already redacts inaccessible originals. Never look
            # up or link an original by ID unless its visible row survived.
            if post["repost_of_id"] and post["orig_username"]:
                source = (f'<a class="watch-source" href="/posts/{post["repost_of_id"]}/comments">'
                          f'{icon("repost")} @{esc(post["orig_username"])}</a>')
                if not media and post["orig_image_name"]:
                    original = {field: post["orig_" + field] for field in (
                        "username", "image_name", "image_alt", "media_kind", "edit_graph",
                        "captions", "captions_en", "media_width", "media_height")}
                    original["id"] = post["repost_of_id"]
                    media = self._post_image(original, autoplay=True)
                caption = caption or post["orig_body"]
            elif post["repost_of_id"] and not caption:
                caption = t("original_deleted")
            if post["author_id"] in rooms:
                label = "Світ автора" if uk else "Author’s world"
                world = (f'<a class="watch-world" href="{profile}#world-room">'
                         f'<img src="/static/world-loft.webp" width="68" height="46" '
                         f'alt="" loading="lazy" decoding="async">'
                         f'<span>{label}</span></a>')
                gift = (f'<a class="watch-gift" href="{profile}#gifts" '
                        f'aria-label="{"Подарувати" if uk else "Send a gift"}">{icon("gift")}</a>')
                portrait = self._mini_avatar(post)
                if not media:
                    backdrop = (f'<div class="slide-avatar"><canvas class="avatar-3d slide-3d" '
                                f'width="432" height="504" '
                                f'data-studio-preview="0" '
                                f'data-initials="{esc(initials(post["display_name"], post["username"]))}" '
                                f'role="img" aria-label="{name}"></canvas></div>')
            playback = ""
            if "<video " in media:
                playback = (f'<button hidden type="button" class="watch-play" '
                            f'aria-label="{"Відтворити" if uk else "Play"}">{icon("play")}</button>'
                            f'<button hidden type="button" class="watch-sound" '
                            f'aria-label="{"Звук" if uk else "Sound"}" '
                            f'aria-pressed="false">{icon("mute")}</button>')
            if viewer:
                saved = bool(post["saved_by_me"])
                bookmark = (f'<button type="button" class="rail-btn watch-save" '
                            f'data-bookmark="{post["id"]}" aria-pressed="{str(saved).lower()}" '
                            f'aria-label="{t("unsave_post" if saved else "save_post")}">'
                            f'{icon("bookmark")}</button>')
            else:
                bookmark = (f'<a class="rail-btn watch-save" href="/login" '
                            f'aria-label="{t("save_post")}">{icon("bookmark")}</a>')
            slides.append(f"""
            <section class="slide" data-hue="{hue}" id="slide-{post["id"]}">
              {backdrop}{media}{playback}
              <div class="slide-info">
                <div class="watch-byline">
                  <a class="author-name" href="{profile}">{portrait}
                    <span class="watch-identity"><bdi>{name}</bdi>
                    <span class="slide-meta"><bdi>@{esc(post["username"])}</bdi> · {esc(relative_time(post["created_at"], lang))}</span></span></a>
                  {gift}
                </div>
                {source}
                <p class="slide-body">{linkify_hashtags(caption or "")}</p>
                {world}
              </div>
              <div class="slide-rail">
                {like_button}
                <a class="rail-btn" href="{permalink}" aria-label="{t("comments")}">
                  <span>{icon("comment")}</span><span data-comment-count>{post["comment_count"]}</span></a>
                <a class="rail-btn watch-share" href="{permalink}" aria-label="{"Поділитися" if uk else "Share"}">{icon("send")}</a>
                {bookmark}
              </div>
            </section>""")
        if not slides:
            slides.append('<section class="slide"><div class="slide-info">'
                          f'<p class="slide-body">{t("watch_empty")}</p>'
                          '</div></section>')
        pager = '<nav class="pager" aria-label="Сторінки">'
        if page > 1:
            pager += f'<a class="btn btn-secondary" href="/watch?mode={mode}&page={page - 1}">{t("back")}</a>'
        if has_next:
            pager += f'<a class="btn btn-primary" data-infinite-next href="/watch?mode={mode}&page={page + 1}">{t("next")}</a>'
        pager += "</nav>"
        content = (f'<h1 class="visually-hidden">{t("vertical_feed")}</h1>'
                   + compose + tabs + '<div class="watch-feed">' + "".join(slides)
                   + "</div>" + pager)
        self._send_html(self._page(i18n.translate("watch", lang), content, viewer,
                                   body_class="watch-page"))

    _trends_cache: dict = {}

    @staticmethod
    def refresh_trend_aggregates(conn: sqlite3.Connection) -> int:
        """Офлайн-агрегати трендів (№19): важкий скан — не на запит.

        Рахує вагу тем за 7 днів (унікальні люди + осмислені дії),
        зливає аліаси мовами в канонічну тему й пише trend_aggregates.
        Викликається scripts/refresh_trends.py за розкладом оператора;
        сторінка трендів лише читає готові рядки.
        """
        rows = conn.execute(
            """
            SELECT pt.tag, COUNT(*) AS uses,
                   COUNT(DISTINCT p.author_id) AS people,
                   (SELECT COUNT(DISTINCT c.author_id) FROM comments c
                    JOIN post_tags pt2 ON pt2.post_id = c.post_id
                    JOIN posts p2 ON p2.id = c.post_id
                    JOIN users u2 ON u2.id = p2.author_id
                    WHERE pt2.tag = pt.tag
                      AND p2.status = 'published' AND p2.held = 0
                      AND p2.audience = 'public' AND p2.group_id IS NULL
                      AND u2.age_band = '18+' AND u2.is_private = 0
                      AND c.created_at >= datetime('now', '-7 days'))
                       AS commenters,
                   (SELECT COUNT(DISTINCT bm.user_id) FROM bookmarks bm
                    JOIN post_tags pt3 ON pt3.post_id = bm.post_id
                    JOIN posts p3 ON p3.id = bm.post_id
                    JOIN users u3 ON u3.id = p3.author_id
                    WHERE pt3.tag = pt.tag
                      AND p3.status = 'published' AND p3.held = 0
                      AND p3.audience = 'public' AND p3.group_id IS NULL
                      AND u3.age_band = '18+' AND u3.is_private = 0)
                       AS savers
            FROM post_tags pt
            JOIN posts p ON p.id = pt.post_id
            JOIN users u ON u.id = p.author_id
            WHERE p.created_at >= datetime('now', '-7 days')
              AND p.status = 'published' AND p.held = 0
              -- Тренди бачать усі, включно з гостями: лише публічні
              -- дорослі дописи поза групами. Теги приватних акаунтів,
              -- неповнолітніх, close-friends і груп не витікають назовні.
              AND p.audience = 'public' AND p.group_id IS NULL
              AND u.age_band = '18+' AND u.is_private = 0
              AND (u.banned_until IS NULL OR u.banned_until <= datetime('now'))
            GROUP BY pt.tag
            """).fetchall()
        merged: dict[str, dict] = {}
        for row in rows:
            canonical = canonical_tag(row["tag"])
            slot = merged.setdefault(canonical, {
                "tag": canonical, "uses": 0, "people": 0,
                "commenters": 0, "savers": 0})
            for field in ("uses", "people", "commenters", "savers"):
                slot[field] += row[field]
        computed_at = now_iso()
        with conn:
            conn.execute("DELETE FROM trend_aggregates")
            conn.executemany(
                "INSERT INTO trend_aggregates"
                " (tag, uses, people, commenters, savers, score,"
                "  computed_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                [(r["tag"], r["uses"], r["people"], r["commenters"],
                  r["savers"],
                  r["people"] + r["commenters"] * 2 + r["savers"] * 2,
                  computed_at) for r in merged.values()])
        SocialHandler._trends_cache.clear()
        return len(merged)

    def _trending_tags(self, conn: sqlite3.Connection, limit: int = 20) -> list:
        # Ключ із db_path: кеш класовий, а баз у процесі може бути
        # кілька (тести, воркери) — чужі тренди не мають протікати.
        cache_key = (self.db_path, limit)
        cached = self._trends_cache.get(cache_key)
        if cached and time.time() - cached[0] < 60:
            return cached[1]
        # Свіжі агрегати читаємо як є; якщо їх ще немає або вони
        # старші за годину — перераховуємо один раз (далі це робить
        # офлайн-скрипт за розкладом, а не кожен запит).
        fresh = conn.execute(
            "SELECT COUNT(*) FROM trend_aggregates"
            " WHERE computed_at >= datetime('now', '-1 hour')"
            " AND computed_at > COALESCE((SELECT MAX(created_at)"
            "  FROM posts WHERE status = 'published' AND held = 0),"
            "  computed_at)").fetchone()[0]
        if not fresh:
            self.refresh_trend_aggregates(conn)
        rows = [dict(row) for row in conn.execute(
            "SELECT tag, uses, people, commenters, savers, score"
            " FROM trend_aggregates ORDER BY score DESC, tag ASC"
            " LIMIT ?", (limit,)).fetchall()]
        self._trends_cache[cache_key] = (time.time(), rows)
        return rows

    def page_trending(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            tags = self._trending_tags(conn)
        items = "".join(
            f'<a class="chip" href="/tags/{quote(t["tag"])}">#{esc(t["tag"])}'
            f' <span class="muted">· {t["people"]} '
            f'{plural_uk(t["people"], ("людина", "люди", "людей"))}</span></a>'
            for t in tags)
        content = f"""
        <h1>{self._p('Тренди тижня')}</h1>
        <form method="get" action="/search" class="search-form" role="search">
          <input type="search" name="q" enterkeyhint="search" maxlength="{LIMITS["search"]}"
                 placeholder="Пошук дописів…" aria-label="Пошук дописів">
          <button type="submit" class="btn btn-primary">{self._p('Знайти')}</button>
        </form>
        <section class="card"><div class="wardrobe-options">
          {items or '<p class="muted">Поки що жодних хештегів. Додайте #тег до допису!</p>'}
        </div>
        <p class="muted">Як рахуються тренди: за унікальними людьми й
           осмисленими діями (коментарі, збереження) за 7 днів.
           Один автор не може накрутити тему сам.</p></section>"""
        self._send_html(self._page("Тренди", content, viewer))

    def page_tag(self, tag: str) -> None:
        # Аліас мовою веде на канонічну тему з дописами всіх мов.
        aliases = topic_tags(tag)
        tag = aliases[0]
        marks = ",".join("?" * len(aliases))
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            post_ids = [row["post_id"] for row in conn.execute(
                f"SELECT DISTINCT post_id FROM post_tags"
                f" WHERE tag IN ({marks})"
                " ORDER BY post_id DESC LIMIT 50", aliases).fetchall()]
            posts, comments = self._posts_by_ids(
                conn, viewer["id"] if viewer else None, post_ids)
            # Споріднені теми: теги, що зустрічаються в тих самих
            # публічних дописах; вага — унікальні автори, аліаси
            # зливаються в канонічну тему, власна тема виключається.
            related_rows = conn.execute(
                f"SELECT pt.tag, COUNT(DISTINCT p.author_id) AS people"
                f" FROM post_tags pt"
                f" JOIN posts p ON p.id = pt.post_id"
                f" JOIN users u ON u.id = p.author_id"
                f" WHERE pt.post_id IN (SELECT post_id FROM post_tags"
                f"                       WHERE tag IN ({marks}))"
                f" AND pt.tag NOT IN ({marks})"
                " AND p.status = 'published' AND p.held = 0"
                " AND p.audience = 'public' AND p.group_id IS NULL"
                " AND u.age_band = '18+' AND u.is_private = 0"
                " GROUP BY pt.tag",
                (*aliases, *aliases)).fetchall()
        related: dict[str, int] = {}
        for row in related_rows:
            canon = canonical_tag(row["tag"])
            if canon == tag:
                continue
            related[canon] = related.get(canon, 0) + row["people"]
        related_chips = ""
        if related:
            top = sorted(related.items(),
                         key=lambda kv: (-kv[1], kv[0]))[:8]
            related_chips = (
                '<p class="muted">' + self._p("Споріднені теми:") + " "
                + " ".join(
                    f'<a class="chip" href="/tags/{quote(name)}">'
                    f"#{esc(name)}</a>" for name, _ in top) + "</p>")
        cards = "".join(self._post_card(p, comments[p["id"]], viewer) for p in posts)
        if not cards:
            cards = ('<section class="card empty"><p>Дописів із цим тегом '
                     'ще немає або вони недоступні.</p></section>')
        follow_block = ""
        if viewer is not None:
            with connect(self.db_path) as conn:
                following = conn.execute(
                    f"SELECT 1 FROM tag_follows WHERE user_id = ?"
                    f" AND tag IN ({marks})",
                    (viewer["id"], *aliases)).fetchone()
                followers = conn.execute(
                    f"SELECT COUNT(DISTINCT user_id) FROM tag_follows"
                    f" WHERE tag IN ({marks})", aliases).fetchone()[0]
            follow_block = f"""
            <form method="post" action="/tags/{quote(tag)}/follow">
              <input type="hidden" name="csrf_token"
                     value="{esc(viewer['csrf_token'])}">
              <button type="submit" class="btn btn-primary">
                {'Відписатися від теми' if following else 'Стежити за темою'}
              </button>
              <span class="muted">{followers} підписників теми</span>
            </form>"""
        alias_chips = ""
        if len(aliases) > 1:
            alias_chips = ('<p class="muted">'
                           + self._p("Тема всіма мовами:")
                           + " " + " ".join(
                               f"#{esc(a)}" for a in aliases[1:]) + "</p>")
        content = (f"<h1>#{esc(tag)}</h1>" + alias_chips + related_chips
                   + follow_block + cards)
        self._send_html(self._page(f"#{tag}", content, viewer))

    def action_follow_tag(self, tag: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        aliases = topic_tags(tag.lstrip("#")[:50])
        tag = aliases[0]
        marks = ",".join("?" * len(aliases))
        existing = conn.execute(
            f"SELECT 1 FROM tag_follows WHERE user_id = ?"
            f" AND tag IN ({marks})", (user["id"], *aliases)).fetchone()
        with conn:
            if existing:
                conn.execute(
                    f"DELETE FROM tag_follows WHERE user_id = ?"
                    f" AND tag IN ({marks})", (user["id"], *aliases))
            else:
                conn.execute(
                    "INSERT OR IGNORE INTO tag_follows"
                    " (user_id, tag, created_at) VALUES (?, ?, ?)",
                    (user["id"], tag, now_iso()))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "following": not existing})
        else:
            self._redirect(f"/tags/{quote(tag)}")

    def action_starter_pack(self, key: str) -> None:
        """Starter pack (ідея Bluesky MIT, власна реалізація):
        підписка на добірку людей в один тап, лише видимі глядачу,
        без блоків і неповнолітніх для дорослих."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        order = {
            "creators": "(SELECT COUNT(*) FROM posts p"
                        " WHERE p.author_id = u.id) DESC",
            "video": "(SELECT COUNT(*) FROM posts p"
                     " WHERE p.author_id = u.id AND p.media_kind = 'video')"
                     " DESC",
            "communities": "(SELECT COUNT(*) FROM groups g"
                           " WHERE g.owner_id = u.id) DESC",
        }[key]
        vis_sql, vis_params = self._people_visibility(user)
        rows = conn.execute(
            f"""SELECT u.id FROM users u
                WHERE u.id <> ? AND {vis_sql}
                  AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                      (b.blocker_id = ? AND b.blocked_id = u.id)
                      OR (b.blocker_id = u.id AND b.blocked_id = ?))
                  AND NOT EXISTS(SELECT 1 FROM follows f WHERE
                      f.follower_id = ? AND f.following_id = u.id)
                ORDER BY {order}, u.id DESC LIMIT 10""",
            (user["id"], *vis_params, user["id"], user["id"],
             user["id"])).fetchall()
        with conn:
            conn.executemany(
                "INSERT OR IGNORE INTO follows"
                " (follower_id, following_id, created_at) VALUES (?, ?, ?)",
                [(user["id"], r["id"], now_iso()) for r in rows])
            for r in rows:
                self._notify(conn, r["id"], user["id"], "follow")
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "followed": len(rows)})
        else:
            self._back("/people")

    @staticmethod
    def _people_visibility(viewer) -> tuple[str, tuple]:
        """№90/91: дорослий/гість бачить лише публічних 18+;
        неповнолітній — публічних однолітків і взаємних. Себе — завжди.
        Фрагмент для аліаса u, параметри — viewer_id тричі."""
        vid = viewer["id"] if viewer else 0
        if viewer is not None and viewer["age_band"] != "18+":
            sql = ("(u.id = ? OR (u.is_private = 0 AND u.age_band != '18+')"
                   " OR EXISTS(SELECT 1 FROM follows f1 WHERE"
                   "  f1.follower_id = ? AND f1.following_id = u.id"
                   "  AND EXISTS(SELECT 1 FROM follows f2 WHERE"
                   "   f2.follower_id = u.id AND f2.following_id = ?)))")
        else:
            sql = ("(u.id = ? OR (u.is_private = 0 AND u.age_band = '18+')"
                   " AND ? >= 0 AND ? >= 0)")
        # Блок — межа на всіх поверхнях людей (ігри/учасники/пошук):
        # заблокований в обидва боки не бачить і не бачиться.
        sql += (" AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                " (b.blocker_id = ? AND b.blocked_id = u.id)"
                " OR (b.blocker_id = u.id AND b.blocked_id = ?))")
        return sql, (vid, vid, vid, vid, vid)

    def api_username_available(self) -> None:
        """Жива перевірка імені при реєстрації: вільне/зайняте/зарезервоване
        + вільні варіанти. Точний збіг лише (як сама реєстрація), rate-limit."""
        if self._rate_limited("username_check", self._client_ip()):
            return self._send_json({"ok": False, "error": "rate"},
                                   HTTPStatus.TOO_MANY_REQUESTS)
        name = (self.query.get("u", [""])[0] or "").strip()
        if not USERNAME_RE.fullmatch(name):
            return self._send_json({"ok": True, "available": False,
                                    "reason": "format", "suggestions": []})
        reserved = {n.strip().lower() for n in
                    os.environ.get("ADMIN_USERNAMES", "").split(",") if n.strip()}
        def taken(candidate: str) -> bool:
            if candidate.lower() in RESERVED_USERNAMES | reserved:
                return True
            with connect(self.db_path) as conn:
                return conn.execute(
                    "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE",
                    (candidate,)).fetchone() is not None
        if not taken(name):
            return self._send_json({"ok": True, "available": True,
                                    "suggestions": []})
        suggestions = []
        for suffix in ("_orysa", ".look", "_world", "_live", "_style"):
            cand = (name[:30 - len(suffix)] + suffix)
            if USERNAME_RE.fullmatch(cand) and not taken(cand):
                suggestions.append(cand)
            if len(suggestions) >= 3:
                break
        return self._send_json({"ok": True, "available": False,
                                "reason": "taken",
                                "suggestions": suggestions})

    def api_search_suggest(self) -> None:
        """Автодоповнення пошуку: люди, спільноти, теги, речі брендів."""
        query_text = (self.query.get("q", [""])[0] or "").strip()[:50]
        if len(query_text) < 2:
            return self._send_json({"ok": True, "suggestions": []})
        like = like_pattern(query_text.lstrip("@#"))
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            viewer_id = viewer["id"] if viewer else 0
            vis_sql, vis_params = self._people_visibility(viewer)
            suggestions = []
            for row in conn.execute(
                    "SELECT username, display_name FROM users u"
                    " WHERE (ulower(username) LIKE ulower(?) ESCAPE '\\'"
                    " OR ulower(display_name) LIKE ulower(?) ESCAPE '\\')"
                    " AND NOT EXISTS(SELECT 1 FROM blocks b"
                    "  WHERE (b.blocker_id = ? AND b.blocked_id = u.id)"
                    "  OR (b.blocker_id = u.id AND b.blocked_id = ?))"
                    f" AND {vis_sql}"
                    " ORDER BY username = ? COLLATE NOCASE DESC, id LIMIT 5",
                    (like, like, viewer_id, viewer_id, *vis_params,
                     query_text.lstrip("@"))):
                suggestions.append({
                    "type": "user", "label": f"@{row['username']}",
                    "hint": row["display_name"],
                    "url": f"/profile/{quote(row['username'])}"})
            for row in conn.execute(
                    "SELECT g.slug, g.name FROM groups g"
                    " JOIN users gu ON gu.id = g.owner_id"
                    " WHERE g.privacy = 'public'"
                    " AND (gu.age_band = '18+') = (? = 1)"
                    " AND (ulower(g.name) LIKE ulower(?) ESCAPE '\\'"
                    " OR ulower(g.slug) LIKE ulower(?) ESCAPE '\\') LIMIT 3",
                    (1 if (viewer is None
                           or viewer["age_band"] == "18+") else 0,
                     like, like)):
                suggestions.append({
                    "type": "group", "label": row["name"],
                    "hint": f"/{row['slug']}",
                    "url": f"/groups/{quote(row['slug'])}"})
            tag_prefix = escape_like(
                query_text.lstrip("#").lower()) + "%"
            for row in conn.execute(
                    "SELECT pt.tag, COUNT(*) AS uses FROM post_tags pt"
                    " JOIN posts p ON p.id = pt.post_id"
                    " JOIN users u ON u.id = p.author_id"
                    " WHERE pt.tag LIKE ? ESCAPE '\\'"
                    " AND p.status = 'published' AND p.held = 0"
                    " AND p.audience = 'public' AND p.group_id IS NULL"
                    " AND u.age_band = '18+' AND u.is_private = 0"
                    " GROUP BY pt.tag ORDER BY uses DESC LIMIT 3",
                    (tag_prefix,)):
                suggestions.append({
                    "type": "tag", "label": f"#{row['tag']}",
                    "hint": f"{row['uses']}",
                    "url": f"/tags/{quote(row['tag'])}"})
            for row in conn.execute(
                    "SELECT e.id, e.title, u.username FROM limited_editions e"
                    " JOIN users u ON u.id = e.creator_id"
                    " WHERE ulower(e.title) LIKE ulower(?) ESCAPE '\\'"
                    " LIMIT 3", (like,)):
                suggestions.append({
                    "type": "thing", "label": row["title"],
                    "hint": f"@{row['username']}", "url": "/marketplace"})
        self._send_json({"ok": True, "suggestions": suggestions})

    def page_search(self) -> None:
        query_text = (self.query.get("q", [""])[0] or "").strip()[:LIMITS["search"]]
        tab = self.query.get("tab", ["all"])[0]
        if tab not in ("all", "people", "groups", "tags", "posts",
                       "things", "style"):
            tab = "all"
        if query_text.startswith("@") and tab == "all":
            tab = "people"
        if query_text.startswith("#") and tab == "all":
            tab = "tags"
        posts, comments = [], {}
        people, groups, tags, things, style_people = [], [], [], [], []
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            viewer_id = viewer["id"] if viewer else 0
            vis_sql, vis_params = self._people_visibility(viewer)
            # Discovery uses the same age and block boundary as People. Never
            # recommend a private profile, the viewer, or an existing follow.
            discovery = []
            if viewer and not query_text:
                discovery = conn.execute(
                    f"""SELECT u.username, u.display_name, u.avatar_config
                        FROM users u WHERE u.id <> ? AND u.is_private = 0
                          AND u.is_ai = 0 AND u.is_assistant = 0 AND {vis_sql}
                          AND (u.banned_until IS NULL OR u.banned_until <= ?)
                          AND NOT EXISTS(SELECT 1 FROM follows f
                            WHERE f.follower_id = ? AND f.following_id = u.id)
                        ORDER BY u.id DESC LIMIT 3""",
                    (viewer_id, *vis_params, now_iso(), viewer_id)).fetchall()
            if query_text:
                like = like_pattern(query_text.lstrip("@#"))
                if tab in ("all", "posts"):
                    post_ids = []
                    fts_query = " ".join(
                        '"' + token.replace('"', '""') + '"*'
                        for token in re.findall(r"[\w]+", query_text,
                                                flags=re.UNICODE))
                    if fts_query:
                        try:
                            post_ids = [row["id"] for row in conn.execute(
                                "SELECT rowid AS id FROM posts_fts"
                                " WHERE posts_fts MATCH ?"
                                " ORDER BY rowid DESC LIMIT 50",
                                (fts_query,)).fetchall()]
                        except sqlite3.Error:
                            post_ids = []
                    if not post_ids:
                        post_ids = [row["id"] for row in conn.execute(
                            "SELECT id FROM posts"
                            " WHERE ulower(body) LIKE ulower(?) ESCAPE '\\'"
                            " ORDER BY id DESC LIMIT 50", (like,)).fetchall()]
                    posts, comments = self._posts_by_ids(
                        conn, viewer_id or None, post_ids)
                if tab in ("all", "people"):
                    people = conn.execute(
                        f"""
                        SELECT u.username, u.display_name, u.bio, u.avatar_config, u.is_ai,
                               u.follower_count AS follower_count
                        FROM users u
                        WHERE (ulower(u.username) LIKE ulower(?) ESCAPE '\\'
                               OR ulower(u.display_name) LIKE ulower(?) ESCAPE '\\'
                               OR ulower(u.bio) LIKE ulower(?) ESCAPE '\\')
                          AND NOT EXISTS(SELECT 1 FROM blocks b
                                         WHERE (b.blocker_id = ? AND b.blocked_id = u.id)
                                            OR (b.blocker_id = u.id AND b.blocked_id = ?))
                          AND {vis_sql}
                        ORDER BY follower_count DESC, u.id DESC LIMIT 10
                        """, (like, like, like, viewer_id, viewer_id,
                              *vis_params)).fetchall()
                if tab in ("all", "groups"):
                    groups = conn.execute(
                        """
                        SELECT g.slug, g.name, g.description,
                               (SELECT COUNT(*) FROM group_members gm
                                WHERE gm.group_id = g.id) AS member_count
                        FROM groups g
                        JOIN users o ON o.id = g.owner_id
                        WHERE (ulower(g.name) LIKE ulower(?) ESCAPE '\\'
                               OR ulower(g.description) LIKE ulower(?) ESCAPE '\\'
                               OR ulower(g.slug) LIKE ulower(?) ESCAPE '\\')
                          AND (g.privacy = 'public' OR EXISTS(
                               SELECT 1 FROM group_members gm
                               WHERE gm.group_id = g.id AND gm.user_id = ?))
                          AND ((o.age_band = '18+') = (? = '18+')
                               OR EXISTS(SELECT 1 FROM group_members gm
                                         WHERE gm.group_id = g.id
                                           AND gm.user_id = ?))
                        ORDER BY member_count DESC LIMIT 10
                        """, (like, like, like, viewer_id,
                              viewer["age_band"] if viewer else "18+",
                              viewer_id)).fetchall()
                if tab in ("all", "tags"):
                    tag_query = query_text.lstrip("#").lower()
                    tags = conn.execute(
                        "SELECT pt.tag, COUNT(*) AS uses FROM post_tags pt"
                        " JOIN posts p ON p.id = pt.post_id"
                        " JOIN users u ON u.id = p.author_id"
                        " WHERE ulower(pt.tag) LIKE ulower(?) ESCAPE '\\'"
                        " AND p.status = 'published' AND p.held = 0"
                        " AND p.audience = 'public' AND p.group_id IS NULL"
                        " AND u.age_band = '18+' AND u.is_private = 0"
                        " GROUP BY pt.tag"
                        " ORDER BY uses DESC LIMIT 10",
                        (like_pattern(tag_query),)).fetchall()
                if tab in ("all", "things"):
                    things = conn.execute(
                        "SELECT e.id, e.title, e.minted, e.edition_size,"
                        " e.price_coins, u.username, u.business_verified"
                        " FROM limited_editions e"
                        " JOIN users u ON u.id = e.creator_id"
                        " WHERE ulower(e.title) LIKE ulower(?) ESCAPE '\\'"
                        " OR ulower(u.business_name) LIKE ulower(?) ESCAPE '\\'"
                        " ORDER BY e.id DESC LIMIT 10",
                        (like, like)).fetchall()
                if tab == "style":
                    style_people = conn.execute(
                        "SELECT DISTINCT u.username, u.display_name,"
                        " u.avatar_config, i.field, i.value FROM inventory i"
                        " JOIN users u ON u.id = i.user_id"
                        " WHERE u.is_private = 0"
                        f" AND {vis_sql}"
                        " AND (ulower(i.value) LIKE ulower(?) ESCAPE '\\'"
                        " OR ulower(i.field) LIKE ulower(?) ESCAPE '\\')"
                        " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                        "  (b.blocker_id = ? AND b.blocked_id = u.id)"
                        "  OR (b.blocker_id = u.id AND b.blocked_id = ?))"
                        " ORDER BY u.id DESC LIMIT 20",
                        (*vis_params, like, like, viewer_id, viewer_id)).fetchall()
            portraits = self._public_portraits(conn, discovery)
        cards = "".join(self._post_card(p, comments[p["id"]], viewer) for p in posts)
        sections = []
        lang = self._language(viewer)
        if discovery:
            faces = "".join(
                f'<a href="/profile/{quote(person["username"])}">'
                f'<span class="hero-person-photo"><canvas width="240" height="300" '
                f'data-studio-preview="{portraits.get(person["username"], 0)}" '
                f'data-initials="{esc(initials(person["display_name"], person["username"]))}" '
                f'aria-hidden="true"></canvas></span>'
                f'<bdi>{esc(person["display_name"])}</bdi>'
                f'<small>@{esc(person["username"])}</small></a>'
                for person in discovery)
            sections.append(
                '<section class="search-faces"><h2>'
                + ("Нові люди" if lang == "uk" else "New people")
                + '</h2><div>' + faces + '</div></section>')
        if tab in ("all", "people") and people:
            items = "".join(
                f'<div class="person">{self._mini_avatar(person)}'
                f'<div class="person-meta"><a class="author-name" '
                f'href="/profile/{quote(person["username"])}">'
                f'{esc(person["display_name"])}</a>{self._ai_badge(person)} '
                f'<span class="muted">@{esc(person["username"])} · '
                f'{person["follower_count"]} '
                f'{esc(i18n.plural_word(lang, person["follower_count"], "followers"))}'
                f'</span></div></div>'
                for person in people)
            sections.append(
                f'<section class="card"><h2>{self._p('Люди')}</h2>'
                f'<div class="people-list">{items}</div></section>')
        if tab == "style" and style_people:
            items = "".join(
                f'<div class="person">{self._mini_avatar(person)}'
                f'<div class="person-meta"><a class="author-name" '
                f'href="/profile/{quote(person["username"])}">'
                f'{esc(person["display_name"])}</a> '
                f'<span class="muted">@{esc(person["username"])} · '
                f'образ: {esc(person["field"])} / {esc(person["value"])}'
                f'</span></div></div>'
                for person in style_people)
            sections.append(
                f'<section class="card"><h2>{self._p('Образи за стилем')}</h2>'
                f'<div class="people-list">{items}</div></section>')
        if tab in ("all", "groups") and groups:
            items = "".join(
                f'<div class="person"><span class="avatar" aria-hidden="true">{icon('users')}</span>'
                f'<div class="person-meta"><a class="author-name" '
                f'href="/groups/{quote(g["slug"])}">{esc(g["name"])}</a> '
                f'<span class="muted">/{esc(g["slug"])} · {g["member_count"]} '
                f'{esc(i18n.plural_word(lang, g["member_count"], "members"))}'
                f'</span></div></div>'
                for g in groups)
            sections.append(
                f'<section class="card"><h2>{self._p('Спільноти')}</h2>'
                f'<div class="people-list">{items}</div></section>')
        if tab in ("all", "tags") and tags:
            chips = "".join(
                f'<a class="chip" href="/tags/{quote(tag["tag"])}">'
                f'#{esc(tag["tag"])} · {tag["uses"]}</a>'
                for tag in tags)
            sections.append(
                f'<section class="card"><h2>{self._p('Теги')}</h2>'
                f'<div class="wardrobe-options">{chips}</div></section>')
        if tab in ("all", "things") and things:
            items = "".join(
                f'<div class="item-card"><strong>{esc(t["title"])}</strong>'
                f'<span class="muted">@{esc(t["username"])}'
                f'{" ✓" if t["business_verified"] else ""} · '
                f'тираж {t["minted"]}/{t["edition_size"]} · '
                f'{icon("coin", "icon coin-inline")} {t["price_coins"]}</span>'
                f'<a href="/marketplace">{self._p('На маркетплейс')}</a></div>'
                for t in things)
            sections.append(
                f'<section class="card"><h2>{self._p('Речі й бренди')}</h2>'
                f'<div class="item-grid">{items}</div></section>')
        if tab in ("all", "posts") and cards:
            sections.append(f"<h2>{self._p('Дописи')}</h2>{cards}")
        if query_text and not sections:
            sections.append(
                '<section class="card empty"><p>Нічого не знайдено. '
                'Спробуйте інше слово.</p></section>')
        tabs_html = ""
        if query_text:
            def tab_link(value, label):
                cls = "chip selected" if tab == value else "chip"
                current = ' aria-current="page"' if tab == value else ""
                return (f'<a class="{cls}" href="/search?q='
                        f'{quote(query_text)}&tab={value}"{current}>{label}</a>')
            tabs_html = ('<nav class="feed-tabs" aria-label="Типи результатів">'
                         + tab_link("all", "Усе")
                         + tab_link("people", "Люди")
                         + tab_link("groups", "Спільноти")
                         + tab_link("tags", "Теги")
                         + tab_link("posts", "Дописи")
                         + tab_link("things", "Речі й бренди")
                         + tab_link("style", "Стиль") + "</nav>")
        content = f"""
        <h1>{self._p('Пошук')}</h1>
        <form method="get" action="/search" class="search-form" role="search">
          <input type="search" name="q" enterkeyhint="search" value="{esc(query_text)}"
                 maxlength="{LIMITS["search"]}" list="search-suggestions"
                 data-search-suggest
                 placeholder="Люди, спільноти, дописи, теги, речі…"
                 aria-label="Пошук">
          <datalist id="search-suggestions"></datalist>
          <button type="submit" class="btn btn-primary">{self._p('Знайти')}</button>
        </form>
        <noscript><nav class="feed-tabs" aria-label="{self._p('Пошук')}">
          <a href="/people">{self._p('Люди')}</a>
          <a href="/trending">{self._p('Тренди')}</a>
          <a href="/groups">{self._p('Спільноти')}</a>
          <a href="/shop/runway">{self._p('Магазин')}</a>
        </nav></noscript>
        {tabs_html}
        {''.join(sections)}"""
        self._send_html(self._page("Пошук", content, viewer))

    def _posts_by_ids(self, conn: sqlite3.Connection, viewer_id: int | None,
                      post_ids: list[int]) -> tuple[list, dict]:
        if not post_ids:
            return [], {}
        placeholders = ",".join("?" for _ in post_ids)
        block_filter = (
            " AND (p.status = 'published' OR p.author_id = ?)"
            " AND (p.held = 0 OR p.author_id = ?)"
            " AND (p.audience = 'public' OR p.author_id = ?"
            " OR EXISTS(SELECT 1 FROM close_friends cf"
            " WHERE cf.owner_id = p.author_id AND cf.friend_id = ?))"
            " AND (u.is_private = 0 OR p.author_id = ?"
            " OR EXISTS(SELECT 1 FROM follows pf"
            "  WHERE pf.follower_id = ? AND pf.following_id = p.author_id))"
            " AND (p.author_id = ? OR u.age_band = '18+'"
            " OR EXISTS(SELECT 1 FROM users v WHERE v.id = ?"
            "  AND v.age_band != '18+'))"
            " AND (p.group_id IS NULL OR p.author_id = ? OR EXISTS("
            "SELECT 1 FROM groups gg WHERE gg.id = p.group_id AND"
            " (gg.privacy = 'public' OR EXISTS(SELECT 1 FROM group_members gm"
            "  WHERE gm.group_id = gg.id AND gm.user_id = ?))))")
        # Порядок ? у SQL: SELECT (лайк/підписка/закладка), IN (...), фільтри.
        params: list = [viewer_id or 0, viewer_id or 0, viewer_id or 0]
        params.extend(post_ids)
        params.extend([viewer_id or 0] * 10)
        if viewer_id:
            block_filter += (
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                " (b.blocker_id = ? AND b.blocked_id = p.author_id)"
                " OR (b.blocker_id = p.author_id AND b.blocked_id = ?))")
            params.extend([viewer_id, viewer_id])
        rows = conn.execute(
            f"""
            SELECT p.*, u.username, u.display_name, u.avatar_config, u.is_ai AS author_is_ai,
                   g.slug AS group_slug, g.name AS group_name,
                   EXISTS(SELECT 1 FROM likes l WHERE l.post_id = p.id AND l.user_id = ?)
                       AS liked_by_me,
                   EXISTS(SELECT 1 FROM follows f
                          WHERE f.follower_id = ? AND f.following_id = p.author_id)
                       AS author_followed,
                   EXISTS(SELECT 1 FROM bookmarks bm
                          WHERE bm.post_id = p.id AND bm.user_id = ?)
                       AS saved_by_me,
                   op.body AS orig_body, op.image_name AS orig_image_name,
                   op.image_alt AS orig_image_alt,
                   op.media_kind AS orig_media_kind, op.edit_graph AS orig_edit_graph,
                   (op.captions != '') AS orig_captions, (op.captions_en != '') AS orig_captions_en,
                   op.media_width AS orig_media_width,
                   op.media_height AS orig_media_height,
                   ou.username AS orig_username,
                   ou.display_name AS orig_display_name,
                   dp.image_name AS duet_image_name,
                   dp.image_alt AS duet_image_alt,
                   du.username AS duet_username,
                   du.display_name AS duet_display_name
            FROM posts p JOIN users u ON u.id = p.author_id
            LEFT JOIN groups g ON g.id = p.group_id
            LEFT JOIN posts op ON op.id = p.repost_of_id
            LEFT JOIN users ou ON ou.id = op.author_id
            LEFT JOIN posts dp ON dp.id = p.duet_of_id
            LEFT JOIN users du ON du.id = dp.author_id
            WHERE p.id IN ({placeholders}){block_filter}
            """, params).fetchall()
        by_id = {row["id"]: row for row in rows}
        posts = [by_id[i] for i in post_ids if i in by_id]
        comments_by_post: dict[int, list] = {p["id"]: [] for p in posts}
        if posts:
            ph = ",".join("?" for _ in posts)
            for row in conn.execute(
                    f"""
                    SELECT * FROM (
                        SELECT c.*, u.username, u.display_name,
                               u.avatar_config,
                               ROW_NUMBER() OVER (
                                   PARTITION BY c.post_id ORDER BY c.id DESC
                               ) AS rn
                        FROM comments c JOIN users u ON u.id = c.author_id
                        WHERE c.post_id IN ({ph})
                          AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                              (b.blocker_id = ? AND b.blocked_id = c.author_id)
                              OR (b.blocker_id = c.author_id
                                  AND b.blocked_id = ?))
                    ) WHERE rn <= 3 ORDER BY post_id, id ASC
                    """, [p["id"] for p in posts]
                    + [viewer_id or 0, viewer_id or 0]).fetchall():
                comments_by_post[row["post_id"]].append(row)
        posts = self._hide_blocked_embeds(conn, posts, viewer_id)
        self._polls = self._attach_polls(conn, posts, viewer_id)
        return posts, comments_by_post

    def page_people(self) -> None:
        query_text = (self.query.get("q", [""])[0] or "").strip()[:LIMITS["search"]]
        query_text = query_text.removeprefix("@")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            viewer_id = viewer["id"] if viewer else 0
            like = like_pattern(query_text)
            vis_sql, vis_params = self._people_visibility(viewer)
            people = conn.execute(
                f"""
                SELECT u.id, u.username, u.display_name, u.bio, u.is_ai,
                       u.avatar_config, u.created_at,
                       u.follower_count AS follower_count,
                       EXISTS(SELECT 1 FROM follows f
                              WHERE f.follower_id = ? AND f.following_id = u.id)
                           AS is_following
                FROM users u
                WHERE (? = '' OR u.username LIKE ? ESCAPE '\\'
                       OR ulower(u.display_name) LIKE ulower(?) ESCAPE '\\')
                  AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                      (b.blocker_id = ? AND b.blocked_id = u.id)
                      OR (b.blocker_id = u.id AND b.blocked_id = ?))
                  AND (? <> '' OR u.id <> ?)
                  AND {vis_sql}
                ORDER BY (u.created_at >= date('now', '-7 days')) DESC,
                         follower_count DESC, u.id DESC
                LIMIT 100
                """,
                (viewer_id, query_text, like, like, viewer_id, viewer_id,
                 query_text, viewer_id, *vis_params),
            ).fetchall()
            portraits = self._public_portraits(conn, people)
        items = []
        lang = self._language(viewer)
        for person in people:
            followers = person["follower_count"]
            items.append(f"""
            <article class="person-card">
              <a class="person-photo hue-{sum(person["username"].encode()) % 6}" href="/profile/{quote(person["username"])}"
                 aria-label="{esc(person["display_name"])}">
                <canvas width="432" height="540"
                        data-studio-preview="{portraits.get(person["username"], 0)}"
                        data-initials="{esc(initials(person["display_name"], person["username"]))}"
                        aria-hidden="true"></canvas>
                <span class="person-overlay">
                  <span class="author-name">{esc(person["display_name"])}</span>{self._ai_badge(person)}
                  <span class="person-sub">@{esc(person["username"])} ·
                    {followers} {esc(i18n.plural_word(lang, followers, "followers"))}</span>
                  {f'<span class="person-bio">{esc(person["bio"])}</span>' if person["bio"] else ""}
                </span>
              </a>
              {self._follow_button(viewer, person, bool(person["is_following"]))}
            </article>""")
        packs = ""
        if viewer is not None and not query_text:
            pack_defs = (("creators", "Творці образів"),
                         ("video", "Відео й танці"),
                         ("communities", "Лідери спільнот"))
            packs = ('<section class="starter-packs" aria-label="Добірки">'
                     + "".join(
                         f'<form method="post" class="pack-card" '
                         f'action="/people/starter-pack/{key}">'
                         f'<input type="hidden" name="csrf_token" '
                         f'value="{esc(viewer["csrf_token"])}">'
                         f'<strong>{self._p(label)}</strong>'
                         f'<span class="muted">Підписка на добірку в один дотик</span>'
                         f'<button type="submit" class="btn btn-secondary">'
                         f'Підписатися</button></form>'
                         for key, label in pack_defs) + "</section>")
        listing = "".join(items) or (
            '<section class="card empty empty-state">'
            f'<span class="empty-ring" aria-hidden="true">{icon("ring", "icon empty-icon")}</span>'
            '<p>Нікого не знайдено за цим запитом.</p></section>')
        content = f"""
        <div class="screen-head"><h1>{self._p('Люди')}</h1></div>
        <p class="muted screen-sub">{self._p('Люди та їхні образи — знайомтеся.')}</p>
        <form method="get" action="/people" class="search-form" role="search">
          <input type="search" name="q" enterkeyhint="search" value="{esc(query_text)}" maxlength="{LIMITS["search"]}"
                 placeholder="Імʼя або @username" aria-label="Пошук людей">
          <button type="submit" class="btn btn-primary">{self._p('Знайти')}</button>
        </form>
        {packs}
        <section class="discover-grid">{listing}</section>"""
        self._send_html(self._page("Люди", content, viewer))

    def _group_row(self, conn: sqlite3.Connection, slug: str,
                   viewer_id: int | None) -> sqlite3.Row | None:
        return conn.execute(
            """
            SELECT g.*, u.username AS owner_username,
                   u.display_name AS owner_name,
                   u.age_band AS owner_age_band,
                   (SELECT COUNT(*) FROM group_members gm
                    WHERE gm.group_id = g.id) AS member_count,
                   (SELECT COUNT(*) FROM posts p WHERE p.group_id = g.id)
                       AS post_count,
                   (SELECT role FROM group_members gm
                    WHERE gm.group_id = g.id AND gm.user_id = ?) AS my_role
            FROM groups g JOIN users u ON u.id = g.owner_id
            WHERE g.slug = ?
            """, (viewer_id or 0, slug)).fetchone()

    # -- міста й локальні події (№57) ---------------------------------------
    # Місто обирає сама людина (без геолокації). Офлайн-події лише 18+,
    # лише публічні місця, список учасників бачить тільки організатор.

    def page_city(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            city = (self.query.get("city", [""])[0] or "").strip()[:60] \
                or (viewer["city"] or "")
            posts, comments = [], {}
            groups, events, people = [], [], []
            if city:
                ids = [row["id"] for row in conn.execute(
                    "SELECT p.id FROM posts p JOIN users u"
                    " ON u.id = p.author_id"
                    " WHERE ulower(u.city) = ulower(?)"
                    " AND p.status = 'published' AND p.audience = 'public'"
                    " AND u.is_private = 0 AND u.age_band = '18+'"
                    " ORDER BY p.id DESC LIMIT 30", (city,)).fetchall()]
                posts, comments = self._posts_by_ids(
                    conn, viewer["id"], ids)
                groups = conn.execute(
                    "SELECT g.slug, g.name, g.city FROM groups g"
                    " JOIN users o ON o.id = g.owner_id"
                    " WHERE ulower(g.city) = ulower(?)"
                    " AND g.privacy = 'public'"
                    " AND (o.age_band = '18+') = (? = 1)"
                    " ORDER BY g.id DESC LIMIT 20",
                    (city, 1 if viewer["age_band"] == "18+" else 0)
                ).fetchall()
                events = conn.execute(
                    "SELECT e.*, u.username AS organizer_username,"
                    " (SELECT COUNT(*) FROM city_event_rsvps r"
                    "  WHERE r.event_id = e.id) AS rsvp_count,"
                    " EXISTS(SELECT 1 FROM city_event_rsvps r"
                    "  WHERE r.event_id = e.id AND r.user_id = ?)"
                    "  AS rsvped"
                    " FROM city_events e JOIN users u"
                    " ON u.id = e.organizer_id"
                    " WHERE ulower(e.city) = ulower(?)"
                    " AND ? = 1 AND u.age_band = '18+'"
                    " AND e.starts_at > ? AND e.status = 'open'"
                    " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                    "  (b.blocker_id = ? AND b.blocked_id = e.organizer_id)"
                    "  OR (b.blocker_id = e.organizer_id"
                    "      AND b.blocked_id = ?))"
                    " ORDER BY e.starts_at LIMIT 20",
                    (viewer["id"], city,
                     1 if viewer["age_band"] == "18+" else 0, now_iso(),
                     viewer["id"], viewer["id"])).fetchall()
                if viewer["age_band"] == "18+":
                    people = conn.execute(
                        "SELECT username, display_name FROM users"
                        " WHERE ulower(city) = ulower(?)"
                        " AND age_band = '18+' AND is_private = 0"
                        " AND is_ai = 0 AND id <> ?"
                        " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                        "  (b.blocker_id = ? AND b.blocked_id = users.id)"
                        "  OR (b.blocker_id = users.id"
                        "      AND b.blocked_id = ?))"
                        " ORDER BY follower_count DESC LIMIT 20",
                        (city, viewer["id"], viewer["id"],
                         viewer["id"])).fetchall()
        adult = viewer["age_band"] == "18+"
        city_form = f"""
        <section class="card">
          <h2>{self._p('Моє місто')}</h2>
          <p class="muted">Місто обираєте ви самі — точну геолокацію ми
             не збираємо. {'Місто видно іншим дорослим у вашому місті.'
             if adult else 'Для неповнолітніх місто нікому не показується.'}</p>
          <form method="post" action="/settings/city" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <label>Місто <input type="text" name="city" maxlength="60"
                   value="{esc(viewer['city'] or '')}"
                   placeholder="Наприклад: Київ"></label>
            <button type="submit" class="btn btn-primary">{self._p('Зберегти')}</button>
          </form>
          <form method="get" action="/city" class="form">
            <label>Переглянути інше місто
              <input type="text" name="city" maxlength="60"
                     value="{esc(city)}"></label>
            <button type="submit" class="btn btn-secondary">{self._p('Показати')}</button>
          </form>
        </section>"""
        if not city:
            content = f"<h1>{self._p('Моє місто')}</h1>{city_form}"
            return self._send_html(self._page("Моє місто", content, viewer))
        event_items = "".join(
            f'<li><strong>{esc(e["title"])}</strong> · '
            f'{esc(format_datetime(e["starts_at"]))} · '
            f'{icon("pin")} {esc(e["place"])} · організатор '
            f'<a href="/u/{esc(e["organizer_username"])}">'
            f'@{esc(e["organizer_username"])}</a> · '
            f'йдуть: {e["rsvp_count"]}'
            + (f'<form method="post" class="inline-form" '
               f'action="/city/events/{e["id"]}/rsvp">'
               f'<input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<button type="submit" class="btn btn-secondary">'
               f'{"Не йду" if e["rsvped"] else "Йду"}</button></form>'
               if adult else "")
            + (f' · квиток {icon("coin", "icon coin-inline")} {e["price_coins"]} '
               f'(організатор отримає '
               f'{recipient_split(e["price_coins"], 10)[0]})'
               + (f'<form method="post" class="inline-form" '
                  f'action="/city/events/{e["id"]}/ticket">'
                  f'<input type="hidden" name="csrf_token" '
                  f'value="{esc(viewer["csrf_token"])}">'
                  f'<button type="submit" class="btn btn-primary">'
                  f'Купити квиток</button></form>' if adult else "")
               if e["price_coins"] else "")
            + (f'<p class="muted">{esc(e["description"])}</p>'
               if e["description"] else "")
            + "</li>"
            for e in events) or '<li class="muted">Подій поки немає.</li>'
        create_event = f"""
          <form method="post" action="/city/events" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <input type="hidden" name="city" value="{esc(city)}">
            <label>Назва <input type="text" name="title" maxlength="120"
                   required></label>
            <label>Публічне місце (кавʼярня, парк, площа)
              <input type="text" name="place" maxlength="120" required></label>
            <label>Коли <input type="datetime-local" name="starts_at"
                   required></label>
            <label>Опис <textarea name="description" maxlength="500"
                   rows="2"></textarea></label>
            <label>Квиток, монет (0 — безкоштовно; організатор отримає
              90%, платформа 10%) <input type="number" name="price_coins"
              min="0" max="100000" value="0"></label>
            <button type="submit" class="btn btn-primary">
              Створити подію</button>
          </form>""" if adult else (
            '<p class="muted">Офлайн-події доступні лише дорослим.</p>')
        content = f"""
        <h1>{icon("pin")} {esc(city)}</h1>
        {city_form}
        <section class="card">
          <h2>{self._p('Події міста')}</h2>
          <p class="muted">Зустрічайтеся лише в публічних місцях, розкажіть
             близьким про план і ніколи не надсилайте гроші незнайомцям.
             Список учасників бачить тільки організатор.</p>
          <ul>{event_items}</ul>
          {create_event}
        </section>
        <section class="card">
          <h2>{self._p('Спільноти міста')}</h2>
          <ul>{''.join(
              f'<li><a href="/groups/{esc(g["slug"])}">{esc(g["name"])}</a></li>'
              for g in groups) or '<li class="muted">Поки немає.</li>'}</ul>
        </section>
        {f'''<section class="card"><h2>{self._p('Люди міста')}</h2><ul>{''.join(
            f'<li><a href="/u/{esc(p["username"])}">'
            f'{esc(p["display_name"])}</a> @{esc(p["username"])}</li>'
            for p in people) or '<li class="muted">Поки нікого.</li>'}</ul>
        </section>''' if adult else ""}
        <h2>{self._p('Стрічка міста')}</h2>
        {''.join(self._post_card(p, comments.get(p["id"], []), viewer)
                 for p in posts)
         or '<p class="muted">Дописів із цього міста поки немає.</p>'}"""
        self._send_html(self._page(f"Місто {city}", content, viewer))

    def action_confirm_age(self) -> None:
        """Перехід 13-15→16-17→18+: смуга лише вгору, DOB не зберігається."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not verify_password(str(data.get("password") or ""),
                               user["password_hash"]):
            conn.close()
            return self._error("Невірний пароль.", HTTPStatus.FORBIDDEN)
        try:
            dob = datetime.strptime(
                str(data.get("date_of_birth") or "").strip(),
                "%Y-%m-%d").date()
        except ValueError:
            conn.close()
            return self._error("Невірна дата народження.",
                               HTTPStatus.BAD_REQUEST)
        today = datetime.now(timezone.utc).date()
        age = today.year - dob.year - (
            (today.month, today.day) < (dob.month, dob.day))
        band = "18+" if age >= 18 else "16-17" if age >= 16 else "13-15"
        order = {"13-15": 0, "16-17": 1, "18+": 2}
        if age < 13 or order[band] <= order[user["age_band"]]:
            conn.close()
            return self._error(
                "Вікова смуга не змінюється за цією датою.",
                HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute("UPDATE users SET age_band = ? WHERE id = ?",
                         (band, user["id"]))
            # sec-fresh4 P0-1: перехід смуги розриває звʼязки, що стали
            # несумісними (дорослий↔неповнолітній, 13-15↔16-17): підписки,
            # близькі друзі, запити, групові чати й спільноти не переживають
            # зміну смуги — інакше самодекларація «відмивала» вік.
            if band == "18+":
                other = "u.age_band != '18+'"
            else:  # 13-15 -> 16-17
                other = "u.age_band = '13-15'"
            uid = user["id"]
            conn.execute(
                "DELETE FROM follows WHERE (follower_id = ? AND following_id"
                " IN (SELECT id FROM users u WHERE " + other + ")) OR"
                " (following_id = ? AND follower_id IN"
                " (SELECT id FROM users u WHERE " + other + "))", (uid, uid))
            conn.execute(
                "DELETE FROM close_friends WHERE (owner_id = ? AND friend_id"
                " IN (SELECT id FROM users u WHERE " + other + ")) OR"
                " (friend_id = ? AND owner_id IN"
                " (SELECT id FROM users u WHERE " + other + "))", (uid, uid))
            conn.execute(
                "DELETE FROM follow_requests WHERE (requester_id = ? AND"
                " target_id IN (SELECT id FROM users u WHERE " + other + "))"
                " OR (target_id = ? AND requester_id IN"
                " (SELECT id FROM users u WHERE " + other + "))", (uid, uid))
            incompatible = conn.execute(
                "SELECT DISTINCT me.chat_id FROM chat_group_members me"
                " JOIN chat_group_members m ON m.chat_id=me.chat_id"
                " JOIN users u ON u.id=m.user_id WHERE me.user_id=? AND m.user_id!=?"
                " AND " + other, (uid, uid)).fetchall()
            for chat in incompatible:
                chat_spaces.leave(conn, chat["chat_id"], uid)
            conn.execute(
                "DELETE FROM group_members WHERE (user_id = ? AND group_id IN"
                " (SELECT g.id FROM groups g JOIN users u"
                " ON u.id = g.owner_id WHERE " + other + ")) OR (group_id IN"
                " (SELECT id FROM groups WHERE owner_id = ?) AND user_id IN"
                " (SELECT id FROM users u WHERE " + other + "))", (uid, uid))
            conn.execute(
                "INSERT INTO audit_log (user_id, action, detail, created_at)"
                " VALUES (?, 'age_band_up', ?, ?)",
                (user["id"], f"{user['age_band']}->{band}", now_iso()))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "age_band": band})
        else:
            self._redirect("/settings?age=1")

    def action_student_badge(self) -> None:
        """Бейдж студента (№68): зберігаємо лише домен пошти, не адресу."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if data.get("remove"):
            with conn:
                conn.execute(
                    "UPDATE users SET student_domain = '' WHERE id = ?",
                    (user["id"],))
            conn.close()
            return self._redirect("/settings?student=removed") \
                if not self._wants_json() else self._send_json(
                    {"ok": True, "student_domain": ""})
        email = normalize_email(data.get("student_email"))
        domain = email.rsplit("@", 1)[-1] if "@" in email else ""
        academic = (domain.endswith((".edu", ".ac.uk", ".edu.ua"))
                    or ".edu." in domain or domain.endswith(".ac"))
        if not is_valid_email(email) or not academic:
            conn.close()
            return self._error(
                "Потрібна університетська пошта (домен .edu / .ac).",
                HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "UPDATE users SET student_domain = ? WHERE id = ?",
                (domain[:80], user["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "student_domain": domain})
        else:
            self._redirect("/settings?student=1")

    def action_set_city(self) -> None:
        data = self._read_body()
        with connect(self.db_path) as conn:
            viewer = self._require_user(conn)
            if viewer is None:
                return
            if not self._check_csrf(viewer, data):
                return
            city = str(data.get("city") or "").strip()[:60]
            if city and moderation.classify_text(city)["action"] == "hold":
                return self._error("Назва міста неприйнятна.",
                                   HTTPStatus.BAD_REQUEST)
            with conn:
                conn.execute("UPDATE users SET city = ? WHERE id = ?",
                             (city, viewer["id"]))
        self._redirect("/city")

    def action_create_city_event(self) -> None:
        data = self._read_body()
        with connect(self.db_path) as conn:
            viewer = self._require_user(conn)
            if viewer is None:
                return
            if not self._check_csrf(viewer, data):
                return
            if viewer["age_band"] != "18+" or viewer["is_ai"]:
                return self._error(
                    "Офлайн-події створюють лише дорослі.",
                    HTTPStatus.FORBIDDEN)
            city = str(data.get("city") or "").strip()[:60]
            title = str(data.get("title") or "").strip()[:120]
            place = str(data.get("place") or "").strip()[:120]
            description = str(data.get("description") or "").strip()[:500]
            starts_raw = str(data.get("starts_at") or "").strip()
            try:
                starts = datetime.fromisoformat(starts_raw)
                if starts.tzinfo is None:
                    starts = starts.replace(tzinfo=timezone.utc)
            except ValueError:
                return self._error("Вкажіть дату й час події.",
                                   HTTPStatus.BAD_REQUEST)
            if not city or not title or not place:
                return self._error("Заповніть місто, назву й місце.",
                                   HTTPStatus.BAD_REQUEST)
            if starts <= datetime.now(timezone.utc):
                return self._error("Подія має бути в майбутньому.",
                                   HTTPStatus.BAD_REQUEST)
            if moderation.classify_text(title + " " + description)["action"] == "hold":
                return self._error("Опис події неприйнятний.",
                                   HTTPStatus.BAD_REQUEST)
            try:
                price = min(100000, max(0, int(data.get("price_coins") or 0)))
            except (TypeError, ValueError):
                price = 0
            with conn:
                cur = conn.execute(
                    "INSERT INTO city_events (organizer_id, city, title,"
                    " place, description, starts_at, price_coins, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (viewer["id"], city, title, place, description,
                     starts.astimezone(timezone.utc).isoformat(
                         timespec="seconds"), price, now_iso()))
                event_id = cur.lastrowid
        if self._wants_json():
            return self._send_json({"ok": True, "id": event_id,
                                    "price_coins": price},
                                   HTTPStatus.CREATED)
        self._redirect(f"/city?city={quote(city)}")

    def action_city_event_rsvp(self, event_id: int) -> None:
        data = self._read_body()
        with connect(self.db_path) as conn:
            viewer = self._require_user(conn)
            if viewer is None:
                return
            if not self._check_csrf(viewer, data):
                return
            if viewer["age_band"] != "18+":
                return self._error("Офлайн-події лише для дорослих.",
                                   HTTPStatus.FORBIDDEN)
            event = conn.execute(
                "SELECT * FROM city_events WHERE id = ? AND status = 'open'"
                " AND starts_at > ?", (event_id, now_iso())).fetchone()
            if event is None:
                return self._error("Подію не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            blocked = conn.execute(
                "SELECT 1 FROM blocks WHERE"
                " (blocker_id = ? AND blocked_id = ?)"
                " OR (blocker_id = ? AND blocked_id = ?)",
                (viewer["id"], event["organizer_id"],
                 event["organizer_id"], viewer["id"])).fetchone()
            if blocked:
                return self._error("Подія недоступна.", HTTPStatus.FORBIDDEN)
            existing = conn.execute(
                "SELECT 1 FROM city_event_rsvps WHERE event_id = ?"
                " AND user_id = ?", (event_id, viewer["id"])).fetchone()
            if (not existing and event["price_coins"]
                    and event["organizer_id"] != viewer["id"]
                    and conn.execute(
                        "SELECT 1 FROM event_tickets WHERE event_id = ?"
                        " AND user_id = ?",
                        (event_id, viewer["id"])).fetchone() is None):
                return self._error(
                    "Подія платна: спочатку купіть квиток.",
                    HTTPStatus.FORBIDDEN)
            with conn:
                if existing:
                    conn.execute(
                        "DELETE FROM city_event_rsvps WHERE event_id = ?"
                        " AND user_id = ?", (event_id, viewer["id"]))
                else:
                    conn.execute(
                        "INSERT INTO city_event_rsvps (event_id, user_id,"
                        " created_at) VALUES (?, ?, ?)",
                        (event_id, viewer["id"], now_iso()))
        self._redirect(f"/city?city={quote(event['city'])}")

    def page_groups(self) -> None:
        query_text = (self.query.get("q", [""])[0] or "").strip()[:LIMITS["search"]]
        lang_filter = (self.query.get("lang", [""])[0] or "").strip().lower()[:10]
        city_filter = (self.query.get("city", [""])[0] or "").strip()[:60]
        kind_filter = (self.query.get("kind", [""])[0] or "").strip().lower()
        if kind_filter not in ("community", "campus"):
            kind_filter = ""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            like = like_pattern(query_text)
            groups = conn.execute(
                """
                SELECT g.*,
                       (SELECT COUNT(*) FROM group_members gm
                        WHERE gm.group_id = g.id) AS member_count,
                       (SELECT COUNT(*) FROM posts p WHERE p.group_id = g.id)
                           AS post_count,
                       (SELECT COUNT(*) FROM posts p WHERE p.group_id = g.id
                         AND substr(p.created_at, 1, 10) >= date('now', '-30 days'))
                           AS recent_posts,
                       EXISTS(SELECT 1 FROM group_members gm
                              WHERE gm.group_id = g.id AND gm.user_id = ?)
                           AS is_member
                FROM groups g JOIN users gu ON gu.id = g.owner_id
                WHERE (g.privacy = 'public' OR EXISTS(
                        SELECT 1 FROM group_members gm2
                        WHERE gm2.group_id = g.id AND gm2.user_id = ?))
                  AND ((gu.age_band = '18+') = (? = 1)
                       OR EXISTS(SELECT 1 FROM group_members gm3
                                 WHERE gm3.group_id = g.id
                                   AND gm3.user_id = ?))
                  AND (? = '' OR g.name LIKE ? ESCAPE '\\' OR g.description LIKE ? ESCAPE '\\'
                       OR g.slug LIKE ? ESCAPE '\\')
                  AND (? = '' OR g.language = ?)
                  AND (? = '' OR ulower(g.city) = ulower(?))
                  AND (? = '' OR g.kind = ?)
                ORDER BY (recent_posts * 3 + post_count * 0.1
                          + member_count * 0.05) DESC, g.created_at ASC
                LIMIT 100
                """,
                (viewer["id"] if viewer else 0,
                 viewer["id"] if viewer else 0,
                 1 if (viewer is None or viewer["age_band"] == "18+") else 0,
                 viewer["id"] if viewer else 0,
                 query_text, like, like, like,
                 lang_filter, lang_filter, city_filter, city_filter,
                 kind_filter, kind_filter),
            ).fetchall()
        items = []
        for group in groups:
            members = group["member_count"]
            items.append(f"""
            <div class="person">
              <span class="avatar" aria-hidden="true">{icon('users')}</span>
              <div class="person-meta">
                <a class="author-name" href="/groups/{quote(group["slug"])}">{esc(group["name"])}</a>
                <span class="muted">/{esc(group["slug"])} ·
                  {members} {plural_uk(members, ("учасник", "учасники", "учасників"))} ·
                  {group["post_count"]} {plural_uk(group["post_count"], ("допис", "дописи", "дописів"))}
                  {"· ви учасник" if group["is_member"] else ""}
                  {f' · {icon("globe")} {esc(group["language"])}' if group["language"] else ""}
                  {f' · {icon("pin")} {esc(group["city"])}' if group["city"] else ""}
                  {f' · {esc(group["category"])}' if group["category"] else ""}
                  {f' · {icon("cap")} кампус' if group["kind"] == 'campus' else ''}</span>
                {f'<p class="person-bio">{esc(group["description"])}</p>' if group["description"] else ""}
              </div>
            </div>""")
        listing = "".join(items) or (
            '<p class="muted">Спільнот ще немає. Створіть першу!</p>'
            if not query_text else
            '<p class="muted">Нічого не знайдено за цим запитом.</p>')
        create_form = ""
        if viewer is not None:
            create_form = f"""
        <details class="create-community" id="new-community">
          <summary>{icon('plus')} {self._p('Створити спільноту')}</summary>
          <form method="post" action="/groups" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <label>Назва
              <input type="text" name="name" maxlength="{LIMITS["group_name"]}" required
                     placeholder="Наприклад: Український стріт-стайл">
            </label>
            <label>Адреса <span class="muted">(необов'язково, латиниця й дефіси)</span>
              <input type="text" name="slug" maxlength="40"
                     pattern="[a-z0-9][a-z0-9-]{{2,39}}"
                     placeholder="street-style-ua">
            </label>
            <label>Опис
              <textarea name="description" rows="2"
                        maxlength="{LIMITS["group_description"]}"></textarea>
            </label>
            <label>Мова <span class="muted">(код, наприклад uk)</span>
              <input type="text" name="language" maxlength="10"></label>
            <label>Місто <input type="text" name="city" maxlength="60"></label>
            <label>Категорія <input type="text" name="category" maxlength="40"
              placeholder="стиль, танці, місто…"></label>
            <label>Приватність <select name="privacy">
              <option value="public">Публічна</option>
              <option value="private">Приватна</option>
            </select></label>
            <label>Тип <select name="kind">
              <option value="community">Спільнота</option>
              <option value="campus">Кампус університету</option>
            </select></label>
            <p class="muted">Кампус — сцена всередині відкритої мережі.
            Не публікуйте адреси гуртожитків і розклади.</p>
            <button type="submit" class="btn btn-primary">{self._p('Створити')}</button>
          </form>
        </details>"""
        content = f"""
        <h1>{self._p('Спільноти')}</h1>
        <form method="get" action="/groups" class="search-form" role="search">
          <input type="search" name="q" enterkeyhint="search" value="{esc(query_text)}"
                 maxlength="{LIMITS["search"]}" placeholder="Пошук спільнот"
                 aria-label="Пошук спільнот">
          <button type="submit" class="btn btn-primary" aria-label="{self._p('Знайти')}">{icon('search')}</button>
          <details class="group-filters"{" open" if lang_filter or city_filter else ""}>
            <summary>{self._p('Мова')} · {self._p('Місто')}</summary>
            <div>
              <label>{self._p('Мова')}<input type="text" name="lang" value="{esc(lang_filter)}" maxlength="10"
                     placeholder="uk" aria-label="Мова спільноти"></label>
              <label>{self._p('Місто')}<input type="text" name="city" value="{esc(city_filter)}" maxlength="60"
                     placeholder="{self._p('Місто')}" aria-label="Місто спільноти"></label>
              <button type="submit" class="btn btn-secondary">{self._p('Знайти')}</button>
              <a class="btn" href="/groups">{self._p('Скинути')}</a>
            </div>
          </details>
        </form>
        <section class="card people-list">{listing}</section>
        {create_form}"""
        self._send_html(self._page("Спільноти", content, viewer))

    def page_group(self, slug: str) -> None:
        page = self._page_number()
        per_page = 20
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            group = self._group_row(conn, slug, viewer["id"] if viewer else None)
            if group is None:
                return self._error("Спільноту не знайдено.", HTTPStatus.NOT_FOUND)
            owner_adult = group["owner_age_band"] == "18+"
            viewer_adult = viewer is not None and viewer["age_band"] == "18+"
            viewer_minor = viewer is not None and not viewer_adult
            if (not owner_adult and not viewer_minor) or \
                    (owner_adult and viewer_minor):
                return self._error("Спільноту не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            if group["privacy"] == "private" and not group["my_role"]:
                requested = False
                if viewer is not None:
                    requested = conn.execute(
                        "SELECT 1 FROM group_join_requests"
                        " WHERE group_id = ? AND user_id = ?",
                        (group["id"], viewer["id"])).fetchone() is not None
                join_block = ""
                if viewer is not None:
                    join_block = (
                        '<p class="muted">Запит на вступ надіслано.</p>'
                        if requested else f"""
                        <form method="post" action="/groups/{quote(slug)}/join">
                          <input type="hidden" name="csrf_token"
                                 value="{esc(viewer['csrf_token'])}">
                          <button type="submit" class="btn btn-primary">
                            Запросити вступ</button>
                        </form>""")
                content = f"""
                <section class="card profile-card">
                  <span class="avatar avatar-lg" aria-hidden="true">{icon('lock')}</span>
                  <h1>{esc(group['name'])}</h1>
                  <p class="muted">Приватна спільнота ·
                    {group['member_count']} учасників</p>
                  {f"<p>{esc(group['description'])}</p>" if group['description'] else ''}
                  {f"<h2>{self._p('Правила')}</h2><p>{esc(group['rules'])}</p>" if group['rules'] else ''}
                  {join_block}
                </section>"""
                return self._send_html(
                    self._page(group["name"], content, viewer))
            posts, comments = self._fetch_posts(
                conn, viewer["id"] if viewer else None,
                limit=per_page + 1, offset=(page - 1) * per_page,
                group_id=group["id"])
            vis_sql, vis_params = self._people_visibility(viewer)
            members = conn.execute(
                f"""
                SELECT u.username, u.display_name, u.avatar_config, gm.role
                FROM group_members gm JOIN users u ON u.id = gm.user_id
                WHERE gm.group_id = ? AND {vis_sql}
                ORDER BY gm.role = 'owner' DESC, gm.joined_at ASC
                LIMIT 50
                """, (group["id"],) + vis_params).fetchall()
            channels = conn.execute(
                "SELECT c.*, (SELECT COUNT(*) FROM channel_messages cm"
                " WHERE cm.channel_id = c.id) AS message_count"
                " FROM group_channels c WHERE c.group_id = ?"
                " ORDER BY c.id ASC LIMIT 100", (group["id"],)).fetchall()
            viewer_id = viewer["id"] if viewer else 0
            self._finalize_due_contests(conn)
            events = [] if not group["my_role"] else conn.execute(
                """
                SELECT e.*,
                       (SELECT COUNT(*) FROM event_rsvps r
                        WHERE r.event_id = e.id) AS rsvp_count,
                       EXISTS(SELECT 1 FROM event_rsvps r
                              WHERE r.event_id = e.id AND r.user_id = ?)
                           AS i_rsvp
                FROM group_events e WHERE e.group_id = ?
                ORDER BY e.starts_at ASC LIMIT 20
                """, (viewer_id, group["id"])).fetchall()
            entries_by_event: dict[int, list] = {}
            if events:
                event_ids = [e["id"] for e in events]
                ph = ",".join("?" for _ in event_ids)
                for row in conn.execute(
                        f"""
                        SELECT ce.*, u.username, u.display_name,
                               (SELECT COUNT(*) FROM contest_votes v
                                WHERE v.entry_id = ce.id) AS vote_count,
                               EXISTS(SELECT 1 FROM contest_votes v
                                      WHERE v.entry_id = ce.id AND v.user_id = ?)
                                   AS i_voted
                        FROM contest_entries ce
                        JOIN users u ON u.id = ce.user_id
                        WHERE ce.event_id IN ({ph})
                        ORDER BY vote_count DESC, ce.id ASC
                        """, [viewer_id] + event_ids).fetchall():
                    # Стеля 50 на подію, як у «Битви образів»: запит
                    # іде за голосами, тож лишаються найсильніші роботи,
                    # а сторінка спільноти не росте безмежно.
                    bucket = entries_by_event.setdefault(row["event_id"], [])
                    if len(bucket) < 50:
                        bucket.append(row)
        has_next = len(posts) > per_page
        posts = posts[:per_page]
        my_role = group["my_role"]
        if viewer is None:
            membership = '<a class="btn btn-primary" href="/login">Увійти, щоб долучитися</a>'
        elif my_role == "owner":
            membership = f"""
            <span class="chip selected">Ви власник спільноти</span>
            <form method="post" action="/groups/{quote(slug)}/delete"
                  class="inline-form"
                  data-confirm="Видалити спільноту? Дописи учасників лишаться у стрічці.">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-secondary">{self._p('Видалити спільноту')}</button>
            </form>"""
        elif my_role == "member":
            membership = f"""
            <form method="post" action="/groups/{quote(slug)}/leave" class="inline-form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-secondary">{self._p('Покинути спільноту')}</button>
            </form>"""
        else:
            membership = f"""
            <form method="post" action="/groups/{quote(slug)}/join" class="inline-form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-primary">{self._p('Долучитися')}</button>
            </form>"""
        composer = ""
        if viewer is not None and my_role:
            composer = f"""
            <section class="card composer">
              <form method="post" action="/posts" class="composer-form"
                    enctype="multipart/form-data">
                <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                <input type="hidden" name="group_slug" value="{esc(slug)}">
                <textarea name="body" rows="3" maxlength="{LIMITS["post"]}"
                          placeholder="Допис у спільноті «{esc(group["name"])}»…"
                          aria-label="Текст допису"></textarea>
                <div class="composer-actions">
                  <label class="btn btn-secondary file-btn">Фото/відео
                    <input type="file" name="image"
                           accept="image/png,image/jpeg,image/gif,image/webp,video/mp4,video/webm">
                  </label>
                  <button type="submit" class="btn btn-primary">{self._p('Опублікувати')}</button>
                </div>
              </form>
            </section>"""
        report_group = ""
        if viewer is not None and group["owner_id"] != viewer["id"]:
            report_group = self._report_form(
                viewer, "group", group["id"], "Поскаржитися на спільноту")
        member_items = "".join(
            f'<div class="person">{self._mini_avatar(m, "avatar-mini-sm")}'
            f'<div class="person-meta"><a class="author-name" '
            f'href="/profile/{quote(m["username"])}">{esc(m["display_name"])}</a> '
            f'<span class="muted">@{esc(m["username"])}'
            f'{" · власник" if m["role"] == "owner" else ""}</span></div></div>'
            for m in members)
        cards = "".join(self._post_card(p, comments[p["id"]], viewer)
                        for p in posts)
        if not cards:
            cards = ('<section class="card empty"><p>У спільноті ще немає '
                     'дописів.</p></section>')
        pager = '<nav class="pager" aria-label="Сторінки">'
        if page > 1:
            pager += f'<a class="btn btn-secondary" href="/groups/{quote(slug)}?page={page - 1}">← Новіші</a>'
        if has_next:
            pager += f'<a class="btn btn-secondary" data-infinite-next href="/groups/{quote(slug)}?page={page + 1}">Старіші →</a>'
        pager += "</nav>"
        event_items = []
        for event in events:
            kind_label = ("Турнір образів" if event["kind"] == "contest"
                          else "Подія")
            actions = ""
            if viewer is not None and my_role:
                actions += f"""
                <form method="post" action="/events/{event["id"]}/rsvp" class="inline-form">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="btn btn-secondary">
                    {"✓ Ви йдете" if event["i_rsvp"] else "Я йду"}</button>
                </form>"""
                if event["kind"] == "contest":
                    actions += f"""
                <form method="post" action="/events/{event["id"]}/enter" class="inline-form">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="btn btn-primary">{self._p('Подати свій образ')}</button>
                </form>"""
            entries_html = ""
            for entry in entries_by_event.get(event["id"], []):
                try:
                    entry_config = json.loads(entry["avatar_config"])
                except (ValueError, TypeError):
                    entry_config = DEFAULT_AVATAR
                vote_form = ""
                if viewer is not None and viewer["id"] != entry["user_id"]:
                    vote_form = f"""
                    <form method="post" action="/contest-entries/{entry["id"]}/vote" class="inline-form">
                      <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                      <button type="submit" class="btn btn-secondary"
                        aria-pressed="{"true" if entry["i_voted"] else "false"}"
                        aria-label="{self._p('Голос за образ')} @{esc(entry["username"])}">
                        {icon("heart", "icon liked" if entry["i_voted"] else "icon")} {entry["vote_count"]}</button>
                    </form>"""
                else:
                    vote_form = f'<span class="muted">{icon("heart")} {entry["vote_count"]}</span>'
                entries_html += f"""
                <div class="contest-entry">
                  <canvas class="avatar-mini" width="96" height="96"
                          data-avatar-mini="{esc(json.dumps(entry_config))}"
                          aria-hidden="true"></canvas>
                  <a class="author-name" href="/profile/{quote(entry["username"])}">{esc(entry["display_name"])}</a>
                  {vote_form}
                </div>"""
            winner_html = ""
            if event["status"] == "finished":
                winner_entry = next(
                    (e for e in entries_by_event.get(event["id"], [])
                     if e["id"] == event["winner_entry_id"]), None)
                winner_html = (
                    f'<p>{icon("trophy")} Переможець: <strong>'
                    f'{esc(winner_entry["display_name"])}</strong> '
                    f'(@{esc(winner_entry["username"])}) — '
                    f'{winner_entry["vote_count"]} голосів. '
                    f'Нагорода: нагородний ящик.</p>'
                    if winner_entry else
                    '<p class="muted">Турнір завершено без учасників.</p>')
            event_items.append(f"""
            <article class="event-card">
              <h3>{kind_label}: {esc(event["title"])}</h3>
              {winner_html}
              <p class="muted">{esc(format_datetime(event["starts_at"]))} ·
                {event["rsvp_count"]} {plural_uk(event["rsvp_count"], ("учасник", "учасники", "учасників"))}</p>
              {f'<p>{esc(event["description"])}</p>' if event["description"] else ""}
              <div class="profile-actions">{actions}</div>
              {f'<div class="contest-entries">{entries_html}</div>' if entries_html else ""}
            </article>""")
        create_event = ""
        if viewer is not None and my_role:
            create_event = f"""
          <details>
            <summary>{self._p('Створити подію або турнір образів')}</summary>
            <form method="post" action="/groups/{quote(slug)}/events" class="form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <label>Тип
                <select name="kind">
                  <option value="meetup">Подія / зустріч</option>
                  <option value="contest">Турнір образів</option>
                </select>
              </label>
              <label>Назва
                <input type="text" name="title" maxlength="80" required>
              </label>
              <label>Опис
                <textarea name="description" rows="2" maxlength="300"></textarea>
              </label>
              <label>Дата й час
                <input type="datetime-local" name="starts_at" required>
              </label>
              <button type="submit" class="btn btn-primary">{self._p('Створити')}</button>
            </form>
          </details>"""
        events_section = f"""
        <section class="card">
          <h2>{self._p('Події та турніри')}</h2>
          {''.join(event_items) or '<p class="muted">Подій ще немає.</p>'}
          {create_event}
        </section>"""
        members_count = group["member_count"]
        staff_section = ""
        if viewer is not None and my_role in ("owner", "moderator"):
            with connect(self.db_path) as conn:
                requests = conn.execute(
                    "SELECT u.id, u.username, u.display_name"
                    " FROM group_join_requests r"
                    " JOIN users u ON u.id = r.user_id"
                    " WHERE r.group_id = ? ORDER BY r.created_at LIMIT 100",
                    (group["id"],)).fetchall()
            request_items = "".join(f"""
              <p>{esc(r['display_name'])} (@{esc(r['username'])})
                <form method="post" class="inline-form"
                      action="/groups/{quote(slug)}/requests/{r['id']}/approve">
                  <input type="hidden" name="csrf_token"
                         value="{esc(viewer['csrf_token'])}">
                  <button type="submit" class="btn btn-primary">{self._p('Схвалити')}</button>
                </form>
                <form method="post" class="inline-form"
                      action="/groups/{quote(slug)}/requests/{r['id']}/reject">
                  <input type="hidden" name="csrf_token"
                         value="{esc(viewer['csrf_token'])}">
                  <button type="submit" class="btn btn-secondary">{self._p('Відхилити')}</button>
                </form></p>""" for r in requests)
            settings_form = ""
            if my_role == "owner":
                settings_form = f"""
              <form method="post" action="/groups/{quote(slug)}/settings"
                    class="form">
                <input type="hidden" name="csrf_token"
                       value="{esc(viewer['csrf_token'])}">
                <label>Приватність
                  <select name="privacy">
                    <option value="public"
                      {'selected' if group['privacy'] == 'public' else ''}>
                      Публічна</option>
                    <option value="private"
                      {'selected' if group['privacy'] == 'private' else ''}>
                      Приватна (вступ за схваленням)</option>
                  </select></label>
                <label>Опис
                  <textarea name="description" rows="2" maxlength="300">
{esc(group['description'])}</textarea></label>
                <label>Правила спільноти
                  <textarea name="rules" rows="3" maxlength="1000"
                    placeholder="Що тут прийнято, а що ні">
{esc(group['rules'])}</textarea></label>
                <button type="submit" class="btn btn-primary">
                  Зберегти налаштування</button>
              </form>"""
            staff_section = f"""
            <section class="card">
              <h2>{self._p('Керування спільнотою')}</h2>
              {request_items or '<p class="muted">Запитів на вступ немає.</p>'}
              {settings_form}
            </section>"""
        scene = "".join(
            f'<a class="scene-person" href="/profile/{quote(m["username"])}">'
            f'{self._mini_avatar(m)}<span>{esc(m["display_name"])}</span></a>'
            for m in members[:12])
        channel_items = "".join(
            f'<li><a href="/groups/{quote(slug)}/channels/{c["id"]}">'
            f'# {esc(c["name"])}</a> <span class="muted">'
            f'{esc(c["kind"])} · {c["message_count"]}</span></li>'
            for c in channels)
        channel_form = ""
        if viewer is not None and my_role in ("owner", "moderator"):
            channel_form = f"""
            <form method="post" action="/groups/{quote(slug)}/channels" class="form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <label>Новий канал <input name="name" maxlength="60" required></label>
              <label>Тип <select name="kind">
                <option value="chat">Розмова</option>
                <option value="announce">Оголошення</option>
                <option value="looks">Образи</option></select></label>
              <label>Ціна доступу, монет (0 — безкоштовно; власник отримає
                90%, платформа 10%) <input type="number" name="price_coins"
                min="0" max="100000" value="0"></label>
              <button type="submit" class="btn btn-secondary" data-testid="channel-create">{self._p('Створити канал')}</button>
            </form>"""
        channels_section = f"""
        <section class="card"><h2>{self._p('Сцена спільноти')}</h2>
          <div class="community-scene">{scene}</div>
          <h2>{self._p('Канали')}</h2><ul class="channel-list">{channel_items or '<li class="muted">Каналів ще немає.</li>'}</ul>
          {channel_form}</section>"""
        with connect(self.db_path) as conn:
            drops = conn.execute(
                "SELECT * FROM limited_editions WHERE group_id = ?"
                " ORDER BY id DESC LIMIT 20", (group["id"],)).fetchall()
        drop_items = "".join(
            f'<div class="person"><div class="person-meta">'
            f'<strong>{esc(d["title"])}</strong> '
            f'<span class="muted">тираж {d["minted"]}/{d["edition_size"]} · '
            f'{icon("coin", "icon coin-inline")} {d["price_coins"]} · спільноті '
            f'{d["community_share_percent"]}%</span></div>'
            + (f'<form method="post" action="/marketplace/editions/{d["id"]}/buy">'
               f'<input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<input type="hidden" name="idem" '
               f'value="{secrets.token_urlsafe(12)}">'
               f'<button class="btn btn-primary" type="submit">{self._p('Купити')}</button></form>'
               if viewer is not None and group["my_role"] else "")
            + "</div>" for d in drops)
        drops_section = (f'<section class="card"><h2>{self._p('Дропи спільноти')}</h2>'
                         f'{drop_items}</section>') if drops else ""
        rules_section = ""
        if group["rules"]:
            rules_section = f"""
            <section class="card"><h2>{self._p('Правила спільноти')}</h2>
              <p>{esc(group['rules'])}</p></section>"""
        content = f"""
        <section class="card profile-card">
          <span class="avatar avatar-lg" aria-hidden="true">{icon('users')}</span>
          <h1>{esc(group["name"])}</h1>
          <p class="muted">/{esc(group["slug"])} ·
            {members_count} {plural_uk(members_count, ("учасник", "учасники", "учасників"))} ·
            власник: <a href="/profile/{quote(group["owner_username"])}">{esc(group["owner_name"])}</a></p>
          {f'<p>{esc(group["description"])}</p>' if group["description"] else ""}
          <div class="profile-actions">{membership}</div>
        </section>
        {channels_section}
        {drops_section}
        {rules_section}
        {staff_section}
        {composer}
        {events_section}
        {cards}
        {pager}
        <section class="card">
          <h2>{self._p('Учасники')}</h2>
          <div class="people-list">{member_items}</div>
          {report_group}
        </section>"""
        self._send_html(self._page(group["name"], content, viewer))

    def page_group_channel(self, slug: str, channel_id: int) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            group = self._group_row(conn, slug, viewer["id"])
            if group is None or (group["privacy"] == "private"
                                 and not group["my_role"]):
                return self._error("Спільноту не знайдено.", HTTPStatus.NOT_FOUND)
            channel = conn.execute(
                "SELECT * FROM group_channels WHERE id = ? AND group_id = ?",
                (channel_id, group["id"])).fetchone()
            if channel is None:
                return self._error("Канал не знайдено.", HTTPStatus.NOT_FOUND)
            if not group["my_role"]:
                return self._error("Канал доступний лише учасникам спільноти.",
                                   HTTPStatus.FORBIDDEN)
            has_access = (
                not channel["price_coins"]
                or group["my_role"] in ("owner", "moderator")
                or conn.execute(
                    "SELECT 1 FROM channel_access WHERE channel_id = ?"
                    " AND user_id = ?",
                    (channel_id, viewer["id"])).fetchone() is not None)
            if not has_access:
                price = channel["price_coins"]
                owner_share = recipient_split(price, 10)[0]
                content = f"""
                <p><a href="/groups/{quote(slug)}">← {esc(group["name"])}</a></p>
                <h1># {esc(channel["name"])}</h1>
                <section class="card">
                  <p>Платний канал спільноти: <strong>{icon("coin", "icon coin-inline")} {price}</strong>.
                  Власник спільноти отримає {owner_share} монет (90%),
                  платформа — {price - owner_share} (10%). Доступ
                  постійний, без підписки й автопродовження.</p>
                  <form method="post"
                    action="/groups/{quote(slug)}/channels/{channel_id}/buy">
                    <input type="hidden" name="csrf_token"
                      value="{esc(viewer["csrf_token"])}">
                    <button class="btn btn-primary" type="submit">
                      Купити доступ за {price} монет</button>
                  </form>
                </section>"""
                return self._send_html(
                    self._page(channel["name"], content, viewer))
            # Найновіші 100 у хронологічному порядку — той самий
            # підзапит, що й у DM: прямий ASC LIMIT 100 назавжди
            # заморожував канал на першій сотні повідомлень.
            messages = conn.execute(
                "SELECT cm.*, u.username, u.display_name, u.avatar_config"
                " FROM (SELECT * FROM channel_messages"
                "       WHERE channel_id = ?"
                "       ORDER BY id DESC LIMIT 100) cm"
                " JOIN users u ON u.id = cm.author_id"
                " ORDER BY cm.id ASC",
                (channel_id,)).fetchall()
            active_call = conn.execute(
                "SELECT r.id, COUNT(p.user_id) AS participants"
                " FROM group_call_rooms r"
                " LEFT JOIN group_call_participants p"
                "  ON p.room_id = r.id AND p.left_at IS NULL"
                "  AND p.kicked_at IS NULL"
                " WHERE r.channel_id = ? AND r.status = 'active'"
                " GROUP BY r.id", (channel_id,)).fetchone()
        items = "".join(
            f'<div class="person">{self._mini_avatar(m, "avatar-mini-sm")}'
            f'<div><strong>{esc(m["display_name"])}</strong> '
            f'<span class="muted">@{esc(m["username"])}</span>'
            f'<p>{esc(m["body"])}</p></div></div>' for m in messages)
        form = ""
        if group["my_role"] and (channel["kind"] != "announce"
                                 or group["my_role"] in ("owner", "moderator")):
            form = f"""
            <form method="post" action="/groups/{quote(slug)}/channels/{channel_id}/messages" class="form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <label>Повідомлення <textarea name="body" maxlength="1000" required></textarea></label>
              <button type="submit" class="btn btn-primary" data-testid="channel-send">{self._p('Надіслати')}</button>
            </form>"""
        call_section = ""
        if group["my_role"]:
            call_label = (
                f"{icon('phone')} {self._p('Долучитися до дзвінка · ')}"
                f'{active_call["participants"]}/8'
                if active_call else self._p("Груповий дзвінок каналу"))
            call_section = f"""
            <section class="card">
              <h2>{self._p('Груповий дзвінок')}</h2>
              <p class="muted">{self._p('Голос, відео або аватар-режим для всіх учасників. Камера й мікрофон — лише після вашого дотику.')}</p>
              <a class="btn btn-primary" data-testid="group-call-open"
                 href="/groups/{quote(slug)}/channels/{channel_id}/call">
                 {call_label}</a>
            </section>"""
        content = (f'<p><a href="/groups/{quote(slug)}">← {esc(group["name"])}</a></p>'
                   f'<h1># {esc(channel["name"])}</h1>{call_section}'
                   f'<section class="card" aria-live="polite">{items or "<p class=muted>Тихо поки.</p>"}</section>{form}')
        self._send_html(self._page(channel["name"], content, viewer))

    def action_create_channel(self, slug: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        group = self._group_row(conn, slug, user["id"])
        if group is None or group["my_role"] not in ("owner", "moderator"):
            conn.close()
            return self._error("Канали створюють власник і модератори.",
                               HTTPStatus.FORBIDDEN)
        name = str(data.get("name") or "").strip()[:60]
        kind = str(data.get("kind") or "chat")
        if not name or kind not in ("chat", "announce", "looks"):
            conn.close()
            return self._error("Вкажіть назву й тип каналу.", HTTPStatus.BAD_REQUEST)
        try:
            price = min(100000, max(0, int(data.get("price_coins") or 0)))
        except (TypeError, ValueError):
            price = 0
        if price and user["age_band"] != "18+":
            conn.close()
            return self._error("Платні канали створюють лише дорослі.",
                               HTTPStatus.FORBIDDEN)
        with conn:
            cur = conn.execute(
                "INSERT INTO group_channels (group_id, name, kind, created_by,"
                " price_coins, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (group["id"], name, kind, user["id"], price, now_iso()))
            channel_id = cur.lastrowid
        if self._wants_json():
            conn.close()
            return self._send_json({"ok": True, "id": channel_id,
                                    "price_coins": price},
                                   HTTPStatus.CREATED)
        conn.close()
        self._back(f"/groups/{quote(slug)}")

    def action_buy_channel(self, slug: str, channel_id: int) -> None:
        """Платний канал спільноти (№69): 90% власнику, 10% платформі."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        group = self._group_row(conn, slug, user["id"])
        channel = None
        if group is not None:
            channel = conn.execute(
                "SELECT * FROM group_channels WHERE id = ? AND group_id = ?",
                (channel_id, group["id"])).fetchone()
        if group is None or channel is None or not channel["price_coins"] \
                or not group["my_role"]:
            conn.close()
            return self._error("Платний канал не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if group["owner_id"] == user["id"]:
            conn.close()
            return self._error("Власник уже має доступ до свого каналу.",
                               HTTPStatus.BAD_REQUEST)
        if self._block_between(conn, user["id"], group["owner_id"]):
            conn.close()
            return self._error("Канал недоступний.", HTTPStatus.FORBIDDEN)
        price = channel["price_coins"]
        try:
            with immediate(conn):
                conn.execute(
                    "INSERT INTO channel_access (channel_id, user_id,"
                    " price_coins, created_at) VALUES (?, ?, ?, ?)",
                    (channel_id, user["id"], price, now_iso()))
                owner_share, platform_share = pay_split(
                    conn, user["id"], group["owner_id"], price,
                    "community_channel", channel_id,
                    pricing.COMMISSIONS["community_channel_percent"])
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error("Не вистачає монет або доступ уже куплено.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "price": price,
                             "owner_share": owner_share,
                             "platform_share": platform_share})
        else:
            self._redirect(f"/groups/{quote(slug)}/channels/{channel_id}")

    def action_buy_event_ticket(self, event_id: int) -> None:
        """Квиток на подію міста (№69): 90% організатору, 10% платформі."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        event = conn.execute(
            "SELECT * FROM city_events WHERE id = ? AND status = 'open'"
            " AND starts_at > ?", (event_id, now_iso())).fetchone()
        if event is None or not event["price_coins"]:
            conn.close()
            return self._error("Платну подію не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if event["organizer_id"] == user["id"]:
            conn.close()
            return self._error("Організатор не купує квиток на власну подію.",
                               HTTPStatus.BAD_REQUEST)
        if self._block_between(conn, user["id"], event["organizer_id"]):
            conn.close()
            return self._error("Подія недоступна.", HTTPStatus.FORBIDDEN)
        price = event["price_coins"]
        try:
            with immediate(conn):
                conn.execute(
                    "INSERT INTO event_tickets (event_id, user_id,"
                    " price_coins, created_at) VALUES (?, ?, ?, ?)",
                    (event_id, user["id"], price, now_iso()))
                organizer_share, platform_share = pay_split(
                    conn, user["id"], event["organizer_id"], price,
                    "event_ticket", event_id,
                    pricing.COMMISSIONS["event_ticket_percent"])
                conn.execute(
                    "INSERT OR IGNORE INTO city_event_rsvps"
                    " (event_id, user_id, created_at) VALUES (?, ?, ?)",
                    (event_id, user["id"], now_iso()))
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error("Не вистачає монет або квиток уже куплено.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "price": price,
                             "organizer_share": organizer_share,
                             "platform_share": platform_share})
        else:
            self._redirect(f"/city?city={quote(event['city'])}")

    def action_channel_message(self, slug: str, channel_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        group = self._group_row(conn, slug, user["id"])
        channel = None
        if group is not None:
            channel = conn.execute(
                "SELECT * FROM group_channels WHERE id = ? AND group_id = ?",
                (channel_id, group["id"])).fetchone()
        if group is None or channel is None or not group["my_role"]:
            conn.close()
            return self._error("Канал недоступний.", HTTPStatus.FORBIDDEN)
        owner_age = conn.execute(
            "SELECT age_band FROM users WHERE id = ?",
            (group["owner_id"],)).fetchone()
        if owner_age is not None and (owner_age["age_band"] == "18+") != \
                (user["age_band"] == "18+"):
            conn.close()
            return self._error(
                "Спільноти дорослих і неповнолітніх розділені.",
                HTTPStatus.FORBIDDEN)
        if channel["price_coins"] and group["my_role"] not in (
                "owner", "moderator") and conn.execute(
                "SELECT 1 FROM channel_access WHERE channel_id = ?"
                " AND user_id = ?", (channel_id, user["id"])).fetchone() is None:
            conn.close()
            return self._error("Спочатку купіть доступ до каналу.",
                               HTTPStatus.FORBIDDEN)
        if channel["kind"] == "announce" and group["my_role"] not in (
                "owner", "moderator"):
            conn.close()
            return self._error("Оголошення пишуть власник і модератори.",
                               HTTPStatus.FORBIDDEN)
        body = str(data.get("body") or "").strip()[:1000]
        if not body:
            conn.close()
            return self._error("Повідомлення порожнє.", HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "INSERT INTO channel_messages (channel_id, author_id, body,"
                " created_at) VALUES (?, ?, ?, ?)",
                (channel_id, user["id"], body, now_iso()))
        conn.close()
        self._back(f"/groups/{quote(slug)}/channels/{channel_id}")

    def _profile_full_visible(self, conn, viewer, profile) -> bool:
        """Повний профіль: свій, публічний 18+, публічний одноліток
        або підписник приватного дорослого. Решті — мінімальна картка
        без bio/гардероба/подарунків (аудит audit-sec2 P0)."""
        if viewer is not None and viewer["id"] == profile["id"]:
            return True
        if self._block_between(conn, viewer["id"] if viewer else 0,
                               profile["id"]):
            return False
        if not profile["is_private"] and profile["age_band"] == "18+":
            return True
        if viewer is None:
            return False
        if (not profile["is_private"] and viewer["age_band"] != "18+"
                and profile["age_band"] != "18+"):
            return True
        if profile["age_band"] == "18+" and conn.execute(
                "SELECT 1 FROM follows WHERE follower_id = ?"
                " AND following_id = ?",
                (viewer["id"], profile["id"])).fetchone():
            return True
        return False

    def page_my_profile(self) -> None:
        with connect(self.db_path) as conn:
            user = self.current_user(conn)
        tab = self.query.get("tab", [""])[0]
        fragment = {"studio": "#studio", "world": "#world-room", "wardrobe": "#wardrobe"}.get(tab, "")
        if tab == "wardrobe":
            piece = self.query.get("piece", [""])[0]
            outfit = self.query.get("runway", [""])[0]
            if re.fullmatch(r"[a-z0-9_]{1,48}", piece):
                fragment = "#piece=" + piece
                if runway.look_for(piece, outfit):
                    fragment += "&runway=" + outfit
            elif outfit in {str(n+1) for n in range(len(runway.LOOKS))}:
                fragment = "#outfit=" + outfit
        if not user:
            return self._redirect("/login" + (fragment if tab == "wardrobe" else ""))
        look = self.query.get("look", [""])[0]
        if tab == "studio" and re.fullmatch(r"[1-9][0-9]?", look):
            number = model_studio.RETIRED_MODELS.get(int(look), int(look))
            if number in model_studio.ACTIVE_MODELS:
                fragment = f"?look={number}" + fragment
        self._redirect("/profile/" + quote(user["username"]) + fragment)

    def page_model(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            settings, revision = (model_studio.load(conn, viewer["id"]) if viewer
                                  else (model_studio.DEFAULT.copy(), 0))
            wardrobe = []
            if viewer and viewer["age_band"] == "18+" and not viewer["is_ai"]:
                wardrobe = [[field, value, "", True] for field, value in sorted(owned_items(conn, viewer["id"]))
                            if field in runway.SLOTS]
            if viewer and not revision:
                current_avatar = avatar_config_of(viewer)
                if current_avatar != DEFAULT_AVATAR:
                    settings = model_studio.initial(current_avatar)
        uk = self._language(viewer) == "uk"
        title = "3D-студія" if uk else "3D Studio"
        back = "/profile/" + quote(viewer["username"]) if viewer else "/"
        scan = viewer["id"] if viewer and viewer["age_band"]=="18+" and not viewer["is_ai"] else ""
        content = f"""
        <section id="portrait-editor" data-scan="{scan}" data-settings="{esc(json.dumps(settings))}"
                 data-wardrobe="{esc(json.dumps(wardrobe))}" data-revision="{revision}" data-back="{esc(back)}">
          <h1>{title}</h1>
          <noscript>Для перегляду 3D увімкніть JavaScript. <a href="/me?tab=wardrobe">{"Гардероб" if uk else "Wardrobe"}</a></noscript>
        </section>"""
        self._send_html(self._page(title, content, viewer, "portrait-page"),
                        extra_headers=[("Cache-Control", "private, no-store")])

    def action_model_save(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        try:
            revision, settings = data.get("revision"), data.get("settings")
            if (type(revision) is not int or revision < 0 or not model_studio.is_model(settings)):
                return self._error("Перевірте параметри моделі.", HTTPStatus.BAD_REQUEST)
            if ("features" in settings or "emotes" in settings) and (user["age_band"]!="18+" or user["is_ai"]):
                return self._error("Створення образу зі сканування доступне з 18 років.", HTTPStatus.FORBIDDEN)
            with immediate(conn):
                saved = model_studio.save(conn, user["id"], revision, settings)
            if not saved:
                return self._error("Модель змінилася в іншій вкладці. Оновіть сторінку.",
                                   HTTPStatus.CONFLICT)
            self._send_json({"ok": True, "revision": revision + 1})
        finally:
            conn.close()

    def page_profile(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            profile = conn.execute(
                """
                SELECT u.*,
                       u.follower_count AS follower_count,
                       (SELECT COUNT(*) FROM follows f WHERE f.follower_id = u.id)
                           AS following_count,
                       EXISTS(SELECT 1 FROM follows f
                              WHERE f.follower_id = ? AND f.following_id = u.id) AS is_following,
                       EXISTS(SELECT 1 FROM blocks b
                              WHERE b.blocker_id = ? AND b.blocked_id = u.id) AS i_blocked
                FROM users u WHERE u.username = ?
                """,
                (viewer["id"] if viewer else 0, viewer["id"] if viewer else 0,
                 username),
            ).fetchone()
            if profile is None:
                self._send_html(
                    self._page("Користувача не знайдено",
                               "<h1>Користувача не знайдено</h1>"
                               "<p><a href=\"/people\">Переглянути всіх людей</a></p>", viewer),
                    HTTPStatus.NOT_FOUND)
                return
            if not self._profile_full_visible(conn, viewer, profile):
                is_own_min = False
                content = f"""
        <section class="card profile-head">
          <div class="profile-meta">
            <h1>{esc(profile["display_name"])}{self._ai_badge(profile)}</h1>
            <p class="muted">@{esc(profile["username"])}</p>
            <p class="muted">{self._p('Приватний профіль')}</p>
          </div>
          <div class="profile-actions">
            {self._follow_button(viewer, profile, bool(profile["is_following"]))}
            {self._profile_safety_controls(viewer, profile, is_own_min)}
          </div>
        </section>"""
                self._send_html(self._page(
                    profile["display_name"], content, viewer))
                return
            posts, comments = self._fetch_posts(
                conn, viewer["id"] if viewer else None, author_id=profile["id"])
            badges = self._badges(conn, profile["id"])
            portrait, portrait_revision = model_studio.load(conn, profile["id"])
            is_own = viewer is not None and viewer["id"] == profile["id"]
            if is_own:
                # This payload is only present on the owner's own profile.
                inventory = owned_items(conn, viewer["id"])
                closet = {
                    "handle": profile["username"],
                    "outfit": avatar_config_of(profile),
                    "colors": GARMENT_COLORS,
                    "balance": coin_balance(conn, viewer["id"]),
                    "canPurchase": viewer["age_band"] == "18+" and not viewer["is_ai"],
                    "prices": {value: SHOP_PRICES.get(tier, 0) for key in ITEM_FIELDS
                               for value, tier in ITEM_RARITY[key].items()},
                    "lookNames": [look[0] for look in runway.LOOKS],
             
... 379338 bytes omitted ...
      "held-for-review",
                                 "Коментар утримано модерацією")
        with conn:
            cursor = conn.execute(
                "INSERT INTO comments (post_id, author_id, body, created_at)"
                " VALUES (?, ?, ?, ?)",
                (post_id, user["id"], body, now_iso()))
            self._notify(conn, post["author_id"], user["id"], "comment",
                         post_id=post_id)
            self._notify_mentions(conn, user["id"], body, post_id)
            response = {"data": {"id": cursor.lastrowid, "post_id": post_id}}
            self._api_store_idempotent(conn, user["id"], key, response)
        conn.close()
        self._send_json(response, HTTPStatus.CREATED)

    def api_v1_follow(self, username: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        target = conn.execute(
            "SELECT id, is_private, age_band FROM users"
            " WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
        if target is None or target["id"] == user["id"]:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Користувача не знайдено")
        blocked = conn.execute(
            "SELECT 1 FROM blocks WHERE (blocker_id = ? AND blocked_id = ?)"
            " OR (blocker_id = ? AND blocked_id = ?)",
            (user["id"], target["id"], target["id"], user["id"])).fetchone()
        if blocked:
            conn.close()
            return self._problem(HTTPStatus.FORBIDDEN, "blocked",
                                 "Підписка недоступна")
        existing = conn.execute(
            "SELECT 1 FROM follows WHERE follower_id = ?"
            " AND following_id = ?", (user["id"], target["id"])).fetchone()
        if not existing and (user["age_band"] == "18+") != \
                (target["age_band"] == "18+"):
            conn.close()
            return self._problem(HTTPStatus.FORBIDDEN, "age",
                                 "Підписка недоступна за віком")
        with conn:
            if existing:
                conn.execute(
                    "DELETE FROM follows WHERE follower_id = ?"
                    " AND following_id = ?", (user["id"], target["id"]))
                state = "unfollowed"
            elif target["is_private"] or target["age_band"] != "18+":
                conn.execute(
                    "INSERT OR IGNORE INTO follow_requests"
                    " (requester_id, target_id, created_at)"
                    " VALUES (?, ?, ?)",
                    (user["id"], target["id"], now_iso()))
                state = "requested"
            else:
                conn.execute(
                    "INSERT OR IGNORE INTO follows"
                    " (follower_id, following_id, created_at)"
                    " VALUES (?, ?, ?)",
                    (user["id"], target["id"], now_iso()))
                self._notify(conn, target["id"], user["id"], "follow")
                state = "following"
        conn.close()
        self._send_json({"data": {"username": username, "state": state}})

    def api_v1_notifications(self) -> None:
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
            cursor = self.query.get("cursor", [None])[0]
            before_id = int(cursor) if cursor else None
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-cursor",
                                 "Невірний курсор або limit")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            rows = conn.execute(
                "SELECT n.id, n.kind, n.post_id, n.created_at, n.read_at,"
                " u.username AS actor_username,"
                " u.display_name AS actor_display_name"
                " FROM notifications n JOIN users u ON u.id = n.actor_id"
                " WHERE n.user_id = ? AND (? IS NULL OR n.id < ?)"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = n.user_id AND b.blocked_id = n.actor_id)"
                "  OR (b.blocker_id = n.actor_id"
                "   AND b.blocked_id = n.user_id))"
                " ORDER BY n.id DESC LIMIT ?",
                (viewer["id"], before_id, before_id, limit + 1)).fetchall()
        has_more = len(rows) > limit
        rows = rows[:limit]
        self._send_json({
            "data": [{
                "id": r["id"], "kind": r["kind"], "post_id": r["post_id"],
                "created_at": r["created_at"],
                "read": r["read_at"] is not None,
                "actor": {"username": r["actor_username"],
                          "display_name": r["actor_display_name"]}}
                for r in rows],
            "next_cursor": str(rows[-1]["id"]) if has_more and rows else None,
        })

    def api_v1_search(self) -> None:
        query_text = (self.query.get("q", [""])[0] or "").strip()[:100]
        if not query_text:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-query",
                                 "Параметр q обовʼязковий")
        pattern = "%" + query_text.replace("\\", "\\\\") \
            .replace("%", "\\%").replace("_", "\\_") + "%"
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            users = conn.execute(
                "SELECT username, display_name, is_ai FROM users"
                " WHERE (ulower(username) LIKE ulower(?) ESCAPE '\\'"
                "  OR ulower(display_name) LIKE ulower(?) ESCAPE '\\')"
                " AND is_private = 0 AND age_band = '18+'"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = users.id)"
                "  OR (b.blocker_id = users.id AND b.blocked_id = ?))"
                " ORDER BY follower_count DESC LIMIT 10",
                (pattern, pattern, viewer["id"], viewer["id"])).fetchall()
            posts = conn.execute(
                "SELECT p.id, p.body, p.created_at, u.username"
                " FROM posts p JOIN users u ON u.id = p.author_id"
                " WHERE ulower(p.body) LIKE ulower(?) ESCAPE '\\'"
                " AND p.status = 'published' AND p.held = 0"
                " AND p.audience = 'public' AND u.is_private = 0"
                " AND p.group_id IS NULL"
                " AND ((u.age_band = '18+') = (? = '18+'))"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = u.id)"
                "  OR (b.blocker_id = u.id AND b.blocked_id = ?))"
                " ORDER BY p.id DESC LIMIT 10",
                (pattern, viewer["age_band"], viewer["id"],
                 viewer["id"])).fetchall()
        self._send_json({"data": {
            "users": [{"username": u["username"],
                       "display_name": u["display_name"],
                       "is_ai": bool(u["is_ai"])} for u in users],
            "posts": [{"id": p["id"], "body": p["body"],
                       "created_at": p["created_at"],
                       "author": {"username": p["username"]}}
                      for p in posts],
        }})

    # -- API v1 фази 2–3: конфіг, каталоги, гаманець, PUT/DELETE ----------

    def api_v1_config(self) -> None:
        """Публічний конфіг клієнта: ліміти й чесні шанси ящиків.

        Жодних внутрішніх деталей: лише те, що клієнт і так бачить
        в інтерфейсі (шанси ящиків публічні за правилами етики)."""
        self._send_json({"data": {
            "api_version": "v1",
            "crate_odds": CRATE_ODDS,
            "limits": {"post": LIMITS["post"],
                       "comment": LIMITS["comment"],
                       "message": LIMITS["message"]},
            "languages": len(i18n.LOCALES),
        }})

    def api_v1_catalog_avatar(self) -> None:
        """Каталог опцій аватара — єдине джерело дозволених значень.

        Умовний GET: каталог змінюється рідко, ETag економить трафік
        мобільних клієнтів (API_DESIGN §3.6)."""
        data = {field: [{"value": value, "label": label}
                        for value, label in options]
                for field, options in AVATAR_OPTIONS.items()}
        etag = '"' + hashlib.sha256(json.dumps(
            data, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:32] + '"'
        if (self.headers.get("If-None-Match") or "").strip() == etag:
            return self._send_bytes(b"", "application/json; charset=utf-8",
                                    HTTPStatus.NOT_MODIFIED,
                                    [("ETag", etag)])
        self._send_json({"data": data},
                        extra_headers=[("ETag", etag)])

    def api_v1_catalog_gifts(self) -> None:
        """Каталог подарунків із цінами — прозоро, без прихованих умов."""
        self._send_json({"data": [
            {"key": key, "label": item["label"],
             "label_en": item.get("label_en", item["label"]),
             "price": item["price"], "rarity": item["rarity"]}
            for key, item in GIFT_CATALOG.items()]})

    def api_v1_wallet(self) -> None:
        """Мій гаманець: баланс і курсорна історія власних транзакцій.

        Лише власні дані; жодних чужих балансів API не віддає."""
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
            cursor = self.query.get("cursor", [None])[0]
            before_id = int(cursor) if cursor else None
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-cursor",
                                 "Невірний курсор або limit")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            balance = coin_balance(conn, viewer["id"])
            rows = conn.execute(
                "SELECT id, amount, reason, created_at FROM coin_transactions"
                " WHERE user_id = ? AND (? IS NULL OR id < ?)"
                " ORDER BY id DESC LIMIT ?",
                (viewer["id"], before_id, before_id, limit + 1)).fetchall()
        has_more = len(rows) > limit
        rows = rows[:limit]
        self._send_json({"data": {
            "balance": balance,
            "transactions": [{
                "id": r["id"], "amount": r["amount"], "reason": r["reason"],
                "created_at": r["created_at"]} for r in rows],
            "next_cursor": str(rows[-1]["id"]) if has_more and rows else None,
        }})

    def api_v1_bookmarks(self) -> None:
        """Мої збережені дописи (курсор за часом збереження)."""
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
            cursor = self.query.get("cursor", [None])[0]
            before_id = int(cursor) if cursor else None
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-cursor",
                                 "Невірний курсор або limit")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            rows = conn.execute(
                "SELECT p.id, p.body, p.created_at, p.like_count,"
                " p.comment_count, u.username, u.display_name"
                " FROM bookmarks b JOIN posts p ON p.id = b.post_id"
                " JOIN users u ON u.id = p.author_id"
                " WHERE b.user_id = ? AND (? IS NULL OR p.id < ?)"
                " AND p.status = 'published' AND p.held = 0"
                " AND NOT EXISTS(SELECT 1 FROM blocks bl WHERE"
                "  (bl.blocker_id = ? AND bl.blocked_id = u.id)"
                "  OR (bl.blocker_id = u.id AND bl.blocked_id = ?))"
                " ORDER BY b.created_at DESC, p.id DESC LIMIT ?",
                (viewer["id"], before_id, before_id,
                 viewer["id"], viewer["id"], limit + 1)).fetchall()
        has_more = len(rows) > limit
        rows = rows[:limit]
        self._send_json({
            "data": [{
                "id": r["id"], "public_id": public_id("post", r["id"]),
                "body": r["body"], "created_at": r["created_at"],
                "like_count": r["like_count"],
                "comment_count": r["comment_count"],
                "author": {"username": r["username"],
                           "display_name": r["display_name"]}}
                for r in rows],
            "next_cursor": str(rows[-1]["id"]) if has_more and rows else None,
        })

    # -- API v1 фаза 3: партнерські ключі бренду -------------------------

    def _brand_api_user(self, conn, needed: str):
        """Власник бренду (сесія) або партнерський ключ зі скоупом."""
        viewer = self.current_user(conn)
        if viewer is None:
            self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                          "Потрібна авторизація")
            return None
        if not viewer["is_business"] or viewer["age_band"] != "18+":
            self._problem(HTTPStatus.NOT_FOUND, "not-found",
                          "Кабінет бренду не знайдено")
            return None
        if not self._partner_scope_ok(viewer, needed):
            self._problem(HTTPStatus.FORBIDDEN, "insufficient-scope",
                          f"Ключу бракує скоупу {needed}")
            return None
        return viewer

    def api_v1_brand_analytics(self) -> None:
        """Аналітика бренду для партнера: ті самі цифри, що й у кабінеті.
        Жодних даних про окремих користувачів чи неповнолітніх."""
        with connect(self.db_path) as conn:
            viewer = self._brand_api_user(conn, "brand:analytics:read")
            if viewer is None:
                return
            stats = self._brand_stats(conn, viewer["id"])
        self._send_json({"data": {
            "brand": viewer["business_name"],
            "revenue_coins": stats["revenue_coins"],
            "wearing_now": stats["wearing_now"],
            "editions": [{
                "id": e["id"], "title": e["title"],
                "edition_size": e["edition_size"], "minted": e["minted"],
                "owners": e["owners"], "resales": e["resales"],
                "price_coins": e["price_coins"],
                "release_at": e["release_at"],
            } for e in stats["editions"]]}})

    def api_v1_brand_products(self) -> None:
        """Продукти бренду в черзі 3D-конверсії (скоуп catalog:read)."""
        with connect(self.db_path) as conn:
            viewer = self._brand_api_user(conn, "brand:catalog:read")
            if viewer is None:
                return
            rows = conn.execute(
                "SELECT id, title, slot, color, status, edition_size,"
                " price_coins, review_note, edition_id, created_at,"
                " updated_at FROM product_submissions"
                " WHERE brand_id = ? ORDER BY id DESC LIMIT 100",
                (viewer["id"],)).fetchall()
        self._send_json({"data": [dict(r) for r in rows]})

    def api_v1_brand_create_product(self) -> None:
        """Створення продукту партнером (скоуп catalog:write).

        Фото продукту партнер завантажує двофазним медіа-API й передає
        media_upload_id-и; права на продукт підтверджуються явно
        (rights_confirmed), без нього — 422, як і у вебформі."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_business"] or user["age_band"] != "18+":
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Кабінет бренду не знайдено")
        if not self._partner_scope_ok(user, "brand:catalog:write"):
            conn.close()
            return self._problem(HTTPStatus.FORBIDDEN,
                                 "insufficient-scope",
                                 "Ключу бракує скоупу brand:catalog:write")
        title = str(data.get("title") or "").strip()[:120]
        slot = str(data.get("slot") or "").strip()
        if not title or slot not in SLOT_TEMPLATES:
            conn.close()
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-product",
                                 "Потрібні title і відомий slot продукту")
        if data.get("rights_confirmed") is not True:
            conn.close()
            return self._problem(
                HTTPStatus.UNPROCESSABLE_ENTITY, "rights-not-confirmed",
                "Підтвердьте права на продукт (rights_confirmed)")
        try:
            edition_size = int(data.get("edition_size") or 100)
            price = int(data.get("price_coins") or 100)
        except (TypeError, ValueError):
            edition_size, price = 0, 0
        if not (1 <= edition_size <= 100000 and price > 0):
            conn.close()
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-product",
                                 "edition_size 1–100000, price_coins > 0")
        color = str(data.get("color") or "#22252a").strip()[:16]
        photos = []
        upload_ids = data.get("media_upload_ids") or []
        if not isinstance(upload_ids, list) or len(upload_ids) > 8:
            conn.close()
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-media",
                                 "media_upload_ids: список до 8")
        for upload_id in upload_ids:
            row = conn.execute(
                "SELECT * FROM media_uploads WHERE upload_id = ?"
                " AND user_id = ? AND status = 'uploaded'",
                (str(upload_id), user["id"])).fetchone()
            if row is None or row["kind"] != "image":
                conn.close()
                return self._problem(
                    HTTPStatus.BAD_REQUEST, "bad-media",
                    "Медіа не знайдено, не ваше або ще не завантажене")
            photos.append({"name": row["media_name"],
                           "width": row["media_width"],
                           "height": row["media_height"],
                           "bytes": row["size"]})
        quality = product_photo_quality(slot, photos)
        status = "in_review" if quality["ready_for_review"] \
            else "needs_photos"
        fit = validate_slot_fit(slot, data.get("fit")) or {}
        with conn:
            cursor = conn.execute(
                "INSERT INTO product_submissions (brand_id, title, slot,"
                " color, status, photos_json, quality_json, fit_json,"
                " edition_size, price_coins, rights_confirmed,"
                " created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)",
                (user["id"], title, slot, color, status,
                 json.dumps(photos), json.dumps(quality), json.dumps(fit),
                 edition_size, price, now_iso(), now_iso()))
            submission_id = cursor.lastrowid
            for upload_id in upload_ids:
                conn.execute(
                    "UPDATE media_uploads SET status = 'consumed'"
                    " WHERE upload_id = ? AND user_id = ?",
                    (str(upload_id), user["id"]))
        conn.close()
        self._send_json({"data": {"id": submission_id, "status": status,
                                  "quality": quality}},
                        HTTPStatus.CREATED)

    # -- API v1: двофазне медіа ------------------------------------------

    def api_v1_media_init(self) -> None:
        """Фаза 1: оголосити завантаження (kind + розмір) → upload_id
        і короткий URL фази 2. Файл на цій фазі не приймається."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        kind = str(data.get("kind") or "")
        try:
            size = int(data.get("size") or 0)
        except (TypeError, ValueError):
            size = 0
        limit = MAX_IMAGE_BYTES if kind == "image" else \
            MAX_VIDEO_BYTES if kind == "video" else 0
        if not limit or not (0 < size <= limit):
            conn.close()
            return self._problem(
                HTTPStatus.BAD_REQUEST, "bad-media-init",
                "kind: image|video; size у межах ліміту типу")
        guard = self._media_guard(conn, user, size)
        if guard:
            conn.close()
            return self._problem(HTTPStatus.INSUFFICIENT_STORAGE,
                                 "media-quota", guard)
        upload_id = secrets.token_hex(16)
        expires = (datetime.now(timezone.utc)
                   + timedelta(hours=MEDIA_UPLOAD_TTL_HOURS)).isoformat(
                       timespec="seconds")
        with conn:
            conn.execute(
                "INSERT INTO media_uploads (upload_id, user_id, kind,"
                " declared_size, expires_at, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (upload_id, user["id"], kind, size, expires, now_iso()))
        conn.close()
        self._send_json({"data": {
            "upload_id": upload_id,
            "upload_url": f"/api/v1/media/uploads/{upload_id}/content",
            "method": "PUT", "max_bytes": limit, "expires_at": expires}},
            HTTPStatus.CREATED)

    def api_v1_media_status(self, upload_id: str) -> None:
        """Стан власного завантаження; чуже — 404 без оракула."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED,
                                     "unauthorized", "Потрібна авторизація")
            row = conn.execute(
                "SELECT upload_id, kind, status, media_name, size,"
                " media_width, media_height, expires_at"
                " FROM media_uploads WHERE upload_id = ? AND user_id = ?",
                (upload_id, viewer["id"])).fetchone()
        if row is None:
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Завантаження не знайдено")
        data = dict(row)
        if data["media_name"]:
            data["url"] = f"/media/{data['media_name']}"
        self._send_json({"data": data})

    def api_v1_media_content(self, upload_id: str) -> None:
        """Фаза 2: сирі байти файлу. Валідація за сигнатурою (не за
        Content-Type клієнта), EXIF/GPS стрипиться, як у вебзавантаженні.
        Повтор із тими самими байтами — ідемпотентний успіх; з іншими —
        409."""
        conn = connect(self.db_path)
        user = self.current_user(conn)
        if user is None:
            conn.close()
            return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                 "Потрібна авторизація")
        if "partner_key_id" in user.keys() and user["partner_key_id"]:
            conn.close()
            return self._problem(HTTPStatus.FORBIDDEN, "forbidden",
                                 "Партнерським ключам медіа недоступне")
        if "api_token_id" not in user.keys() or not user["api_token_id"]:
            supplied = self.headers.get("X-CSRF-Token") or ""
            if not supplied or not hmac.compare_digest(
                    supplied, user["csrf_token"] or ""):
                conn.close()
                return self._problem(HTTPStatus.FORBIDDEN, "bad-csrf",
                                     "Потрібен X-CSRF-Token сесії")
        row = conn.execute(
            "SELECT * FROM media_uploads WHERE upload_id = ?"
            " AND user_id = ?", (upload_id, user["id"])).fetchone()
        if row is None:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Завантаження не знайдено")
        limit = MAX_IMAGE_BYTES if row["kind"] == "image" \
            else MAX_VIDEO_BYTES
        try:
            length = self._content_length(limit)
        except ValueError:
            conn.close()
            return self._problem(HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                                 "media-too-large", "Файл завеликий")
        payload = self._read_exactly(length) if length else b""
        if row["kind"] == "image":
            inspected = inspect_image(payload)
            if inspected is None:
                conn.close()
                return self._problem(
                    HTTPStatus.BAD_REQUEST, "media-unsupported",
                    "Зображення лише PNG/JPEG/GIF/WebP за сигнатурою")
            extension, _mime, width, height = inspected
        else:
            video = inspect_video(payload)
            if video is None:
                conn.close()
                return self._problem(
                    HTTPStatus.BAD_REQUEST, "media-unsupported",
                    "Відео лише MP4/WebM за сигнатурою")
            extension, _mime = video
            width = height = 0
        cleaned = strip_media_metadata(payload, extension)
        digest = hashlib.sha256(cleaned).hexdigest()
        if row["status"] == "uploaded":
            conn.close()
            if hmac.compare_digest(row["sha256"] or "", digest):
                return self._send_json({"data": {
                    "upload_id": upload_id, "status": "uploaded",
                    "media_name": row["media_name"],
                    "url": f"/media/{row['media_name']}",
                    "size": row["size"]}})
            return self._problem(HTTPStatus.CONFLICT, "media-conflict",
                                 "Завантаження вже має інший файл")
        if row["status"] != "initiated" or row["expires_at"] <= now_iso():
            conn.close()
            return self._problem(HTTPStatus.GONE, "media-expired",
                                 "Завантаження прострочене або використане")
        if row["declared_size"] and len(payload) != row["declared_size"]:
            conn.close()
            return self._problem(
                HTTPStatus.BAD_REQUEST, "media-size-mismatch",
                "Розмір файлу не збігається з оголошеним у фазі 1")
        guard = self._media_guard(conn, user, len(payload))
        if guard:
            conn.close()
            return self._problem(HTTPStatus.INSUFFICIENT_STORAGE,
                                 "media-quota", guard)
        media_name = f"{secrets.token_hex(16)}.{extension}"
        upload_dir = Path(self.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)
        (upload_dir / media_name).write_bytes(cleaned)
        with conn:
            conn.execute(
                "UPDATE media_uploads SET status = 'uploaded',"
                " media_name = ?, size = ?, media_width = ?,"
                " media_height = ?, sha256 = ?, completed_at = ?"
                " WHERE id = ?",
                (media_name, len(cleaned), width, height, digest,
                 now_iso(), row["id"]))
        conn.close()
        self._send_json({"data": {
            "upload_id": upload_id, "status": "uploaded",
            "media_name": media_name, "url": f"/media/{media_name}",
            "size": len(cleaned), "width": width, "height": height}},
            HTTPStatus.CREATED)

    def api_v1_user_posts(self, username: str) -> None:
        """Дописи публічного дорослого автора; ті самі ворота, що й
        api_v1_user: приватний/неповнолітній/заблокований — 404."""
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
            cursor = self.query.get("cursor", [None])[0]
            before_id = int(cursor) if cursor else None
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-cursor",
                                 "Невірний курсор або limit")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            author = conn.execute(
                "SELECT id FROM users WHERE username = ?"
                " AND is_private = 0 AND age_band = '18+'"
                " AND NOT EXISTS (SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = users.id)"
                "  OR (b.blocker_id = users.id AND b.blocked_id = ?))",
                (username, viewer["id"], viewer["id"])).fetchone()
            if author is None:
                return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                     "Користувача не знайдено")
            rows = conn.execute(
                "SELECT id, body, created_at, like_count, comment_count"
                " FROM posts WHERE author_id = ? AND status = 'published'"
                " AND held = 0 AND audience = 'public' AND group_id IS NULL"
                " AND (? IS NULL OR id < ?) ORDER BY id DESC LIMIT ?",
                (author["id"], before_id, before_id, limit + 1)).fetchall()
        has_more = len(rows) > limit
        rows = rows[:limit]
        self._send_json({
            "data": [{
                "id": r["id"], "public_id": public_id("post", r["id"]),
                "body": r["body"], "created_at": r["created_at"],
                "like_count": r["like_count"],
                "comment_count": r["comment_count"]} for r in rows],
            "next_cursor": str(rows[-1]["id"]) if has_more and rows else None,
        })

    def _api_visible_post(self, conn, user, post_id: int):
        post = self._post_visible(conn, user["id"], post_id)
        if post is None or post["status"] != "published" or post["held"]:
            return None
        if self._block_between(conn, user["id"], post["author_id"]):
            return None
        return post

    def api_v1_set_like(self, post_id: int, liked: bool) -> None:
        """PUT/DELETE лайка: ідемпотентний стан, не toggle."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        post = self._api_visible_post(conn, user, post_id)
        if post is None:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Допис не знайдено")
        with conn:
            if liked:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO likes (user_id, post_id,"
                    " created_at) VALUES (?, ?, ?)",
                    (user["id"], post_id, now_iso()))
                if cur.rowcount:
                    self._notify(conn, post["author_id"], user["id"], "like",
                                 post_id=post_id)
            else:
                conn.execute(
                    "DELETE FROM likes WHERE user_id = ? AND post_id = ?",
                    (user["id"], post_id))
            count = conn.execute(
                "SELECT COUNT(*) AS c FROM likes WHERE post_id = ?",
                (post_id,)).fetchone()["c"]
        conn.close()
        self._send_json({"data": {"post_id": post_id,
                                  "public_id": public_id("post", post_id),
                                  "liked": liked, "like_count": count}})

    def api_v1_set_bookmark(self, post_id: int, saved: bool) -> None:
        """PUT/DELETE закладки: повторний PUT безпечний."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        post = self._api_visible_post(conn, user, post_id)
        if post is None:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Допис не знайдено")
        with conn:
            if saved:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO bookmarks (user_id, post_id,"
                    " created_at) VALUES (?, ?, ?)",
                    (user["id"], post_id, now_iso()))
                if cur.rowcount:
                    self._learn_interests(conn, user["id"], post_id, 1.0)
            else:
                conn.execute(
                    "DELETE FROM bookmarks WHERE user_id = ? AND post_id = ?",
                    (user["id"], post_id))
        conn.close()
        self._send_json({"data": {"post_id": post_id,
                                  "public_id": public_id("post", post_id),
                                  "saved": saved}})

    def api_v1_set_follow(self, username: str, want: bool) -> None:
        """PUT/DELETE підписки: відомий кінцевий стан без toggle.

        PUT на приватного/неповнолітнього створює запит (як POST-версія);
        повторний PUT стан не змінює. DELETE знімає і підписку, і запит."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        target = conn.execute(
            "SELECT id, is_private, age_band FROM users"
            " WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
        if target is None or target["id"] == user["id"]:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Користувача не знайдено")
        if self._block_between(conn, user["id"], target["id"]):
            conn.close()
            return self._problem(HTTPStatus.FORBIDDEN, "blocked",
                                 "Підписка недоступна")
        existing = conn.execute(
            "SELECT 1 FROM follows WHERE follower_id = ? AND following_id = ?",
            (user["id"], target["id"])).fetchone()
        requested = conn.execute(
            "SELECT 1 FROM follow_requests WHERE requester_id = ?"
            " AND target_id = ?", (user["id"], target["id"])).fetchone()
        if want and not existing and not requested and \
                (user["age_band"] == "18+") != (target["age_band"] == "18+"):
            conn.close()
            return self._problem(HTTPStatus.FORBIDDEN, "age",
                                 "Підписка недоступна за віком")
        with conn:
            if not want:
                conn.execute(
                    "DELETE FROM follows WHERE follower_id = ?"
                    " AND following_id = ?", (user["id"], target["id"]))
                conn.execute(
                    "DELETE FROM follow_requests WHERE requester_id = ?"
                    " AND target_id = ?", (user["id"], target["id"]))
                state = "none"
            elif existing:
                state = "following"
            elif requested:
                state = "requested"
            elif target["is_private"] or target["age_band"] != "18+":
                conn.execute(
                    "INSERT OR IGNORE INTO follow_requests"
                    " (requester_id, target_id, created_at) VALUES (?, ?, ?)",
                    (user["id"], target["id"], now_iso()))
                state = "requested"
            else:
                conn.execute(
                    "INSERT OR IGNORE INTO follows"
                    " (follower_id, following_id, created_at) VALUES (?, ?, ?)",
                    (user["id"], target["id"], now_iso()))
                self._notify(conn, target["id"], user["id"], "follow")
                state = "following"
        conn.close()
        self._send_json({"data": {"username": username, "state": state}})

    def api_v1_delete_post(self, post_id: int) -> None:
        """DELETE власного допису; чужий — 404 (без оракула існування)."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        post = conn.execute("SELECT * FROM posts WHERE id = ?",
                            (post_id,)).fetchone()
        if post is None or post["author_id"] != user["id"]:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Допис не знайдено")
        with conn:
            clawback_coins(conn, user["id"], "post", post_id)
            conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
        conn.close()
        self._remove_media_file(post["image_name"])
        self._send_json({"data": {"deleted": True,
                                  "public_id": public_id("post", post_id)}})

    def api_v1_delete_comment(self, comment_id: int) -> None:
        """DELETE власного коментаря; чужий — 404."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        comment = conn.execute("SELECT * FROM comments WHERE id = ?",
                               (comment_id,)).fetchone()
        if comment is None or comment["author_id"] != user["id"]:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Коментар не знайдено")
        with conn:
            clawback_coins(conn, user["id"], "comment", comment_id)
            conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
        conn.close()
        self._send_json({"data": {
            "deleted": True,
            "public_id": public_id("comment", comment_id)}})

    def api_v1_trends(self) -> None:
        """API v1: тренди за унікальними людьми (ті самі агрегати, що /trending)."""
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-limit",
                                 "Невірний limit")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            tags = self._trending_tags(conn, limit=limit)
        self._send_json({"data": [{
            "tag": t["tag"], "people": t["people"], "uses": t["uses"],
            "score": t["score"],
            "url": f"/tags/{quote(t['tag'])}"} for t in tags]})

    @staticmethod
    def _api_community_row(row) -> dict:
        return {
            "slug": row["slug"], "name": row["name"],
            "description": row["description"], "privacy": row["privacy"],
            "language": row["language"], "city": row["city"],
            "category": row["category"], "kind": row["kind"],
            "member_count": row["member_count"],
            "post_count": row["post_count"],
            "is_member": bool(row["is_member"]),
            "created_at": row["created_at"],
        }

    def api_v1_communities(self) -> None:
        """API v1: спільноти. Приватні видно лише учасникам."""
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-limit",
                                 "Невірний limit")
        kind = (self.query.get("kind", [""])[0] or "").strip().lower()
        if kind not in ("community", "campus"):
            kind = ""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            rows = conn.execute(
                """
                SELECT g.slug, g.name, g.description, g.privacy,
                       g.language, g.city, g.category, g.kind, g.created_at,
                       (SELECT COUNT(*) FROM group_members gm
                        WHERE gm.group_id = g.id) AS member_count,
                       (SELECT COUNT(*) FROM posts p
                        WHERE p.group_id = g.id
                          AND p.status = 'published' AND p.held = 0)
                           AS post_count,
                       EXISTS(SELECT 1 FROM group_members gm
                              WHERE gm.group_id = g.id AND gm.user_id = ?)
                           AS is_member
                FROM groups g
                JOIN users o ON o.id = g.owner_id
                WHERE (g.privacy = 'public' OR EXISTS(
                           SELECT 1 FROM group_members gm
                           WHERE gm.group_id = g.id AND gm.user_id = ?))
                  AND ((o.age_band = '18+') = (? = '18+')
                       OR EXISTS(SELECT 1 FROM group_members gm
                                 WHERE gm.group_id = g.id
                                   AND gm.user_id = ?))
                  AND (? = '' OR g.kind = ?)
                ORDER BY member_count DESC, g.created_at ASC
                LIMIT ?
                """,
                (viewer["id"], viewer["id"], viewer["age_band"],
                 viewer["id"], kind, kind, limit)).fetchall()
        self._send_json({"data": [self._api_community_row(r) for r in rows]})

    def api_v1_community(self, slug: str) -> None:
        """API v1: одна спільнота; приватна для не-учасника — 404."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            row = conn.execute(
                """
                SELECT g.slug, g.name, g.description, g.privacy, g.rules,
                       g.language, g.city, g.category, g.kind, g.created_at,
                       (SELECT COUNT(*) FROM group_members gm
                        WHERE gm.group_id = g.id) AS member_count,
                       (SELECT COUNT(*) FROM posts p
                        WHERE p.group_id = g.id
                          AND p.status = 'published' AND p.held = 0)
                           AS post_count,
                       EXISTS(SELECT 1 FROM group_members gm
                              WHERE gm.group_id = g.id AND gm.user_id = ?)
                           AS is_member,
                       (SELECT u.username FROM users u
                        WHERE u.id = g.owner_id AND u.is_private = 0
                          AND u.age_band = '18+') AS owner_username
                FROM groups g
                JOIN users o ON o.id = g.owner_id
                WHERE g.slug = ? COLLATE NOCASE
                  AND (g.privacy = 'public' OR EXISTS(
                           SELECT 1 FROM group_members gm
                           WHERE gm.group_id = g.id AND gm.user_id = ?))
                  AND ((o.age_band = '18+') = (? = '18+')
                       OR EXISTS(SELECT 1 FROM group_members gm
                                 WHERE gm.group_id = g.id
                                   AND gm.user_id = ?))
                """,
                (viewer["id"], slug, viewer["id"], viewer["age_band"],
                 viewer["id"])).fetchone()
        if row is None:
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Спільноту не знайдено")
        data = self._api_community_row(row)
        data["rules"] = row["rules"]
        # Власника показуємо лише публічного дорослого: приватні й
        # неповнолітні власники через API не розкриваються.
        data["owner"] = ({"username": row["owner_username"]}
                         if row["owner_username"] else None)
        self._send_json({"data": data})

    def api_users(self) -> None:
        query_text = (self.query.get("q", [""])[0] or "").strip()[:LIMITS["search"]]
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._send_json(
                    {"ok": False, "error": "Потрібно увійти."},
                    HTTPStatus.UNAUTHORIZED)
            if not query_text:
                return self._send_json({"ok": True, "users": []})
            like = like_pattern(query_text)
            rows = conn.execute(
                "SELECT username, display_name, bio FROM users"
                " WHERE is_private = 0 AND age_band = '18+' AND id != ?"
                " AND (username LIKE ? ESCAPE '\\'"
                " OR display_name LIKE ? ESCAPE '\\')"
                " AND NOT EXISTS (SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = users.id)"
                "  OR (b.blocker_id = users.id AND b.blocked_id = ?))"
                " ORDER BY username ASC LIMIT 20",
                (viewer["id"], like, like, viewer["id"], viewer["id"]),
            ).fetchall()
        self._send_json({"ok": True, "users": [dict(r) for r in rows]})

    # -- дії ------------------------------------------------------------------

    def action_register(self) -> None:
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        if self._rate_limited("register", self._client_ip()):
            return
        username = str(data.get("username") or "").strip()
        display_name = strip_bidi(str(data.get("display_name") or "")).strip()
        email = normalize_email(data.get("email"))
        password = str(data.get("password") or "")
        starter = str(data.get("starter_look") or "")
        values = {"username": username, "display_name": display_name, "email": email,
                  "starter_look": starter}

        def fail(message: str) -> None:
            if self._wants_json():
                self._send_json({"ok": False, "error": message}, HTTPStatus.BAD_REQUEST)
            else:
                self._send_html(self._auth_page("register", message, values),
                                HTTPStatus.BAD_REQUEST)

        if not USERNAME_RE.fullmatch(username):
            return fail("Ім'я користувача: 3–30 символів, лише латинські літери, цифри або _.")
        reserved = {name.strip().lower() for name in
                    os.environ.get("ADMIN_USERNAMES", "").split(",")
                    if name.strip()}
        if username.lower() in RESERVED_USERNAMES | reserved:
            return fail("Це ім'я користувача зарезервоване.")
        if not display_name or len(display_name) > LIMITS["display_name"]:
            return fail(f"Ім'я має містити від 1 до {LIMITS['display_name']} символів.")
        if not LIMITS["password_min"] <= len(password) <= LIMITS["password_max"]:
            return fail(f"Пароль має містити щонайменше {LIMITS['password_min']} символів.")
        if email and not is_valid_email(email):
            return fail("Перевірте адресу email.")
        if str(data.get("rules_accepted") or "") not in ("1", "true", "on"):
            return fail("Щоб створити акаунт, прийміть правила спільноти.")
        dob_raw = str(data.get("date_of_birth") or "").strip()
        try:
            dob = datetime.strptime(dob_raw, "%Y-%m-%d").date()
        except ValueError:
            return fail("Вкажіть дату народження.")
        today = datetime.now(timezone.utc).date()
        age = today.year - dob.year - (
            (today.month, today.day) < (dob.month, dob.day))
        if age < 13 or age > 120:
            return fail("Orysa доступна користувачам від 13 років.")
        # Зберігаємо лише віковий діапазон, не точну дату (мінімум даних).
        age_band = "13-15" if age < 16 else "16-17" if age < 18 else "18+"
        is_private = 1 if age < 18 else 0
        # Канал залучення — лише груба категорія і лише для дорослих;
        # неповнолітніх не профілюємо навіть джерелом реєстрації.
        acquisition_source = (
            pricing.normalize_acquisition_source(
                data.get("acquisition_source") or data.get("source")
                or data.get("utm_source"))
            if age_band == "18+" else "unknown")

        with connect(self.db_path) as conn:
            if email and conn.execute(
                    "SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
                return fail("Цей email уже використовується іншим акаунтом.")
            # Закрита бета: REGISTRATION_MODE=invite — реєстрація лише за
            # кодом запрошення. Виняток: перший акаунт (власник) на
            # порожній базі, інакше нікому створити перший інвайт.
            invite = None
            bootstrap_owner = False
            if os.environ.get("REGISTRATION_MODE", "").strip().lower() == "invite":
                users_count = conn.execute(
                    "SELECT COUNT(*) FROM users WHERE is_assistant = 0"
                ).fetchone()[0]
                if users_count == 0:
                    # Bootstrap власника: якщо оператор задав
                    # BOOTSTRAP_SECRET у середовищі сервера, перший
                    # акаунт створює лише той, хто знає секрет
                    # (поле коду запрошення). Без секрету — локальний
                    # режим розробки, у проді секрет обов'язковий (BETA.md).
                    secret = os.environ.get("BOOTSTRAP_SECRET") or ""
                    code = str(data.get("invite_code") or "").strip()
                    # Fail-closed: invite-режим на порожній базі без
                    # секрету = публічний URL, де перший акаунт власника
                    # створить сторонній (ефемерний диск скидає базу
                    # щоразу). Відкритий bootstrap — лише явно для dev.
                    if not secret and os.environ.get(
                            "ALLOW_OPEN_BOOTSTRAP") != "1":
                        return fail(
                            "Сервер не налаштовано: оператор має задати"
                            " BOOTSTRAP_SECRET у середовищі.")
                    if secret and len(secret) < 32:
                        return fail(
                            "BOOTSTRAP_SECRET на сервері закороткий:"
                            " потрібно щонайменше 32 символи.")
                    if secret and not secrets.compare_digest(code, secret):
                        return fail(
                            "Перший акаунт власника: потрібен код"
                            " bootstrap із середовища сервера.")
                    if age_band != "18+":
                        return fail(
                            "Перший акаунт власника має бути 18+. "
                            "Перевірте дату народження — акаунт не створено.")
                    bootstrap_owner = True
                if users_count > 0:
                    code = str(data.get("invite_code") or "").strip()
                    invite = conn.execute(
                        "SELECT * FROM beta_invites WHERE code_hash = ?",
                        (_token_hash(code),)).fetchone() if code else None
                    if (invite is None or invite["revoked_at"]
                            or invite["uses"] >= invite["max_uses"]
                            or (invite["expires_at"]
                                and invite["expires_at"] < now_iso())):
                        return fail(
                            "Закрита бета: потрібен дійсний код запрошення."
                            " Заявка на участь — на сторінці /beta.")
            if invite is not None and age_band == "18+" \
                    and acquisition_source == "unknown":
                acquisition_source = "beta"
            try:
                cursor = conn.execute(
                    "INSERT INTO users (username, display_name, bio, password_hash,"
                    " email, age_band, is_private, rules_accepted_at,"
                    " acquisition_source, beta_tester, beta_wave, is_admin,"
                    " created_at)"
                    " VALUES (?, ?, '', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (username, display_name, hash_password(password), email,
                     age_band, is_private, now_iso(), acquisition_source,
                     1 if invite is not None or bootstrap_owner else 0,
                     invite["wave"] if invite is not None else None,
                     1 if bootstrap_owner else 0,
                     now_iso()),
                )
                if invite is not None:
                    used = conn.execute(
                        "UPDATE beta_invites SET uses = uses + 1"
                        " WHERE id = ? AND uses < max_uses"
                        " AND revoked_at IS NULL", (invite["id"],))
                    if used.rowcount != 1:
                        conn.rollback()
                        return fail("Код запрошення вже вичерпаний.")
                new_user_id = cursor.lastrowid
                grant_items(conn, new_user_id, STARTER_ITEMS, "starter")
                for legacy, (number, _) in STARTER_MODELS.items():
                    if starter in (legacy, f"model-{number}"):
                        model_studio.save(conn, new_user_id, 0,
                                          dict(model_studio.DEFAULT, model=number, active=0))
                        starter = legacy
                        break
                if starter in STARTER_LOOKS:
                    look = STARTER_LOOKS[starter]
                    if all((key, look[key]) in STARTER_ITEMS for key in ITEM_FIELDS):
                        conn.execute("UPDATE users SET avatar_config = ? WHERE id = ?",
                                     (json.dumps(look), new_user_id))
                # Реферал (dir-growth P0-2): фіксований набір обом,
                # лише коли обидві сторони дорослі й запрошувач ще не
                # досяг стелі винагород; код чужий/неіснуючий — тиша.
                ref = str(data.get("ref") or "").strip()[:32]
                if ref and age_band == "18+":
                    ref_row = conn.execute(
                        "SELECT user_id FROM referral_codes WHERE code = ?",
                        (ref,)).fetchone()
                    if ref_row and ref_row[0] != new_user_id:
                        referrer = conn.execute(
                            "SELECT age_band, is_assistant FROM users"
                            " WHERE id = ?", (ref_row[0],)).fetchone()
                        rewarded_count = conn.execute(
                            "SELECT COUNT(*) FROM referrals"
                            " WHERE referrer_id = ? AND rewarded = 1",
                            (ref_row[0],)).fetchone()[0]
                        rewarded = 1 if (
                            referrer is not None
                            and referrer["age_band"] == "18+"
                            and not referrer["is_assistant"]
                            and rewarded_count < REFERRAL_REWARD_CAP) else 0
                        conn.execute(
                            "INSERT OR IGNORE INTO referrals"
                            " (referrer_id, referred_id, rewarded, created_at)"
                            " VALUES (?, ?, ?, ?)",
                            (ref_row[0], new_user_id, rewarded, now_iso()))
                        if rewarded:
                            grant_items(conn, ref_row[0], REFERRAL_SET,
                                        "referral")
                            grant_items(conn, new_user_id, REFERRAL_SET,
                                        "referral")
                            self._notify(conn, ref_row[0], new_user_id,
                                         "referral")
                record_event(conn, cursor.lastrowid, "account_created",
                             {"age_band": age_band,
                              "source": acquisition_source},
                             f"account_created:{cursor.lastrowid}")
                if email:
                    queue_verification_mail(conn, cursor.lastrowid, email)
                conn.commit()
            except sqlite3.IntegrityError:
                return fail("Це ім'я користувача або email вже зайняті.")
            token, _ = create_session(
                conn, cursor.lastrowid,
                self.headers.get("User-Agent") or "")
        cookie = self._cookie_header(token, SESSION_DAYS * 24 * 3600)
        if self._wants_json():
            self._send_json({"ok": True, "username": username},
                            HTTPStatus.CREATED, [cookie])
        else:
            self._redirect("/welcome", [cookie])

    def action_login(self) -> None:
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        username = str(data.get("username") or "").strip()
        password = str(data.get("password") or "")[:LIMITS["password_max"] + 1]
        ip = self._client_ip()
        if self._rate_limited("login_ip", ip):
            return
        if self._rate_limited("login", f"{ip}:{username.lower()}"):
            return
        with connect(self.db_path) as conn:
            user = conn.execute(
                "SELECT * FROM users WHERE username = ?"
                " OR (email = ? AND email_verified_at IS NOT NULL)",
                (username, normalize_email(username))).fetchone()
            stored_hash = (user["password_hash"] if user is not None
                           else _dummy_password_hash())
            password_ok = verify_password(password, stored_hash)
            if (user is not None and user["banned_until"]
                    and user["banned_until"] > now_iso()):
                message = ("Акаунт заблоковано за порушення правил. "
                           "Деталі й апеляція — після звернення до підтримки.")
                if self._wants_json():
                    return self._send_json({"ok": False, "error": message},
                                           HTTPStatus.FORBIDDEN)
                return self._send_html(
                    self._auth_page("login", message, {"username": username}),
                    HTTPStatus.FORBIDDEN)
            if user is None or not password_ok:
                message = "Невірне ім'я користувача або пароль."
                if self._wants_json():
                    return self._send_json({"ok": False, "error": message},
                                           HTTPStatus.UNAUTHORIZED)
                return self._send_html(
                    self._auth_page("login", message, {"username": username}),
                    HTTPStatus.UNAUTHORIZED)
            if user["totp_enabled_at"]:
                code = str(data.get("totp_code") or "").strip()
                counter = totp_verify(user["totp_secret"], code,
                                      user["totp_last_counter"])
                if counter is not None:
                    with conn:
                        conn.execute(
                            "UPDATE users SET totp_last_counter = ?"
                            " WHERE id = ?", (counter, user["id"]))
                else:
                    # Резервний код: одноразовий, у базі лише хеш.
                    recovery = conn.execute(
                        "SELECT id FROM recovery_codes WHERE user_id = ?"
                        " AND code_hash = ? AND used_at IS NULL",
                        (user["id"],
                         _token_hash(code.replace("-", "").upper()))
                        ).fetchone() if code else None
                    if recovery is None:
                        message = ("Введіть код двофакторної автентифікації"
                                   " або резервний код.")
                        if self._wants_json():
                            return self._send_json(
                                {"ok": False, "error": message,
                                 "requires_2fa": True},
                                HTTPStatus.UNAUTHORIZED)
                        return self._send_html(
                            self._auth_page("login", message,
                                            {"username": username}),
                            HTTPStatus.UNAUTHORIZED)
                    with conn:
                        conn.execute(
                            "UPDATE recovery_codes SET used_at = ?"
                            " WHERE id = ?", (now_iso(), recovery["id"]))
            # Ротація: сесія, з якою прийшли на вхід, більше не діє.
            presented = self._session_cookie_value()
            if presented:
                with conn:
                    conn.execute(
                        "DELETE FROM sessions WHERE token_hash = ?",
                        (_token_hash(presented),))
            token, _ = create_session(
                conn, user["id"], self.headers.get("User-Agent") or "")
        # Успішний вхід скидає лічильник спроб для цього імені.
        self.rate_limiter.reset(f"login:{ip}:{username.lower()}")
        cookie = self._cookie_header(token, SESSION_DAYS * 24 * 3600)
        if self._wants_json():
            self._send_json({"ok": True, "username": user["username"]}, 200, [cookie])
        else:
            self._redirect("/", [cookie])

    def action_logout(self) -> None:
        try:
            data = self._read_body()
        except ValueError:
            data = {}
        with connect(self.db_path) as conn:
            user = self.current_user(conn)
            if user is not None and not self._check_csrf(user, data):
                return
            token = self._session_cookie_value()
            if token:
                conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))
                conn.commit()
        cleared = self._cookie_header("", 0)
        if self._wants_json():
            self._send_json({"ok": True}, 200, [cleared])
        else:
            self._redirect("/", [cleared])

    def action_forgot_password(self) -> None:
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        if self._rate_limited("password_reset", self._client_ip()):
            return
        email = normalize_email(data.get("email"))
        # Відповідь однакова незалежно від існування акаунта: жодного
        # перебору адрес для з'ясування, хто зареєстрований.
        if is_valid_email(email):
            with connect(self.db_path) as conn:
                user = conn.execute(
                    "SELECT id FROM users WHERE email = ?"
                    " AND email_verified_at IS NOT NULL", (email,)).fetchone()
                if user is not None:
                    with conn:
                        queue_reset_mail(conn, user["id"], email)
        message = (("Якщо акаунт із таким підтвердженим email існує, "
                    "ми надіслали посилання для скидання пароля.")
                   if os.environ.get("RESEND_API_KEY") else
                   ("Пошта в закритій беті ще не підключена: лист не "
                    "прийде. Напишіть команді бети з каналу запрошення — "
                    "скинемо пароль вручну."))
        if self._wants_json():
            self._send_json({"ok": True, "message": message})
        else:
            self.page_forgot_password(message)

    def action_reset_password(self) -> None:
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        if self._rate_limited("password_reset", self._client_ip()):
            return
        token = str(data.get("token") or "")
        password = str(data.get("password") or "")
        if not LIMITS["password_min"] <= len(password) <= LIMITS["password_max"]:
            message = f"Пароль має містити щонайменше {LIMITS['password_min']} символів."
            if self._wants_json():
                return self._send_json({"ok": False, "error": message},
                                       HTTPStatus.BAD_REQUEST)
            self.query = {"token": [token]}
            return self.page_reset_password(message)
        with connect(self.db_path) as conn:
            row = find_auth_token(conn, token, "reset_password")
            if row is None:
                return self._error("Посилання недійсне або застаріле.",
                                   HTTPStatus.BAD_REQUEST)
            try:
                with immediate(conn):
                    cursor = conn.execute(
                        "UPDATE auth_tokens SET used_at = ?"
                        " WHERE token_hash = ? AND used_at IS NULL"
                        " AND expires_at > ?",
                        (now_iso(), row["token_hash"], now_iso()))
                    if cursor.rowcount != 1:
                        raise _RaceLost
                    conn.execute(
                        "UPDATE users SET password_hash = ? WHERE id = ?",
                        (hash_password(password), row["user_id"]))
                    # Усі старі сесії гаснуть: скидання = вихід звідусіль.
                    conn.execute("DELETE FROM sessions WHERE user_id = ?",
                                 (row["user_id"],))
                    conn.execute(
                        "UPDATE api_tokens SET revoked_at = ?"
                        " WHERE user_id = ? AND revoked_at IS NULL",
                        (now_iso(), row["user_id"]))
                    scrub_mail_tokens(conn, token)
            except _RaceLost:
                return self._error("Посилання недійсне або застаріле.",
                                   HTTPStatus.BAD_REQUEST)
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect("/login")

    def action_change_email(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        email = normalize_email(data.get("email"))
        password = str(data.get("password") or "")
        if not verify_password(password, user["password_hash"]):
            conn.close()
            return self._error("Поточний пароль невірний.", HTTPStatus.FORBIDDEN)
        if not is_valid_email(email):
            conn.close()
            return self._error("Перевірте адресу email.", HTTPStatus.BAD_REQUEST)
        if email == (user["email"] or ""):
            conn.close()
            return self._error("Це вже ваш поточний email.", HTTPStatus.BAD_REQUEST)
        taken = conn.execute(
            "SELECT 1 FROM users WHERE email = ? AND id <> ?",
            (email, user["id"])).fetchone()
        if taken:
            conn.close()
            return self._error("Цей email уже використовується іншим акаунтом.",
                               HTTPStatus.BAD_REQUEST)
        try:
            with conn:
                conn.execute(
                    "UPDATE users SET email = ?, email_verified_at = NULL"
                    " WHERE id = ?", (email, user["id"]))
                queue_verification_mail(conn, user["id"], email)
        except sqlite3.IntegrityError:
            conn.close()
            return self._error("Цей email уже використовується іншим акаунтом.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "email": email, "verified": False})
        else:
            self._redirect("/settings")

    def action_resend_verification(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        if user["email"] and not user["email_verified_at"]:
            with conn:
                queue_verification_mail(conn, user["id"], user["email"])
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect("/settings")

    def action_change_password(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        current = str(data.get("current_password") or "")
        new = str(data.get("new_password") or "")
        if not verify_password(current, user["password_hash"]):
            conn.close()
            return self._error("Поточний пароль невірний.", HTTPStatus.FORBIDDEN)
        if not LIMITS["password_min"] <= len(new) <= LIMITS["password_max"]:
            conn.close()
            return self._error(
                f"Пароль має містити щонайменше {LIMITS['password_min']} символів.",
                HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?",
                         (hash_password(new), user["id"]))
            # Ротація: усі сесії гаснуть, поточна отримує новий токен.
            conn.execute("DELETE FROM sessions WHERE user_id = ?",
                         (user["id"],))
            conn.execute(
                "UPDATE api_tokens SET revoked_at = ?"
                " WHERE user_id = ? AND revoked_at IS NULL",
                (now_iso(), user["id"]))
        token, _ = create_session(
            conn, user["id"], self.headers.get("User-Agent") or "")
        conn.close()
        cookie = self._cookie_header(token, SESSION_DAYS * 24 * 3600)
        if self._wants_json():
            self._send_json({"ok": True}, extra_headers=[cookie])
        else:
            self._redirect("/settings", [cookie])

    def _read_multipart(self) -> tuple[dict, dict]:
        content_type = self.headers.get("Content-Type") or ""
        match = re.search(r"boundary=([^;]+)", content_type)
        if not match:
            raise ValueError("no_boundary")
        length = self._content_length(MAX_VIDEO_BYTES + MAX_BODY_BYTES)
        raw = self._read_exactly(length) if length else b""
        return parse_multipart(raw, match.group(1).strip().strip('"'))

    def action_privacy_settings(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        is_private = 1 if str(data.get("is_private") or "") in (
            "1", "true", "on") else 0
        if user["age_band"] != "18+":
            is_private = 1  # неповнолітні завжди приватні (QA P0)
        with conn:
            conn.execute("UPDATE users SET is_private = ? WHERE id = ?",
                         (is_private, user["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "is_private": bool(is_private)})
        else:
            self._back("/settings")

    def api_vapid_public_key(self) -> None:
        key = os.environ.get("VAPID_PUBLIC_KEY", "")
        self._send_json({"ok": bool(key), "public_key": key})

    def action_push_subscribe(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        endpoint = str(data.get("endpoint") or "").strip()
        keys = data.get("keys") if isinstance(data.get("keys"), dict) else {}
        parsed = urlparse(endpoint)
        host = (parsed.hostname or "").lower()
        # SSRF: push-сервіси — лише публічні імена, не IP/локальні хости.
        import ipaddress as _ip
        try:
            _ip.ip_address(host)
            host_is_ip = True
        except ValueError:
            host_is_ip = False
        if parsed.scheme != "https" or not host or host_is_ip \
                or "." not in host or host.endswith(".local") \
                or parsed.username or parsed.password \
                or len(endpoint) > 1000:
            conn.close()
            return self._error("Некоректний push endpoint.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "INSERT INTO push_subscriptions"
                " (user_id, endpoint, p256dh, auth, created_at)"
                " VALUES (?, ?, ?, ?, ?)"
                " ON CONFLICT(endpoint) DO UPDATE SET"
                " p256dh = excluded.p256dh, auth = excluded.auth"
                " WHERE push_subscriptions.user_id = excluded.user_id",
                (user["id"], endpoint, str(keys.get("p256dh") or "")[:200],
                 str(keys.get("auth") or "")[:200], now_iso()))
        conn.close()
        self._send_json({"ok": True}, HTTPStatus.CREATED)

    def action_push_unsubscribe(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        endpoint = str(data.get("endpoint") or "").strip()
        with conn:
            conn.execute(
                "DELETE FROM push_subscriptions"
                " WHERE user_id = ? AND endpoint = ?",
                (user["id"], endpoint))
        conn.close()
        self._send_json({"ok": True})

    def action_revoke_other_sessions(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        current_hash = _token_hash(self._session_cookie_value() or "")
        with conn:
            conn.execute(
                "DELETE FROM sessions WHERE user_id = ? AND token_hash <> ?",
                (user["id"], current_hash))
            conn.execute(
                "INSERT INTO audit_log (user_id, action, detail, created_at)"
                " VALUES (?, 'sessions_revoke_others', ?, ?)",
                (user["id"], self._client_ip(), now_iso()))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect("/settings")

    def action_export_data(self) -> None:
        """Експорт усіх даних: лише POST + CSRF + пароль (аудит S3)."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        with conn:
            if not verify_password(str(data.get("password") or ""),
                                   user["password_hash"]):
                return self._error("Пароль невірний.", HTTPStatus.FORBIDDEN)
            uid = user["id"]

            def rows(sql: str, params: tuple = ()) -> list[dict]:
                return [dict(r) for r in conn.execute(sql, params).fetchall()]

            payload = {
                "exported_at": now_iso(),
                "app": APP_NAME,
                "profile": {
                    "username": user["username"],
                    "display_name": user["display_name"],
                    "bio": user["bio"],
                    "email": user["email"],
                    "email_verified": bool(user["email_verified_at"]),
                    "created_at": user["created_at"],
                    "avatar": avatar_config_of(user),
                },
                "posts": rows(
                    "SELECT id, body, image_name, image_alt, media_kind, group_id,"
                    " repost_of_id, duet_of_id, created_at"
                    " FROM posts WHERE author_id = ? ORDER BY id", (uid,)),
                "comments": rows(
                    "SELECT id, post_id, body, created_at FROM comments"
                    " WHERE author_id = ? ORDER BY id", (uid,)),
                "likes": rows(
                    "SELECT post_id, created_at FROM likes WHERE user_id = ?"
                    " ORDER BY created_at", (uid,)),
                "following": rows(
                    "SELECT u.username, f.created_at FROM follows f"
                    " JOIN users u ON u.id = f.following_id"
                    " WHERE f.follower_id = ? ORDER BY f.created_at", (uid,)),
                "followers": rows(
                    "SELECT u.username, f.created_at FROM follows f"
                    " JOIN users u ON u.id = f.follower_id"
                    " WHERE f.following_id = ? ORDER BY f.created_at", (uid,)),
                "messages": rows(
                    "SELECT m.id, s.username AS sender, r.username AS recipient,"
                    " m.body, m.created_at, m.read_at FROM messages m"
                    " JOIN users s ON s.id = m.sender_id"
                    " JOIN users r ON r.id = m.recipient_id"
                    " WHERE m.sender_id = ? OR m.recipient_id = ? ORDER BY m.id",
                    (uid, uid)),
                "inventory": rows(
                    "SELECT field, value, source, acquired_at FROM inventory"
                    " WHERE user_id = ? ORDER BY field, value", (uid,)),
                "mission_claims": rows(
                    "SELECT mission_key, claimed_at FROM mission_claims"
                    " WHERE user_id = ?", (uid,)),
                "crates": rows(
                    "SELECT id, source, created_at, opened_at, reward_field,"
                    " reward_value, reward_rarity FROM crates"
                    " WHERE user_id = ? ORDER BY id", (uid,)),
                "groups": rows(
                    "SELECT g.slug, g.name, gm.role, gm.joined_at"
                    " FROM group_members gm JOIN groups g ON g.id = gm.group_id"
                    " WHERE gm.user_id = ? ORDER BY gm.joined_at", (uid,)),
                "preferences": self._prefs(conn, uid),
                "stories": rows(
                    "SELECT id, body, image_name, media_kind, created_at,"
                    " expires_at FROM stories WHERE user_id = ? ORDER BY id",
                    (uid,)),
                "gifts": rows(
                    "SELECT g.id, s.username AS sender,"
                    " r.username AS recipient, g.field, g.value, g.message,"
                    " g.created_at FROM gifts g"
                    " JOIN users s ON s.id = g.sender_id"
                    " JOIN users r ON r.id = g.recipient_id"
                    " WHERE g.sender_id = ? OR g.recipient_id = ?"
                    " ORDER BY g.id", (uid, uid)),
                "animated_gifts": rows(
                    "SELECT g.id, s.username AS sender,"
                    " r.username AS recipient, g.gift_key, g.message,"
                    " g.created_at FROM animated_gifts g"
                    " JOIN users s ON s.id = g.sender_id"
                    " JOIN users r ON r.id = g.recipient_id"
                    " WHERE g.sender_id = ? OR g.recipient_id = ?"
                    " ORDER BY g.id", (uid, uid)),
                "wallet": {"balance": coin_balance(conn, uid)},
                "coin_transactions": rows(
                    "SELECT amount, reason, created_at FROM coin_transactions"
                    " WHERE user_id = ? ORDER BY id", (uid,)),
                "bookmarks": rows(
                    "SELECT post_id, created_at FROM bookmarks"
                    " WHERE user_id = ? ORDER BY created_at", (uid,)),
                "blocks": rows(
                    "SELECT u.username, b.created_at FROM blocks b"
                    " JOIN users u ON u.id = b.blocked_id"
                    " WHERE b.blocker_id = ? ORDER BY b.created_at", (uid,)),
                "poll_votes": rows(
                    "SELECT poll_id, option_id, created_at FROM poll_votes"
                    " WHERE user_id = ? ORDER BY created_at", (uid,)),
                "reports": rows(
                    "SELECT target_type, target_id, reason, status,"
                    " created_at FROM reports WHERE reporter_id = ?"
                    " ORDER BY id", (uid,)),
                "notifications": rows(
                    "SELECT kind, post_id, created_at, read_at"
                    " FROM notifications WHERE user_id = ? ORDER BY id",
                    (uid,)),
                "live": rows(
                    "SELECT id, title, started_at, ended_at"
                    " FROM live_sessions WHERE host_id = ? ORDER BY id",
                    (uid,)),
                "events": rows(
                    "SELECT event_id, created_at FROM event_rsvps"
                    " WHERE user_id = ?", (uid,)),
            }
            conn.execute(
                "INSERT INTO audit_log (user_id, action, detail, created_at)"
                " VALUES (?, 'data_export', ?, ?)",
                (uid, self._client_ip(), now_iso()))
        filename = f"orysa-{user['username']}-data.json"
        self._send_bytes(
            json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8"),
            "application/json; charset=utf-8",
            extra_headers=[("Content-Disposition",
                            f'attachment; filename="{filename}"')])

    def action_delete_account(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        confirm = str(data.get("confirm_username") or "").strip()
        password = str(data.get("password") or "")
        if confirm.lower() != user["username"].lower():
            conn.close()
            return self._error(
                "Введіть ваше ім'я користувача точно для підтвердження.",
                HTTPStatus.BAD_REQUEST)
        if not verify_password(password, user["password_hash"]):
            conn.close()
            return self._error("Пароль невірний.", HTTPStatus.FORBIDDEN)
        image_names = [row[0] for row in conn.execute(
            "SELECT image_name FROM posts WHERE author_id = ?"
            " AND image_name IS NOT NULL", (user["id"],)).fetchall()]
        image_names += [row[0] for row in conn.execute(
            "SELECT image_name FROM stories WHERE user_id = ?"
            " AND image_name IS NOT NULL", (user["id"],)).fetchall()]
        # Голосові DM і фото продуктів бренду: каскад прибирає рядки,
        # файли стирати треба явно, інакше лишаються сиротами.
        image_names += [row[0] for row in conn.execute(
            "SELECT voice_name FROM messages WHERE sender_id = ?"
            " AND voice_name IS NOT NULL", (user["id"],)).fetchall()]
        for (photos_json,) in conn.execute(
                "SELECT photos_json FROM product_submissions"
                " WHERE brand_id = ?", (user["id"],)).fetchall():
            try:
                for name in json.loads(photos_json or "[]"):
                    if isinstance(name, str):
                        image_names.append(name)
            except (ValueError, TypeError):
                pass
        with immediate(conn):
            # Чуже ескроу не горить при видаленні продавця: відкриті
            # пропозиції на його лотах повертаються покупцям.
            for offer in conn.execute(
                    "SELECT o.id, o.buyer_id, o.price_coins"
                    " FROM marketplace_offers o"
                    " JOIN marketplace_listings l ON l.id = o.listing_id"
                    " WHERE l.seller_id = ? AND o.buyer_id != ?"
                    " AND o.status IN ('pending', 'countered')",
                    (user["id"], user["id"])).fetchall():
                cursor = conn.execute(
                    "UPDATE marketplace_offers SET status = 'declined',"
                    " updated_at = ? WHERE id = ?"
                    " AND status IN ('pending', 'countered')",
                    (now_iso(), offer["id"]))
                if cursor.rowcount == 1:
                    self._credit_coins(
                        conn, offer["buyer_id"], offer["price_coins"],
                        "offer_refund", offer["id"])
            # Видання творця з чужими речами не каскадяться (500) і не
            # зникають: творець анонімізується в tombstone, роялті — йому.
            if conn.execute(
                    "SELECT 1 FROM limited_editions WHERE creator_id = ?",
                    (user["id"],)).fetchone():
                tomb = conn.execute(
                    "SELECT id FROM users WHERE username = 'orysa-deleted'"
                ).fetchone()
                if tomb is None:
                    cur = conn.execute(
                        "INSERT INTO users (username, display_name,"
                        " password_hash, is_private, created_at)"
                        " VALUES ('orysa-deleted', 'Видалений автор',"
                        " '!', 1, ?)", (now_iso(),))
                    tomb_id = cur.lastrowid
                else:
                    tomb_id = tomb["id"]
                conn.execute(
                    "UPDATE limited_editions SET creator_id = ?"
                    " WHERE creator_id = ?", (tomb_id, user["id"]))
            if user["email"]:
                conn.execute(
                    "DELETE FROM mail_outbox WHERE recipient = ?",
                    (user["email"],))
            # Каскад прибирає сесії, дописи, коментарі, повідомлення,
            # інвентар, власні спільноти тощо.
            conn.execute("DELETE FROM message_requests WHERE scope=?", (f"dm:{user['id']}",))
            conn.execute("UPDATE chat_groups SET revision=revision+1 WHERE id IN"
                         " (SELECT chat_id FROM chat_group_members WHERE user_id=?)", (user["id"],))
            conn.execute("DELETE FROM users WHERE id = ?", (user["id"],))
        conn.close()
        for image_name in image_names:
            self._remove_media_file(image_name)
        cleared = self._cookie_header("", 0)
        if self._wants_json():
            self._send_json({"ok": True, "deleted": True}, 200, [cleared])
        else:
            self._redirect("/", [cleared])

    def _authed_write(self) -> tuple[sqlite3.Connection, sqlite3.Row, dict] | None:
        """Спільний початок захищених дій: тіло запиту + вхід + CSRF."""
        try:
            data = self._read_body()
        except ValueError:
            self._error("Запит завеликий.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            return None
        return self._authed_write_data(data)

    def _authed_write_data(self, data: dict) -> tuple[sqlite3.Connection, sqlite3.Row, dict] | None:
        conn = connect(self.db_path)
        user = self._require_user(conn)
        if user is None:
            conn.close()
            return None
        path = urlparse(self.path).path
        economy = (
            path.rstrip("/") in ("/shop/buy", "/shop/checkout", "/gifts", "/gift-link", "/season/pass",
                     "/phygital/redeem", "/settings/business",
                     "/crates/open", "/season/claim")
            or re.fullmatch(r"/missions/[^/]+/claim", path)
            or re.fullmatch(r"/gift/[A-Za-z0-9_-]{20,80}/(claim|cancel)",
                            path)
            or path.startswith(("/marketplace/", "/plus/", "/brand/",
                               "/designer/"))
            or re.fullmatch(r"/users/[^/]+/gift", path)
            or re.fullmatch(r"/looks/\d+/buy", path)
            or re.fullmatch(r"/groups/[^/]+/channels/\d+/buy", path)
            or re.fullmatch(r"/city/events/\d+/ticket", path))
        if economy and user["is_ai"]:
            conn.close()
            self._error("ШІ-персонажі не беруть участі в економіці.",
                        HTTPStatus.FORBIDDEN)
            return None
        if economy and user["age_band"] != "18+":
            conn.close()
            self._error("Фінансові механіки доступні з 18 років.",
                        HTTPStatus.FORBIDDEN)
            return None
        if (self.headers.get("Authorization") or "").startswith("Bearer ") \
                and (economy or path.startswith("/settings/")
                     or path.startswith("/api-tokens")):
            conn.close()
            self._error("API-токену недоступні економіка й налаштування"
                        " акаунта.", HTTPStatus.FORBIDDEN)
            return None
        if self._is_restricted(user) and not (
                path.startswith(("/settings", "/appeals", "/logout",
                                 "/moderation/appeal"))
                or path in ("/logout",)):
            conn.close()
            self._error("Акаунт тимчасово обмежено модерацією.",
                        HTTPStatus.FORBIDDEN)
            return None
        if not self._check_csrf(user, data):
            conn.close()
            return None
        if self._rate_limited("write", str(user["id"])):
            conn.close()
            return None
        return conn, user, data

    def action_create_group(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        name = str(data.get("name") or "").strip()
        description = str(data.get("description") or "").strip()
        slug = str(data.get("slug") or "").strip().lower() or slugify(name)
        language = str(data.get("language") or "").strip().lower()[:10]
        city = str(data.get("city") or "").strip()[:60]
        category = str(data.get("category") or "").strip()[:40]
        privacy = str(data.get("privacy") or "public")
        if privacy not in ("public", "private"):
            privacy = "public"
        if user["age_band"] != "18+":
            privacy = "private"
        kind = str(data.get("kind") or "community")
        if kind not in ("community", "campus"):
            kind = "community"
        if language and not i18n.is_supported(language):
            conn.close()
            return self._error("Невідомий код мови спільноти.",
                               HTTPStatus.BAD_REQUEST)
        if not name or len(name) > LIMITS["group_name"]:
            conn.close()
            return self._error(
                f"Назва спільноти — від 1 до {LIMITS['group_name']} символів.",
                HTTPStatus.BAD_REQUEST)
        if len(description) > LIMITS["group_description"]:
            conn.close()
            return self._error(
                f"Опис — щонайбільше {LIMITS['group_description']} символів.",
                HTTPStatus.BAD_REQUEST)
        if not GROUP_SLUG_RE.fullmatch(slug):
            conn.close()
            return self._error(
                "Адреса спільноти: 3–40 символів, латиниця, цифри й дефіси.",
                HTTPStatus.BAD_REQUEST)
        try:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO groups (slug, name, description, owner_id,"
                    " language, city, category, kind, privacy, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (slug, name, description, user["id"], language, city,
                     category, kind, privacy, now_iso()))
                conn.execute(
                    "INSERT INTO group_members (group_id, user_id, role, joined_at)"
                    " VALUES (?, ?, 'owner', ?)",
                    (cursor.lastrowid, user["id"], now_iso()))
        except sqlite3.IntegrityError:
            conn.close()
            return self._error("Спільнота з такою адресою вже існує.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "slug": slug}, HTTPStatus.CREATED)
        else:
            self._redirect(f"/groups/{quote(slug)}")

    def action_group_membership(self, slug: str, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        group = conn.execute("SELECT * FROM groups WHERE slug = ?",
                             (slug,)).fetchone()
        if group is None:
            conn.close()
            return self._error("Спільноту не знайдено.", HTTPStatus.NOT_FOUND)
        member = conn.execute(
            "SELECT role FROM group_members WHERE group_id = ? AND user_id = ?",
            (group["id"], user["id"])).fetchone()
        if action == "join":
            owner = conn.execute(
                "SELECT age_band FROM users WHERE id = ?",
                (group["owner_id"],)).fetchone()
            if owner is not None and (
                    (owner["age_band"] == "18+") !=
                    (user["age_band"] == "18+")
                    or ("13-15" in {owner["age_band"], user["age_band"]}
                        and owner["age_band"] != user["age_band"])):
                conn.close()
                return self._error(
                    "Спільноти дорослих і неповнолітніх розділені.",
                    HTTPStatus.FORBIDDEN)
            if self._block_between(conn, user["id"], group["owner_id"]):
                conn.close()
                return self._error("Долучитися до цієї спільноти недоступно.",
                                   HTTPStatus.FORBIDDEN)
            if member is not None:
                result = {"ok": True, "member": True}
            elif group["privacy"] == "private":
                with conn:
                    conn.execute(
                        "INSERT OR IGNORE INTO group_join_requests"
                        " (group_id, user_id, created_at) VALUES (?, ?, ?)",
                        (group["id"], user["id"], now_iso()))
                result = {"ok": True, "member": False, "requested": True}
            else:
                with conn:
                    conn.execute(
                        "INSERT OR IGNORE INTO group_members"
                        " (group_id, user_id, role, joined_at)"
                        " VALUES (?, ?, 'member', ?)",
                        (group["id"], user["id"], now_iso()))
                result = {"ok": True, "member": True}
        elif action == "leave":
            if member is not None and member["role"] == "owner":
                conn.close()
                return self._error(
                    "Власник не може покинути власну спільноту; "
                    "її можна видалити.", HTTPStatus.BAD_REQUEST)
            with conn:
                conn.execute(
                    "DELETE FROM group_members WHERE group_id = ? AND user_id = ?",
                    (group["id"], user["id"]))
            result = {"ok": True, "member": False}
        else:  # delete
            if group["owner_id"] != user["id"]:
                conn.close()
                return self._error("Видалити спільноту може лише власник.",
                                   HTTPStatus.FORBIDDEN)
            with conn:
                conn.execute("DELETE FROM groups WHERE id = ?", (group["id"],))
            result = {"ok": True, "deleted": True}
        conn.close()
        if self._wants_json():
            self._send_json(result)
        elif action == "delete":
            self._redirect("/groups")
        else:
            self._redirect(f"/groups/{quote(slug)}")

    def _group_staff(self, conn, slug: str, user_id: int):
        return conn.execute(
            "SELECT g.*, gm.role AS my_role FROM groups g"
            " LEFT JOIN group_members gm ON gm.group_id = g.id"
            " AND gm.user_id = ? WHERE g.slug = ?",
            (user_id, slug)).fetchone()

    def action_group_settings(self, slug: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        group = self._group_staff(conn, slug, user["id"])
        if group is None or group["owner_id"] != user["id"]:
            conn.close()
            return self._error("Налаштування спільноти — лише власник.",
                               HTTPStatus.FORBIDDEN)
        privacy = str(data.get("privacy") or "public")
        rules = str(data.get("rules") or "").strip()[:1000]
        description = str(data.get("description")
                          or group["description"]).strip()[:300]
        if privacy not in ("public", "private"):
            conn.close()
            return self._error("Приватність: public або private.",
                               HTTPStatus.BAD_REQUEST)
        # sec-fresh4 P0-4: спільнота неповнолітнього власника не може
        # стати (чи лишитися) публічною через налаштування.
        if user["age_band"] != "18+" and privacy == "public":
            conn.close()
            return self._error(
                "Спільноти неповнолітніх можуть бути лише приватними.",
                HTTPStatus.FORBIDDEN)
        if user["age_band"] != "18+":
            privacy = "private"
        with conn:
            conn.execute(
                "UPDATE groups SET privacy = ?, rules = ?,"
                " description = ? WHERE id = ?",
                (privacy, rules, description, group["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "privacy": privacy})
        else:
            self._redirect(f"/groups/{quote(slug)}")

    def action_group_request(self, slug: str, requester_id: int,
                             action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        group = self._group_staff(conn, slug, user["id"])
        if group is None or group["my_role"] not in ("owner", "moderator"):
            conn.close()
            return self._error("Запити розглядають власник і модератори.",
                               HTTPStatus.FORBIDDEN)
        with conn:
            cursor = conn.execute(
                "DELETE FROM group_join_requests"
                " WHERE group_id = ? AND user_id = ?",
                (group["id"], requester_id))
            if cursor.rowcount == 1 and action == "approve":
                ages = conn.execute(
                    "SELECT (SELECT age_band FROM users WHERE id = ?)"
                    " AS owner_age, (SELECT age_band FROM users"
                    " WHERE id = ?) AS requester_age",
                    (group["owner_id"], requester_id)).fetchone()
                if (ages["owner_age"] == "18+") != \
                        (ages["requester_age"] == "18+") or (
                        "13-15" in {ages["owner_age"], ages["requester_age"]}
                        and ages["owner_age"] != ages["requester_age"]):
                    conn.close()
                    return self._error(
                        "Спільноти дорослих і неповнолітніх розділені.",
                        HTTPStatus.FORBIDDEN)
                conn.execute(
                    "INSERT OR IGNORE INTO group_members"
                    " (group_id, user_id, role, joined_at)"
                    " VALUES (?, ?, 'member', ?)",
                    (group["id"], requester_id, now_iso()))
        conn.close()
        if cursor.rowcount != 1:
            return self._error("Запит не знайдено.", HTTPStatus.NOT_FOUND)
        if self._wants_json():
            self._send_json({"ok": True, "approved": action == "approve"})
        else:
            self._redirect(f"/groups/{quote(slug)}")

    def action_group_member_role(self, slug: str, username: str,
                                 action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        group = self._group_staff(conn, slug, user["id"])
        if group is None:
            conn.close()
            return self._error("Спільноту не знайдено.",
                               HTTPStatus.NOT_FOUND)
        target = conn.execute(
            "SELECT u.id, gm.role FROM users u"
            " JOIN group_members gm ON gm.user_id = u.id"
            " AND gm.group_id = ? WHERE u.username = ? COLLATE NOCASE",
            (group["id"], username)).fetchone()
        if target is None or target["role"] == "owner":
            conn.close()
            return self._error("Учасника не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if action in ("promote", "demote"):
            if group["owner_id"] != user["id"]:
                conn.close()
                return self._error("Ролі призначає власник.",
                                   HTTPStatus.FORBIDDEN)
            new_role = "moderator" if action == "promote" else "member"
            with conn:
                conn.execute(
                    "UPDATE group_members SET role = ?"
                    " WHERE group_id = ? AND user_id = ?",
                    (new_role, group["id"], target["id"]))
            result = {"ok": True, "role": new_role}
        else:  # remove: owner or moderator (not moderators by moderators)
            if group["my_role"] not in ("owner", "moderator") or (
                    group["my_role"] == "moderator"
                    and target["role"] == "moderator"):
                conn.close()
                return self._error("Видаляти учасників можуть власник"
                                   " і модератори.", HTTPStatus.FORBIDDEN)
            with conn:
                conn.execute(
                    "DELETE FROM group_members"
                    " WHERE group_id = ? AND user_id = ?",
                    (group["id"], target["id"]))
            result = {"ok": True, "removed": True}
        conn.close()
        if self._wants_json():
            self._send_json(result)
        else:
            self._redirect(f"/groups/{quote(slug)}")

    def action_create_event(self, slug: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        group = conn.execute(
            "SELECT g.id FROM groups g JOIN group_members gm"
            " ON gm.group_id = g.id AND gm.user_id = ? WHERE g.slug = ?",
            (user["id"], slug)).fetchone()
        if group is None:
            conn.close()
            return self._error(
                "Події можуть створювати лише учасники спільноти.",
                HTTPStatus.FORBIDDEN)
        kind = str(data.get("kind") or "meetup")
        if kind == "meetup" and user["age_band"] != "18+":
            conn.close()
            return self._error(
                "Офлайн-зустрічі доступні лише дорослим.",
                HTTPStatus.FORBIDDEN)
        title = str(data.get("title") or "").strip()
        description = str(data.get("description") or "").strip()
        starts_raw = str(data.get("starts_at") or "").strip()
        try:
            starts_dt = datetime.fromisoformat(starts_raw)
        except ValueError:
            conn.close()
            return self._error("Вкажіть коректну дату й час події.",
                               HTTPStatus.BAD_REQUEST)
        if starts_dt.tzinfo is None:
            starts_dt = starts_dt.replace(tzinfo=timezone.utc)
        if starts_dt <= datetime.now(timezone.utc):
            conn.close()
            return self._error("Дата події має бути в майбутньому.",
                               HTTPStatus.BAD_REQUEST)
        starts_at = starts_dt.astimezone(timezone.utc).isoformat(
            timespec="seconds")
        ends_at = None
        ends_raw = str(data.get("ends_at") or "").strip()
        if ends_raw:
            try:
                ends_dt = datetime.fromisoformat(ends_raw)
            except ValueError:
                conn.close()
                return self._error("Некоректний дедлайн турніру.",
                                   HTTPStatus.BAD_REQUEST)
            if ends_dt.tzinfo is None:
                ends_dt = ends_dt.replace(tzinfo=timezone.utc)
            if ends_dt <= starts_dt:
                conn.close()
                return self._error(
                    "Дедлайн має бути після початку події.",
                    HTTPStatus.BAD_REQUEST)
            ends_at = ends_dt.astimezone(timezone.utc).isoformat(
                timespec="seconds")
        elif kind == "contest":
            ends_at = (starts_dt + timedelta(days=7)).astimezone(
                timezone.utc).isoformat(timespec="seconds")
        if kind not in ("meetup", "contest") or not title or len(title) > 80 \
                or len(description) > 300:
            conn.close()
            return self._error(
                "Назва події — до 80 символів, опис — до 300.",
                HTTPStatus.BAD_REQUEST)
        with conn:
            cursor = conn.execute(
                "INSERT INTO group_events (group_id, created_by, kind, title,"
                " description, starts_at, ends_at, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (group["id"], user["id"], kind, title, description,
                 starts_at, ends_at, now_iso()))
        event_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": event_id, "kind": kind,
                             "ends_at": ends_at}, HTTPStatus.CREATED)
        else:
            self._redirect(f"/groups/{quote(slug)}")

    def _finalize_due_contests(self, conn: sqlite3.Connection) -> None:
        """Турніри з дедлайном, що минув, завершуються самі: переможець,
        нагородний ящик, архів результату. Раніше турнір не завершувався
        ніколи (помічник №21)."""
        due = conn.execute(
            "SELECT id, created_by FROM group_events"
            " WHERE kind = 'contest' AND status = 'open'"
            " AND ends_at IS NOT NULL AND ends_at <= ?",
            (now_iso(),)).fetchall()
        for event in due:
            winner = conn.execute(
                "SELECT ce.id, ce.user_id,"
                " (SELECT COUNT(*) FROM contest_votes v"
                "  WHERE v.entry_id = ce.id) AS votes"
                " FROM contest_entries ce WHERE ce.event_id = ?"
                " ORDER BY votes DESC, ce.id ASC LIMIT 1",
                (event["id"],)).fetchone()
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE group_events SET status = 'finished',"
                    " winner_entry_id = ?, finalized_at = ?"
                    " WHERE id = ? AND status = 'open'",
                    (winner["id"] if winner else None, now_iso(),
                     event["id"]))
                if cursor.rowcount != 1 or winner is None:
                    continue
                conn.execute(
                    "INSERT INTO crates (user_id, source, created_at)"
                    " VALUES (?, 'contest_win', ?)",
                    (winner["user_id"], now_iso()))
                if winner["user_id"] != event["created_by"]:
                    self._notify(conn, winner["user_id"],
                                 event["created_by"], "gift")

    def action_event_participate(self, event_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        self._finalize_due_contests(conn)
        event = conn.execute(
            "SELECT e.*, g.slug FROM group_events e"
            " JOIN groups g ON g.id = e.group_id WHERE e.id = ?",
            (event_id,)).fetchone()
        if event is None:
            conn.close()
            return self._error("Подію не знайдено.", HTTPStatus.NOT_FOUND)
        member = conn.execute(
            "SELECT 1 FROM group_members WHERE group_id = ? AND user_id = ?",
            (event["group_id"], user["id"])).fetchone()
        if member is None:
            conn.close()
            return self._error(
                "Брати участь можуть лише учасники спільноти.",
                HTTPStatus.FORBIDDEN)
        if action == "rsvp":
            # sec-fresh4 P0-4: офлайн-зустрічі — лише 18+ учасники
            # (створення вже гейтиться, участь досі була без гейта).
            if event["kind"] == "meetup" and user["age_band"] != "18+":
                conn.close()
                return self._error(
                    "Офлайн-зустрічі доступні лише повнолітнім учасникам.",
                    HTTPStatus.FORBIDDEN)
            existing = conn.execute(
                "SELECT 1 FROM event_rsvps WHERE event_id = ? AND user_id = ?",
                (event_id, user["id"])).fetchone()
            with conn:
                if existing:
                    conn.execute(
                        "DELETE FROM event_rsvps"
                        " WHERE event_id = ? AND user_id = ?",
                        (event_id, user["id"]))
                    attending = False
                else:
                    conn.execute(
                        "INSERT INTO event_rsvps (event_id, user_id, created_at)"
                        " VALUES (?, ?, ?)", (event_id, user["id"], now_iso()))
                    attending = True
            result = {"ok": True, "attending": attending}
        else:  # enter contest with current look
            if event["kind"] != "contest":
                conn.close()
                return self._error("Це не турнір образів.",
                                   HTTPStatus.BAD_REQUEST)
            if event["status"] == "finished":
                conn.close()
                return self._error("Турнір уже завершено.",
                                   HTTPStatus.BAD_REQUEST)
            config = avatar_config_of(user)
            with conn:
                conn.execute(
                    "INSERT INTO contest_entries"
                    " (event_id, user_id, avatar_config, created_at)"
                    " VALUES (?, ?, ?, ?)"
                    " ON CONFLICT(event_id, user_id) DO UPDATE SET"
                    " avatar_config = excluded.avatar_config",
                    (event_id, user["id"], json.dumps(config), now_iso()))
            result = {"ok": True, "entered": True}
        conn.close()
        if self._wants_json():
            self._send_json(result)
        else:
            self._redirect(f"/groups/{quote(event['slug'])}")

    def action_contest_vote(self, entry_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        self._finalize_due_contests(conn)
        entry = conn.execute(
            "SELECT ce.*, g.slug, e.group_id, e.status AS event_status"
            " FROM contest_entries ce"
            " JOIN group_events e ON e.id = ce.event_id"
            " JOIN groups g ON g.id = e.group_id WHERE ce.id = ?",
            (entry_id,)).fetchone()
        if entry is None:
            conn.close()
            return self._error("Заявку не знайдено.", HTTPStatus.NOT_FOUND)
        member = conn.execute(
            "SELECT 1 FROM group_members WHERE group_id = ? AND user_id = ?",
            (entry["group_id"], user["id"])).fetchone()
        if member is None:
            conn.close()
            return self._error(
                "Голосувати можуть лише учасники спільноти.",
                HTTPStatus.FORBIDDEN)
        if entry["event_status"] == "finished":
            conn.close()
            return self._error("Турнір уже завершено: голосування закрито.",
                               HTTPStatus.BAD_REQUEST)
        if entry["user_id"] == user["id"]:
            conn.close()
            return self._error("За власний образ голосувати не можна.",
                               HTTPStatus.BAD_REQUEST)
        if self._block_between(conn, user["id"], entry["user_id"]):
            conn.close()
            return self._error("Голосування недоступне.",
                               HTTPStatus.FORBIDDEN)
        existing = conn.execute(
            "SELECT 1 FROM contest_votes WHERE entry_id = ? AND user_id = ?",
            (entry_id, user["id"])).fetchone()
        with conn:
            if existing:
                conn.execute(
                    "DELETE FROM contest_votes WHERE entry_id = ? AND user_id = ?",
                    (entry_id, user["id"]))
                voted = False
            else:
                # Один голос на турнір: попередній за іншу заявку знімається.
                conn.execute(
                    "DELETE FROM contest_votes WHERE user_id = ?"
                    " AND entry_id IN (SELECT id FROM contest_entries"
                    " WHERE event_id = ?)",
                    (user["id"], entry["event_id"]))
                conn.execute(
                    "INSERT INTO contest_votes (entry_id, user_id, created_at)"
                    " VALUES (?, ?, ?)", (entry_id, user["id"], now_iso()))
                voted = True
        count = conn.execute(
            "SELECT COUNT(*) FROM contest_votes WHERE entry_id = ?",
            (entry_id,)).fetchone()[0]
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "voted": voted, "vote_count": count})
        else:
            self._redirect(f"/groups/{quote(entry['slug'])}")

    def action_send_gift(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        field = str(data.get("field") or "")
        value = str(data.get("value") or "")
        username = str(data.get("username") or "").strip().lstrip("@")
        message = str(data.get("message") or "").strip()[:200]
        rarity = ITEM_RARITY.get(field, {}).get(value)
        if rarity is None or rarity == "common":
            conn.close()
            return self._error(
                "Дарувати можна лише рідкісні, епічні або легендарні речі.",
                HTTPStatus.BAD_REQUEST)
        if conn.execute(
                "SELECT 1 FROM edition_items i"
                " JOIN limited_editions e ON e.id = i.edition_id"
                " WHERE i.owner_id = ? AND e.field = ? AND e.value = ?",
                (user["id"], field, value)).fetchone():
            conn.close()
            return self._error(
                "Тиражні речі передаються лише через маркетплейс,"
                " щоб серійник не дублювався.",
                HTTPStatus.BAD_REQUEST)
        recipient = conn.execute(
            "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
            (username,)).fetchone()
        if recipient is None:
            conn.close()
            return self._error("Користувача не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if recipient["id"] == user["id"]:
            conn.close()
            return self._error("Не можна дарувати собі.",
                               HTTPStatus.BAD_REQUEST)
        if recipient["age_band"] != "18+" or recipient["is_ai"]:
            conn.close()
            return self._error(
                "Подарунки з монетами — лише дорослим людям.",
                HTTPStatus.FORBIDDEN)
        if self._block_between(conn, user["id"], recipient["id"]):
            conn.close()
            return self._error("Подарунок цьому користувачу недоступний.",
                               HTTPStatus.FORBIDDEN)
        owned = owned_items(conn, user["id"])
        if (field, value) not in owned:
            conn.close()
            return self._error("Цієї речі немає у вашій колекції.",
                               HTTPStatus.FORBIDDEN)
        if (field, value) in owned_items(conn, recipient["id"]):
            conn.close()
            return self._error(
                "У цього користувача вже є така річ.",
                HTTPStatus.BAD_REQUEST)
        label = dict(AVATAR_OPTIONS[field])[value]
        try:
            with immediate(conn):
                cursor = conn.execute(
                    "DELETE FROM inventory WHERE user_id = ? AND field = ?"
                    " AND value = ?", (user["id"], field, value))
                if cursor.rowcount != 1:
                    raise _RaceLost
                conn.execute(
                    "INSERT INTO inventory (user_id, field, value, source,"
                    " acquired_at) VALUES (?, ?, ?, 'gift', ?)",
                    (recipient["id"], field, value, now_iso()))
                conn.execute(
                    "INSERT INTO gifts (sender_id, recipient_id, field, value,"
                    " message, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (user["id"], recipient["id"], field, value, message,
                     now_iso()))
                # Якщо річ була вдягнена — повертаємо базовий варіант.
                reset_equipped_item(conn, user["id"], field, value)
                self._notify(conn, recipient["id"], user["id"], "gift")
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error(
                "Річ уже передано або отримувач її має.",
                HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "gift": label,
                             "recipient": recipient["username"]})
        else:
            self._redirect("/collections")

    def _gift_ticket(self, conn, token: str):
        """Квиток подарунка за хешем; прострочений повертає річ власнику."""
        row = conn.execute(
            "SELECT t.*, u.username AS sender_name, u.display_name"
            " AS sender_display FROM gift_tickets t"
            " JOIN users u ON u.id = t.sender_id WHERE t.token_hash = ?",
            (_token_hash(token),)).fetchone()
        if (row is not None and row["claimed_at"] is None
                and row["returned_at"] is None
                and row["expires_at"] <= now_iso()):
            try:
                with immediate(conn):
                    cur = conn.execute(
                        "UPDATE gift_tickets SET returned_at = ?"
                        " WHERE id = ? AND claimed_at IS NULL"
                        " AND returned_at IS NULL",
                        (now_iso(), row["id"]))
                    if cur.rowcount == 1:
                        conn.execute(
                            "INSERT OR IGNORE INTO inventory"
                            " (user_id, field, value, source, acquired_at)"
                            " VALUES (?, ?, ?, 'gift-return', ?)",
                            (row["sender_id"], row["field"], row["value"],
                             now_iso()))
            except sqlite3.Error:
                pass
            row = conn.execute(
                "SELECT t.*, u.username AS sender_name, u.display_name"
                " AS sender_display FROM gift_tickets t"
                " JOIN users u ON u.id = t.sender_id WHERE t.id = ?",
                (row["id"],)).fetchone()
        return row

    def _sweep_gift_tickets(self, conn, user_id: int) -> None:
        """Прострочені подарунки повертаються самі, без відкриття посилання."""
        rows = conn.execute(
            "SELECT id, field, value FROM gift_tickets"
            " WHERE sender_id = ? AND claimed_at IS NULL"
            " AND returned_at IS NULL AND expires_at <= ?",
            (user_id, now_iso())).fetchall()
        for row in rows:
            try:
                with immediate(conn):
                    cur = conn.execute(
                        "UPDATE gift_tickets SET returned_at = ?"
                        " WHERE id = ? AND claimed_at IS NULL"
                        " AND returned_at IS NULL",
                        (now_iso(), row["id"]))
                    if cur.rowcount == 1:
                        conn.execute(
                            "INSERT OR IGNORE INTO inventory"
                            " (user_id, field, value, source, acquired_at)"
                            " VALUES (?, ?, ?, 'gift-return', ?)",
                            (user_id, row["field"], row["value"],
                             now_iso()))
            except sqlite3.Error:
                pass

    def action_create_gift_link(self) -> None:
        """Подарунок людині поза Orysa: річ в ескроу, посилання на 30 днів."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        field = str(data.get("field") or "")
        value = str(data.get("value") or "")
        message = str(data.get("message") or "").strip()[:200]
        rarity = ITEM_RARITY.get(field, {}).get(value)
        if rarity is None or rarity == "common":
            conn.close()
            return self._error(
                "Дарувати можна лише рідкісні, епічні або легендарні речі.",
                HTTPStatus.BAD_REQUEST)
        if conn.execute(
                "SELECT 1 FROM edition_items i"
                " JOIN limited_editions e ON e.id = i.edition_id"
                " WHERE i.owner_id = ? AND e.field = ? AND e.value = ?",
                (user["id"], field, value)).fetchone():
            conn.close()
            return self._error(
                "Тиражні речі передаються лише через маркетплейс,"
                " щоб серійник не дублювався.",
                HTTPStatus.BAD_REQUEST)
        token = secrets.token_urlsafe(32)
        expires = (datetime.now(timezone.utc)
                   + timedelta(days=30)).isoformat(timespec="seconds")
        try:
            with immediate(conn):
                cur = conn.execute(
                    "DELETE FROM inventory WHERE user_id = ? AND field = ?"
                    " AND value = ?", (user["id"], field, value))
                if cur.rowcount != 1:
                    raise _RaceLost
                conn.execute(
                    "INSERT INTO gift_tickets (sender_id, token_hash, field,"
                    " value, message, created_at, expires_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (user["id"], _token_hash(token), field, value, message,
                     now_iso(), expires))
                reset_equipped_item(conn, user["id"], field, value)
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error("Цієї речі немає у вашій колекції.",
                               HTTPStatus.FORBIDDEN)
        conn.close()
        url = f"/gift/{token}"
        if self._wants_json():
            return self._send_json({"ok": True, "url": url,
                                    "expires_at": expires})
        label = dict(AVATAR_OPTIONS[field])[value]
        content = f"""
        <section class="card empty">
          <span class="item-icon">{icon('gift')}</span>
          <h1>{self._p('Подарунок готовий')}</h1>
          <p><strong>{esc(label)}</strong> чекає в ескроу 30 днів.
             Надішліть посилання людині — вона забере річ після
             реєстрації. Не забере — річ повернеться вам.</p>
          <input type="text" readonly value="{esc(url)}"
                 aria-label="Посилання-подарунок"
                 data-select-on-click>
          <p><a class="btn btn-primary" href="{esc(url)}">
             {self._p('Відкрити подарунок')}</a>
             <a class="btn" href="/collections">{self._p('Колекції')}</a></p>
        </section>"""
        self._send_html(self._page("Подарунок готовий", content, user))

    def page_gift_ticket(self, token: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            row = self._gift_ticket(conn, token)
        if row is None:
            return self._error("Подарунок не знайдено.",
                               HTTPStatus.NOT_FOUND)
        label = dict(AVATAR_OPTIONS.get(row["field"], [])).get(
            row["value"], row["value"])
        rarity = ITEM_RARITY.get(row["field"], {}).get(row["value"], "rare")
        if row["claimed_at"]:
            state = "<p>Цей подарунок уже забрали.</p>"
        elif row["returned_at"]:
            state = "<p>Термін минув, річ повернулась дарувальнику.</p>"
        elif viewer is None:
            state = f"""
          <p>Зареєструйтесь або увійдіть, щоб забрати річ.
             Подарунки доступні з 18 років.</p>
          <p><a class="btn btn-primary" href="/register">
             {self._p('Створити акаунт')}</a>
             <a class="btn" href="/login">{self._p('Увійти')}</a></p>"""
        elif viewer["id"] == row["sender_id"]:
            state = f"""
          <p>Це ваш подарунок. Надішліть посилання людині або
             скасуйте — річ повернеться одразу.</p>
          <form method="post" action="/gift/{esc(token)}/cancel">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <button type="submit" class="btn btn-secondary">
              {self._p('Скасувати подарунок')}</button>
          </form>"""
        elif viewer["age_band"] != "18+" or viewer["is_ai"]:
            state = "<p>Подарунки доступні лише дорослим людям.</p>"
        else:
            state = f"""
          <form method="post" action="/gift/{esc(token)}/claim">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <button type="submit" class="btn btn-primary">
              {icon('gift')} {self._p('Забрати подарунок')}</button>
          </form>"""
        content = f"""
        <section class="card empty">
          <div class="item-stage rarity-border-{esc(rarity)}">
            <span class="item-icon">{icon('gift')}</span>
          </div>
          <h1>{esc(label)}</h1>
          <p class="muted">від @{esc(row['sender_name'])}
             · <span class="rarity-tag rarity-{esc(rarity)}">
             {esc(RARITY_LABELS.get(rarity, rarity))}</span></p>
          {f'<p>{esc(row["message"])}</p>' if row['message'] else ''}
          {state}
        </section>"""
        self._send_html(self._page("Подарунок", content, viewer))

    def action_gift_ticket(self, token: str, verb: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        row = self._gift_ticket(conn, token)
        if row is None or row["claimed_at"] or row["returned_at"]:
            conn.close()
            return self._error("Подарунок уже недоступний.",
                               HTTPStatus.BAD_REQUEST)
        try:
            with immediate(conn):
                if verb == "cancel":
                    if row["sender_id"] != user["id"]:
                        raise _RaceLost
                    cur = conn.execute(
                        "UPDATE gift_tickets SET returned_at = ?"
                        " WHERE id = ? AND claimed_at IS NULL"
                        " AND returned_at IS NULL",
                        (now_iso(), row["id"]))
                    if cur.rowcount != 1:
                        raise _RaceLost
                    conn.execute(
                        "INSERT OR IGNORE INTO inventory"
                        " (user_id, field, value, source, acquired_at)"
                        " VALUES (?, ?, ?, 'gift-return', ?)",
                        (user["id"], row["field"], row["value"], now_iso()))
                else:
                    if row["sender_id"] == user["id"]:
                        raise _RaceLost
                    if self._block_between(conn, user["id"],
                                           row["sender_id"]):
                        raise _RaceLost
                    if (row["field"], row["value"]) in owned_items(
                            conn, user["id"]):
                        raise _RaceLost
                    cur = conn.execute(
                        "UPDATE gift_tickets SET claimed_by = ?,"
                        " claimed_at = ? WHERE id = ?"
                        " AND claimed_at IS NULL AND returned_at IS NULL",
                        (user["id"], now_iso(), row["id"]))
                    if cur.rowcount != 1:
                        raise _RaceLost
                    conn.execute(
                        "INSERT INTO inventory (user_id, field, value,"
                        " source, acquired_at) VALUES (?, ?, ?, 'gift', ?)",
                        (user["id"], row["field"], row["value"], now_iso()))
                    conn.execute(
                        "INSERT INTO gifts (sender_id, recipient_id, field,"
                        " value, message, created_at)"
                        " VALUES (?, ?, ?, ?, ?, ?)",
                        (row["sender_id"], user["id"], row["field"],
                         row["value"], row["message"], now_iso()))
                    self._notify(conn, row["sender_id"], user["id"], "gift")
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error("Подарунок уже недоступний.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            return self._send_json({"ok": True, "verb": verb})
        self._redirect("/collections")

    def page_stories(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            author = conn.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
                (username,)).fetchone()
            if author is None:
                return self._error("Користувача не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            if viewer is not None and self._block_between(
                    conn, viewer["id"], author["id"]):
                return self._error("Історії недоступні.",
                                   HTTPStatus.FORBIDDEN)
            viewer_id = viewer["id"] if viewer else 0
            own_stories = viewer is not None and viewer["id"] == author["id"]
            age_ok = own_stories or (
                viewer is not None
                and ((author["age_band"] == "18+")
                     == (viewer["age_band"] == "18+")
                     or self._mutual_follow(conn, viewer["id"],
                                            author["id"])))
            public_ok = (author["age_band"] == "18+"
                         and not author["is_private"])
            if not own_stories and (not age_ok or (
                    author["age_band"] != "18+" and viewer is None)):
                return self._error("Історії недоступні.",
                                   HTTPStatus.FORBIDDEN)
            # Найновіші 50 історій у хронологічному порядку: раніше
            # запит не мав жодної стелі (кожна історія — окрема картка
            # з медіа), хоча сусідні списки обмежені всюди.
            stories = conn.execute(
                "SELECT * FROM (SELECT * FROM stories"
                " WHERE user_id = ? AND expires_at > ?"
                " AND ((audience = 'public' AND ? = 1) OR user_id = ?"
                " OR (EXISTS(SELECT 1 FROM close_friends cf"
                " WHERE cf.owner_id = stories.user_id AND cf.friend_id = ?)"
                " AND ? = 1))"
                " ORDER BY id DESC LIMIT 50)"
                " ORDER BY created_at ASC, id ASC",
                (author["id"], now_iso(), 1 if public_ok else 0,
                 viewer_id, viewer_id, 1 if age_ok else 0)).fetchall()
        items = []
        for story_index, story in enumerate(stories):
            media = ""
            if story["image_name"] and MEDIA_NAME_RE.fullmatch(story["image_name"]):
                if story["media_kind"] == "video":
                    # Лише перша історія грає сама: десять autoplay-відео
                    # на сторінці з'їдають трафік і батарею глядача.
                    play = ("controls autoplay muted loop playsinline"
                            if story_index == 0 else
                            'controls preload="none" muted loop playsinline')
                    media = (f'<video class="post-image post-video" '
                             f'src="/media/{story["image_name"]}" '
                             f'aria-label="Відеоісторія користувача '
                             f'{esc(author["display_name"])}" '
                             f'{play}></video>')
                else:
                    # Як і з відео вище: пріоритет — лише першій історії.
                    # Усі фото з fetchpriority="high" змагалися за канал
                    # і гальмували перший екран; решта — lazy/low.
                    prio = ('fetchpriority="high"' if story_index == 0
                            else 'loading="lazy" fetchpriority="low"')
                    media = (f'<img class="post-image" '
                             f'src="/media/{story["image_name"]}" '
                             f'alt="Історія користувача {esc(author["display_name"])}"'
                             f'{self._dims_attr(story)} '
                             f'decoding="async" {prio}>')
            delete = ""
            if viewer is not None and viewer["id"] == author["id"]:
                delete = f"""
                <form method="post" action="/stories/{story["id"]}/delete"
                      data-confirm="Видалити цю історію?">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="btn btn-secondary">{self._p('Видалити')}</button>
                </form>"""
            items.append(f"""
            <article class="card story-card">
              {media}
              {f'<p class="post-body">{linkify_hashtags(story["body"])}</p>' if story["body"] else ""}
              <p class="muted">{esc(format_datetime(story["created_at"]))}</p>
              {delete}
              {self._report_form(viewer, "story", story["id"], "Поскаржитися на історію") if viewer is not None and viewer["id"] != author["id"] else ""}
            </article>""")
        if not items:
            items.append('<section class="card empty"><p>Активних історій '
                         'немає — вони живуть 24 години.</p></section>')
        content = (f'<h1>Історії: {esc(author["display_name"])}</h1>'
                   + "".join(items)
                   + '<p><a class="btn btn-secondary" href="/">До стрічки</a></p>')
        self._send_html(self._page(
            f'Історії {author["display_name"]}', content, viewer))

    def action_create_story(self) -> None:
        files: dict = {}
        if (self.headers.get("Content-Type") or "").startswith("multipart/form-data"):
            try:
                data, files = self._read_multipart()
            except ValueError:
                return self._error("Запит завеликий або некоректний.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            ctx = self._authed_write_data(data)
        else:
            ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        body = str(data.get("body") or "").strip()[:280]
        audience = str(data.get("audience") or "public")
        if user["age_band"] != "18+":
            audience = "close"  # історії дітей ніколи не публічні
        if audience not in ("public", "close"):
            conn.close()
            return self._error("Невідома аудиторія історії.",
                               HTTPStatus.BAD_REQUEST)
        upload = files.get("image")
        if upload is None:
            conn.close()
            return self._error("Додайте фото або відео до історії.",
                               HTTPStatus.BAD_REQUEST)
        _name, _type, payload = upload
        media_width = media_height = 0
        video = inspect_video(payload)
        if video is not None:
            if len(payload) > MAX_VIDEO_BYTES:
                conn.close()
                return self._error("Відео завелике.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            media_kind, extension = "video", video[0]
        else:
            if len(payload) > MAX_IMAGE_BYTES:
                conn.close()
                return self._error("Зображення завелике.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            inspected = inspect_image(payload)
            if inspected is None:
                conn.close()
                return self._error(
                    "Підтримуються зображення PNG/JPEG/GIF/WebP або відео MP4/WebM.",
                    HTTPStatus.BAD_REQUEST)
            media_kind, extension = "image", inspected[0]
            media_width, media_height = inspected[2], inspected[3]
        guard = self._media_guard(conn, user, len(payload))
        if guard:
            conn.close()
            return self._error(guard, HTTPStatus.INSUFFICIENT_STORAGE)
        image_name = f"{secrets.token_hex(16)}.{extension}"
        upload_dir = Path(self.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)
        saved_path = upload_dir / image_name
        saved_path.write_bytes(strip_media_metadata(payload, extension))
        expires = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()
        try:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO stories (user_id, body, image_name,"
                    " media_kind, media_width, media_height, audience,"
                    " created_at, expires_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (user["id"], body, image_name, media_kind, media_width,
                     media_height, audience, now_iso(), expires))
        except Exception:
            saved_path.unlink(missing_ok=True)
            conn.close()
            raise
        story_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": story_id,
                             "expires_at": expires}, HTTPStatus.CREATED)
        else:
            self._redirect(f"/stories/{quote(user['username'])}")

    def action_delete_story(self, story_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        story = conn.execute("SELECT * FROM stories WHERE id = ?",
                             (story_id,)).fetchone()
        if story is None:
            conn.close()
            return self._error("Історію не знайдено.", HTTPStatus.NOT_FOUND)
        if story["user_id"] != user["id"]:
            conn.close()
            return self._error("Можна видаляти лише власні історії.",
                               HTTPStatus.FORBIDDEN)
        with conn:
            conn.execute("DELETE FROM stories WHERE id = ?", (story_id,))
        conn.close()
        self._remove_media_file(story["image_name"])
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect("/")

    def page_runway(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            owned = owned_items(conn, viewer["id"]) if viewer else set()
            balance = coin_balance(conn, viewer["id"]) if viewer else 0
        body = runway.page(viewer, owned, balance, self._runway_prices(),
                           self._language(viewer), static_version(), APP_NAME)
        self._send_html(body, extra_headers=[("Cache-Control", "private, no-store")])

    @staticmethod
    def _runway_prices():
        return {v: SHOP_PRICES[ITEM_RARITY[f][v]] for f, v in runway.PIECES}

    def action_world_choice(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        try:
            item, value = data.get("item"), data.get("value")
            if (item not in ("coat", "like", "bookmark") or type(value) is not int
                    or not 0 <= value <= (3 if item == "coat" else 1)):
                return self._error("Некоректний вибір.", HTTPStatus.BAD_REQUEST)
            with immediate(conn):
                conn.execute("INSERT INTO world_choices(user_id,item,value) VALUES (?,?,?) "
                             "ON CONFLICT(user_id,item) DO UPDATE SET value=excluded.value",
                             (user["id"], item, value))
            self._send_json({"ok": True})
        finally:
            conn.close()

    def action_runway_checkout(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        uid = user["id"]
        try:
            try:
                items, total = runway.price_cart(data.get("items"), self._runway_prices())
            except ValueError:
                return self._error("Некоректний кошик.", HTTPStatus.BAD_REQUEST)
            if type(data.get("total")) is not int or data["total"] != total:
                return self._error("Ціна змінилася. Оновіть сторінку.", HTTPStatus.CONFLICT)
            replay = False
            try:
                with immediate(conn):
                    receipt = json.dumps({"items": sorted(items), "total": total})
                    self._idem_claim(conn, uid, data, receipt=receipt)
                    if owned_items(conn, uid) & items:
                        raise _RaceLost
                    debit = conn.execute(
                        "UPDATE wallets SET balance = balance - ?"
                        " WHERE user_id = ? AND balance >= ?", (total, uid, total))
                    if debit.rowcount != 1:
                        raise _RaceLost
                    stamp = now_iso()
                    for field, value in items:
                        conn.execute(
                            "INSERT INTO inventory (user_id, field, value, source,"
                            " acquired_at) VALUES (?, ?, ?, 'shop', ?)",
                            (uid, field, value, stamp))
                    conn.execute(
                        "INSERT INTO coin_transactions (user_id, amount, reason,"
                        " created_at) VALUES (?, ?, 'shop', ?)", (uid, -total, stamp))
            except _IdemReplay:
                replay = True
            except _IdemConflict:
                return self._error("Перевірте попередню покупку й оновіть кошик.",
                                   HTTPStatus.CONFLICT)
            except (_RaceLost, sqlite3.IntegrityError):
                return self._error("Не вистачає монет або річ уже куплено.",
                                   HTTPStatus.CONFLICT)
            self._send_json({"ok": True, "replay": replay, "balance": coin_balance(conn, uid),
                             "owned": [v for f, v in owned_items(conn, uid) & runway.PIECES]})
        finally:
            conn.close()

    def page_shop(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            owned = owned_items(conn, viewer["id"]) if viewer else set()
            balance = coin_balance(conn, viewer["id"]) if viewer else None
            wearing = avatar_config_of(viewer) if viewer else {}
            can_purchase = bool(viewer and viewer["age_band"] == "18+" and not viewer["is_ai"])
            history = [] if not viewer else conn.execute(
                "SELECT amount, reason, created_at FROM coin_transactions"
                " WHERE user_id = ? ORDER BY id DESC LIMIT 10",
                (viewer["id"],)).fetchall()
        sections = []
        for rarity in ("rare", "epic", "legendary", "common"):
            price = SHOP_PRICES.get(rarity, 0)
            cards = []
            for field in ITEM_FIELDS:
                for value, item_rarity in ITEM_RARITY[field].items():
                    if item_rarity != rarity or value in ("none", "bald"):
                        continue
                    label = dict(AVATAR_OPTIONS[field])[value]
                    have = (field, value) in owned
                    if have:
                        action = (f'<span class="owned-tag">{icon("check")} '
                                  f'У колекції</span>')
                    elif not price:
                        action = f'<span class="owned-tag">{self._p("Безкоштовно")}</span>'
                    elif can_purchase and balance >= price:
                        action = f"""
                        <form method="post" action="/shop/buy"
                              data-confirm="Додати «{esc(label)}» до колекції за {price} монет? Одяг 3D-моделі не зміниться.">
                          <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                          <input type="hidden" name="field" value="{esc(field)}">
                          <input type="hidden" name="value" value="{esc(value)}">
                          <input type="hidden" name="total" value="{price}">
                          <button type="submit" class="btn btn-primary btn-price">{icon("coin")} {price}</button>
                        </form>"""
                    else:
                        action = (f'<span class="muted price-tag">'
                                  f'{icon("coin")} {price}</span>')
                    field_icon = {"hair_style": "hair", "top": "shirt",
                                  "bottoms": "hanger", "shoes": "shoe",
                                  "accessory": "glasses"}.get(field, "sparkles")
                    styles = runway.styles_for(field, value)
                    look = styles[0] if styles else ""
                    dye = {"top": "top_color", "bottoms": "bottom_color", "shoes": "shoe_color"}.get(field)
                    colors = ",".join(runway.outfit(i - 1)[dye] for i in styles)
                    try_url = ("/me?tab=wardrobe&amp;piece=" if viewer else "/login#piece=") + quote(value)
                    cards.append(f"""
                    <div class="item-card rarity-border-{rarity}" data-piece="{esc(value)}" data-slot="{esc(field)}" data-look="{look}"
                         data-price="{price}" data-owned="{int(have)}" data-worn="{int(wearing.get(field) == value)}"
                         data-looks="{','.join(map(str, styles))}" data-colors="{colors}">
                      <div class="item-stage stage-v{sum((field + value).encode()) % 4}" aria-hidden="true">
                        {icon(field_icon, "icon item-icon")}
                        <span class="rarity-tag rarity-{rarity}">{esc(RARITY_LABELS[rarity])}</span>
                      </div>
                      <strong>{esc(label)}</strong>
                      <span class="muted">{esc(AVATAR_LABELS[field])}</span>
                      <div class="item-actions">
                        <a class="btn btn-secondary btn-try" href="{try_url}">{self._p('Переглянути' if viewer else 'Увійти')}</a>
                        {action}
                      </div>
                    </div>""")
            rarity_plural = {"common": "Базові", "rare": "Рідкісні", "epic": "Епічні",
                             "legendary": "Легендарні"}[rarity]
            sections.append(f'<h2>{rarity_plural} речі</h2>'
                            f'<div class="item-rail">{"".join(cards)}</div>')
        reason_labels = {"post": "Допис", "comment": "Коментар",
                         "mission": "Місія", "season": "Сезон",
                         "shop": "Купівля в магазині"}
        history_items = "".join(
            f'<li>{"+" if row["amount"] > 0 else ""}{row["amount"]} монет — '
            f'{esc(reason_labels.get(row["reason"], row["reason"]))} '
            f'<span class="muted">{esc(format_datetime(row["created_at"]))}</span></li>'
            for row in history) or '<li class="muted">Поки порожньо.</li>'
        wallet = balance if viewer else ("Монети" if self._language() == "uk" else "Coins")
        history_html = (f'<h2>{self._p("Останні операції")}</h2>'
                        f'<ul class="coin-history">{history_items}</ul>') if viewer else ""
        content = f"""
        <div class="screen-head">
          <h1>{self._p('Магазин')}</h1>
          <a class="runway-link" href="/shop/runway">SS27 · 3D Runway</a>
          <span class="balance-pill" data-balance="{balance or 0}" data-purchase="{int(can_purchase)}">{icon("coin")} {wallet}</span>
        </div>
        <p class="muted screen-sub">{self._p('Речі для вашого образу. Монети — лише за активність, жодного pay-to-win.')}
          <a href="/pricing">{self._p('Як це працює')}</a></p>
        {''.join(sections)}
        <details class="card rules-card">
          <summary>{self._p('Як заробляти монети')}</summary>
          <p class="muted">Допис +5 (до 25/день), коментар +2 (до 20/день),
             місія +50, сезон +100. Монети не продаються за реальні гроші
             й не виводяться — це лише косметика.</p>
          {history_html}
        </details>"""
        self._send_html(self._page("Магазин", content, viewer))

    def action_buy_item(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        field = str(data.get("field") or "")
        value = str(data.get("value") or "")
        destination = "/shop"
        if field in ITEM_FIELDS and value in ITEM_RARITY[field]:
            destination += "?piece=" + quote(value)
            number = runway.look_for(value, data.get("runway"))
            if number:
                destination += "&look=" + str(number)
        rarity = ITEM_RARITY.get(field, {}).get(value)
        if rarity not in SHOP_PRICES:
            conn.close()
            return self._error("Цю річ не продають у магазині.",
                               HTTPStatus.BAD_REQUEST)
        price = SHOP_PRICES[rarity]
        if "total" in data and str(data["total"]) != str(price):
            conn.close()
            return self._error("Ціна змінилася. Оновіть сторінку.", HTTPStatus.CONFLICT)
        if field not in ITEM_FIELDS:
            conn.close()
            return self._error("Цієї речі немає у каталозі.", HTTPStatus.BAD_REQUEST)
        label = dict(AVATAR_OPTIONS[field])[value]
        receipt = json.dumps({"field": field, "value": value, "price": price})
        replay = False
        try:
            with immediate(conn):
                self._idem_claim(conn, user["id"], data, receipt=receipt)
                if (field, value) in owned_items(conn, user["id"]):
                    raise _RaceLost
                cursor = conn.execute(
                    "UPDATE wallets SET balance = balance - ?"
                    " WHERE user_id = ? AND balance >= ?",
                    (price, user["id"], price))
                if cursor.rowcount != 1:
                    raise _RaceLost
                conn.execute(
                    "INSERT INTO inventory (user_id, field, value, source,"
                    " acquired_at) VALUES (?, ?, ?, 'shop', ?)",
                    (user["id"], field, value, now_iso()))
                conn.execute(
                    "INSERT INTO coin_transactions (user_id, amount, reason,"
                    " created_at) VALUES (?, ?, 'shop', ?)",
                    (user["id"], -price, now_iso()))
        except _IdemConflict:
            conn.close()
            return self._error("Перевірте попередню покупку й оновіть кошик.",
                               HTTPStatus.CONFLICT)
        except _IdemReplay:
            # A receipt for a subsequently gifted item cannot unlock it again.
            if (field, value) not in owned_items(conn, user["id"]):
                conn.close()
                return self._error("Річ уже передано. Оновіть гардероб.", HTTPStatus.CONFLICT)
            replay = True
        except (_RaceLost, sqlite3.IntegrityError):
            already_owned = (field, value) in owned_items(conn, user["id"])
            balance = coin_balance(conn, user["id"])
            conn.close()
            if already_owned:
                return self._error("Ця річ уже у вашій колекції.", HTTPStatus.BAD_REQUEST)
            if balance < price:
                return self._error(
                    f"Не вистачає монет: треба {price}, у вас {balance}. "
                    "Заробляйте активністю та місіями.",
                    HTTPStatus.BAD_REQUEST)
            return self._error("Оновіть гардероб і повторіть спробу.", HTTPStatus.CONFLICT)
        new_balance = coin_balance(conn, user["id"])
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "item": label, "price": price,
                             "balance": new_balance, "replay": replay})
        else:
            self._redirect(destination)

    def action_send_animated_gift(self, username: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        gift_key = str(data.get("gift_key") or "")
        if self._idem_seen(conn, user["id"], data):
            conn.close()
            if self._wants_json():
                return self._send_json({"ok": True, "replay": True})
            return self._redirect(f"/profile/{quote(username)}")
        gift = GIFT_CATALOG.get(gift_key)
        if gift is None:
            conn.close()
            return self._error("Подарунок не знайдено в каталозі.",
                               HTTPStatus.BAD_REQUEST)
        recipient = conn.execute(
            "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
            (username,)).fetchone()
        if recipient is None:
            conn.close()
            return self._error("Користувача не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if recipient["id"] == user["id"]:
            conn.close()
            return self._error("Не можна дарувати собі.",
                               HTTPStatus.BAD_REQUEST)
        if recipient["age_band"] != "18+" or recipient["is_ai"]:
            conn.close()
            return self._error(
                "Подарунки з монетами — лише дорослим людям.",
                HTTPStatus.FORBIDDEN)
        if self._block_between(conn, user["id"], recipient["id"]):
            conn.close()
            return self._error("Подарунок цьому користувачу недоступний.",
                               HTTPStatus.FORBIDDEN)
        price = gift["price"]
        balance = coin_balance(conn, user["id"])
        if balance < price:
            conn.close()
            return self._error(
                f"Не вистачає монет: треба {price}, у вас {balance}. "
                "Монети заробляються активністю та місіями.",
                HTTPStatus.BAD_REQUEST)
        message = str(data.get("message") or "").strip()[:200]
        try:
            with immediate(conn):
                self._idem_claim(conn, user["id"], data)
                cursor = conn.execute(
                    "UPDATE wallets SET balance = balance - ?"
                    " WHERE user_id = ? AND balance >= ?",
                    (price, user["id"], price))
                if cursor.rowcount != 1:
                    raise _RaceLost
                conn.execute(
                    "INSERT INTO coin_transactions (user_id, amount, reason,"
                    " created_at) VALUES (?, ?, 'gift', ?)",
                    (user["id"], -price, now_iso()))
                cursor = conn.execute(
                    "INSERT INTO animated_gifts (sender_id, recipient_id,"
                    " gift_key, message, created_at) VALUES (?, ?, ?, ?, ?)",
                    (user["id"], recipient["id"], gift_key, message, now_iso()))
                author_share = creator_share(price)
                conn.execute(
                    "INSERT INTO gift_ledger (sender_id, recipient_id,"
                    " gift_key, coins, author_share, platform_share,"
                    " created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (user["id"], recipient["id"], gift_key, price,
                     author_share, price - author_share, now_iso()))
                if author_share:
                    conn.execute(
                        "INSERT INTO wallets (user_id, balance)"
                        " VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET"
                        " balance = balance + excluded.balance",
                        (recipient["id"], author_share))
                    conn.execute(
                        "INSERT INTO coin_transactions (user_id, amount,"
                        " reason, created_at) VALUES (?, ?, 'gift_income', ?)",
                        (recipient["id"], author_share, now_iso()))
                self._notify(conn, recipient["id"], user["id"], "gift")
        except _IdemReplay:
            conn.close()
            if self._wants_json():
                return self._send_json({"ok": True, "replay": True})
            return self._redirect(f"/profile/{quote(recipient['username'])}")
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error("Не вистачає монет.",
                               HTTPStatus.BAD_REQUEST)
        gift_id = cursor.lastrowid
        new_balance = coin_balance(conn, user["id"])
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": gift_id, "gift": gift["label"],
                             "emoji": gift["emoji"], "price": price,
                             "balance": new_balance}, HTTPStatus.CREATED)
        else:
            self._redirect(f"/profile/{quote(recipient['username'])}")



    # -- Міграція аудиторій: чесний імпорт, картка образу, крос-постинг -----
    def page_migrate(self, preview: dict | None = None) -> None:
        with connect(self.db_path) as conn:
            viewer = self._require_user(conn)
            if viewer is None:
                return
        preview_html = ""
        if preview is not None:
            people = "".join(
                f'<label class="checkbox-row"><input type="checkbox" '
                f'name="follow" value="{esc(u["username"])}" checked> '
                f'{esc(u["display_name"])} @{esc(u["username"])}{self._ai_badge(u)}'
                f'{" (приватний — запит)" if u["is_private"] else ""}</label>'
                for u in preview["people"]) or \
                '<p class="muted">Збігів серед публічних акаунтів не знайдено.</p>'
            preview_html = f"""
            <section class="card"><h2>{self._p("Прев'ю імпорту")}</h2>
              <p>Знайдено людей: {len(preview["people"])} ·
                 ваших дописів до імпорту: {len(preview["posts"])}</p>
              <form method="post" action="/migrate/import" class="form">
                <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                <input type="hidden" name="archive" value="{esc(preview["raw"])}">
                {people}
                <label class="checkbox-row"><input type="checkbox" name="import_posts"
                  value="1" checked> Імпортувати мої текстові дописи (до 50)</label>
                <button class="btn btn-primary" type="submit">{self._p('Підтвердити імпорт')}</button>
              </form></section>"""
        content = f"""
        <h1>{self._p('Переїзд в Orysa')} {icon('sun')}</h1>
        <section class="card">
          <p>Завантажте <strong>офіційний архів своїх даних</strong> у TikTok,
          Instagram або Telegram і вставте його JSON нижче. Ми ніколи не просимо
          пароль від іншої мережі й нічого не скрейпимо.</p>
          <ol><li>Експортуйте дані в налаштуваннях тієї мережі.</li>
          <li>Вставте JSON зі списком підписок і, за бажанням, ваших дописів.</li>
          <li>Перевірте прев'ю й підтвердьте. Приватні акаунти й неповнолітні
          не розкриваються; чужий контент не переноситься.</li></ol>
          <form method="post" action="/migrate/preview" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <label>JSON архіву
              <textarea name="archive" rows="8" maxlength="200000" required
                placeholder='{{"following": ["friend"], "posts": ["Мій допис"]}}'></textarea></label>
            <label class="checkbox-row"><input type="checkbox" name="own_archive"
              value="1" required> Це мій власний архів даних</label>
            <button class="btn btn-primary" type="submit">{self._p("Показати прев'ю")}</button>
          </form>
          <p><a href="/card/{quote(viewer["username"])}">Моя картка образу</a> —
          поділіться нею в інших мережах, щоб люди знайшли вас тут.</p>
        </section>{preview_html}"""
        self._send_html(self._page("Переїзд в Orysa", content, viewer))

    @staticmethod
    def _parse_archive(raw: str) -> tuple[list[str], list[str]]:
        data = json.loads(raw)
        names: list[str] = []
        posts: list[str] = []
        def walk(node, key=""):
            if isinstance(node, dict):
                for k, v in node.items():
                    lk = str(k).lower()
                    if lk in ("body", "caption", "text", "title") and isinstance(v, str):
                        posts.append(v.strip())
                    elif lk in ("username", "user_name", "handle", "value") \
                            and isinstance(v, str):
                        names.append(v.strip().lstrip("@"))
                    else:
                        walk(v, lk)
            elif isinstance(node, list):
                for item in node[:2000]:
                    if isinstance(item, str):
                        if key in ("posts", "captions"):
                            posts.append(item.strip())
                        else:
                            names.append(item.strip().lstrip("@"))
                    else:
                        walk(item, key)
        walk(data)
        clean_names = []
        for name in names:
            if USERNAME_RE.fullmatch(name) and name.lower() not in \
                    {n.lower() for n in clean_names}:
                clean_names.append(name)
        clean_posts = [t[:LIMITS["post"]] for t in posts if t][:50]
        return clean_names[:500], clean_posts

    def action_migrate_preview(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        raw = str(data.get("archive") or "")
        if str(data.get("own_archive") or "") not in ("1", "true", "on") \
                or len(raw) > 200000:
            conn.close()
            return self._error("Підтвердьте, що це ваш архів (до 200 КБ).",
                               HTTPStatus.BAD_REQUEST)
        try:
            names, posts = self._parse_archive(raw)
        except (ValueError, TypeError):
            conn.close()
            return self._error("Не вдалося прочитати JSON архіву.",
                               HTTPStatus.BAD_REQUEST)
        people = []
        for name in names:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE"
                " AND id != ? AND age_band = '18+'"
                " AND NOT EXISTS (SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = users.id)"
                "  OR (b.blocker_id = users.id AND b.blocked_id = ?))",
                (name, user["id"], user["id"], user["id"])).fetchone()
            if row is not None:
                people.append(row)
        conn.close()
        if self._wants_json():
            return self._send_json({"ok": True,
                "people": [u["username"] for u in people],
                "posts": len(posts)})
        self.page_migrate({"people": people, "posts": posts, "raw": raw})

    def action_migrate_import(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        raw = str(data.get("archive") or "")
        try:
            _names, posts = self._parse_archive(raw)
        except (ValueError, TypeError):
            conn.close()
            return self._error("Не вдалося прочитати JSON архіву.",
                               HTTPStatus.BAD_REQUEST)
        selected = data.get("follow")
        if isinstance(selected, str):
            selected = [selected]
        selected = [str(x) for x in (selected or [])][:500]
        followed = requested = imported = 0
        with conn:
            for name in selected:
                target = conn.execute(
                    "SELECT * FROM users WHERE username = ? COLLATE NOCASE"
                    " AND id != ?", (name, user["id"])).fetchone()
                if target is None or (target["age_band"] == "18+") != \
                        (user["age_band"] == "18+") or self._block_between(
                        conn, user["id"], target["id"]):
                    continue
                if target["is_private"]:
                    cur = conn.execute(
                        "INSERT OR IGNORE INTO follow_requests"
                        " (requester_id, target_id, created_at) VALUES (?, ?, ?)",
                        (user["id"], target["id"], now_iso()))
                    requested += cur.rowcount
                else:
                    cur = conn.execute(
                        "INSERT OR IGNORE INTO follows"
                        " (follower_id, following_id, created_at) VALUES (?, ?, ?)",
                        (user["id"], target["id"], now_iso()))
                    if cur.rowcount:
                        followed += 1
                        self._notify(conn, target["id"], user["id"], "follow")
            if str(data.get("import_posts") or "") in ("1", "true", "on"):
                for body in posts:
                    exists = conn.execute(
                        "SELECT 1 FROM posts WHERE author_id = ? AND body = ?",
                        (user["id"], body)).fetchone()
                    if exists:
                        continue
                    risk = moderation.classify_text(body)
                    held = 1 if risk["action"] == "hold" else 0
                    cur = conn.execute(
                        "INSERT INTO posts (author_id, body, held, held_reason,"
                        " created_at) VALUES (?, ?, ?, ?, ?)",
                        (user["id"], body, held,
                         f"score={risk['score']}" if held else "", now_iso()))
                    if not held:
                        for tag in extract_hashtags(body):
                            conn.execute(
                                "INSERT OR IGNORE INTO post_tags (post_id, tag)"
                                " VALUES (?, ?)", (cur.lastrowid, tag))
                    imported += 1
        conn.close()
        if self._wants_json():
            return self._send_json({"ok": True, "followed": followed,
                "requested": requested, "imported_posts": imported})
        self._redirect(f"/profile/{quote(user['username'])}")

    def page_outfit_card(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            profile = conn.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE"
                " AND is_private = 0 AND age_band = '18+'",
                (username,)).fetchone()
            if profile is not None and viewer is not None \
                    and self._block_between(conn, viewer["id"],
                                            profile["id"]):
                profile = None
            if profile is None:
                return self._error("Картку не знайдено.", HTTPStatus.NOT_FOUND)
            items = conn.execute(
                "SELECT field, value FROM inventory WHERE user_id = ?"
                " ORDER BY field, value LIMIT 30", (profile["id"],)).fetchall()
        item_html = "".join(
            f'<span class="badge">{esc(i["field"])}: {esc(i["value"])}</span>'
            for i in items) or '<span class="muted">Образ ще формується</span>'
        content = f"""
        <section class="card empty">
          <p class="muted">Orysa · картка образу</p>
          <h1>{esc(profile["display_name"])}{self._ai_badge(profile)}</h1>
          <p class="muted">@{esc(profile["username"])}{
             f' · {profile["follower_count"]} підписників'
             if profile["follower_count"] else ''}</p>
          <p>{esc(profile["bio"])}</p>
          <div class="badges">{item_html}</div>
          <p><img src="/card/{quote(profile["username"])}.svg"
               alt="Картка образу {esc(profile["display_name"])}" width="320" height="400" decoding="async"></p>
          <p><a class="btn btn-primary" href="/profile/{quote(profile["username"])}">
             Відкрити профіль в Orysa</a></p>
        </section>"""
        self._send_html(self._page(
            f"Образ {profile['display_name']} в Orysa", content, viewer))

    def outfit_card_svg(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            profile = conn.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE"
                " AND is_private = 0 AND age_band = '18+'",
                (username,)).fetchone()
            if profile is not None and viewer is not None \
                    and self._block_between(conn, viewer["id"],
                                            profile["id"]):
                profile = None
        if profile is None:
            return self._error("Картку не знайдено.", HTTPStatus.NOT_FOUND)
        config = avatar_config_of(profile)
        def color(key, fallback):
            value = str(config.get(key) or "")
            return value if re.fullmatch(r"#[0-9a-fA-F]{6}", value) else fallback
        ai_suffix = " · ШІ" if profile["is_ai"] else ""
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="1000" viewBox="0 0 800 1000">
<rect width="800" height="1000" fill="#12101A"/>
<circle cx="400" cy="360" r="230" fill="none" stroke="#8B6FF0" stroke-width="18"/>
<circle cx="575" cy="205" r="34" fill="#FF9E7A"/>
<circle cx="400" cy="300" r="78" fill="{color("skin_color", "#E8B48C")}"/>
<rect x="300" y="385" width="200" height="230" rx="55" fill="{color("top_color", "#8B6FF0")}"/>
<rect x="325" y="610" width="62" height="190" rx="28" fill="{color("bottom_color", "#2B2440")}"/>
<rect x="413" y="610" width="62" height="190" rx="28" fill="{color("bottom_color", "#2B2440")}"/>
<text x="400" y="880" text-anchor="middle" font-family="sans-serif" font-size="54" fill="#FAF6F0">{esc(profile["display_name"])}</text>
<text x="400" y="940" text-anchor="middle" font-family="sans-serif" font-size="36" fill="#FF9E7A">@{esc(profile["username"])} · Orysa{ai_suffix}</text>
</svg>"""
        self._send_bytes(svg.encode("utf-8"), "image/svg+xml; charset=utf-8")

    # -- AI-персонажі: завжди марковані, без імперсонації -------------------
    def page_ai_characters(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            vid = viewer["id"] if viewer is not None else 0
            chars = conn.execute(
                "SELECT u.*, o.username AS owner_username FROM users u"
                " LEFT JOIN users o ON o.id = u.ai_owner_id"
                " WHERE u.is_ai = 1 AND u.ai_active = 1"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id IN (u.id, o.id))"
                "  OR (b.blocker_id IN (u.id, o.id)"
                "   AND b.blocked_id = ?))"
                " ORDER BY u.follower_count DESC, u.id DESC LIMIT 50",
                (vid, vid)).fetchall()
            show_owner = (viewer is not None
                          and viewer["age_band"] == "18+")
            mine = []
            if viewer is not None and not viewer["is_ai"]:
                mine = conn.execute(
                    "SELECT * FROM users WHERE is_ai = 1 AND ai_owner_id = ?"
                    " ORDER BY id DESC", (viewer["id"],)).fetchall()
        items = "".join(
            f'<div class="person">{self._mini_avatar(c)}'
            f'<div class="person-meta"><a class="author-name" '
            f'href="/profile/{quote(c["username"])}">{esc(c["display_name"])}</a>'
            f'{self._ai_badge(c)} <span class="muted">@{esc(c["username"])}'
            f'{" · власник @" + esc(c["owner_username"]) if c["owner_username"] and show_owner else ""}</span>'
            f'<p>{esc(c["ai_disclosure"])}</p></div></div>' for c in chars) or \
            '<p class="muted">ШІ-персонажів поки немає.</p>'
        create = ""
        if viewer is not None and viewer["age_band"] == "18+" and not viewer["is_ai"]:
            rows = ""
            for c in mine:
                rows += f"""
                <div class="card">
                  <strong>{esc(c["display_name"])}</strong>{self._ai_badge(c)}
                  <span class="muted">@{esc(c["username"])} ·
                  {"активний" if c["ai_active"] else "вимкнений"}</span>
                  <form method="post" action="/ai/{c["id"]}/post" class="form">
                    <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                    <label>Допис від ШІ-персонажа
                      <textarea name="body" maxlength="{LIMITS["post"]}" required></textarea></label>
                    <button class="btn btn-primary" type="submit">{self._p('Опублікувати з позначкою ШІ')}</button>
                  </form>
                  <form method="post" action="/ai/{c["id"]}/live" class="form">
                    <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                    <label>Назва ШІ-ефіру <input type="text" name="title" maxlength="80"></label>
                    <button class="btn btn-secondary" type="submit">{icon('bolt')} {self._p('ШІ-ефір')}</button>
                  </form>
                  <form method="post" action="/ai/{c["id"]}/toggle">
                    <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                    <button class="btn btn-secondary" type="submit">
                      {"Вимкнути" if c["ai_active"] else "Увімкнути"} персонажа</button>
                  </form>
                </div>"""
            create = f"""
            <section class="card"><h2>{self._p('Мої ШІ-персонажі')}</h2>{rows}
              <form method="post" action="/ai/create" class="form">
                <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                <label>Ім'я персонажа <input type="text" name="display_name"
                  maxlength="{LIMITS["display_name"]}" required></label>
                <label>Username <input type="text" name="username" required
                  pattern="[A-Za-z0-9_]{{3,30}}" autocapitalize="none" spellcheck="false"></label>
                <label>Розкриття (хто це і що це ШІ)
                  <textarea name="ai_disclosure" maxlength="300" required
                    placeholder="Наприклад: віртуальна стилістка Orysa, створена ШІ"></textarea></label>
                <label class="checkbox-row"><input type="checkbox" name="no_impersonation"
                  value="1" required> Це не реальна людина і не імітація реальної особи</label>
                <button class="btn btn-primary" type="submit">{self._p('Створити ШІ-персонажа')}</button>
              </form></section>"""
        content = f"""
        <h1>{self._p('ШІ-персонажі')} {icon('sparkles')}</h1>
        <p class="muted">Це не реальні люди. Кожен персонаж має позначку ШІ,
        розкриття й відповідального власника. ШІ не веде приватних розмов
        і не бере участі в економіці.</p>
        <section class="card"><div class="people-list">{items}</div></section>
        {create}"""
        self._send_html(self._page("ШІ-персонажі", content, viewer))

    def action_create_ai_character(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        username = str(data.get("username") or "").strip()
        display_name = strip_bidi(str(data.get("display_name") or "")).strip()
        disclosure = str(data.get("ai_disclosure") or "").strip()
        if user["is_ai"] or user["age_band"] != "18+":
            conn.close()
            return self._error("ШІ-персонажів створюють лише дорослі люди.",
                               HTTPStatus.FORBIDDEN)
        if not USERNAME_RE.fullmatch(username) or username.lower() in RESERVED_USERNAMES:
            conn.close()
            return self._error("Некоректне або зарезервоване ім'я користувача.",
                               HTTPStatus.BAD_REQUEST)
        if not display_name or len(display_name) > LIMITS["display_name"] \
                or not 10 <= len(disclosure) <= 300 \
                or str(data.get("no_impersonation") or "") not in ("1", "true", "on"):
            conn.close()
            return self._error(
                "Потрібні ім'я, розкриття 10–300 символів і підтвердження, "
                "що це не імітація реальної особи.", HTTPStatus.BAD_REQUEST)
        count = conn.execute(
            "SELECT COUNT(*) AS c FROM users WHERE is_ai = 1 AND ai_owner_id = ?",
            (user["id"],)).fetchone()["c"]
        if count >= 3:
            conn.close()
            return self._error("Щонайбільше 3 ШІ-персонажі на власника.",
                               HTTPStatus.BAD_REQUEST)
        try:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO users (username, display_name, bio, password_hash,"
                    " age_band, is_private, rules_accepted_at, is_ai, ai_owner_id,"
                    " ai_disclosure, created_at) VALUES (?, ?, ?, ?, '18+', 0, ?,"
                    " 1, ?, ?, ?)",
                    (username, display_name,
                     f"ШІ-персонаж. {disclosure}",
                     hash_password(secrets.token_urlsafe(48)),
                     now_iso(), user["id"], disclosure, now_iso()))
                conn.execute(
                    "INSERT OR IGNORE INTO user_prefs (user_id) VALUES (?)",
                    (cursor.lastrowid,))
        except sqlite3.IntegrityError:
            conn.close()
            return self._error("Це ім'я користувача вже зайняте.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": cursor.lastrowid, "is_ai": True},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/ai")

    def action_ai_character(self, character_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        char = conn.execute(
            "SELECT * FROM users WHERE id = ? AND is_ai = 1 AND ai_owner_id = ?",
            (character_id, user["id"])).fetchone()
        if char is None or user["age_band"] != "18+":
            conn.close()
            return self._error("ШІ-персонажа не знайдено.", HTTPStatus.NOT_FOUND)
        if action == "toggle":
            with conn:
                conn.execute(
                    "UPDATE users SET ai_active = 1 - ai_active WHERE id = ?",
                    (character_id,))
                if char["ai_active"]:
                    conn.execute(
                        "UPDATE live_sessions SET ended_at = ? WHERE host_id = ?"
                        " AND ended_at IS NULL", (now_iso(), character_id))
            conn.close()
            return self._redirect("/ai") if not self._wants_json() else \
                self._send_json({"ok": True, "ai_active": 1 - char["ai_active"]})
        if not char["ai_active"]:
            conn.close()
            return self._error("ШІ-персонажа вимкнено власником.",
                               HTTPStatus.FORBIDDEN)
        if action == "post":
            body = str(data.get("body") or "").strip()
            if not body or len(body) > LIMITS["post"]:
                conn.close()
                return self._error("Допис: від 1 до "
                                   f"{LIMITS['post']} символів.",
                                   HTTPStatus.BAD_REQUEST)
            risk = moderation.classify_text(body)
            held = 1 if risk["action"] == "hold" else 0
            with conn:
                cursor = conn.execute(
                    "INSERT INTO posts (author_id, body, held, held_reason,"
                    " ai_generated, created_at) VALUES (?, ?, ?, ?, 1, ?)",
                    (character_id, body, held,
                     f"score={risk['score']}" if held else "", now_iso()))
                if not held:
                    for tag in extract_hashtags(body):
                        conn.execute(
                            "INSERT OR IGNORE INTO post_tags (post_id, tag)"
                            " VALUES (?, ?)", (cursor.lastrowid, tag))
            conn.close()
            if self._wants_json():
                return self._send_json(
                    {"ok": True, "id": cursor.lastrowid, "ai_generated": True},
                    HTTPStatus.CREATED)
            return self._redirect(f"/profile/{quote(char['username'])}")
        # live
        title = str(data.get("title") or "").strip()[:80]
        with conn:
            conn.execute(
                "UPDATE live_sessions SET ended_at = ? WHERE host_id = ?"
                " AND ended_at IS NULL", (now_iso(), character_id))
            cursor = conn.execute(
                "INSERT INTO live_sessions (host_id, title, is_ai, started_at)"
                " VALUES (?, ?, 1, ?)", (character_id, title, now_iso()))
        conn.close()
        if self._wants_json():
            return self._send_json(
                {"ok": True, "id": cursor.lastrowid, "is_ai": True},
                HTTPStatus.CREATED)
        return self._redirect(f"/live/{quote(char['username'])}")

    def page_live_list(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            lives = conn.execute(
                """
                SELECT l.*, u.username, u.display_name, u.avatar_config, u.is_ai AS author_is_ai,
                       (SELECT COUNT(*) FROM live_chat c WHERE c.live_id = l.id)
                           AS chat_count
                FROM live_sessions l JOIN users u ON u.id = l.host_id
                WHERE l.ended_at IS NULL
                  AND u.age_band = '18+'
                  AND (u.banned_until IS NULL OR u.banned_until <= ?)
                  AND (? = 1)
                  AND (u.is_private = 0 OR l.host_id = ?
                       OR EXISTS(SELECT 1 FROM follows f
                                 WHERE f.follower_id = ?
                                   AND f.following_id = l.host_id))
                  AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                      (b.blocker_id = ? AND b.blocked_id = l.host_id)
                      OR (b.blocker_id = l.host_id AND b.blocked_id = ?))
                ORDER BY l.id DESC LIMIT 50
                """, (now_iso(),
                      1 if viewer is None
                      or viewer["age_band"] == "18+" else 0,
                      viewer["id"] if viewer else 0,
                      viewer["id"] if viewer else 0,
                      viewer["id"] if viewer else 0,
                      viewer["id"] if viewer else 0)).fetchall()
            my_live = None
            if viewer is not None:
                my_live = conn.execute(
                    "SELECT * FROM live_sessions WHERE host_id = ?"
                    " AND ended_at IS NULL ORDER BY id DESC LIMIT 1",
                    (viewer["id"],)).fetchone()
            portraits = self._public_portraits(conn, lives)
        ring_row = "".join(
            f'<a class="live-ring" href="/live/{quote(live["username"])}">'
            f'<span class="ring ring-live">{self._mini_avatar(live)}</span>'
            f'<span>{esc(live["display_name"])}</span></a>'
            for live in lives[:12])
        items = "".join(
            f'<article class="person-card live-card">'
            f'<a class="person-photo" href="/live/{quote(live["username"])}" '
            f'aria-label="{esc(live["title"] or live["display_name"])}">'
            f'<canvas width="432" height="540" '
            f'data-studio-preview="{portraits.get(live["username"], 0)}" '
            f'data-initials="{esc(initials(live["display_name"], live["username"]))}" '
            f'aria-hidden="true"></canvas>'
            f'<span class="live-badge">LIVE</span>'
            f'<span class="person-overlay">'
            f'<span class="author-name">{esc(live["title"] or live["display_name"])}</span>'
            f'{self._ai_badge(live)}'
            f'<span class="person-sub">@{esc(live["username"])} · '
            f'{live["chat_count"]} повідомлень у чаті</span></span></a></article>'
            for live in lives) or (
            '<section class="card empty empty-state">'
            f'<span class="empty-ring" aria-hidden="true">{icon("ring", "icon empty-icon")}</span>'
            '<p>Зараз ніхто не в ефірі. Почніть першим!</p></section>')
        controls = ""
        if viewer is not None and my_live is None:
            controls = f"""
        <section class="card">
          <h2>{self._p('Почати свій ефір')}</h2>
          <form method="post" action="/live/start" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <label>Назва ефіру
              <input type="text" name="title" maxlength="80"
                     placeholder="Наприклад: показую новий образ">
            </label>
            <button type="submit" class="btn btn-primary">{icon('bolt')} {self._p('У ефір')}</button>
          </form>
        </section>"""
        elif viewer is not None and my_live is not None:
            controls = f"""
        <section class="card">
          <p>Ви зараз у ефірі: <strong>{esc(my_live["title"])}</strong></p>
          <p><a class="btn btn-primary" href="/live/{quote(viewer["username"])}">До моєї кімнати</a></p>
          <form method="post" action="/live/stop">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <button type="submit" class="btn btn-secondary">{self._p('Завершити ефір')}</button>
          </form>
        </section>"""
        content = f"""
        <div class="screen-head"><h1>{"Ефіри" if self._language(viewer) == "uk" else "Live"}</h1>
          <span class="balance-pill">{icon("sparkles", "icon")}{len(lives)} {self._p('в ефірі')}</span></div>
        {f'<nav class="live-rings" aria-label="Live">{ring_row}</nav>' if ring_row else ''}
        <section class="discover-grid live-grid">{items}</section>
        {controls}"""
        self._send_html(self._page("Ефіри", content, viewer))

    def page_live_room(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            host = conn.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
                (username,)).fetchone()
            if host is None:
                return self._error("Користувача не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            if viewer is not None and self._block_between(
                    conn, viewer["id"], host["id"]):
                return self._error("Ефір недоступний.",
                                   HTTPStatus.FORBIDDEN)
            # Ефір дорослого: неповнолітній не читає кімнату й чат,
            # приватний хост — лише підписникам/власнику.
            if host["age_band"] != "18+" or (
                    viewer is not None
                    and viewer["age_band"] != "18+"
                    and viewer["id"] != host["id"]) or (
                    host["banned_until"]
                    and host["banned_until"] > now_iso()
                    and (viewer is None or viewer["id"] != host["id"])) or (
                    host["is_private"] and (viewer is None or (
                        viewer["id"] != host["id"] and not conn.execute(
                            "SELECT 1 FROM follows WHERE follower_id = ?"
                            " AND following_id = ?",
                            (viewer["id"], host["id"])).fetchone()))):
                return self._error("Ефір недоступний.",
                                   HTTPStatus.NOT_FOUND)
            live = conn.execute(
                "SELECT * FROM live_sessions WHERE host_id = ?"
                " AND ended_at IS NULL ORDER BY id DESC LIMIT 1",
                (host["id"],)).fetchone()
            chat = []
            if live is not None:
                chat = conn.execute(
                    """
                    SELECT c.*, u.username, u.display_name
                    FROM live_chat c JOIN users u ON u.id = c.user_id
                    WHERE c.live_id = ? ORDER BY c.id DESC LIMIT 50
                    """, (live["id"],)).fetchall()[::-1]
        config_json = esc(json.dumps(avatar_config_of(host)))
        if live is None:
            content = f"""
            <section class="card empty">
              <h1>{esc(host["display_name"])} зараз не в ефірі</h1>
              <p><a class="btn btn-primary" href="/live">{self._p('До списку ефірів')}</a>
                 <a class="btn btn-secondary" href="/profile/{quote(host["username"])}">Профіль</a></p>
            </section>"""
            return self._send_html(self._page("Ефір", content, viewer))
        chat_items = "".join(
            f'<div class="live-chat-item"><strong>{esc(m["display_name"])}</strong> '
            f'{linkify_hashtags(m["body"])}</div>' for m in chat) or (
            '<p class="muted">Чат поки тихий — привітайтеся!</p>')
        report_live = ""
        if viewer is not None and viewer["id"] != host["id"]:
            report_live = self._report_form(
                viewer, "live", live["id"], "Поскаржитися на ефір")
        chat_form = ""
        if viewer is not None:
            chat_form = f"""
            <form method="post" action="/live/{live["id"]}/chat" class="comment-form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <input type="text" name="body" maxlength="280" required
                     placeholder="Повідомлення в чат ефіру" aria-label="Чат ефіру">
              <button type="submit" class="btn btn-primary">{self._p('Надіслати')}</button>
            </form>
            <p><a class="btn btn-secondary" href="/profile/{quote(host["username"])}">
               Подарувати подарунок ведучому</a></p>"""
        content = f"""
        <h1><span class="live-dot" aria-hidden="true"></span> {esc(live["title"] or host["display_name"])}{self._ai_badge(host)}</h1>
        {'<p class="ai-label">' + icon("sparkles") + ' Ефір ШІ-персонажа, не реальної людини. ' + esc(host["ai_disclosure"]) + '</p>' if host["is_ai"] else ""}
        <section class="card live-room"{' data-sfu="1"' if os.environ.get("LIVEKIT_URL") and not host["is_ai"] else ""}>
          <canvas class="avatar-3d avatar-3d-large" width="420" height="500"
                  data-avatar-3d="{config_json}" data-avatar-hero="1"
                  role="img" aria-label="3D-аватар ведучого {esc(host["display_name"])}"></canvas>
          <p class="muted">Ведучий: <a href="/profile/{quote(host["username"])}">
             {esc(host["display_name"])}</a> · з {esc(format_datetime(live["started_at"]))}</p>
        </section>
        <section class="card">
          <h2>{self._p('Чат ефіру')}</h2>
          <div class="live-chat" aria-live="polite">{chat_items}</div>
          {chat_form}
            {report_live}
        </section>"""
        self._send_html(self._page(live["title"] or "Ефір", content, viewer))

    def action_live_start(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if user["age_band"] != "18+":
            conn.close()
            return self._error("Вести ефіри можуть лише дорослі.",
                               HTTPStatus.FORBIDDEN)
        title = str(data.get("title") or "").strip()[:80]
        with conn:
            conn.execute(
                "UPDATE live_sessions SET ended_at = ?"
                " WHERE host_id = ? AND ended_at IS NULL",
                (now_iso(), user["id"]))
            cursor = conn.execute(
                "INSERT INTO live_sessions (host_id, title, started_at)"
                " VALUES (?, ?, ?)", (user["id"], title, now_iso()))
        live_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": live_id, "live": True},
                            HTTPStatus.CREATED)
        else:
            self._redirect(f"/live/{quote(user['username'])}")

    def action_live_stop(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        with conn:
            conn.execute(
                "UPDATE live_sessions SET ended_at = ?"
                " WHERE host_id = ? AND ended_at IS NULL",
                (now_iso(), user["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "live": False})
        else:
            self._redirect("/live")

    def action_live_chat(self, live_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        body = str(data.get("body") or "").strip()
        live = conn.execute(
            "SELECT * FROM live_sessions WHERE id = ? AND ended_at IS NULL",
            (live_id,)).fetchone()
        if live is None:
            conn.close()
            return self._error("Ефір уже завершено.", HTTPStatus.NOT_FOUND)
        if not body or len(body) > 280:
            conn.close()
            return self._error("Повідомлення — від 1 до 280 символів.",
                               HTTPStatus.BAD_REQUEST)
        host = conn.execute(
            "SELECT age_band, is_private FROM users WHERE id = ?",
            (live["host_id"],)).fetchone()
        if host is not None and host["is_private"] \
                and user["id"] != live["host_id"] and not conn.execute(
                    "SELECT 1 FROM follows WHERE follower_id = ?"
                    " AND following_id = ?",
                    (user["id"], live["host_id"])).fetchone():
            conn.close()
            return self._error("Чат недоступний.", HTTPStatus.NOT_FOUND)
        if host is not None and (host["age_band"] == "18+") != \
                (user["age_band"] == "18+"):
            conn.close()
            return self._error("Чат ефіру недоступний за віком.",
                               HTTPStatus.FORBIDDEN)
        if self._block_between(conn, user["id"], live["host_id"]):
            conn.close()
            return self._error("Чат недоступний.", HTTPStatus.FORBIDDEN)
        with conn:
            cursor = conn.execute(
                "INSERT INTO live_chat (live_id, user_id, body, created_at)"
                " VALUES (?, ?, ?, ?)",
                (live_id, user["id"], body, now_iso()))
        message_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": message_id},
                            HTTPStatus.CREATED)
        else:
            self._back("/live")

    def action_live_token(self, live_id: int) -> None:
        """Токен LiveKit для ефіру: ведучий публікує, глядач лише дивиться.

        Доступ той самий, що й до чату: приватний ефір лише для
        підписників, розділення за віком, блокування. Без LIVEKIT_* —
        404, і клієнт лишається на прямому WebRTC."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        live = conn.execute(
            "SELECT l.*, h.age_band AS host_age, h.is_private AS host_private,"
            " h.is_ai AS host_ai FROM live_sessions l"
            " JOIN users h ON h.id = l.host_id"
            " WHERE l.id = ? AND l.ended_at IS NULL", (live_id,)).fetchone()
        is_host = live is not None and live["host_id"] == user["id"]
        denied = None
        if live is None:
            denied = ("Ефір уже завершено.", HTTPStatus.NOT_FOUND)
        elif live["host_ai"]:
            denied = ("Відео для цього ефіру недоступне.", HTTPStatus.NOT_FOUND)
        elif not is_host:
            if live["host_private"] and not conn.execute(
                    "SELECT 1 FROM follows WHERE follower_id = ?"
                    " AND following_id = ?",
                    (user["id"], live["host_id"])).fetchone():
                denied = ("Ефір недоступний.", HTTPStatus.NOT_FOUND)
            elif (live["host_age"] == "18+") != (user["age_band"] == "18+"):
                denied = ("Ефір недоступний за віком.", HTTPStatus.FORBIDDEN)
            elif self._block_between(conn, user["id"], live["host_id"]):
                denied = ("Ефір недоступний.", HTTPStatus.FORBIDDEN)
        elif user["age_band"] != "18+":
            denied = ("Вести ефіри можуть лише дорослі.", HTTPStatus.FORBIDDEN)
        conn.close()
        if denied:
            return self._error(*denied)
        sfu = self._livekit_token(
            None, user, is_host, room_name=f"orysa-live-{live_id}",
            publish_data=False)
        if sfu is None:
            return self._error("Відеосервер не налаштований.",
                               HTTPStatus.NOT_FOUND)
        sfu["publish"] = is_host
        self._send_json(sfu)

    def _mutual_followers(self, conn, a: int, b: int) -> bool:
        return conn.execute(
            "SELECT COUNT(*) FROM follows WHERE"
            " (follower_id = ? AND following_id = ?)"
            " OR (follower_id = ? AND following_id = ?)",
            (a, b, b, a)).fetchone()[0] == 2

    def action_start_call(self) -> None:
        """Дзвінок 1-на-1: лише взаємні підписники, без незнайомців.

        Неповнолітнім — теж лише взаємні (дорослий незнайомець не
        додзвониться), блокування діє, антиспам: 5 дзвінків/10 хв,
        один активний дзвінок на людину.
        """
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        mode = str(data.get("mode") or "audio")
        if mode not in ("audio", "video", "avatar"):
            mode = "audio"
        name = str(data.get("to") or "").strip().lstrip("@")
        callee = conn.execute(
            "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
            (name,)).fetchone()
        if callee is None or callee["id"] == user["id"] or callee["is_ai"] \
                or user["is_ai"]:
            conn.close()
            return self._error("Абонента не знайдено.", HTTPStatus.NOT_FOUND)
        if self._block_between(conn, user["id"], callee["id"]):
            conn.close()
            return self._error("Дзвінок недоступний.", HTTPStatus.FORBIDDEN)
        if {callee["age_band"], user["age_band"]} == {"18+", "13-15"}:
            conn.close()
            return self._error(
                "Дзвінки дорослого дитині 13–15 років недоступні.",
                HTTPStatus.FORBIDDEN)
        if not self._mutual_followers(conn, user["id"], callee["id"]):
            conn.close()
            return self._error(
                "Дзвонити можна лише взаємним підписникам.",
                HTTPStatus.FORBIDDEN)
        recent = (datetime.now(timezone.utc)
                  - timedelta(minutes=10)).isoformat(timespec="seconds")
        attempts = conn.execute(
            "SELECT COUNT(*) FROM calls WHERE caller_id = ?"
            " AND created_at >= ?", (user["id"], recent)).fetchone()[0]
        if attempts >= 5:
            conn.close()
            return self._error("Забагато дзвінків. Зачекайте трохи.",
                               HTTPStatus.TOO_MANY_REQUESTS,
                               [("Retry-After", "600")])
        busy = conn.execute(
            "SELECT 1 FROM calls WHERE status IN ('ringing', 'accepted')"
            " AND (caller_id IN (?, ?) OR callee_id IN (?, ?)) LIMIT 1",
            (user["id"], callee["id"], user["id"], callee["id"])).fetchone()
        if busy:
            conn.close()
            return self._error("Лінія зайнята.", HTTPStatus.CONFLICT)
        with conn:
            cur = conn.execute(
                "INSERT INTO calls (caller_id, callee_id, mode, created_at)"
                " VALUES (?, ?, ?, ?)",
                (user["id"], callee["id"], mode, now_iso()))
            call_id = cur.lastrowid
        conn.close()
        self.server.wakeups.notify(callee["id"], b"r")
        self._send_json({"ok": True, "id": call_id, "mode": mode,
                         "status": "ringing"}, HTTPStatus.CREATED)

    def _call_row(self, conn, call_id: int, user_id: int):
        return conn.execute(
            "SELECT c.*, cu.username AS caller_username,"
            " cu.display_name AS caller_name,"
            " tu.username AS callee_username,"
            " tu.display_name AS callee_name"
            " FROM calls c JOIN users cu ON cu.id = c.caller_id"
            " JOIN users tu ON tu.id = c.callee_id"
            " WHERE c.id = ? AND (c.caller_id = ? OR c.callee_id = ?)",
            (call_id, user_id, user_id)).fetchone()

    def api_call_status(self, call_id: int) -> None:
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            call = self._call_row(conn, call_id, user["id"])
            if call is None:
                return self._error("Дзвінок не знайдено.",
                                   HTTPStatus.NOT_FOUND)
        self._send_json({"id": call["id"], "mode": call["mode"],
                         "status": call["status"],
                         "caller": call["caller_username"],
                         "callee": call["callee_username"]})

    @staticmethod
    def _ring_cutoff() -> str:
        return (datetime.now(timezone.utc) - timedelta(seconds=60)).isoformat(timespec="seconds")

    def api_events(self):
        hub = self.server.wakeups
        if not hub.enabled:
            return self.send_error(503)
        origin = self.headers.get("Origin")
        if (self.command != "GET" or self.headers.get("Upgrade", "").lower() != "websocket"
                or origin not in self._allowed_origins() or len(self.headers.get_all("Origin", [])) != 1
                or (os.getenv("COOKIE_SECURE") == "1" and not origin.startswith("https://"))):
            return self.send_error(403)
        token = self._session_cookie_value()
        if not token:
            return self.send_error(401)
        digest = _token_hash(token)

        def session_user():
            cutoff = (datetime.now(timezone.utc) - timedelta(days=SESSION_IDLE_DAYS)).isoformat(timespec="seconds")
            with connect(self.db_path) as conn:
                row = conn.execute(
                    "SELECT user_id FROM sessions WHERE token_hash = ? AND expires_at > ?"
                    " AND (last_seen_at = '' OR last_seen_at > ?)",
                    (digest, now_iso(), cutoff)).fetchone()
                return row[0] if row else None

        user_id = session_user()
        if user_id is None:
            return self.send_error(401)
        with hub.listen(user_id) as reader:
            if reader is None:
                return self.send_error(503)
            try:
                realtime.serve(self, reader, origin, lambda: session_user() == user_id)
            except (OSError, sqlite3.Error):
                self.close_connection = True

    def api_poll(self) -> None:
        """Об'єднаний поллінг масштабу: бейджі + вхідні дзвінки одним
        запитом і одним з'єднанням замість кількох поллерів."""
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            stale = self._ring_cutoff()
            if conn.execute(
                    "SELECT 1 FROM calls WHERE callee_id = ?"
                    " AND status = 'ringing' AND created_at < ?"
                    " LIMIT 1", (user["id"], stale)).fetchone():
                with conn:
                    conn.execute(
                        "UPDATE calls SET status = 'missed', ended_at = ?"
                        " WHERE callee_id = ? AND status = 'ringing'"
                        " AND created_at < ?",
                        (now_iso(), user["id"], stale))
            row = chat_counts(conn, user)
            inbox = chat_spaces.inbox_stamp(conn, user["id"]) if self.headers.get("X-Orysa-Inbox") == "1" else None
            calls = conn.execute(
                "SELECT c.id, c.mode, c.created_at,"
                " u.username AS caller_username,"
                " u.display_name AS caller_name"
                " FROM calls c JOIN users u ON u.id = c.caller_id"
                " WHERE c.callee_id = ? AND c.status = 'ringing'"
                " AND c.created_at >= ?"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = c.caller_id)"
                "  OR (b.blocker_id = c.caller_id AND b.blocked_id = ?))"
                " ORDER BY c.id DESC LIMIT 5",
                (user["id"], stale, user["id"], user["id"])).fetchall()
        self._send_json({
            "unread_messages": row["m"],
            "unread_notifications": row["n"],
            "unread_total": row["m"] + row["n"] - row["duplicate"],
            "inbox": inbox,
            "viewer": user["username"],
            "version": APP_VERSION,
            "incoming": [
                {"id": r["id"], "mode": r["mode"],
                 "from": r["caller_username"], "name": r["caller_name"]}
                for r in calls]})

    def api_calls_incoming(self) -> None:
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            # Пропущені: дзвінки старші за 60 с без відповіді.
            stale = self._ring_cutoff()
            # Sweep лише своїх прострочених (індекс callee), полінг не
            # пише глобально кожні 5 с.
            if conn.execute(
                    "SELECT 1 FROM calls WHERE callee_id = ?"
                    " AND status = 'ringing' AND created_at < ?"
                    " LIMIT 1", (user["id"], stale)).fetchone():
                with conn:
                    conn.execute(
                        "UPDATE calls SET status = 'missed', ended_at = ?"
                        " WHERE callee_id = ? AND status = 'ringing'"
                        " AND created_at < ?",
                        (now_iso(), user["id"], stale))
            rows = conn.execute(
                "SELECT c.id, c.mode, c.created_at,"
                " u.username AS caller_username,"
                " u.display_name AS caller_name"
                " FROM calls c JOIN users u ON u.id = c.caller_id"
                " WHERE c.callee_id = ? AND c.status = 'ringing'"
                " AND c.created_at >= ?"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = c.caller_id)"
                "  OR (b.blocker_id = c.caller_id AND b.blocked_id = ?))"
                " ORDER BY c.id DESC LIMIT 5",
                (user["id"], stale, user["id"], user["id"])).fetchall()
        self._send_json({"incoming": [
            {"id": r["id"], "mode": r["mode"],
             "from": r["caller_username"], "name": r["caller_name"]}
            for r in rows]})

    def action_call(self, call_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        call = self._call_row(conn, call_id, user["id"])
        if call is None:
            conn.close()
            return self._error("Дзвінок не знайдено.", HTTPStatus.NOT_FOUND)
        other_id = (call["callee_id"] if call["caller_id"] == user["id"]
                    else call["caller_id"])
        if self._block_between(conn, user["id"], other_id):
            with conn:
                conn.execute(
                    "UPDATE calls SET status = 'ended', ended_at = ?"
                    " WHERE id = ?", (now_iso(), call_id))
            conn.close()
            return self._error("Дзвінок недоступний.", HTTPStatus.FORBIDDEN)
        if action == "signal":
            kind = str(data.get("kind") or "")
            payload = data.get("payload")
            if kind not in ("offer", "answer", "ice") or payload is None \
                    or call["status"] != "accepted":
                conn.close()
                return self._error("Некоректний сигнал дзвінка.",
                                   HTTPStatus.BAD_REQUEST)
            payload_text = json.dumps(payload)
            if len(payload_text) > 20000:
                conn.close()
                return self._error("Сигнал завеликий.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            with conn:
                cur = conn.execute(
                    "INSERT INTO webrtc_signals (sender_id, recipient_id,"
                    " kind, payload, call_id, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (user["id"], other_id, kind, payload_text, call_id,
                     now_iso()))
                signal_id = cur.lastrowid
            conn.close()
            self.server.wakeups.notify(other_id, b"s")
            return self._send_json({"ok": True, "id": signal_id},
                                   HTTPStatus.CREATED)
        if action in ("accept", "decline") and (
                call["callee_id"] != user["id"]
                or call["status"] != "ringing"):
            conn.close()
            return self._error("Дія з дзвінком недоступна.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            if action == "accept":
                conn.execute(
                    "UPDATE calls SET status = 'accepted', answered_at = ?"
                    " WHERE id = ?", (now_iso(), call_id))
                status = "accepted"
            elif action == "decline":
                conn.execute(
                    "UPDATE calls SET status = 'declined', ended_at = ?"
                    " WHERE id = ?", (now_iso(), call_id))
                status = "declined"
            else:  # end
                conn.execute(
                    "UPDATE calls SET status = 'ended', ended_at = ?"
                    " WHERE id = ? AND status IN ('ringing', 'accepted')",
                    (now_iso(), call_id))
                status = "ended"
        conn.close()
        self.server.wakeups.notify(other_id, b"c")
        self._send_json({"ok": True, "id": call_id, "status": status})

    def api_call_signal_poll(self) -> None:
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            rows = conn.execute(
                "SELECT s.*, u.username AS sender_username"
                " FROM webrtc_signals s JOIN users u ON u.id = s.sender_id"
                " WHERE s.recipient_id = ? AND s.delivered_at IS NULL"
                " AND s.call_id IS NOT NULL"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = s.sender_id)"
                "  OR (b.blocker_id = s.sender_id AND b.blocked_id = ?))"
                " ORDER BY s.id ASC LIMIT 50",
                (user["id"], user["id"], user["id"])).fetchall()
            if rows:
                with conn:
                    conn.executemany(
                        "UPDATE webrtc_signals SET delivered_at = ?"
                        " WHERE id = ?",
                        [(now_iso(), row["id"]) for row in rows])
        self._send_json({"signals": [
            {"id": row["id"], "call_id": row["call_id"],
             "from": row["sender_username"], "kind": row["kind"],
             "payload": json.loads(row["payload"])} for row in rows]})

    def page_calls_history(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            rows = conn.execute(
                "SELECT c.*, u.username, u.display_name FROM calls c"
                " JOIN users u ON u.id = CASE WHEN c.caller_id = ?"
                " THEN c.callee_id ELSE c.caller_id END"
                " WHERE c.caller_id = ? OR c.callee_id = ?"
                " ORDER BY c.id DESC LIMIT 50",
                (viewer["id"], viewer["id"], viewer["id"])).fetchall()
            rooms = conn.execute(
                "SELECT g.slug, g.name AS group_name, ch.id AS channel_id,"
                " ch.name AS channel_name,"
                " COUNT(p.user_id) AS participants"
                " FROM group_call_rooms r"
                " JOIN groups g ON g.id = r.group_id"
                " JOIN group_channels ch ON ch.id = r.channel_id"
                " JOIN group_members me ON me.group_id = g.id"
                "  AND me.user_id = ?"
                " LEFT JOIN group_call_participants p ON p.room_id = r.id"
                "  AND p.left_at IS NULL AND p.kicked_at IS NULL"
                " WHERE r.status = 'active'"
                "  AND (ch.price_coins = 0 OR me.role IN ('owner','moderator')"
                "   OR EXISTS (SELECT 1 FROM channel_access ca"
                "    WHERE ca.channel_id = ch.id AND ca.user_id = ?))"
                " GROUP BY r.id ORDER BY r.id DESC LIMIT 20",
                (viewer["id"], viewer["id"])).fetchall()
        labels = {"ringing": "дзвонить", "accepted": "триває",
                  "declined": "відхилено", "ended": "завершено",
                  "missed": "пропущено"}
        modes = {"audio": "Голосовий", "video": "Відео",
                 "avatar": "Аватар-режим"}
        items = "".join(
            f'<li class="call-history-row">'
            f'<span>{icon("phone")} <a href="/profile/'
            f'{quote(r["username"])}">{esc(r["display_name"])}</a>'
            f' <span class="muted">{"вихідний" if r["caller_id"] == viewer["id"] else "вхідний"}'
            f' · {modes.get(r["mode"], r["mode"])}'
            f' · {labels.get(r["status"], r["status"])}</span></span>'
            f'<a class="btn btn-secondary" href="/calls/'
            f'{quote(r["username"])}">{self._p("Зателефонувати")}</a></li>'
            for r in rows)
        room_items = "".join(
            f'<li class="call-history-row"><span>{icon("users")} '
            f'{esc(r["group_name"])} · {esc(r["channel_name"])}'
            f' <span class="muted">учасників: {r["participants"]}</span>'
            f'</span><a class="btn btn-primary" href="/groups/'
            f'{quote(r["slug"])}/channels/{r["channel_id"]}/call">'
            f'{self._p("Приєднатися")}</a></li>' for r in rooms)
        rooms_section = (
            f'<section class="card"><h2>{self._p("Групові дзвінки")}</h2>'
            f'<ul class="call-history">{room_items}</ul></section>'
            if room_items else "")
        content = f"""
        <h1>{icon('phone')} {self._p('Дзвінки')}</h1>
        {rooms_section}
        <section class="card">
        {f'<ul class="call-history">{items}</ul>' if items else
         '<p class="muted">Дзвінків ще не було. Зателефонувати можна '
         'взаємним підписникам із їхнього профілю.</p>'}
        </section>"""
        self._send_html(self._page("Дзвінки", content, viewer))

    def page_call(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            target = conn.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
                (username,)).fetchone()
            if target is None or target["id"] == viewer["id"]:
                return self._error("Абонента не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            mutual = self._mutual_followers(conn, viewer["id"], target["id"])
            blocked = self._block_between(conn, viewer["id"], target["id"])
        if blocked or not mutual:
            content = f"""
            <h1>{icon('phone')} Дзвінок</h1>
            <section class="card"><p>Дзвонити в Orysa можна лише взаємним
            підписникам — так жоден незнайомець не додзвониться вам чи
            дитині. Підпишіться одне на одного, щоб відкрити дзвінки.</p>
            <p><a href="/profile/{quote(target["username"])}">
            Профіль {esc(target["display_name"])}</a></p></section>"""
            return self._send_html(self._page("Дзвінок", content, viewer))
        # Проміжної сторінки вибору режиму більше немає: точка входу
        # (кнопка дзвінка в чаті, профілі чи історії) одразу визначає
        # режим через ?mode=, а calls.js автостартує виклик при
        # завантаженні — натискання в чаті і є початком дзвінка.
        query = getattr(self, "query", {})
        entry_mode = (query.get("mode") or [""])[0]
        if entry_mode not in ("audio", "video", "avatar"):
            entry_mode = "audio"
        start_icon = {"video": "video", "avatar": "person"}.get(
            entry_mode, "mic")
        start_label = {"video": "Відеодзвінок",
                       "avatar": "Аватар-дзвінок"}.get(
                           entry_mode, "Голосовий")
        content = f"""
        <section class="card call-card" data-version="{static_version()}" data-call-target="{esc(target["username"])}" data-mode="{entry_mode}">
          <h1 class="call-name">{icon('phone')} {esc(target["display_name"])}</h1>
          <div class="call-stage">
            <video id="call-remote" autoplay playsinline
                   aria-label="{self._p('Відео співрозмовника')}"></video>
            <video id="call-local" autoplay playsinline muted
                   aria-label="{self._p('Ваше відео')}"></video>
            <div class="call-portrait">{self._avatar(target["display_name"], target["username"], "avatar-lg")}</div>
            <canvas class="avatar-3d" width="300" height="360"
              data-avatar-3d="{esc(json.dumps(avatar_config_of(target)))}" data-avatar-hero="1"
              role="img" aria-label="Аватар співрозмовника"></canvas>
          </div>
          <p id="call-status" role="status">З'єднуємо…</p>
          <div class="call-actions">
            <button class="btn btn-primary call-start" id="call-start"
              type="button" hidden>{icon(start_icon)} {self._p(start_label)}</button>
            <button class="btn btn-secondary" id="call-hangup"
              type="button" hidden>Завершити</button>
          </div>
          <span hidden data-call-icon="audio">{icon('mic')}</span>
          <span hidden data-call-icon="video">{icon('video')}</span>
        </section>
        <script src="/static/call-runway.js?v={static_version()}" defer></script>
        <script src="/static/calls.js?v={static_version()}" defer></script>"""
        self._send_html(self._page("Дзвінок", content, viewer,
                                   body_class="call-page"))

    # -- групові дзвінки спільнот ---------------------------------------
    # Кімната прив'язана до каналу. Зараз транспорт — WebRTC mesh до 8
    # учасників (без зовнішніх витрат); якщо оператор задасть
    # LIVEKIT_URL/API_KEY/API_SECRET, join додатково видає короткоживучий
    # LiveKit JWT для власного SFU. Секрет ніколи не йде клієнту.

    def _group_call_channel(self, conn, slug: str, channel_id: int,
                            user):
        group = self._group_row(conn, slug, user["id"])
        if group is None or not group["my_role"]:
            return None, None, ("Дзвінки каналу доступні учасникам спільноти.",
                                HTTPStatus.FORBIDDEN)
        channel = conn.execute(
            "SELECT * FROM group_channels WHERE id = ? AND group_id = ?",
            (channel_id, group["id"])).fetchone()
        if channel is None:
            return group, None, ("Канал не знайдено.", HTTPStatus.NOT_FOUND)
        has_access = (
            not channel["price_coins"]
            or group["my_role"] in ("owner", "moderator")
            or conn.execute(
                "SELECT 1 FROM channel_access WHERE channel_id = ?"
                " AND user_id = ?", (channel_id, user["id"])).fetchone())
        if not has_access:
            return group, channel, (
                "Спочатку відкрийте доступ до платного каналу.",
                HTTPStatus.FORBIDDEN)
        return group, channel, None

    def _group_call_room(self, conn, room_id: int):
        return conn.execute(
            "SELECT r.*, g.slug AS group_slug, g.name AS group_name,"
            " c.name AS channel_name, hu.username AS host_username"
            " FROM group_call_rooms r"
            " JOIN groups g ON g.id = r.group_id"
            " JOIN group_channels c ON c.id = r.channel_id"
            " JOIN users hu ON hu.id = r.host_id WHERE r.id = ?",
            (room_id,)).fetchone()

    def _group_call_participants(self, conn, room_id: int):
        return conn.execute(
            "SELECT p.*, u.username, u.display_name, u.avatar_config,"
            " u.age_band, gm.role AS group_role"
            " FROM group_call_participants p"
            " JOIN users u ON u.id = p.user_id"
            " JOIN group_call_rooms r ON r.id = p.room_id"
            " LEFT JOIN group_members gm"
            "  ON gm.group_id = r.group_id AND gm.user_id = p.user_id"
            " WHERE p.room_id = ? AND p.left_at IS NULL"
            " AND p.kicked_at IS NULL ORDER BY p.joined_at, p.user_id",
            (room_id,)).fetchall()

    def _group_call_join_problem(self, conn, room, user) -> str | None:
        if user["is_ai"]:
            return "ШІ-персонажі не беруть участі у дзвінках."
        group = self._group_row(conn, room["group_slug"], user["id"])
        if group is None or not group["my_role"]:
            return "Дзвінки каналу доступні учасникам спільноти."
        _, _, problem = self._group_call_channel(
            conn, room["group_slug"], room["channel_id"], user)
        if problem:
            return problem[0]
        previous = conn.execute(
            "SELECT kicked_at FROM group_call_participants"
            " WHERE room_id = ? AND user_id = ?",
            (room["id"], user["id"])).fetchone()
        if previous and previous["kicked_at"]:
            return "Модератор видалив вас із цього дзвінка."
        participants = self._group_call_participants(conn, room["id"])
        if user["id"] not in {p["user_id"] for p in participants} \
                and len(participants) >= room["max_participants"]:
            return "Кімната заповнена (максимум 8 учасників)."
        for participant in participants:
            if participant["user_id"] == user["id"]:
                continue
            if self._block_between(conn, user["id"],
                                   participant["user_id"]):
                return "Дзвінок недоступний через блокування."
            # Дитина ніколи не опиняється у голосі/відео з незнайомцем:
            # якщо хоч один із пари неповнолітній, потрібні взаємні
            # підписки, як у дзвінках 1-на-1.
            if (user["age_band"] != "18+"
                    or participant["age_band"] != "18+") \
                    and not self._mutual_followers(
                        conn, user["id"], participant["user_id"]):
                return ("Неповнолітні можуть бути у дзвінку лише з "
                        "взаємними підписниками.")
        return None

    def _livekit_token(self, room, user, can_publish: bool,
                       room_name: str | None = None,
                       publish_data: bool = True) -> dict | None:
        url = os.environ.get("LIVEKIT_URL", "").strip()
        api_key = os.environ.get("LIVEKIT_API_KEY", "").strip()
        api_secret = os.environ.get("LIVEKIT_API_SECRET", "")
        if not (url and api_key and api_secret):
            return None
        now = int(time.time())

        def encoded(value: dict) -> str:
            raw = json.dumps(value, separators=(",", ":")).encode()
            return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

        header = encoded({"alg": "HS256", "typ": "JWT"})
        payload = encoded({
            "iss": api_key, "sub": user["username"],
            "name": user["display_name"], "nbf": now, "exp": now + 3600,
            "video": {
                "roomJoin": True,
                "room": room_name or f"orysa-group-{room['id']}",
                "canPublish": can_publish,
                "canSubscribe": True,
                "canPublishData": publish_data,
            },
        })
        signature = hmac.new(
            api_secret.encode(), f"{header}.{payload}".encode(),
            hashlib.sha256).digest()
        token = (f"{header}.{payload}."
                 + base64.urlsafe_b64encode(signature).rstrip(b"=").decode())
        return {"provider": "livekit", "url": url, "token": token,
                "room": room_name or f"orysa-group-{room['id']}"}

    def _group_call_state(self, conn, room, user) -> dict:
        participants = self._group_call_participants(conn, room["id"])
        mine = next((p for p in participants
                     if p["user_id"] == user["id"]), None)
        return {
            "id": room["id"], "status": room["status"],
            "mode": room["mode"], "group": room["group_slug"],
            "group_name": room["group_name"],
            "channel_id": room["channel_id"],
            "channel": room["channel_name"],
            "host": room["host_username"],
            "max_participants": room["max_participants"],
            "transport": ("livekit" if os.environ.get("LIVEKIT_URL")
                          else "mesh"),
            "me": user["username"],
            "joined": mine is not None,
            "participants": [{
                "id": p["user_id"], "username": p["username"],
                "name": p["display_name"], "mode": p["mode"],
                "muted": bool(p["muted"] or p["moderator_muted"]),
                "moderator_muted": bool(p["moderator_muted"]),
                "host": p["user_id"] == room["host_id"],
                "group_role": p["group_role"],
                "avatar": avatar_config_of(p),
            } for p in participants],
        }

    def _join_group_call(self, conn, room, user, mode: str) -> str | None:
        problem = self._group_call_join_problem(conn, room, user)
        if problem:
            return problem
        conn.execute(
            "INSERT INTO group_call_participants"
            " (room_id, user_id, mode, muted, moderator_muted, joined_at)"
            " VALUES (?, ?, ?, 0, 0, ?)"
            " ON CONFLICT(room_id, user_id) DO UPDATE SET"
            " mode = excluded.mode, left_at = NULL,"
            " joined_at = excluded.joined_at",
            (room["id"], user["id"], mode, now_iso()))
        return None

    def page_group_call(self, slug: str, channel_id: int) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            group, channel, problem = self._group_call_channel(
                conn, slug, channel_id, viewer)
            if problem:
                return self._error(problem[0], problem[1])
            room = conn.execute(
                "SELECT id FROM group_call_rooms WHERE channel_id = ?"
                " AND status = 'active'", (channel_id,)).fetchone()
        room_id = room["id"] if room else ""
        content = f"""
        <p><a href="/groups/{quote(slug)}/channels/{channel_id}">
          ← # {esc(channel["name"])}</a></p>
        <h1>{icon("phone")} {self._p('Груповий дзвінок')}</h1>
        <section class="card group-call" data-group-call
                 data-group="{esc(slug)}" data-channel="{channel_id}"
                 data-room="{room_id}">
          <p class="muted">{esc(group["name"])} · # {esc(channel["name"])}.
          {self._p('До 8 учасників. Аватар-режим доступний кожному: голос і ваш 3D-образ замість камери. Камера й мікрофон вмикаються лише після вашого дотику, запис не ведеться.')}</p>
          <div class="group-call-grid" id="group-call-grid"
               aria-live="polite"></div>
          <p id="group-call-status" role="status">
            {self._p('Оберіть режим і долучайтеся.')}</p>
          <div class="call-actions">
            <button class="btn btn-primary" type="button"
                    data-group-call-mode="audio">{icon('mic')} {self._p('Голос')}</button>
            <button class="btn btn-primary" type="button"
                    data-group-call-mode="video">{icon('video')} {self._p('Відео')}</button>
            <button class="btn btn-secondary" type="button"
                    data-group-call-mode="avatar">{icon('person')} {self._p('Аватар')}</button>
            <button class="btn btn-secondary" type="button"
                    id="group-call-mute" hidden>{self._p('Вимкнути мікрофон')}</button>
            <button class="btn btn-secondary" type="button"
                    id="group-call-leave" hidden>{self._p('Вийти')}</button>
            <button class="btn btn-secondary" type="button"
                    id="group-call-end" hidden>{self._p('Завершити для всіх')}</button>
          </div>
          <p class="muted">{self._p('Модератори можуть вимикати мікрофони й видаляти учасників. Блокування та захист неповнолітніх діють і тут.')}</p>
        </section>
        <script src="/static/group-calls.js" defer></script>"""
        self._send_html(self._page("Груповий дзвінок", content, viewer))

    def action_group_call_start(self, slug: str, channel_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        mode = str(data.get("mode") or "audio")
        if mode not in ("audio", "video", "avatar"):
            mode = "audio"
        group, channel, problem = self._group_call_channel(
            conn, slug, channel_id, user)
        if problem:
            conn.close()
            return self._error(problem[0], problem[1])
        if user["is_ai"]:
            conn.close()
            return self._error("ШІ-персонажі не беруть участі у дзвінках.",
                               HTTPStatus.FORBIDDEN)
        created = False
        outcome_error = None
        state = sfu = None
        with immediate(conn):
            room = conn.execute(
                "SELECT * FROM group_call_rooms WHERE channel_id = ?"
                " AND status = 'active'", (channel_id,)).fetchone()
            if room is not None:
                active = conn.execute(
                    "SELECT COUNT(*) FROM group_call_participants"
                    " WHERE room_id = ? AND left_at IS NULL"
                    " AND kicked_at IS NULL", (room["id"],)).fetchone()[0]
                stale = room["created_at"] < (
                    datetime.now(timezone.utc)
                    - timedelta(minutes=2)).isoformat(timespec="seconds")
                if active == 0 and stale:
                    conn.execute(
                        "UPDATE group_call_rooms SET status = 'ended',"
                        " ended_at = ? WHERE id = ?",
                        (now_iso(), room["id"]))
                    room = None
            if room is None:
                recent = (datetime.now(timezone.utc)
                          - timedelta(minutes=10)).isoformat(
                              timespec="seconds")
                attempts = conn.execute(
                    "SELECT COUNT(*) FROM group_call_rooms"
                    " WHERE host_id = ? AND created_at >= ?",
                    (user["id"], recent)).fetchone()[0]
                if attempts >= 5:
                    outcome_error = (
                        "Забагато групових дзвінків. Зачекайте трохи.",
                        HTTPStatus.TOO_MANY_REQUESTS,
                        [("Retry-After", "600")])
                    room_id = None
                else:
                    cur = conn.execute(
                        "INSERT INTO group_call_rooms"
                        " (group_id, channel_id, host_id, mode, created_at)"
                        " VALUES (?, ?, ?, ?, ?)",
                        (group["id"], channel_id, user["id"], mode,
                         now_iso()))
                    room_id = cur.lastrowid
                    created = True
            else:
                room_id = room["id"]
            if outcome_error is None:
                room = self._group_call_room(conn, room_id)
                problem_text = self._join_group_call(conn, room, user, mode)
                if problem_text:
                    if created:
                        conn.execute(
                            "UPDATE group_call_rooms SET status = 'ended',"
                            " ended_at = ? WHERE id = ?",
                            (now_iso(), room_id))
                    outcome_error = (problem_text, HTTPStatus.FORBIDDEN, None)
                else:
                    state = self._group_call_state(conn, room, user)
                    sfu = self._livekit_token(room, user, True)
        conn.close()
        if outcome_error:
            return self._error(outcome_error[0], outcome_error[1],
                               outcome_error[2])
        self._send_json({"ok": True, "created": created, "room": state,
                         "sfu": sfu},
                        HTTPStatus.CREATED if created else HTTPStatus.OK)

    def api_group_call_state(self, room_id: int) -> None:
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            room = self._group_call_room(conn, room_id)
            if room is None:
                return self._error("Дзвінок не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            _, _, problem = self._group_call_channel(
                conn, room["group_slug"], room["channel_id"], user)
            if problem:
                return self._error(problem[0], problem[1])
            state = self._group_call_state(conn, room, user)
        self._send_json(state)

    def action_group_call(self, room_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        room = self._group_call_room(conn, room_id)
        if room is None:
            conn.close()
            return self._error("Дзвінок не знайдено.", HTTPStatus.NOT_FOUND)
        group, _, problem = self._group_call_channel(
            conn, room["group_slug"], room["channel_id"], user)
        if problem:
            conn.close()
            return self._error(problem[0], problem[1])
        if action == "join":
            mode = str(data.get("mode") or room["mode"])
            if mode not in ("audio", "video", "avatar"):
                mode = "audio"
            outcome_error = None
            state = sfu = None
            with immediate(conn):
                room = self._group_call_room(conn, room_id)
                if room["status"] != "active":
                    outcome_error = ("Дзвінок уже завершено.",
                                     HTTPStatus.CONFLICT)
                else:
                    problem_text = self._join_group_call(
                        conn, room, user, mode)
                    if problem_text:
                        outcome_error = (problem_text, HTTPStatus.FORBIDDEN)
                    else:
                        state = self._group_call_state(conn, room, user)
                        sfu = self._livekit_token(room, user, True)
            conn.close()
            if outcome_error:
                return self._error(outcome_error[0], outcome_error[1])
            return self._send_json({"ok": True, "room": state, "sfu": sfu})

        participant = conn.execute(
            "SELECT * FROM group_call_participants WHERE room_id = ?"
            " AND user_id = ? AND left_at IS NULL AND kicked_at IS NULL",
            (room_id, user["id"])).fetchone()
        staff = (room["host_id"] == user["id"]
                 or group["my_role"] in ("owner", "moderator"))
        if action == "signal":
            if participant is None or room["status"] != "active":
                conn.close()
                return self._error("Ви не у цьому дзвінку.",
                                   HTTPStatus.FORBIDDEN)
            kind = str(data.get("kind") or "")
            payload = data.get("payload")
            recipient = None
            if data.get("to_id") is not None:
                try:
                    recipient_id = int(data["to_id"])
                except (TypeError, ValueError):
                    recipient_id = 0
                recipient = conn.execute(
                    "SELECT u.* FROM users u"
                    " JOIN group_call_participants p"
                    "  ON p.user_id = u.id AND p.room_id = ?"
                    "  AND p.left_at IS NULL AND p.kicked_at IS NULL"
                    " WHERE u.id = ?", (room_id, recipient_id)).fetchone()
            else:
                name = str(data.get("to") or "").strip().lstrip("@")
                recipient = conn.execute(
                    "SELECT u.* FROM users u"
                    " JOIN group_call_participants p"
                    "  ON p.user_id = u.id AND p.room_id = ?"
                    "  AND p.left_at IS NULL AND p.kicked_at IS NULL"
                    " WHERE u.username = ? COLLATE NOCASE",
                    (room_id, name)).fetchone()
            if kind not in ("offer", "answer", "ice") or payload is None \
                    or recipient is None or recipient["id"] == user["id"]:
                conn.close()
                return self._error("Некоректний сигнал дзвінка.",
                                   HTTPStatus.BAD_REQUEST)
            if self._block_between(conn, user["id"], recipient["id"]) or (
                    (user["age_band"] != "18+"
                     or recipient["age_band"] != "18+")
                    and not self._mutual_followers(
                        conn, user["id"], recipient["id"])):
                conn.close()
                return self._error("Сигнал недоступний.",
                                   HTTPStatus.FORBIDDEN)
            payload_text = json.dumps(payload)
            if len(payload_text) > 20000:
                conn.close()
                return self._error("Сигнал завеликий.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            with conn:
                cur = conn.execute(
                    "INSERT INTO webrtc_signals"
                    " (sender_id, recipient_id, kind, payload,"
                    " group_call_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (user["id"], recipient["id"], kind, payload_text,
                     room_id, now_iso()))
                signal_id = cur.lastrowid
            conn.close()
            return self._send_json({"ok": True, "id": signal_id},
                                   HTTPStatus.CREATED)

        if action == "mute":
            if participant is None:
                conn.close()
                return self._error("Ви не у цьому дзвінку.",
                                   HTTPStatus.FORBIDDEN)
            muted = 0 if participant["muted"] else 1
            with conn:
                conn.execute(
                    "UPDATE group_call_participants SET muted = ?"
                    " WHERE room_id = ? AND user_id = ?",
                    (muted, room_id, user["id"]))
            conn.close()
            return self._send_json({
                "ok": True,
                "muted": bool(muted or participant["moderator_muted"])})

        if action == "moderate":
            if not staff:
                conn.close()
                return self._error("Модерація дзвінка недоступна.",
                                   HTTPStatus.FORBIDDEN)
            moderation = str(data.get("moderation") or "")
            name = str(data.get("user") or "").strip().lstrip("@")
            target = conn.execute(
                "SELECT u.id FROM users u"
                " JOIN group_call_participants p ON p.user_id = u.id"
                "  AND p.room_id = ? AND p.left_at IS NULL"
                "  AND p.kicked_at IS NULL"
                " WHERE u.username = ? COLLATE NOCASE",
                (room_id, name)).fetchone()
            if moderation not in ("mute", "unmute", "kick") \
                    or target is None or target["id"] == user["id"] \
                    or (target["id"] == room["host_id"]
                        and group["my_role"] != "owner"):
                conn.close()
                return self._error("Дія модерації недоступна.",
                                   HTTPStatus.BAD_REQUEST)
            with conn:
                if moderation == "kick":
                    conn.execute(
                        "UPDATE group_call_participants"
                        " SET kicked_at = ?, left_at = ?"
                        " WHERE room_id = ? AND user_id = ?",
                        (now_iso(), now_iso(), room_id, target["id"]))
                else:
                    conn.execute(
                        "UPDATE group_call_participants"
                        " SET moderator_muted = ?"
                        " WHERE room_id = ? AND user_id = ?",
                        (1 if moderation == "mute" else 0,
                         room_id, target["id"]))
            conn.close()
            return self._send_json({"ok": True, "moderation": moderation,
                                    "user": name})

        if action == "end":
            if not staff:
                conn.close()
                return self._error("Завершити дзвінок може ведучий"
                                   " або модератор.",
                                   HTTPStatus.FORBIDDEN)
            with immediate(conn):
                conn.execute(
                    "UPDATE group_call_rooms SET status = 'ended',"
                    " ended_at = ? WHERE id = ? AND status = 'active'",
                    (now_iso(), room_id))
                conn.execute(
                    "UPDATE group_call_participants SET left_at = ?"
                    " WHERE room_id = ? AND left_at IS NULL",
                    (now_iso(), room_id))
            conn.close()
            return self._send_json({"ok": True, "status": "ended"})

        # leave
        if participant is None:
            conn.close()
            return self._send_json({"ok": True, "status": room["status"]})
        with immediate(conn):
            conn.execute(
                "UPDATE group_call_participants SET left_at = ?"
                " WHERE room_id = ? AND user_id = ?",
                (now_iso(), room_id, user["id"]))
            remaining = self._group_call_participants(conn, room_id)
            if not remaining:
                conn.execute(
                    "UPDATE group_call_rooms SET status = 'ended',"
                    " ended_at = ? WHERE id = ?", (now_iso(), room_id))
            elif room["host_id"] == user["id"]:
                conn.execute(
                    "UPDATE group_call_rooms SET host_id = ? WHERE id = ?",
                    (remaining[0]["user_id"], room_id))
        conn.close()
        self._send_json({"ok": True, "status": "left"})

    def api_group_call_signal_poll(self, room_id: int) -> None:
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            room = self._group_call_room(conn, room_id)
            if room is None:
                return self._error("Дзвінок не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            participant = conn.execute(
                "SELECT 1 FROM group_call_participants WHERE room_id = ?"
                " AND user_id = ? AND left_at IS NULL"
                " AND kicked_at IS NULL", (room_id, user["id"])).fetchone()
            if participant is None or room["status"] != "active":
                return self._error("Ви не у цьому дзвінку.",
                                   HTTPStatus.FORBIDDEN)
            rows = conn.execute(
                "SELECT s.*, u.username AS sender_username"
                " FROM webrtc_signals s JOIN users u ON u.id = s.sender_id"
                " WHERE s.recipient_id = ? AND s.delivered_at IS NULL"
                " AND s.group_call_id = ?"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = s.sender_id)"
                "  OR (b.blocker_id = s.sender_id AND b.blocked_id = ?))"
                " ORDER BY s.id ASC LIMIT 100",
                (user["id"], room_id, user["id"], user["id"])).fetchall()
            if rows:
                with conn:
                    conn.executemany(
                        "UPDATE webrtc_signals SET delivered_at = ?"
                        " WHERE id = ?",
                        [(now_iso(), row["id"]) for row in rows])
        self._send_json({"signals": [{
            "id": row["id"], "group_call_id": row["group_call_id"],
            "from": row["sender_username"], "from_id": row["sender_id"],
            "kind": row["kind"], "payload": json.loads(row["payload"]),
        } for row in rows]})

    def action_live_signal_send(self) -> None:
        """WebRTC-сигналізація: offer/answer/ice між користувачами."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        kind = str(data.get("kind") or "")
        payload = data.get("payload")
        recipient_name = str(data.get("to") or "").strip().lstrip("@")
        if kind not in ("offer", "answer", "ice") or payload is None:
            conn.close()
            return self._error("Некоректний сигнал.", HTTPStatus.BAD_REQUEST)
        payload_text = json.dumps(payload)
        if len(payload_text) > 20000:
            conn.close()
            return self._error("Сигнал завеликий.",
                               HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        recipient = conn.execute(
            "SELECT id, age_band, is_private FROM users"
            " WHERE username = ? COLLATE NOCASE",
            (recipient_name,)).fetchone()
        if user["age_band"] != "18+" or (
                recipient is not None
                and recipient["age_band"] != "18+"):
            conn.close()
            return self._error("Сигнал недоступний.", HTTPStatus.FORBIDDEN)
        if recipient is None or recipient["id"] == user["id"]:
            conn.close()
            return self._error("Отримувача не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if self._block_between(conn, user["id"], recipient["id"]):
            conn.close()
            return self._error("Сигнал недоступний.", HTTPStatus.FORBIDDEN)
        if recipient["is_private"] and not conn.execute(
                "SELECT 1 FROM follows WHERE follower_id = ?"
                " AND following_id = ?",
                (user["id"], recipient["id"])).fetchone() and not conn.execute(
                "SELECT 1 FROM live_sessions WHERE ended_at IS NULL"
                " AND host_id = ?", (user["id"],)).fetchone():
            conn.close()
            return self._error("Сигнал недоступний.", HTTPStatus.NOT_FOUND)
        active = conn.execute(
            "SELECT 1 FROM live_sessions WHERE ended_at IS NULL"
            " AND host_id IN (?, ?) LIMIT 1",
            (user["id"], recipient["id"])).fetchone()
        if active is None:
            conn.close()
            return self._error("Немає активного ефіру для сигналізації.",
                               HTTPStatus.NOT_FOUND)
        with conn:
            cursor = conn.execute(
                "INSERT INTO webrtc_signals (sender_id, recipient_id, kind,"
                " payload, created_at) VALUES (?, ?, ?, ?, ?)",
                (user["id"], recipient["id"], kind, payload_text, now_iso()))
        signal_id = cursor.lastrowid
        conn.close()
        self._send_json({"ok": True, "id": signal_id}, HTTPStatus.CREATED)

    def api_live_signal_poll(self) -> None:
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            rows = conn.execute(
                """
                SELECT s.*, u.username AS sender_username
                FROM webrtc_signals s JOIN users u ON u.id = s.sender_id
                WHERE s.recipient_id = ? AND s.delivered_at IS NULL
                  AND s.call_id IS NULL AND s.group_call_id IS NULL
                  AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                      (b.blocker_id = ? AND b.blocked_id = s.sender_id)
                      OR (b.blocker_id = s.sender_id AND b.blocked_id = ?))
                ORDER BY s.id ASC LIMIT 50
                """, (user["id"], user["id"], user["id"])).fetchall()
            if rows:
                with conn:
                    conn.executemany(
                        "UPDATE webrtc_signals SET delivered_at = ?"
                        " WHERE id = ?",
                        [(now_iso(), row["id"]) for row in rows])
        self._send_json({"signals": [
            {"id": row["id"], "from": row["sender_username"],
             "kind": row["kind"], "payload": json.loads(row["payload"])}
            for row in rows]})

    def action_create_post(self) -> None:
        type(self)._trends_cache.clear()
        files: dict = {}
        if (self.headers.get("Content-Type") or "").startswith("multipart/form-data"):
            try:
                data, files = self._read_multipart()
            except ValueError:
                return self._error("Запит завеликий або некоректний.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            ctx = self._authed_write_data(data)
        else:
            ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if self._is_restricted(user):
            conn.close()
            return self._error(
                "Ваш акаунт тимчасово обмежено за порушення правил.",
                HTTPStatus.FORBIDDEN)
        body = str(data.get("body") or "").strip()
        image_alt = str(data.get("image_alt") or "").strip()
        group_id = None
        group_slug = str(data.get("group_slug") or "").strip().lower()
        if group_slug:
            group = conn.execute(
                "SELECT g.id FROM groups g JOIN group_members gm"
                " ON gm.group_id = g.id AND gm.user_id = ?"
                " WHERE g.slug = ?", (user["id"], group_slug)).fetchone()
            if group is None:
                conn.close()
                return self._error(
                    "Публікувати у спільноті можуть лише її учасники.",
                    HTTPStatus.FORBIDDEN)
            group_id = group["id"]
        poll_question = str(data.get("poll_question") or "").strip()
        raw_options = data.get("poll_options")
        if isinstance(raw_options, list):
            poll_options = [str(o).strip() for o in raw_options if str(o).strip()]
        else:
            poll_options = [str(data.get(f"poll_option_{i}") or "").strip()
                            for i in range(1, 5)]
            poll_options = [o for o in poll_options if o]
        if poll_question or poll_options:
            if (not poll_question or len(poll_question) > 200
                    or not 2 <= len(poll_options) <= 4
                    or any(len(o) > 80 for o in poll_options)
                    or len({o.lower() for o in poll_options}) != len(poll_options)):
                conn.close()
                return self._error(
                    "Опитування: питання до 200 символів і 2–4 різні "
                    "варіанти до 80 символів.", HTTPStatus.BAD_REQUEST)
        repost_of_id = None
        repost_author_id = None
        raw_repost = data.get("repost_of")
        if raw_repost not in (None, ""):
            try:
                requested_id = int(raw_repost)
            except (TypeError, ValueError):
                conn.close()
                return self._error("Допис для репосту не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            original = conn.execute(
                "SELECT id, author_id, repost_of_id FROM posts WHERE id = ?",
                (requested_id,)).fetchone()
            if original is None:
                conn.close()
                return self._error("Допис для репосту не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            # Репост репосту вказує на кореневий оригінал.
            root_id = original["repost_of_id"] or original["id"]
            root = conn.execute(
                "SELECT id, author_id FROM posts WHERE id = ?",
                (root_id,)).fetchone()
            visible = self._post_visible(conn, user["id"], root_id)
            if root is None or visible is None \
                    or visible["audience"] != "public" \
                    or visible["group_id"] is not None:
                conn.close()
                return self._error("Цей допис недоступний для репосту.",
                                   HTTPStatus.FORBIDDEN)
            already = None
            if not body:  # чистий репост — один; цитати з коментарем можна
                already = conn.execute(
                    "SELECT 1 FROM posts WHERE author_id = ?"
                    " AND repost_of_id = ? AND body = ''",
                    (user["id"], root["id"])).fetchone()
            if already:
                conn.close()
                return self._error("Ви вже ділилися цим дописом.",
                                   HTTPStatus.BAD_REQUEST)
            repost_of_id = root["id"]
            repost_author_id = root["author_id"]
        duet_of_id = None
        duet_author_id = None
        raw_duet = data.get("duet_of")
        if raw_duet not in (None, ""):
            try:
                requested_duet = int(raw_duet)
            except (TypeError, ValueError):
                conn.close()
                return self._error("Відео для дуєту не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            original = conn.execute(
                "SELECT id, author_id, media_kind, image_name,"
                " duet_of_id, duets_allowed FROM posts WHERE id = ?",
                (requested_duet,)).fetchone()
            if original is None:
                conn.close()
                return self._error("Відео для дуєту не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            # Дуєт дуєту вказує на кореневий оригінал.
            root_id = original["duet_of_id"] or original["id"]
            root = conn.execute(
                "SELECT id, author_id, media_kind, image_name,"
                " duets_allowed FROM posts WHERE id = ?",
                (root_id,)).fetchone()
            if (root is None or root["media_kind"] != "video"
                    or not root["image_name"]):
                conn.close()
                return self._error(
                    "Дуєт можливий лише з відеодописом.",
                    HTTPStatus.BAD_REQUEST)
            if not root["duets_allowed"] and root["author_id"] != user["id"]:
                conn.close()
                return self._error(
                    "Автор заборонив дуети з цим відео.",
                    HTTPStatus.FORBIDDEN)
            visible = self._post_visible(conn, user["id"], root_id)
            if visible is None or visible["audience"] != "public" \
                    or visible["group_id"] is not None:
                conn.close()
                return self._error("Це відео недоступне для дуєту.",
                                   HTTPStatus.FORBIDDEN)
            duet_of_id = root["id"]
            duet_author_id = root["author_id"]
        duets_allowed = 0 if str(data.get("duets_allowed") or "") in (
            "0", "false", "off") else 1
        audience = str(data.get("audience") or "public")
        status = str(data.get("status") or "published")
        publish_at = None
        if status not in ("published", "draft", "scheduled"):
            conn.close()
            return self._error("Невідомий статус допису.",
                               HTTPStatus.BAD_REQUEST)
        if status == "scheduled":
            try:
                publish_dt = datetime.fromisoformat(
                    str(data.get("publish_at") or "").strip())
            except ValueError:
                conn.close()
                return self._error("Вкажіть час запланованої публікації.",
                                   HTTPStatus.BAD_REQUEST)
            if publish_dt.tzinfo is None:
                publish_dt = publish_dt.replace(tzinfo=timezone.utc)
            now_dt = datetime.now(timezone.utc)
            if not now_dt < publish_dt <= now_dt + timedelta(days=30):
                conn.close()
                return self._error(
                    "Час публікації: у майбутньому, щонайбільше за 30 днів.",
                    HTTPStatus.BAD_REQUEST)
            publish_at = publish_dt.astimezone(timezone.utc).isoformat(
                timespec="seconds")
        # Локальний каскад модерації: високий ризик утримує допис до
        # людини; нічого не видаляється автоматично.
        risk = moderation.classify_text(body)
        held = 1 if risk["action"] == "hold" and status == "published" else 0
        held_reason = (f"score={risk['score']}; "
                       + ", ".join(risk["reasons"])) if held else ""
        if audience not in ("public", "close"):
            conn.close()
            return self._error("Невідома аудиторія допису.",
                               HTTPStatus.BAD_REQUEST)
        image_name = None
        media_kind = "image"
        media_width = media_height = 0
        upload = files.get("image")
        if upload is not None:
            _client_name, _client_type, payload = upload
            video = inspect_video(payload)
            if video is not None:
                if len(payload) > MAX_VIDEO_BYTES:
                    conn.close()
                    return self._error(
                        f"Відео завелике: щонайбільше "
                        f"{MAX_VIDEO_BYTES // (1024 * 1024)} МБ.",
                        HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                media_kind = "video"
                extension = video[0]
            else:
                if len(payload) > MAX_IMAGE_BYTES:
                    conn.close()
                    return self._error(
                        f"Зображення завелике: щонайбільше "
                        f"{MAX_IMAGE_BYTES // (1024 * 1024)} МБ.",
                        HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                inspected = inspect_image(payload)
                if inspected is None:
                    conn.close()
                    return self._error(
                        "Підтримуються зображення PNG, JPEG, GIF, WebP "
                        "або відео MP4/WebM розумного розміру.",
                        HTTPStatus.BAD_REQUEST)
                extension = inspected[0]
                media_width, media_height = inspected[2], inspected[3]
            image_name = f"{secrets.token_hex(16)}.{extension}"
        if duet_of_id is not None and media_kind != "video":
            conn.close()
            return self._error(
                "Для дуєту додайте власне відео поруч з оригіналом.",
                HTTPStatus.BAD_REQUEST)
        if len(body) > LIMITS["post"] or (
                not body and not image_name and not repost_of_id):
            conn.close()
            return self._error(
                f"Допис має містити текст до {LIMITS['post']} символів або фото.",
                HTTPStatus.BAD_REQUEST)
        if len(image_alt) > LIMITS["image_alt"]:
            conn.close()
            return self._error(
                f"Опис фото — щонайбільше {LIMITS['image_alt']} символів.",
                HTTPStatus.BAD_REQUEST)
        if image_name is not None:
            guard = self._media_guard(conn, user, len(files["image"][2]))
            if guard:
                conn.close()
                return self._error(guard, HTTPStatus.INSUFFICIENT_STORAGE)
        saved_path = None
        try:
            if image_name is not None:
                upload_dir = Path(self.upload_dir)
                upload_dir.mkdir(parents=True, exist_ok=True)
                saved_path = upload_dir / image_name
                saved_path.write_bytes(
                    strip_media_metadata(files["image"][2], extension))
            with conn:
                cursor = conn.execute(
                    "INSERT INTO posts (author_id, body, image_name, image_alt,"
                    " media_kind, media_width, media_height, group_id,"
                    " repost_of_id, duet_of_id,"
                    " duets_allowed, audience, held, held_reason, captions, status,"
                    " publish_at, ai_generated, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (user["id"], body, image_name, image_alt, media_kind,
                     media_width, media_height, group_id, repost_of_id,
                     duet_of_id, duets_allowed,
                     audience, held, held_reason,
                     str(data.get("captions") or "").strip()[:4000],
                     status, publish_at,
                     1 if (user["is_ai"] or str(data.get("ai_label") or "") == "1") else 0,
                     now_iso()))
                if status == "published":
                    for tag in extract_hashtags(body):
                        conn.execute(
                            "INSERT OR IGNORE INTO post_tags (post_id, tag)"
                            " VALUES (?, ?)", (cursor.lastrowid, tag))
                    self._notify_mentions(conn, user["id"], body,
                                          cursor.lastrowid)
                if media_kind == "video" and image_name:
                    conn.execute(
                        "INSERT INTO media_jobs(post_id, source_name,"
                        " created_at) VALUES (?, ?, ?)",
                        (cursor.lastrowid, image_name, now_iso()))
                if poll_question:
                    poll_cursor = conn.execute(
                        "INSERT INTO polls (post_id, question) VALUES (?, ?)",
                        (cursor.lastrowid, poll_question))
                    for position, label in enumerate(poll_options):
                        conn.execute(
                            "INSERT INTO poll_options"
                            " (poll_id, label, position) VALUES (?, ?, ?)",
                            (poll_cursor.lastrowid, label, position))
                if status == "published" and repost_author_id is not None:
                    self._notify(conn, repost_author_id, user["id"], "repost",
                                 post_id=cursor.lastrowid)
                if status == "published" and duet_author_id is not None:
                    self._notify(conn, duet_author_id, user["id"], "duet",
                                 post_id=cursor.lastrowid)
                if status == "published" and repost_author_id is None:
                    earn_coins(conn, user["id"], "post", cursor.lastrowid)
                if status == "published":
                    record_event(conn, user["id"], "post_created",
                                 {"format": media_kind,
                                  "audience": audience},
                                 f"post_created:{cursor.lastrowid}")
                    record_event(conn, user["id"], "meaningful_action",
                                 {"type": "create"},
                                 f"meaningful:create:{cursor.lastrowid}")
        except Exception:
            if saved_path is not None:
                saved_path.unlink(missing_ok=True)
            conn.close()
            raise
        post_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            payload = {"ok": True, "id": post_id, "status": status,
                       "publish_at": publish_at}
            if image_name:
                payload["image_url"] = f"/media/{image_name}"
            self._send_json(payload, HTTPStatus.CREATED)
        elif status != "published":
            self._redirect("/drafts")
        elif group_slug:
            self._redirect(f"/groups/{quote(group_slug)}")
        else:
            self._redirect("/")

    def _publish_due(self, conn: sqlite3.Connection) -> None:
        """Заплановані дописи, чий час настав, публікуються самі.
        Спочатку дешевий EXISTS за індексом (status, publish_at):
        звичайний перегляд стрічки не тягне рядки й не пише."""
        now = now_iso()
        if not conn.execute(
                "SELECT 1 FROM posts WHERE status = 'scheduled'"
                " AND publish_at <= ? LIMIT 1", (now,)).fetchone():
            return
        due = conn.execute(
            "SELECT id, author_id, body, publish_at FROM posts"
            " WHERE status = 'scheduled' AND publish_at <= ?",
            (now,)).fetchall()
        if not due:
            return
        with conn:
            for post in due:
                cursor = conn.execute(
                    "UPDATE posts SET status = 'published',"
                    " created_at = publish_at WHERE id = ?"
                    " AND status = 'scheduled'", (post["id"],))
                if cursor.rowcount != 1:
                    continue
                for tag in extract_hashtags(post["body"]):
                    conn.execute(
                        "INSERT OR IGNORE INTO post_tags (post_id, tag)"
                        " VALUES (?, ?)", (post["id"], tag))
                self._notify_mentions(conn, post["author_id"],
                                      post["body"], post["id"])
                earn_coins(conn, post["author_id"], "post", post["id"])

    def action_publish_post(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        post = conn.execute("SELECT * FROM posts WHERE id = ?",
                            (post_id,)).fetchone()
        if post is None or post["author_id"] != user["id"]:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        if post["status"] == "published":
            conn.close()
            return self._error("Допис уже опубліковано.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "UPDATE posts SET status = 'published', publish_at = NULL,"
                " created_at = ? WHERE id = ?", (now_iso(), post_id))
            for tag in extract_hashtags(post["body"]):
                conn.execute(
                    "INSERT OR IGNORE INTO post_tags (post_id, tag)"
                    " VALUES (?, ?)", (post_id, tag))
            self._notify_mentions(conn, user["id"], post["body"], post_id)
            if post["repost_of_id"] is None:
                earn_coins(conn, user["id"], "post", post_id)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "status": "published"})
        else:
            self._redirect("/drafts")

    def action_pin_post(self, post_id: int) -> None:
        """Один закріплений допис у профілі; повторне натискання знімає."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        post = conn.execute("SELECT * FROM posts WHERE id = ?",
                            (post_id,)).fetchone()
        if post is None or post["author_id"] != user["id"]:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        if post["status"] != "published":
            conn.close()
            return self._error("Закріпити можна лише опублікований допис.",
                               HTTPStatus.BAD_REQUEST)
        pinned = 0 if post["pinned"] else 1
        with conn:
            conn.execute(
                "UPDATE posts SET pinned = 0 WHERE author_id = ?",
                (user["id"],))
            conn.execute("UPDATE posts SET pinned = ? WHERE id = ?",
                         (pinned, post_id))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "pinned": bool(pinned)})
        else:
            self._back(f"/profile/{quote(user['username'])}")

    def page_drafts(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            self._publish_due(conn)
            rows = conn.execute(
                "SELECT * FROM posts WHERE author_id = ?"
                " AND status IN ('draft', 'scheduled')"
                " ORDER BY COALESCE(publish_at, created_at) DESC",
                (viewer["id"],)).fetchall()
        cards = []
        for row in rows:
            when = (f"{icon('clock')} {esc(format_datetime(row['publish_at']))}"
                    if row["status"] == "scheduled"
                    else f"{icon('pen')} {self._p('Чернетка')}")
            cards.append(f"""
            <article class="card draft-card">
              <p class="muted">{when}</p>
              <p>{esc(row['body'][:300])}</p>
              <form method="post" action="/posts/{row['id']}/publish"
                    class="inline-form">
                <input type="hidden" name="csrf_token"
                       value="{esc(viewer['csrf_token'])}">
                <button type="submit" class="btn btn-primary">
                  Опублікувати зараз</button>
              </form>
              <form method="post" action="/posts/{row['id']}/delete"
                    class="inline-form" data-confirm="Видалити чернетку?">
                <input type="hidden" name="csrf_token"
                       value="{esc(viewer['csrf_token'])}">
                <button type="submit" class="btn btn-secondary">{self._p('Видалити')}</button>
              </form>
            </article>""")
        # Календар-план автора (CREATOR_TOOLS §8): заплановані дописи
        # згруповано за днем публікації — чесний план без «секретних
        # годин» і маніпулятивних підказок.
        scheduled = [r for r in rows if r["status"] == "scheduled"
                     and r["publish_at"]]
        plan = ""
        if scheduled:
            by_day: dict[str, list] = {}
            for row in sorted(scheduled, key=lambda r: r["publish_at"]):
                by_day.setdefault(row["publish_at"][:10], []).append(row)
            items = "".join(
                f'<li><strong>{esc(day)}</strong> · {len(day_rows)} — '
                + "; ".join(esc(r["body"][:60]) for r in day_rows)
                + "</li>"
                for day, day_rows in by_day.items())
            plan = (f'<section class="card" data-testid="content-plan">'
                    f'<h2>{self._p("План публікацій")}</h2>'
                    f"<ul>{items}</ul></section>")
        content = ("<h1>Чернетки й заплановані</h1>" + plan
                   + ("".join(cards) or
                      '<section class="card empty"><p>Порожньо. '
                      'Чернетки бачите лише ви.</p></section>'))
        self._send_html(self._page("Чернетки", content, viewer))

    def action_delete_post(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        if post is None:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        if post["author_id"] != user["id"]:
            staff = None
            if post["group_id"]:
                staff = conn.execute(
                    "SELECT role FROM group_members WHERE group_id = ?"
                    " AND user_id = ? AND role IN ('owner', 'moderator')",
                    (post["group_id"], user["id"])).fetchone()
            if staff is None:
                conn.close()
                return self._error("Можна видаляти лише власні дописи.",
                                   HTTPStatus.FORBIDDEN)
            with conn:
                conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
            conn.close()
            self._remove_media_file(post["image_name"])
            if self._wants_json():
                self._send_json({"ok": True, "moderated": True})
            else:
                self._back("/")
            return
        with conn:
            clawback_coins(conn, user["id"], "post", post_id)
            conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
        conn.close()
        self._remove_media_file(post["image_name"])
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._back("/")

    def _remove_media_file(self, image_name: str | None) -> None:
        """Стирає все сімейство медіа: оригінал + похідні + HLS.

        Веб-доступ до orphan закритий, але це не стирання: похідні
        (270/480/720p, AV1, постер, сегменти) не мають лишатися на
        диску й у бекапах після видалення контенту."""
        erase_media_family(self.upload_dir, image_name)

    def _post_visible(self, conn, viewer_id: int, post_id: int):
        """Допис, видимий глядачу, або None (QA P0: дії за id не
        розкривають чернетки/close-friends/приватних/неповнолітніх)."""
        rows = self._visible_posts(conn, viewer_id, (post_id,))
        return rows[0] if rows else None

    @staticmethod
    def _visible_posts(conn, viewer_id: int, post_ids):
        """Спільні правила доступу для дій над дописом та вкладених оригіналів."""
        marks = ",".join("?" for _ in post_ids)
        return conn.execute(
            f"""SELECT p.id, p.author_id, p.status, p.audience, p.held, p.group_id
               FROM posts p JOIN users u ON u.id = p.author_id
               JOIN users v ON v.id = ?
               WHERE p.id IN ({marks})
                 AND (p.author_id = ? OR (
                   p.status = 'published' AND p.held = 0
                   AND (p.audience = 'public' OR EXISTS(
                     SELECT 1 FROM close_friends cf
                     WHERE cf.owner_id = p.author_id
                       AND cf.friend_id = ?))
                   AND (u.is_private = 0 OR EXISTS(
                     SELECT 1 FROM follows pf
                     WHERE pf.follower_id = ?
                       AND pf.following_id = p.author_id))
                   AND ((u.age_band = '18+') = (v.age_band = '18+')
                        OR EXISTS(SELECT 1 FROM follows f1
                          WHERE f1.follower_id = ?
                            AND f1.following_id = p.author_id
                            AND EXISTS(SELECT 1 FROM follows f2
                              WHERE f2.follower_id = p.author_id
                                AND f2.following_id = ?)))
                   AND (p.group_id IS NULL OR EXISTS(
                     SELECT 1 FROM groups gg WHERE gg.id = p.group_id AND
                     (gg.privacy = 'public' OR EXISTS(
                       SELECT 1 FROM group_members gm
                       WHERE gm.group_id = gg.id AND gm.user_id = ?))))
                   AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                     (b.blocker_id = ? AND b.blocked_id = p.author_id)
                     OR (b.blocker_id = p.author_id
                         AND b.blocked_id = ?))))""",
            (viewer_id, *post_ids, viewer_id, viewer_id, viewer_id,
             viewer_id, viewer_id, viewer_id, viewer_id,
             viewer_id)).fetchall()

    def action_toggle_reaction(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        emoji = str(data.get("emoji") or "")
        if emoji not in REACTION_EMOJIS:
            conn.close()
            return self._error("Невідома реакція.", HTTPStatus.BAD_REQUEST)
        post = self._post_visible(conn, user["id"], post_id)
        if post is None:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        if self._block_between(conn, user["id"], post["author_id"]):
            conn.close()
            return self._error("Реакція недоступна.", HTTPStatus.FORBIDDEN)
        existing = conn.execute(
            "SELECT emoji FROM post_reactions"
            " WHERE user_id = ? AND post_id = ?",
            (user["id"], post_id)).fetchone()
        mine = None
        with conn:
            if existing is not None and existing["emoji"] == emoji:
                conn.execute(
                    "DELETE FROM post_reactions"
                    " WHERE user_id = ? AND post_id = ?",
                    (user["id"], post_id))
            else:
                conn.execute(
                    "INSERT INTO post_reactions"
                    " (user_id, post_id, emoji, created_at)"
                    " VALUES (?, ?, ?, ?)"
                    " ON CONFLICT(user_id, post_id)"
                    " DO UPDATE SET emoji = excluded.emoji,"
                    " created_at = excluded.created_at",
                    (user["id"], post_id, emoji, now_iso()))
                mine = emoji
        counts = {row["emoji"]: row["c"] for row in conn.execute(
            "SELECT emoji, COUNT(*) AS c FROM post_reactions"
            " WHERE post_id = ? GROUP BY emoji", (post_id,))}
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "mine": mine, "counts": counts})
        else:
            self._back("/")

    def action_toggle_like(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        post = self._post_visible(conn, user["id"], post_id)
        if post is None:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        existing = conn.execute(
            "SELECT 1 FROM likes WHERE user_id = ? AND post_id = ?",
            (user["id"], post_id)).fetchone()
        if not existing and self._block_between(
                conn, user["id"], post["author_id"]):
            conn.close()
            return self._error("Дія недоступна.", HTTPStatus.FORBIDDEN)
        with conn:
            if existing:
                conn.execute("DELETE FROM likes WHERE user_id = ? AND post_id = ?",
                             (user["id"], post_id))
                liked = False
            else:
                conn.execute("INSERT OR IGNORE INTO likes (user_id, post_id, created_at) VALUES (?, ?, ?)",
                             (user["id"], post_id, now_iso()))
                liked = True
                self._learn_interests(conn, user["id"], post_id, 0.3)
                self._notify(conn, post["author_id"], user["id"], "like",
                             post_id=post_id)
        count = conn.execute("SELECT COUNT(*) AS c FROM likes WHERE post_id = ?",
                             (post_id,)).fetchone()["c"]
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "liked": liked, "like_count": count})
        else:
            self._back("/")

    def page_owner_metrics(self) -> None:
        """Дашборд власника: WMEU, когорти, анти-метрики (помічник №17).

        Лише адмін. Агрегати з групою < 5 не показуємо (k-поріг).
        Неповнолітні у події не потрапляють взагалі.
        """
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if not viewer["is_admin"]:
                return self._error("Дашборд власника — лише для оператора.",
                                   HTTPStatus.FORBIDDEN)
            week_ago = (datetime.now(timezone.utc)
                        - timedelta(days=7)).isoformat(timespec="seconds")
            wmeu = conn.execute(
                "SELECT COUNT(DISTINCT user_id) FROM analytics_events"
                " WHERE event = 'meaningful_action' AND created_at >= ?",
                (week_ago,)).fetchone()[0]
            wau = conn.execute(
                "SELECT COUNT(DISTINCT user_id) FROM analytics_events"
                " WHERE created_at >= ?", (week_ago,)).fetchone()[0]
            cohorts = conn.execute(
                """
                SELECT substr(u.created_at, 1, 10) AS cohort_day,
                       COUNT(DISTINCT u.id) AS users,
                       COUNT(DISTINCT CASE
                           WHEN datetime(u.created_at) <= datetime('now', '-8 days')
                           THEN u.id END) AS mature_users,
                       COUNT(DISTINCT CASE
                           WHEN datetime(u.created_at) <= datetime('now', '-8 days')
                            AND datetime(e.created_at) >= datetime(u.created_at, '+7 days')
                            AND datetime(e.created_at) < datetime(u.created_at, '+8 days')
                           THEN u.id END) AS active_d7
                FROM users u
                LEFT JOIN analytics_events e
                  ON e.user_id = u.id AND e.event = 'meaningful_action'
                WHERE u.age_band = '18+' AND u.is_admin = 0 AND u.is_ai = 0
                GROUP BY cohort_day ORDER BY cohort_day DESC LIMIT 14
                """).fetchall()
            month_ago = (datetime.now(timezone.utc)
                         - timedelta(days=30)).isoformat(timespec="seconds")
            acquisition = conn.execute(
                """
                SELECT u.acquisition_source AS channel,
                       COUNT(DISTINCT u.id) AS registrations,
                       COUNT(DISTINCT CASE
                           WHEN datetime(u.created_at) <= datetime('now', '-8 days')
                           THEN u.id END) AS mature_users,
                       COUNT(DISTINCT CASE
                           WHEN datetime(u.created_at) <= datetime('now', '-8 days')
                            AND datetime(e.created_at) >= datetime(u.created_at, '+7 days')
                            AND datetime(e.created_at) < datetime(u.created_at, '+8 days')
                           THEN u.id END) AS active_d7
                FROM users u
                LEFT JOIN analytics_events e
                  ON e.user_id = u.id AND e.event = 'meaningful_action'
                WHERE u.age_band = '18+' AND u.is_admin = 0 AND u.is_ai = 0
                  AND u.created_at >= ?
                GROUP BY u.acquisition_source
                """, (month_ago,)).fetchall()
            spend_rows = conn.execute(
                "SELECT channel, COALESCE(SUM(amount_cents), 0) AS cents"
                " FROM marketing_spend WHERE period_end >= date('now', '-30 days')"
                " GROUP BY channel").fetchall()
            reports_7d = conn.execute(
                "SELECT COUNT(*) FROM analytics_events"
                " WHERE event = 'report_filed' AND created_at >= ?",
                (week_ago,)).fetchone()[0]
            posts_7d = conn.execute(
                "SELECT COUNT(*) FROM analytics_events"
                " WHERE event = 'post_created' AND created_at >= ?",
                (week_ago,)).fetchone()[0]
            feed_less_7d = conn.execute(
                """SELECT CASE WHEN COUNT(DISTINCT f.user_id) >= 5 THEN COUNT(*) END
                   FROM feed_less f JOIN users u ON u.id = f.user_id
                   WHERE f.created_at >= ? AND u.age_band = '18+'
                     AND u.is_admin = 0 AND u.is_ai = 0""",
                (week_ago,)).fetchone()[0]
            # Active public threads, independent of the historical WMEU series.
            conversations_7d = conn.execute(
                """SELECT CASE WHEN COUNT(DISTINCT c.author_id) >= 5
                               THEN COUNT(DISTINCT p.id) END
                   FROM comments c JOIN posts p ON p.id = c.post_id
                   JOIN users u ON u.id = c.author_id
                   JOIN users a ON a.id = p.author_id
                   WHERE c.created_at >= ? AND c.author_id <> p.author_id
                     AND p.status = 'published' AND p.held = 0
                     AND p.audience = 'public' AND p.group_id IS NULL
                     AND u.age_band = '18+' AND a.age_band = '18+'
                     AND u.is_admin = 0 AND u.is_ai = 0
                     AND a.is_admin = 0 AND a.is_ai = 0""",
                (week_ago,)).fetchone()[0]
            events_by_type = conn.execute(
                "SELECT event, COUNT(*) AS c FROM analytics_events"
                " WHERE created_at >= ? GROUP BY event ORDER BY c DESC",
                (week_ago,)).fetchall()
        quality = round(wmeu * 100 / wau) if wau else 0
        reports_per_1000 = (round(reports_7d * 1000 / posts_7d)
                            if posts_7d else 0)
        cohort_rows = "".join(
            f"<tr><td>{esc(c['cohort_day'])}</td><td>{c['users']}</td>"
            f"<td>{c['active_d7'] if c['mature_users'] >= 5 else '— (k<5)'}"
            f"{' / ' + format(c['active_d7'] * 100 / c['mature_users'], '.1f') + '%' if c['mature_users'] >= 5 else ''}</td></tr>"
            for c in cohorts)
        spend_by_channel = {r["channel"]: r["cents"] / 100
                            for r in spend_rows}
        acquisition_by_channel = {r["channel"]: r for r in acquisition}
        channels = sorted(set(pricing.ACQUISITION_CHANNELS)
                          | set(acquisition_by_channel)
                          | set(spend_by_channel))
        acquisition_rows = []
        total_spend = total_registrations = 0
        mature_total = active_total = 0
        paid_mature = paid_active = 0
        for channel in channels:
            row = acquisition_by_channel.get(channel)
            registrations = row["registrations"] if row else 0
            mature = row["mature_users"] if row else 0
            active = row["active_d7"] if row else 0
            spend = spend_by_channel.get(channel, 0.0)
            if channel in pricing.PAID_CHANNELS:
                total_spend += spend
                total_registrations += registrations
                paid_mature += mature
                paid_active += active
            mature_total += mature
            active_total += active
            if not registrations and not spend:
                continue
            cac = spend / registrations if registrations and spend else None
            d7 = active * 100 / mature if mature >= 5 else None
            acquisition_rows.append(
                f"<tr><td>{self._p(pricing.ACQUISITION_CHANNELS.get(channel, channel))}</td>"
                f"<td>{registrations}</td><td>${spend:.2f}</td>"
                f"<td>{('$' + format(cac, '.2f')) if cac is not None else '—'}</td>"
                f"<td>{(format(d7, '.1f') + '%') if d7 is not None else '— (k<5)'}</td></tr>")
        blended_cac = (total_spend / total_registrations
                       if total_registrations and total_spend else None)
        d7_percent = (active_total * 100 / mature_total
                      if mature_total >= 5 else None)
        paid_d7_percent = (paid_active * 100 / paid_mature
                           if paid_mature >= 5 else None)
        ltv_cac = (pricing.LTV_MODEL["contribution_usd"] / blended_cac
                   if blended_cac else None)
        acquisition_decision = pricing.acquisition_decision(
            blended_cac, d7_percent, paid_d7_percent)
        channel_options = "".join(
            f'<option value="{esc(key)}">{self._p(label)}</option>'
            for key, label in pricing.ACQUISITION_CHANNELS.items()
            if key != "unknown")
        event_rows = "".join(
            f"<li>{esc(e['event'])}: {e['c']}</li>" for e in events_by_type)
        content = f"""
        <h1>{icon('chart')} {self._p('Метрики Orysa')}</h1>
        <section class="card">
          <h2>North Star: WMEU = {wmeu}</h2>
          <p>Тижневі осмислено активні користувачі. WAU (за подіями): {wau},
             якість активності WMEU/WAU: {quality}%.
             NSM росте здорово, лише якщо частка не падає.</p>
          <p>Публічні дописи з коментарями інших людей за 7 днів —
             <strong>{conversations_7d if conversations_7d is not None else '— (k&lt;5)'}</strong>.
             Кожен допис враховано один раз, окремо від WMEU.</p>
          <p>D7 — частка людей з осмисленою дією на восьму добу після реєстрації. Враховуємо лише повні доби.</p>
        </section>
        <section class="card">
          <h2>{self._p('Анти-метрики (7 днів)')}</h2>
          <ul>
            <li>Скарг на 1000 дописів: {reports_per_1000}
                (тривога: стійкий ріст)</li>
            <li>«Показувати менше»: {feed_less_7d if feed_less_7d is not None else '— (k&lt;5)'}
                (тривога: ріст частки)</li>
            <li>Час у застосунку не оптимізуємо вгору: фіча, що піднімає
                час без осмислених дій, не викочується.</li>
          </ul>
        </section>
        <section class="card">
          <h2>{self._p('Когорти реєстрації й D7')}</h2>
          <table><thead><tr><th>{self._p('День')}</th>
          <th>{self._p('Користувачів')}</th>
          <th>{self._p('Активні на D7 (7–8 днів)')}</th></tr></thead>
          <tbody>{cohort_rows or f'<tr><td colspan="3">{self._p("Поки порожньо.")}</td></tr>'}
          </tbody></table>
          <p class="muted">{self._p('Групи менші за 5 не розкриваємо (k-поріг). Неповнолітні у поведінкові метрики не потрапляють.')}</p>
        </section>
        <section class="card">
          <h2>{self._p('CAC / D7 / LTV (№71, 30 днів)')}</h2>
          <p>{self._p('Платні витрати')}: <strong>${total_spend:.2f}</strong> ·
             {self._p('платних реєстрацій')}: <strong>{total_registrations}</strong> ·
             CAC: <strong>{('$' + format(blended_cac, '.2f')) if blended_cac is not None else '—'}</strong> ·
             D7: <strong>{(format(d7_percent, '.1f') + '%') if d7_percent is not None else '— (k<5)'}</strong> ·
             {self._p('платний D7')}: <strong>{(format(paid_d7_percent, '.1f') + '%') if paid_d7_percent is not None else '— (k<5)'}</strong></p>
          <p>{self._p('Модель LTV')}: ${pricing.LTV_MODEL['revenue_usd']:.2f} {self._p('доходу')},
             ${pricing.LTV_MODEL['contribution_usd']:.2f} {self._p('внеску')}
             (ARPU ${pricing.LTV_MODEL['arpu_month_usd']:.2f} ×
             {pricing.LTV_MODEL['lifetime_months']} {self._p('міс.')}, {self._p('сценарій 1 млн MAU')});
             {self._p('LTV-внесок/CAC')}:
             <strong>{(format(ltv_cac, '.2f') + '×') if ltv_cac is not None else '—'}</strong>.
             {self._p('Стеля CAC')} ${pricing.LTV_MODEL['cac_ceiling_usd']:.2f}.</p>
          <p><strong>{self._p('Рішення')}:</strong> {self._p(acquisition_decision)}.</p>
          <table><thead><tr><th>{self._p('Канал')}</th>
          <th>{self._p('Реєстрацій')}</th>
          <th>{self._p('Витрати')}</th><th>CAC</th><th>D7</th></tr></thead>
          <tbody>{''.join(acquisition_rows) or f'<tr><td colspan="5">{self._p("Даних ще немає.")}</td></tr>'}</tbody></table>
          <p class="muted">{self._p('Лише грубий канал першої сторони для дорослих; сирі UTM, трекери й джерела неповнолітніх не зберігаються. D7 — осмислена дія у вікні 7–8 днів після реєстрації.')}</p>
          <form method="post" action="/owner/marketing-spend" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <label>{self._p('Канал')} <select name="channel">{channel_options}</select></label>
            <label>{self._p('Сума, USD')} <input type="number" name="amount_usd"
              min="0" max="1000000" step="0.01" required></label>
            <label>{self._p('Початок періоду')} <input type="date"
              name="period_start" required></label>
            <label>{self._p('Кінець періоду')} <input type="date"
              name="period_end" required></label>
            <label>{self._p('Нотатка')} <input type="text" name="note" maxlength="160"></label>
            <button class="btn btn-secondary" type="submit">
              {self._p('Записати витрати')}</button>
          </form>
        </section>
        <section class="card">
          <h2>{self._p('Події за 7 днів')}</h2>
          <ul>{event_rows or '<li class="muted">Подій ще немає.</li>'}</ul>
        </section>"""
        self._send_html(self._page("Метрики Orysa", content, viewer))

    def action_marketing_spend(self) -> None:
        """Оператор вручну записує фактичні витрати каналу (№71).

        Це облік для CAC, не платіж: гроші тут не рухаються.
        """
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Витрати записує лише оператор.",
                               HTTPStatus.FORBIDDEN)
        channel = pricing.normalize_acquisition_source(data.get("channel"))
        try:
            amount_cents = round(float(data.get("amount_usd") or 0) * 100)
            period_start = datetime.strptime(
                str(data.get("period_start") or ""), "%Y-%m-%d").date()
            period_end = datetime.strptime(
                str(data.get("period_end") or ""), "%Y-%m-%d").date()
        except (TypeError, ValueError):
            conn.close()
            return self._error("Перевірте суму й дати періоду.",
                               HTTPStatus.BAD_REQUEST)
        if channel == "unknown" or amount_cents < 0 \
                or amount_cents > 100_000_000 \
                or period_end < period_start:
            conn.close()
            return self._error("Перевірте канал, суму й період.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            cur = conn.execute(
                "INSERT INTO marketing_spend"
                " (channel, amount_cents, period_start, period_end, note,"
                " created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (channel, amount_cents, period_start.isoformat(),
                 period_end.isoformat(),
                 str(data.get("note") or "").strip()[:160],
                 user["id"], now_iso()))
            spend_id = cur.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": spend_id,
                             "channel": channel,
                             "amount_cents": amount_cents},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/owner/metrics")

    def page_owner_experiments(self) -> None:
        """Реєстр експериментів №66: гіпотези, MDE, призначення, пороги."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if not viewer["is_admin"]:
                return self._error("Експерименти — лише для оператора.",
                                   HTTPStatus.FORBIDDEN)
            counts = {(r["experiment"], r["variant"]): r["c"]
                      for r in conn.execute(
                          "SELECT experiment, variant, COUNT(*) AS c"
                          " FROM experiment_assignments"
                          " GROUP BY experiment, variant")}
        rows = "".join(
            f"<tr><td>{esc(key)}</td><td>{esc(hyp)}</td><td>{esc(metric)}</td>"
            f"<td>{mde:g} п.п.</td><td>{wave}</td>"
            f"<td>{'18+' if adult else 'усі'}</td>"
            f"<td>{counts.get((key, 'a'), 0)} / {counts.get((key, 'b'), 0)}</td></tr>"
            for key, (hyp, metric, mde, wave, adult)
            in experiments.REGISTRY.items())
        content = f"""
        <h1>{icon('flask')} Експерименти Orysa</h1>
        <section class="card">
          <p>Гіпотеза й MDE фіксуються до старту; мінімум
          {experiments.MIN_DAYS} днів; впровадження B лише за ефекту ≥ MDE
          з 95% інтервалом без нуля. Анти-метрики (скарги, блокування,
          скасування) зупиняють експеримент навіть за зростання основної:
          скарги/блокування +{experiments.STOP_REPORTS_RELATIVE:.0%} —
          негайна зупинка. North Star — WMEU, не час у застосунку.
          Неповнолітні поза економічними експериментами на рівні розподілу.</p>
          <table><thead><tr><th>Ключ</th><th>Гіпотеза</th><th>Метрика</th>
          <th>MDE</th><th>Хвиля</th><th>Хто</th><th>Призначень A/B</th>
          </tr></thead><tbody>{rows}</tbody></table>
        </section>"""
        self._send_html(self._page("Експерименти", content, viewer))

    def page_wallet(self) -> None:
        """Ledger гаманця: кожна монета має запис, баланс звіряється."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            self._expire_offers(conn)  # ескроу не заморожене безстроково
            balance = coin_balance(conn, viewer["id"])
            ledger_sum = conn.execute(
                "SELECT COALESCE(SUM(amount), 0) FROM coin_transactions"
                " WHERE user_id = ?", (viewer["id"],)).fetchone()[0]
            rows = conn.execute(
                "SELECT amount, reason, ref_id, created_at"
                " FROM coin_transactions WHERE user_id = ?"
                " ORDER BY id DESC LIMIT 100", (viewer["id"],)).fetchall()
        consistent = balance == ledger_sum
        uk = self._language(viewer) == "uk"
        reasons = {"post": "Допис", "comment": "Коментар", "mission": "Місія",
                   "season": "Сезон", "shop": "Покупка", "gift": "Подарунок",
                   "like": "Вподобання"} if uk else {}
        items = "".join(
            f"<tr><td>{esc(format_datetime(r['created_at']))}</td>"
            f"<td>{esc(reasons.get(r['reason'], r['reason']))}</td>"
            f"<td>{'+' if r['amount'] > 0 else ''}{r['amount']} {icon("coin", "icon coin-inline")}</td></tr>"
            for r in rows)
        content = f"""
        <h1>{self._p('Гаманець')}</h1>
        <section class="card">
          <span class="muted">{"Баланс монет" if uk else "Coin balance"}</span>
          <p class="wallet-total">{icon("coin")} {balance}</p>
          <p class="muted">{"Тестові монети нараховуються за активність. Купити їх або вивести як гроші не можна." if uk else "Earn test coins through activity. They cannot be bought or redeemed for money."}</p>
          <details class="wallet-check"{"" if consistent else " open"}>
            <summary>{"Перевірка балансу" if uk else "Balance check"}</summary>
            <p class="{"" if consistent else "wallet-warning"}">
              {"Ledger-звірка" if uk else "Ledger"} ·
              {icon("check") if consistent else icon("warn")}
              {("баланс дорівнює сумі записів" if uk else "Balance matches the ledger") if consistent else
               ("Є розбіжність. Зверніться до підтримки." if uk else "Balance mismatch. Contact support.")}
            </p>
          </details>
        </section>
        <h2>{"Історія операцій" if uk else "History"}</h2>
        <table class="wallet-history">
          <thead><tr><th>{"Дата" if uk else "Date"}</th><th>{"Подія" if uk else "Activity"}</th><th>{"Сума" if uk else "Amount"}</th></tr></thead>
          <tbody>{items or '<tr><td colspan="3">Операцій ще немає.</td></tr>'}</tbody>
        </table>"""
        self._send_html(self._page("Гаманець", content, viewer))

    def page_owner_finance(self) -> None:
        """Юніт-економіка власника (тестові монети, не реальні гроші)."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if not viewer["is_admin"]:
                return self._error("Фінанси власника — лише для оператора.",
                                   HTTPStatus.FORBIDDEN)
            by_reason = conn.execute(
                "SELECT reason, COUNT(*) AS ops,"
                " COALESCE(SUM(amount), 0) AS total"
                " FROM coin_transactions GROUP BY reason"
                " ORDER BY ABS(total) DESC").fetchall()
            minted = conn.execute(
                "SELECT COALESCE(SUM(amount), 0) FROM coin_transactions"
                " WHERE amount > 0").fetchone()[0]
            spent = conn.execute(
                "SELECT COALESCE(-SUM(amount), 0) FROM coin_transactions"
                " WHERE amount < 0").fetchone()[0]
            balances = conn.execute(
                "SELECT COALESCE(SUM(balance), 0) FROM wallets"
                ).fetchone()[0]
            gift_liability = conn.execute(
                "SELECT COALESCE(SUM(author_share), 0) FROM gift_ledger"
                ).fetchone()[0]
            platform_rows = conn.execute(
                "SELECT stream, COUNT(*) AS ops,"
                " COALESCE(SUM(amount_coins), 0) AS total"
                " FROM platform_ledger GROUP BY stream").fetchall()
            gift_platform = conn.execute(
                "SELECT COALESCE(SUM(platform_share), 0) FROM gift_ledger"
                ).fetchone()[0]
            week_ago = (datetime.now(timezone.utc)
                        - timedelta(days=7)).isoformat(timespec="seconds")
            wmeu = conn.execute(
                "SELECT COUNT(DISTINCT user_id) FROM analytics_events"
                " WHERE event = 'meaningful_action' AND created_at >= ?",
                (week_ago,)).fetchone()[0]
        rows = "".join(
            f"<tr><td>{esc(r['reason'])}</td><td>{r['ops']}</td>"
            f"<td>{r['total']} {icon("coin", "icon coin-inline")}</td></tr>" for r in by_reason)
        stream_totals = {r["stream"]: r["total"] for r in platform_rows}
        stream_totals["gift_platform"] = gift_platform
        stream_rows = "".join(
            f"<tr><td>{esc(label)}</td>"
            f"<td>{stream_totals.get(key, 0)} {icon("coin", "icon coin-inline")}</td></tr>"
            for key, label in pricing.REVENUE_STREAMS.items())
        ladder = "".join(
            f"<tr><td>{esc(country)}</td>"
            f"<td>${pricing.price_for('orysa_plus_month', country)}</td>"
            f"<td>${pricing.price_for('season_pass', country)}</td></tr>"
            for country in ("US", "UA", "PL", "IN", "BR"))
        content = f"""
        <h1>{icon('coin')} {self._p('Фінанси Orysa')}</h1>
        <section class="card">
          <p>Тестовий режим: реальні платежі не підключено.
             Випущено монет: <strong>{minted}</strong>, витрачено:
             <strong>{spent}</strong>, на балансах: <strong>{balances}</strong>
             (звірка: {icon("check") if minted - spent == balances else icon("warn")}).</p>
          <p>Зобовʼязання перед авторами за подарунками (70%):
             <strong>{icon("coin", "icon coin-inline")} {gift_liability}</strong> ·
             WMEU: {wmeu}</p>
          <p class="muted">Комісії: дропи брендів
             {pricing.COMMISSIONS['brand_drop_percent']}%, UGC
             {pricing.COMMISSIONS['ugc_drop_percent']}%, перепродаж
             {pricing.COMMISSIONS['resale_platform_percent']}% + роялті
             {pricing.COMMISSIONS['resale_royalty_percent']}%, подарунки
             авторам 70%.</p>
        </section>
        <section class="card">
          <h2>Дохід за потоками (комісії платформи, тестові монети)</h2>
          <table><thead><tr><th>Потік</th><th>Комісія платформи</th>
          </tr></thead><tbody>{stream_rows}</tbody></table>
          <p class="muted">Тарифи бізнесу: {', '.join(
              f"{esc(plan['name'])} ${plan['price_usd_month']}/міс"
              for plan in pricing.BUSINESS_PLANS.values())};
          API: {', '.join(
              f"{esc(plan['name'])} "
              + (f"${plan['price_usd_month']}/міс"
                 if plan['price_usd_month'] is not None else "за обсягом")
              for plan in pricing.API_PLANS.values())}.
          Реальні платежі не підключено.</p>
        </section>
        <section class="card">
          <h2>{self._p('Операції за причинами')}</h2>
          <table><thead><tr><th>Причина</th><th>Операцій</th>
          <th>Сума</th></tr></thead><tbody>{rows}</tbody></table>
        </section>
        <section class="card">
          <h2>{self._p('Регіональна драбина цін (референс USD)')}</h2>
          <table><thead><tr><th>Країна</th><th>Orysa+/міс</th>
          <th>Сезонний пропуск</th></tr></thead>
          <tbody>{ladder}</tbody></table>
          <p class="muted">Одна драбина для регіону, відкрита користувачу.
             Жодних персональних цін за поведінкою.</p>
        </section>"""
        self._send_html(self._page("Фінанси Orysa", content, viewer))

    def page_analytics(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            uid = viewer["id"]

            def scalar(sql: str, params: tuple) -> int:
                return conn.execute(sql, params).fetchone()[0]

            totals = {
                "views": scalar(
                    "SELECT COUNT(*) FROM post_views v"
                    " JOIN posts p ON p.id = v.post_id"
                    " WHERE p.author_id = ?", (uid,)),
                "likes": scalar(
                    "SELECT COUNT(*) FROM likes l"
                    " JOIN posts p ON p.id = l.post_id"
                    " WHERE p.author_id = ?", (uid,)),
                "comments": scalar(
                    "SELECT COUNT(*) FROM comments c"
                    " JOIN posts p ON p.id = c.post_id"
                    " WHERE p.author_id = ?", (uid,)),
                "followers": scalar(
                    "SELECT COUNT(*) FROM follows WHERE following_id = ?",
                    (uid,)),
                "posts": scalar(
                    "SELECT COUNT(*) FROM posts WHERE author_id = ?", (uid,)),
            }
            windows = []
            for days in (7, 30):
                since = (datetime.now(timezone.utc)
                         - timedelta(days=days)).date().isoformat()
                views = scalar(
                    "SELECT COUNT(*) FROM post_views v"
                    " JOIN posts p ON p.id = v.post_id"
                    " WHERE p.author_id = ? AND v.viewed_on >= ?",
                    (uid, since))
                new_followers = scalar(
                    "SELECT COUNT(*) FROM follows WHERE following_id = ?"
                    " AND substr(created_at, 1, 10) >= ?", (uid, since))
                windows.append((days, views, new_followers))
            gift_row = conn.execute(
                "SELECT COUNT(*) AS gifts,"
                " COALESCE(SUM(coins), 0) AS coins,"
                " COALESCE(SUM(author_share), 0) AS share"
                " FROM gift_ledger WHERE recipient_id = ?",
                (uid,)).fetchone()
            gift_income = {"gifts": gift_row["gifts"],
                           "coins": gift_row["coins"],
                           "share": gift_row["share"]}
            top = conn.execute(
                """
                SELECT p.id, p.body, p.created_at,
                       (SELECT COUNT(*) FROM post_views v
                        WHERE v.post_id = p.id) AS views,
                       (SELECT COUNT(*) FROM likes l
                        WHERE l.post_id = p.id) AS likes,
                       (SELECT COUNT(*) FROM comments c
                        WHERE c.post_id = p.id) AS comments
                FROM posts p WHERE p.author_id = ?
                ORDER BY views DESC, likes DESC, p.id DESC LIMIT 10
                """, (uid,)).fetchall()
            kind_rows = conn.execute(
                "SELECT p.media_kind, COUNT(DISTINCT p.id) AS posts,"
                " COUNT(v.post_id) AS views FROM posts p"
                " LEFT JOIN post_views v ON v.post_id = p.id"
                " WHERE p.author_id = ? GROUP BY p.media_kind"
                " ORDER BY views DESC", (uid,)).fetchall()
            template_uses = conn.execute(
                "SELECT COALESCE(SUM(uses), 0) FROM edit_templates"
                " WHERE user_id = ?", (uid,)).fetchone()[0]
            look_row = conn.execute(
                "SELECT COUNT(*) AS looks,"
                " COALESCE(SUM(uses), 0) AS tries,"
                " COALESCE(SUM(is_public), 0) AS public_looks"
                " FROM saved_looks WHERE user_id = ?", (uid,)).fetchone()
            top_look = conn.execute(
                "SELECT name, uses FROM saved_looks WHERE user_id = ?"
                " ORDER BY uses DESC, id DESC LIMIT 1", (uid,)).fetchone()
        kind_labels = {"video": icon("video") + " Відео",
                       "image": icon("camera") + " Фото",
                       "text": icon("doc") + " Текст",
                       "audio": icon("mic") + " Аудіо"}
        kind_items = "".join(
            f'<li>{kind_labels.get(r["media_kind"], esc(r["media_kind"]))}: '
            f'{r["posts"]} дописів · {icon("eye")} {r["views"]} · середнє '
            f'{round(r["views"] / r["posts"], 1) if r["posts"] else 0} '
            f'на допис</li>' for r in kind_rows)
        engagement = (round((totals["likes"] + totals["comments"]) * 100
                            / totals["views"], 1) if totals["views"] else 0)
        window_rows = "".join(
            f"<li>Останні {days} днів: {icon('eye')} {views} переглядів,"
            f" +{followers} підписників</li>"
            for days, views, followers in windows)
        top_items = "".join(
            f'<li><a href="/#post-{row["id"]}">'
            f'{esc((row["body"] or "Медіадопис")[:80])}</a>'
            f' <span class="muted">{icon("eye")} {row["views"]} · {icon("heart")} {row["likes"]}'
            f' · {icon("comment")} {row["comments"]}</span></li>' for row in top)
        content = f"""
        <h1>{icon('chart')} {self._p('Аналітика')}</h1>
        <section class="card">
          <h2>{self._p('Загалом')}</h2>
          <ul>
            <li>{icon('eye')} Перегляди: <strong>{totals["views"]}</strong></li>
            <li>{icon('heart')} Вподобання: <strong>{totals["likes"]}</strong></li>
            <li>{icon('comment')} Коментарі: <strong>{totals["comments"]}</strong></li>
            <li>{icon('users')} Підписники: <strong>{totals["followers"]}</strong></li>
            <li>{icon('doc')} Дописи: <strong>{totals["posts"]}</strong></li>
            <li>{icon('trend')} Залученість: <strong>{engagement}%</strong>
                <span class="muted">(лайки+коментарі / перегляди)</span></li>
          </ul>
        </section>
        <section class="card">
          <h2>{self._p('Зростання')}</h2>
          <ul>{window_rows}</ul>
        </section>
        <section class="card">
          <h2>{icon('gift')} {self._p('Дохід від подарунків')}</h2>
          <p>Отримано подарунків: <strong>{gift_income["gifts"]}</strong>,
             ваша частка (70%): <strong>{icon("coin", "icon coin-inline")} {gift_income["share"]}</strong>
             з {gift_income["coins"]} монет вартості.
             <span class="muted">Тестовий режим: лише внутрішні монети,
             без готівкового еквівалента.</span></p>
        </section>
        <section class="card">
          <h2>{self._p('Що працює у вас')}</h2>
          <ul>{kind_items or '<li class="muted">Поки немає даних.</li>'}</ul>
          <p>{icon("sparkles")} Ваші шаблони монтажу застосували
             <strong>{template_uses}</strong> разів.</p>
          <p>{icon("hanger")} Ваші образи приміряли
             <strong>{look_row["tries"]}</strong> разів
             ({look_row["public_looks"]} публічних з {look_row["looks"]}).</p>
          {f'<p class="muted">Найпопулярніший образ: {esc(top_look["name"])}'
           f' — {top_look["uses"]} примірянь.</p>' if top_look else ""}
          <p class="muted">Підказки лише з ваших власних даних, без
             порівняння з іншими й без тиску публікувати частіше.</p>
        </section>
        <section class="card">
          <h2>{self._p('Найкращі дописи')}</h2>
          <ol>{top_items or '<li class="muted">Поки немає дописів.</li>'}</ol>
        </section>"""
        self._send_html(self._page("Аналітика", content, viewer))

    def page_saved(self) -> None:
        page = self._page_number()
        per_page = 20
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            ids = [row[0] for row in conn.execute(
                "SELECT post_id FROM bookmarks WHERE user_id = ?"
                " ORDER BY created_at DESC, post_id DESC LIMIT ? OFFSET ?",
                (viewer["id"], per_page + 1, (page - 1) * per_page)).fetchall()]
            has_next = len(ids) > per_page
            posts, comments = self._posts_by_ids(
                conn, viewer["id"], ids[:per_page])
            campaign = page == 1 and conn.execute(
                "SELECT 1 FROM world_choices WHERE user_id=? AND item='bookmark' AND value=1",
                (viewer["id"],)).fetchone()
        cards = "".join(self._post_card(p, comments[p["id"]], viewer)
                        for p in posts)
        if campaign:
            label = "Колекція Софії" if self._language(viewer) == "uk" else "Sofia’s collection"
            cards = f'<a class="story-portal" href="/?world=sofia">{label} {icon("bookmark")}</a>' + cards
        if not cards:
            cards = ('<section class="card empty"><p>Поки нічого не збережено. '
                     'Натисніть закладку під дописом, щоб повернутися до нього пізніше.'
                     f'</p><a class="btn btn-secondary" href="/">{self._tr("feed", viewer)}</a></section>')
        pager = '<nav class="pager" aria-label="Сторінки">'
        if page > 1:
            pager += f'<a class="btn btn-secondary" href="/saved?page={page - 1}">← Новіші</a>'
        if has_next:
            pager += f'<a class="btn btn-secondary" data-infinite-next href="/saved?page={page + 1}">Старіші →</a>'
        pager += "</nav>"
        if page <= 1 and not has_next:
            pager = ""
        content = f"<h1>{self._p('Збережене')} {icon('bookmark')}</h1>{cards}{pager}"
        self._send_html(self._page("Збережене", content, viewer))

    def action_toggle_bookmark(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        post = self._post_visible(conn, user["id"], post_id)
        if post is None:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        if self._block_between(conn, user["id"], post["author_id"]):
            conn.close()
            return self._error("Цей допис недоступний.", HTTPStatus.FORBIDDEN)
        existing = conn.execute(
            "SELECT 1 FROM bookmarks WHERE user_id = ? AND post_id = ?",
            (user["id"], post_id)).fetchone()
        with conn:
            if existing:
                conn.execute(
                    "DELETE FROM bookmarks WHERE user_id = ? AND post_id = ?",
                    (user["id"], post_id))
                saved = False
            else:
                conn.execute(
                    "INSERT OR IGNORE INTO bookmarks (user_id, post_id, created_at)"
                    " VALUES (?, ?, ?)", (user["id"], post_id, now_iso()))
                self._learn_interests(conn, user["id"], post_id, 1.0)
                record_event(conn, user["id"], "meaningful_action",
                             {"type": "save"},
                             f"meaningful:save:{user['id']}:{post_id}")
                saved = True
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "saved": saved})
        else:
            self._back("/saved")

    def action_poll_vote(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        try:
            option_id = int(data.get("option_id"))
        except (TypeError, ValueError):
            conn.close()
            return self._error("Варіант не знайдено.", HTTPStatus.NOT_FOUND)
        poll = conn.execute(
            "SELECT p.id, po.author_id FROM polls p"
            " JOIN posts po ON po.id = p.post_id WHERE p.post_id = ?",
            (post_id,)).fetchone()
        option = None
        if poll is not None:
            option = conn.execute(
                "SELECT id FROM poll_options WHERE id = ? AND poll_id = ?",
                (option_id, poll["id"])).fetchone()
        if poll is None or option is None or self._post_visible(
                conn, user["id"], post_id) is None:
            conn.close()
            return self._error("Опитування або варіант не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if self._block_between(conn, user["id"], poll["author_id"]):
            conn.close()
            return self._error("Це опитування недоступне.",
                               HTTPStatus.FORBIDDEN)
        with conn:
            conn.execute(
                "INSERT INTO poll_votes (poll_id, option_id, user_id, created_at)"
                " VALUES (?, ?, ?, ?)"
                " ON CONFLICT(poll_id, user_id) DO UPDATE SET"
                " option_id = excluded.option_id,"
                " created_at = excluded.created_at",
                (poll["id"], option_id, user["id"], now_iso()))
        results = self._attach_polls(
            conn, [{"id": post_id}], user["id"])[post_id]
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "total": results["total"],
                             "my_vote": results["my_vote"],
                             "options": results["options"]})
        else:
            self._back("/")

    def action_create_comment(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if self._is_restricted(user):
            conn.close()
            return self._error(
                "Ваш акаунт тимчасово обмежено за порушення правил.",
                HTTPStatus.FORBIDDEN)
        body = str(data.get("body") or "").strip()
        if not body or len(body) > LIMITS["comment"]:
            conn.close()
            return self._error(f"Коментар має містити від 1 до {LIMITS['comment']} символів.",
                               HTTPStatus.BAD_REQUEST)
        post = self._post_visible(conn, user["id"], post_id)
        if post is None:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        if self._block_between(conn, user["id"], post["author_id"]):
            conn.close()
            return self._error("Коментування недоступне.",
                               HTTPStatus.FORBIDDEN)
        parent_id = None
        parent_author_id = None
        raw_parent = data.get("parent_id")
        if raw_parent not in (None, ""):
            try:
                requested_parent = int(raw_parent)
            except (TypeError, ValueError):
                conn.close()
                return self._error("Коментар для відповіді не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            parent = conn.execute(
                "SELECT id, author_id, parent_id FROM comments"
                " WHERE id = ? AND post_id = ?",
                (requested_parent, post_id)).fetchone()
            if parent is None:
                conn.close()
                return self._error("Коментар для відповіді не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            if self._block_between(conn, user["id"], parent["author_id"]):
                conn.close()
                return self._error("Відповідь недоступна.",
                                   HTTPStatus.FORBIDDEN)
            # Глибина щонайбільше 2 рівні: відповідь на відповідь — у гілку.
            parent_id = parent["parent_id"] or parent["id"]
            parent_author_id = parent["author_id"]
        with conn:
            cursor = conn.execute(
                "INSERT INTO comments (post_id, author_id, parent_id, body,"
                " created_at) VALUES (?, ?, ?, ?, ?)",
                (post_id, user["id"], parent_id, body, now_iso()))
            if (parent_author_id is not None
                    and parent_author_id not in (user["id"],
                                                 post["author_id"])):
                self._notify(conn, parent_author_id, user["id"], "comment",
                             post_id=post_id)
            # Явна згадка автора — сповіщення про згадку замість коментаря,
            # щоб не було двох сповіщень про одну дію.
            author = conn.execute(
                "SELECT username FROM users WHERE id = ?",
                (post["author_id"],)).fetchone()
            if author and author["username"].lower() in extract_mentions(body):
                self._notify(conn, post["author_id"], user["id"], "mention",
                             post_id=post_id)
            else:
                self._notify(conn, post["author_id"], user["id"], "comment",
                             post_id=post_id)
            self._notify_mentions(conn, user["id"], body, post_id,
                                  exclude_ids={post["author_id"]})
            if post["author_id"] != user["id"]:
                earn_coins(conn, user["id"], "comment", cursor.lastrowid)
        comment_id = cursor.lastrowid
        count = conn.execute("SELECT comment_count FROM posts WHERE id = ?", (post_id,)).fetchone()
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": comment_id,
                             "comment_count": count[0] if count else None,
                             "parent_id": parent_id, "body": body,
                             "username": user["username"],
                             "display_name": user["display_name"]},
                            HTTPStatus.CREATED)
        else:
            self._back("/")

    def action_delete_comment(self, comment_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        comment = conn.execute("SELECT * FROM comments WHERE id = ?",
                               (comment_id,)).fetchone()
        if comment is None:
            conn.close()
            return self._error("Коментар не знайдено.", HTTPStatus.NOT_FOUND)
        if comment["author_id"] != user["id"]:
            conn.close()
            return self._error("Можна видаляти лише власні коментарі.", HTTPStatus.FORBIDDEN)
        with conn:
            clawback_coins(conn, user["id"], "comment", comment_id)
            conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._back("/")

    @staticmethod
    def _mutual_follow(conn: sqlite3.Connection, a: int, b: int) -> bool:
        rows = conn.execute(
            "SELECT COUNT(*) FROM follows WHERE"
            " (follower_id = ? AND following_id = ?)"
            " OR (follower_id = ? AND following_id = ?)",
            (a, b, b, a)).fetchone()[0]
        return rows == 2

    def _profile_badges(self, profile: sqlite3.Row) -> str:
        badges = []
        try:
            if profile["is_business"]:
                verified = (" ✓" if profile["business_verified"] else "")
                badges.append(
                    f'<span class="badge">{icon("building")} Бізнес{verified}</span>')
        except (KeyError, IndexError):
            pass
        with connect(self.db_path) as conn:
            plus = conn.execute(
                "SELECT 1 FROM subscriptions WHERE user_id = ?"
                " AND status = 'active' AND renews_at > ?",
                (profile["id"], now_iso())).fetchone()
        if plus:
            badges.append(f'<span class="badge">{icon("sparkles")} Orysa+</span>')
        return " ".join(badges)

    def _spend_coins(self, conn: sqlite3.Connection, user_id: int,
                     price: int, reason: str,
                     ref_id: int | None = None) -> bool:
        cursor = conn.execute(
            "UPDATE wallets SET balance = balance - ?"
            " WHERE user_id = ? AND balance >= ?", (price, user_id, price))
        if cursor.rowcount != 1:
            return False
        conn.execute(
            "INSERT INTO coin_transactions (user_id, amount, reason,"
            " ref_id, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, -price, reason, ref_id, now_iso()))
        return True

    def action_plus_subscribe(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        active = conn.execute(
            "SELECT 1 FROM subscriptions WHERE user_id = ?"
            " AND status = 'active' AND renews_at > ?",
            (user["id"], now_iso())).fetchone()
        if active:
            conn.close()
            return self._error("Orysa+ уже активна.", HTTPStatus.BAD_REQUEST)
        try:
            with immediate(conn):
                if conn.execute(
                        "SELECT 1 FROM subscriptions WHERE user_id = ?"
                        " AND status = 'active' AND renews_at > ?",
                        (user["id"], now_iso())).fetchone():
                    raise _RaceLost
                if not self._spend_coins(conn, user["id"],
                                         PLUS_PRICE_COINS, "orysa_plus"):
                    raise _RaceLost
                renews = (datetime.now(timezone.utc)
                          + timedelta(days=30)).isoformat(timespec="seconds")
                conn.execute(
                    "INSERT INTO subscriptions (user_id, plan, status,"
                    " price_coins, started_at, renews_at)"
                    " VALUES (?, 'orysa_plus', 'active', ?, ?, ?)",
                    (user["id"], PLUS_PRICE_COINS, now_iso(), renews))
                record_event(conn, user["id"], "subscription_started",
                             {"plan": "orysa_plus"})
        except _RaceLost:
            conn.close()
            return self._error(
                f"Не вистачає монет: Orysa+ коштує {PLUS_PRICE_COINS} "
                "зароблених монет (тестовий режим).",
                HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "plan": "orysa_plus"},
                            HTTPStatus.CREATED)
        else:
            self._back("/pricing")

    def action_plus_cancel(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        with conn:
            conn.execute(
                "UPDATE subscriptions SET status = 'cancelled',"
                " cancelled_at = ? WHERE user_id = ? AND status = 'active'",
                (now_iso(), user["id"]))
            record_event(conn, user["id"], "subscription_cancelled",
                         {"plan": "orysa_plus"})
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "cancelled": True})
        else:
            self._back("/pricing")

    def action_season_pass(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        season = self._season_info()
        existing = conn.execute(
            "SELECT 1 FROM season_passes WHERE user_id = ?"
            " AND season_key = ?", (user["id"], season["key"])).fetchone()
        if existing:
            conn.close()
            return self._error("Сезонний пропуск уже ваш.",
                               HTTPStatus.BAD_REQUEST)
        try:
            with immediate(conn):
                if not self._spend_coins(conn, user["id"],
                                         SEASON_PASS_PRICE_COINS,
                                         "season_pass"):
                    raise _RaceLost
                # Чесний пропуск: expires_at = NULL, прогрес не згорає.
                conn.execute(
                    "INSERT INTO season_passes (user_id, season_key, track,"
                    " price_coins, purchased_at, expires_at)"
                    " VALUES (?, ?, 'premium', ?, ?, NULL)",
                    (user["id"], season["key"], SEASON_PASS_PRICE_COINS,
                     now_iso()))
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error(
                "Сезонний пропуск уже ваш або не вистачає монет.",
                HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "season": season["key"]},
                            HTTPStatus.CREATED)
        else:
            self._back("/season")

    def action_2fa_setup(self) -> None:
        """Початок увімкнення TOTP: секрет ще не діє до підтвердження кодом."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not verify_password(str(data.get("password") or ""),
                               user["password_hash"]):
            conn.close()
            return self._error("Невірний пароль.", HTTPStatus.FORBIDDEN)
        if user["totp_enabled_at"]:
            conn.close()
            return self._error("2FA вже увімкнено.", HTTPStatus.BAD_REQUEST)
        secret = totp_secret_new()
        with conn:
            conn.execute(
                "UPDATE users SET totp_secret = ?, totp_last_counter = -1"
                " WHERE id = ?", (secret, user["id"]))
        conn.close()
        uri = (f"otpauth://totp/{quote(APP_NAME)}:{quote(user['username'])}"
               f"?secret={secret}&issuer={quote(APP_NAME)}&digits=6&period=30")
        if self._wants_json():
            self._send_json({"ok": True, "secret": secret,
                             "otpauth_uri": uri})
        else:
            self._send_html(self._page(
                "Двофакторна автентифікація",
                f"<h1>{icon('lock')} {self._p('Двофакторна автентифікація')}</h1>"
                "<section class=\"card\"><p>Додайте секрет у застосунок-"
                "автентифікатор (Google Authenticator, Aegis, 1Password),"
                " потім підтвердьте кодом у налаштуваннях. Секрет"
                " показується лише зараз:</p>"
                f"<p><code>{esc(secret)}</code></p>"
                f"<p class=\"muted\">{esc(uri)}</p>"
                "<p><a class=\"btn btn-primary\" href=\"/settings\">"
                "До налаштувань</a></p></section>", user))

    def action_2fa_confirm(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if user["totp_enabled_at"] or not user["totp_secret"]:
            conn.close()
            return self._error("Спочатку почніть налаштування 2FA.",
                               HTTPStatus.BAD_REQUEST)
        counter = totp_verify(user["totp_secret"],
                              str(data.get("code") or ""))
        if counter is None:
            conn.close()
            return self._error("Невірний код. Перевірте час на пристрої.",
                               HTTPStatus.BAD_REQUEST)
        recovery = [secrets.token_hex(5).upper() for _ in range(8)]
        with conn:
            conn.execute(
                "UPDATE users SET totp_enabled_at = ?,"
                " totp_last_counter = ? WHERE id = ?",
                (now_iso(), counter, user["id"]))
            conn.execute("DELETE FROM recovery_codes WHERE user_id = ?",
                         (user["id"],))
            conn.executemany(
                "INSERT INTO recovery_codes (user_id, code_hash, created_at)"
                " VALUES (?, ?, ?)",
                [(user["id"], _token_hash(code), now_iso())
                 for code in recovery])
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "recovery_codes": recovery})
        else:
            codes = "".join(f"<li><code>{esc(c)}</code></li>"
                            for c in recovery)
            self._send_html(self._page(
                "2FA увімкнено",
                f"<h1>{icon('check')} {self._p('2FA увімкнено')}</h1><section class=\"card\">"
                "<p>Збережіть резервні коди в безпечному місці — кожен"
                " діє один раз і більше не показується:</p>"
                f"<ul>{codes}</ul>"
                "<p><a class=\"btn btn-primary\" href=\"/settings\">"
                "До налаштувань</a></p></section>", user))

    def action_2fa_disable(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not verify_password(str(data.get("password") or ""),
                               user["password_hash"]):
            conn.close()
            return self._error("Невірний пароль.", HTTPStatus.FORBIDDEN)
        code = str(data.get("code") or "").strip()
        counter = totp_verify(user["totp_secret"], code,
                              user["totp_last_counter"])
        recovery_ok = conn.execute(
            "SELECT 1 FROM recovery_codes WHERE user_id = ?"
            " AND code_hash = ? AND used_at IS NULL",
            (user["id"], _token_hash(code.replace("-", "").upper()))
            ).fetchone() is not None if code else False
        if not user["totp_enabled_at"] or (counter is None
                                           and not recovery_ok):
            conn.close()
            return self._error("Потрібен дійсний код 2FA або резервний.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "UPDATE users SET totp_secret = '', totp_enabled_at = NULL,"
                " totp_last_counter = -1 WHERE id = ?", (user["id"],))
            conn.execute("DELETE FROM recovery_codes WHERE user_id = ?",
                         (user["id"],))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "disabled": True})
        else:
            self._redirect("/settings")

    def action_business_settings(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        is_business = 1 if str(data.get("is_business") or "") in (
            "1", "true", "on") else 0
        name = str(data.get("business_name") or "").strip()[:80]
        category = str(data.get("business_category") or "").strip()[:60]
        with conn:
            conn.execute(
                "UPDATE users SET is_business = ?, business_name = ?,"
                " business_category = ? WHERE id = ?",
                (is_business, name, category, user["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "is_business": bool(is_business)})
        else:
            self._back("/settings")

    @staticmethod
    def _ledger_platform(conn, stream, amount, payer_id, recipient_id,
                         ref_id) -> None:
        if amount > 0:
            conn.execute(
                "INSERT INTO platform_ledger (stream, amount_coins,"
                " payer_id, recipient_id, ref_id, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (stream, amount, payer_id, recipient_id, ref_id,
                 now_iso()))

    def _credit_coins(self, conn: sqlite3.Connection, user_id: int,
                      amount: int, reason: str,
                      ref_id: int | None = None) -> None:
        if amount <= 0:
            return
        conn.execute(
            "INSERT INTO wallets (user_id, balance) VALUES (?, ?)"
            " ON CONFLICT(user_id) DO UPDATE SET"
            " balance = balance + excluded.balance", (user_id, amount))
        conn.execute(
            "INSERT INTO coin_transactions (user_id, amount, reason,"
            " ref_id, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, reason, ref_id, now_iso()))

    def action_create_edition(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        creator_type = ("brand" if user["is_business"]
                        and user["business_verified"] else "ugc")
        field = str(data.get("field") or "")
        value = str(data.get("value") or "")
        title = str(data.get("title") or "").strip()[:100]
        try:
            edition_size = int(data.get("edition_size"))
            price = int(data.get("price_coins"))
            royalty = int(data.get("royalty_percent") or 5)
        except (TypeError, ValueError):
            conn.close()
            return self._error("Некоректні параметри видання.",
                               HTTPStatus.BAD_REQUEST)
        group_id = None
        community_share = 0
        if data.get("group_slug"):
            group = conn.execute(
                "SELECT g.id FROM groups g JOIN group_members gm"
                " ON gm.group_id = g.id AND gm.user_id = ?"
                " WHERE g.slug = ? AND gm.role IN ('owner', 'moderator')",
                (user["id"], str(data["group_slug"]).strip().lower())).fetchone()
            if group is None:
                conn.close()
                return self._error(
                    "Дроп спільноти створює її власник або модератор.",
                    HTTPStatus.FORBIDDEN)
            group_id = group["id"]
            try:
                community_share = int(data.get("community_share_percent") or 10)
            except (TypeError, ValueError):
                community_share = -1
            if not 0 <= community_share <= 50:
                conn.close()
                return self._error("Частка спільноти: 0–50%.",
                                   HTTPStatus.BAD_REQUEST)
        release_at = None
        if data.get("release_at"):
            try:
                release_dt = datetime.fromisoformat(
                    str(data["release_at"]).strip())
            except ValueError:
                conn.close()
                return self._error("Некоректна дата дропу.",
                                   HTTPStatus.BAD_REQUEST)
            if release_dt.tzinfo is None:
                release_dt = release_dt.replace(tzinfo=timezone.utc)
            release_at = release_dt.astimezone(timezone.utc).isoformat(
                timespec="seconds")
        if (field not in ITEM_RARITY or value not in ITEM_RARITY[field]
                or not title or not 1 <= edition_size <= 100000
                or not 1 <= price <= 10_000_000
                or not 0 <= royalty <= 30):
            conn.close()
            return self._error("Некоректні параметри видання.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            cursor = conn.execute(
                "INSERT INTO limited_editions (creator_id, field, value,"
                " title, edition_size, price_coins, royalty_percent,"
                " creator_type, group_id, community_share_percent,"
                " release_at, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], field, value, title, edition_size, price,
                 royalty, creator_type, group_id, community_share,
                 release_at, now_iso()))
        edition_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": edition_id},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/marketplace")

    def action_drop_waitlist(self, edition_id: int) -> None:
        """Список очікування дропу: чесний сигнал попиту бренду,
        без таймерів тиску; повторний тап — вихід зі списку."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        edition = conn.execute(
            "SELECT id FROM limited_editions WHERE id = ?",
            (edition_id,)).fetchone()
        if edition is None:
            conn.close()
            return self._error("Видання не знайдено.", HTTPStatus.NOT_FOUND)
        with conn:
            cur = conn.execute(
                "DELETE FROM drop_waitlist WHERE edition_id = ? AND user_id = ?",
                (edition_id, user["id"]))
            if cur.rowcount == 0:
                conn.execute(
                    "INSERT INTO drop_waitlist (edition_id, user_id, created_at)"
                    " VALUES (?, ?, ?)", (edition_id, user["id"], now_iso()))
        conn.close()
        self._back("/marketplace")

    def action_watch_edition(self, edition_id: int) -> None:
        """Watchlist видання: чесний алерт про новий лот/ціну,
        максимум один на день, вимкнення в один тап (№85)."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        if conn.execute("SELECT 1 FROM limited_editions WHERE id = ?",
                        (edition_id,)).fetchone() is None:
            conn.close()
            return self._error("Видання не знайдено.", HTTPStatus.NOT_FOUND)
        with conn:
            cur = conn.execute(
                "DELETE FROM edition_watchlist"
                " WHERE edition_id = ? AND user_id = ?",
                (edition_id, user["id"]))
            if cur.rowcount == 0:
                conn.execute(
                    "INSERT INTO edition_watchlist"
                    " (edition_id, user_id, created_at) VALUES (?, ?, ?)",
                    (edition_id, user["id"], now_iso()))
        conn.close()
        self._back("/marketplace")

    def action_buy_edition(self, edition_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if self._idem_seen(conn, user["id"], data):
            conn.close()
            if self._wants_json():
                return self._send_json({"ok": True, "replay": True})
            return self._redirect("/marketplace")
        edition = conn.execute(
            "SELECT * FROM limited_editions WHERE id = ?",
            (edition_id,)).fetchone()
        if edition is None:
            conn.close()
            return self._error("Видання не знайдено.", HTTPStatus.NOT_FOUND)
        if edition["release_at"] and edition["release_at"] > now_iso():
            conn.close()
            return self._error(
                f"Дроп відкриється {format_datetime(edition['release_at'])}."
                " Тираж і умови вже відкриті — жодного тиску.",
                HTTPStatus.BAD_REQUEST)
        if edition["group_id"]:
            member = conn.execute(
                "SELECT 1 FROM group_members WHERE group_id = ? AND user_id = ?",
                (edition["group_id"], user["id"])).fetchone()
            if member is None:
                conn.close()
                return self._error(
                    "Цей дроп — лише для учасників спільноти.",
                    HTTPStatus.FORBIDDEN)
        if edition["creator_id"] == user["id"]:
            conn.close()
            return self._error("Не можна купити власне видання.",
                               HTTPStatus.BAD_REQUEST)
        owned = conn.execute(
            "SELECT COUNT(*) FROM edition_items"
            " WHERE edition_id = ? AND owner_id = ?",
            (edition_id, user["id"])).fetchone()[0]
        if owned >= edition["limit_per_user"]:
            conn.close()
            return self._error(
                "Ліміт на руки в цьому дропі вичерпано.",
                HTTPStatus.BAD_REQUEST)
        try:
            with immediate(conn):
                self._idem_claim(conn, user["id"], data)
                owned_now = conn.execute(
                    "SELECT COUNT(*) FROM edition_items"
                    " WHERE edition_id = ? AND owner_id = ?",
                    (edition_id, user["id"])).fetchone()[0]
                if owned_now >= edition["limit_per_user"]:
                    raise _RaceLost
                cursor = conn.execute(
                    "UPDATE limited_editions SET minted = minted + 1"
                    " WHERE id = ? AND minted < edition_size",
                    (edition_id,))
                if cursor.rowcount != 1:
                    raise _RaceLost
                serial = conn.execute(
                    "SELECT minted FROM limited_editions WHERE id = ?",
                    (edition_id,)).fetchone()[0]
                if not self._spend_coins(conn, user["id"],
                                         edition["price_coins"],
                                         "limited_edition"):
                    raise _RaceLost
                authenticity_code = self._authenticity_code()
                cursor = conn.execute(
                    "INSERT INTO edition_items (edition_id, serial,"
                    " owner_id, price_paid, acquired_at, authenticity_hash)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (edition_id, serial, user["id"],
                     edition["price_coins"], now_iso(),
                     _token_hash(authenticity_code)))
                item_id = cursor.lastrowid
                conn.execute(
                    "INSERT INTO ownership_history (item_id, from_user_id,"
                    " to_user_id, price_coins, kind, created_at)"
                    " VALUES (?, ?, ?, ?, 'mint', ?)",
                    (item_id, edition["creator_id"], user["id"],
                     edition["price_coins"], now_iso()))
                # Комісія первинного дропу: бренди 15%, UGC 20%.
                commission_rate = (15 if edition["creator_type"] == "brand"
                                   else 20)
                creator_share = recipient_split(
                    edition["price_coins"], commission_rate)[0]
                community_coins = 0
                if edition["group_id"] and edition["community_share_percent"]:
                    community_coins = fee_share(
                        creator_share, edition["community_share_percent"])
                    owner = conn.execute(
                        "SELECT g.owner_id FROM groups g"
                        " JOIN users u ON u.id = g.owner_id"
                        " WHERE g.id = ? AND u.age_band = '18+'"
                        " AND u.is_ai = 0",
                        (edition["group_id"],)).fetchone()
                    if owner is None:
                        community_coins = 0
                    if owner is not None and community_coins:
                        self._credit_coins(conn, owner["owner_id"],
                                           community_coins, "community_drop")
                self._credit_coins(conn, edition["creator_id"],
                                   creator_share - community_coins,
                                   "edition_sale")
                self._ledger_platform(
                    conn, ("edition_platform"
                           if edition["creator_type"] == "brand"
                           else "ugc_platform"),
                    edition["price_coins"] - creator_share, user["id"],
                    edition["creator_id"], edition_id)
                grant_items(conn, user["id"],
                            [(edition["field"], edition["value"])],
                            "limited_edition")
                self._emit_webhook(conn, edition["creator_id"], "edition.sale", {
                    "edition_id": edition_id, "item_id": item_id,
                    "serial": serial, "price_coins": edition["price_coins"],
                    "buyer": user["username"]})
        except _IdemReplay:
            conn.close()
            if self._wants_json():
                return self._send_json({"ok": True, "replay": True})
            return self._redirect("/marketplace")
        except _RaceLost:
            conn.close()
            return self._error(
                "Тираж вичерпано або не вистачає монет.",
                HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "item_id": item_id,
                             "serial": serial,
                             "authenticity_code": authenticity_code,
                             "verify_url": f"/verify/item/{item_id}"},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/marketplace")

    def action_list_item(self, item_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        item = conn.execute(
            "SELECT * FROM edition_items WHERE id = ? AND owner_id = ?",
            (item_id, user["id"])).fetchone()
        if item is None:
            conn.close()
            return self._error("Річ не знайдено.", HTTPStatus.NOT_FOUND)
        try:
            price = int(data.get("price_coins"))
        except (TypeError, ValueError):
            price = 0
        if not 1 <= price <= 10_000_000:
            conn.close()
            return self._error("Ціна: 1–10 000 000 монет.",
                               HTTPStatus.BAD_REQUEST)
        edition = conn.execute(
            "SELECT resale_cooldown_hours FROM limited_editions"
            " WHERE id = ?", (item["edition_id"],)).fetchone()
        cooldown = edition["resale_cooldown_hours"] if edition else 24
        try:
            acquired = datetime.fromisoformat(item["acquired_at"])
            if acquired.tzinfo is None:
                acquired = acquired.replace(tzinfo=timezone.utc)
        except ValueError:
            acquired = datetime.now(timezone.utc)
        if datetime.now(timezone.utc) < acquired + timedelta(
                hours=cooldown):
            conn.close()
            return self._error(
                f"Період охолодження перепродажу: {cooldown} год "
                "від купівлі.", HTTPStatus.BAD_REQUEST)
        try:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO marketplace_listings (item_id, seller_id,"
                    " price_coins, created_at) VALUES (?, ?, ?, ?)",
                    (item_id, user["id"], price, now_iso()))
        except sqlite3.IntegrityError:
            conn.close()
            return self._error("Річ уже виставлено на продаж.",
                               HTTPStatus.BAD_REQUEST)
        listing_id = cursor.lastrowid
        cutoff = (datetime.now(timezone.utc)
                  - timedelta(days=1)).isoformat(timespec="seconds")
        watchers = conn.execute(
            "SELECT user_id FROM edition_watchlist WHERE edition_id = ?"
            " AND user_id != ?"
            " AND (last_alert_at IS NULL OR last_alert_at < ?)",
            (item["edition_id"], user["id"], cutoff)).fetchall()
        with conn:
            for w in watchers:
                self._notify(conn, w["user_id"], user["id"], "watch")
                conn.execute(
                    "UPDATE edition_watchlist SET last_alert_at = ?"
                    " WHERE edition_id = ? AND user_id = ?",
                    (now_iso(), item["edition_id"], w["user_id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": listing_id},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/marketplace")

    def action_buy_listing(self, listing_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        listing = conn.execute(
            "SELECT l.*, i.edition_id, e.creator_id, e.royalty_percent,"
            " e.field, e.value FROM marketplace_listings l"
            " JOIN edition_items i ON i.id = l.item_id"
            " JOIN limited_editions e ON e.id = i.edition_id"
            " WHERE l.id = ? AND l.status = 'active'",
            (listing_id,)).fetchone()
        if listing is None:
            conn.close()
            return self._error("Лістинг не знайдено.", HTTPStatus.NOT_FOUND)
        if listing["seller_id"] == user["id"]:
            conn.close()
            return self._error("Не можна купити власну річ.",
                               HTTPStatus.BAD_REQUEST)
        if self._block_between(conn, user["id"], listing["seller_id"]):
            conn.close()
            return self._error("Купівля недоступна.", HTTPStatus.FORBIDDEN)
        price = listing["price_coins"]
        royalty = fee_share(price, listing["royalty_percent"])
        commission = fee_share(price, 5)  # Orysa 5%, округлення на користь продавця
        seller_share = price - royalty - commission
        try:
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_listings SET status = 'sold'"
                    " WHERE id = ? AND status = 'active'", (listing_id,))
                if cursor.rowcount != 1:
                    raise _RaceLost
                if not self._spend_coins(conn, user["id"], price,
                                         "marketplace_buy"):
                    raise _RaceLost
                cursor = conn.execute(
                    "UPDATE edition_items SET owner_id = ?,"
                    " price_paid = ?, acquired_at = ?"
                    " WHERE id = ? AND owner_id = ?",
                    (user["id"], price, now_iso(), listing["item_id"],
                     listing["seller_id"]))
                if cursor.rowcount != 1:
                    raise _RaceLost
                conn.execute(
                    "INSERT INTO ownership_history (item_id, from_user_id,"
                    " to_user_id, price_coins, kind, created_at)"
                    " VALUES (?, ?, ?, ?, 'resale', ?)",
                    (listing["item_id"], listing["seller_id"], user["id"],
                     price, now_iso()))
                self._credit_coins(conn, listing["seller_id"],
                                   seller_share, "marketplace_sale")
                self._credit_coins(conn, listing["creator_id"], royalty,
                                   "edition_royalty")
                self._ledger_platform(
                    conn, "resale_platform", commission, user["id"],
                    listing["seller_id"], listing_id)
                # Пряма купівля закриває всі відкриті пропозиції:
                # ескроу повертається одразу, не через 72 год.
                for offer in conn.execute(
                        "SELECT id, buyer_id, price_coins"
                        " FROM marketplace_offers WHERE listing_id = ?"
                        " AND status IN ('pending', 'countered')",
                        (listing_id,)).fetchall():
                    conn.execute(
                        "UPDATE marketplace_offers SET status = 'declined',"
                        " updated_at = ? WHERE id = ?",
                        (now_iso(), offer["id"]))
                    self._credit_coins(conn, offer["buyer_id"],
                                       offer["price_coins"],
                                       "offer_refund", offer["id"])
                grant_items(conn, user["id"],
                            [(listing["field"], listing["value"])],
                            "marketplace")
                reconcile_resale(conn, listing)
        except _RaceLost:
            conn.close()
            return self._error("Лістинг уже продано або не вистачає монет.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "price": price,
                             "royalty": royalty,
                             "commission": commission,
                             "seller_share": seller_share})
        else:
            self._redirect("/marketplace")

    def action_cancel_listing(self, listing_id: int) -> None:
        """Продавець скасовує лот; ескроу пропозицій повертається."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        try:
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_listings SET status = 'cancelled'"
                    " WHERE id = ? AND seller_id = ? AND status = 'active'",
                    (listing_id, user["id"]))
                if cursor.rowcount != 1:
                    raise _RaceLost
                offers = conn.execute(
                    "SELECT id, buyer_id, price_coins"
                    " FROM marketplace_offers WHERE listing_id = ?"
                    " AND status IN ('pending', 'countered')",
                    (listing_id,)).fetchall()
                for offer in offers:
                    conn.execute(
                        "UPDATE marketplace_offers SET status = 'declined',"
                        " updated_at = ? WHERE id = ?",
                        (now_iso(), offer["id"]))
                    self._credit_coins(conn, offer["buyer_id"],
                                       offer["price_coins"],
                                       "offer_refund", offer["id"])
        except _RaceLost:
            conn.close()
            return self._error("Активний лот не знайдено.",
                               HTTPStatus.NOT_FOUND)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "status": "cancelled"})
        else:
            self._redirect("/marketplace")

    # -- Пропозиції ціни (offer/counteroffer) з ескроу монет ---------------
    def _expire_offers(self, conn) -> None:
        """Прострочені пропозиції: ескроу повертається покупцеві."""
        rows = conn.execute(
            "SELECT id, buyer_id, price_coins FROM marketplace_offers"
            " WHERE status IN ('pending', 'countered')"
            " AND expires_at <= ?", (now_iso(),)).fetchall()
        for row in rows:
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_offers SET status = 'expired',"
                    " updated_at = ? WHERE id = ?"
                    " AND status IN ('pending', 'countered')",
                    (now_iso(), row["id"]))
                if cursor.rowcount == 1:
                    self._credit_coins(conn, row["buyer_id"],
                                       row["price_coins"], "offer_refund", row["id"])

    def action_make_offer(self, listing_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        self._expire_offers(conn)
        listing = conn.execute(
            "SELECT * FROM marketplace_listings"
            " WHERE id = ? AND status = 'active'", (listing_id,)).fetchone()
        if listing is None:
            conn.close()
            return self._error("Лістинг не знайдено.", HTTPStatus.NOT_FOUND)
        if listing["seller_id"] == user["id"]:
            conn.close()
            return self._error("Не можна пропонувати ціну за власну річ.",
                               HTTPStatus.BAD_REQUEST)
        blocked = conn.execute(
            "SELECT 1 FROM blocks WHERE (blocker_id = ? AND blocked_id = ?)"
            " OR (blocker_id = ? AND blocked_id = ?)",
            (user["id"], listing["seller_id"],
             listing["seller_id"], user["id"])).fetchone()
        if blocked:
            conn.close()
            return self._error("Пропозиція недоступна.", HTTPStatus.FORBIDDEN)
        try:
            price = int(data.get("price_coins"))
        except (TypeError, ValueError):
            price = 0
        floor = (listing["price_coins"] + 1) // 2
        if not floor <= price < listing["price_coins"]:
            conn.close()
            return self._error(
                f"Пропозиція: від {floor} до "
                f"{listing['price_coins'] - 1} монет (нижче — спам,"
                " за повну ціну просто купіть).", HTTPStatus.BAD_REQUEST)
        open_count = conn.execute(
            "SELECT COUNT(*) FROM marketplace_offers WHERE buyer_id = ?"
            " AND status IN ('pending', 'countered')",
            (user["id"],)).fetchone()[0]
        if open_count >= 10:
            conn.close()
            return self._error(
                "Забагато відкритих пропозицій (максимум 10).",
                HTTPStatus.BAD_REQUEST)
        expires = (datetime.now(timezone.utc)
                   + timedelta(hours=72)).isoformat(timespec="seconds")
        try:
            with immediate(conn):
                # Переперевірка в транзакції: гонка з cancel/buy не
                # заморозить ескроу на мертвому лоті (audit-sec2 P1).
                fresh = conn.execute(
                    "SELECT * FROM marketplace_listings"
                    " WHERE id = ? AND status = 'active'",
                    (listing_id,)).fetchone()
                if fresh is None or fresh["seller_id"] == user["id"] \
                        or not (fresh["price_coins"] + 1) // 2 <= price \
                        < fresh["price_coins"]:
                    raise _RaceLost
                open_now = conn.execute(
                    "SELECT COUNT(*) FROM marketplace_offers"
                    " WHERE buyer_id = ?"
                    " AND status IN ('pending', 'countered')",
                    (user["id"],)).fetchone()[0]
                if open_now >= 10:
                    raise _RaceLost
                # Ескроу: монети заморожуються до рішення продавця.
                if not self._spend_coins(conn, user["id"], price,
                                         "offer_escrow"):
                    raise _RaceLost
                cursor = conn.execute(
                    "INSERT INTO marketplace_offers (listing_id, buyer_id,"
                    " price_coins, expires_at, created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (listing_id, user["id"], price, expires,
                     now_iso(), now_iso()))
                offer_id = cursor.lastrowid
                conn.execute(
                    "UPDATE coin_transactions SET ref_id = ? WHERE id ="
                    " (SELECT MAX(id) FROM coin_transactions"
                    "  WHERE user_id = ? AND reason = 'offer_escrow'"
                    "  AND ref_id IS NULL)", (offer_id, user["id"]))
                self._notify(conn, listing["seller_id"], user["id"], "offer")
        except (sqlite3.IntegrityError, _RaceLost):
            conn.close()
            return self._error(
                "У вас уже є відкрита пропозиція на цю річ"
                " або не вистачає монет.", HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": offer_id,
                             "expires_at": expires}, HTTPStatus.CREATED)
        else:
            self._redirect("/marketplace")

    def action_offer_decide(self, offer_id: int, decision: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        self._expire_offers(conn)
        offer = conn.execute(
            "SELECT o.*, l.seller_id, l.item_id, l.status AS listing_status,"
            " l.price_coins AS listing_price, i.edition_id,"
            " e.creator_id, e.royalty_percent, e.field, e.value"
            " FROM marketplace_offers o"
            " JOIN marketplace_listings l ON l.id = o.listing_id"
            " JOIN edition_items i ON i.id = l.item_id"
            " JOIN limited_editions e ON e.id = i.edition_id"
            " WHERE o.id = ?", (offer_id,)).fetchone()
        if offer is None:
            conn.close()
            return self._error("Пропозицію не знайдено.",
                               HTTPStatus.NOT_FOUND)
        is_seller = offer["seller_id"] == user["id"]
        is_buyer = offer["buyer_id"] == user["id"]
        if decision in ("accept", "counter") and self._block_between(
                conn, offer["seller_id"], offer["buyer_id"]):
            conn.close()
            return self._error("Пропозиція недоступна.",
                               HTTPStatus.FORBIDDEN)
        if decision == "withdraw":
            if not is_buyer or offer["status"] not in ("pending",
                                                       "countered"):
                conn.close()
                return self._error("Пропозиція недоступна.",
                                   HTTPStatus.BAD_REQUEST)
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_offers SET status = 'withdrawn',"
                    " updated_at = ? WHERE id = ?"
                    " AND status IN ('pending', 'countered')",
                    (now_iso(), offer_id))
                if cursor.rowcount == 1:
                    self._credit_coins(conn, offer["buyer_id"],
                                       offer["price_coins"], "offer_refund", offer_id)
            won = cursor.rowcount == 1
            conn.close()
            if not won:
                return self._error("Пропозицію вже змінено.",
                                   HTTPStatus.CONFLICT)
            return self._offer_reply({"ok": True, "status": "withdrawn"})
        if decision == "decline":
            # Продавець відхиляє pending; покупець відхиляє counter.
            allowed = (is_seller and offer["status"] == "pending") or \
                (is_buyer and offer["status"] == "countered")
            if not allowed:
                conn.close()
                return self._error("Пропозиція недоступна.",
                                   HTTPStatus.BAD_REQUEST)
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_offers SET status = 'declined',"
                    " updated_at = ? WHERE id = ?"
                    " AND status IN ('pending', 'countered')",
                    (now_iso(), offer_id))
                if cursor.rowcount == 1:
                    self._credit_coins(conn, offer["buyer_id"],
                                       offer["price_coins"], "offer_refund", offer_id)
                    self._notify(
                        conn,
                        offer["buyer_id"] if is_seller
                        else offer["seller_id"],
                        user["id"], "offer")
            won = cursor.rowcount == 1
            conn.close()
            if not won:
                return self._error("Пропозицію вже змінено.",
                                   HTTPStatus.CONFLICT)
            return self._offer_reply({"ok": True, "status": "declined"})
        if decision == "counter":
            if not is_seller or offer["status"] != "pending":
                conn.close()
                return self._error("Пропозиція недоступна.",
                                   HTTPStatus.BAD_REQUEST)
            try:
                counter = int(data.get("price_coins"))
            except (TypeError, ValueError):
                counter = 0
            if not offer["price_coins"] < counter < offer["listing_price"]:
                conn.close()
                return self._error(
                    "Зустрічна ціна має бути між пропозицією покупця"
                    " і ціною лістингу.", HTTPStatus.BAD_REQUEST)
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_offers SET status = 'countered',"
                    " counter_price = ?, updated_at = ? WHERE id = ?"
                    " AND status = 'pending'",
                    (counter, now_iso(), offer_id))
                if cursor.rowcount == 1:
                    self._notify(conn, offer["buyer_id"], user["id"],
                                 "offer")
            won = cursor.rowcount == 1
            conn.close()
            if not won:
                return self._error("Пропозицію вже змінено.",
                                   HTTPStatus.CONFLICT)
            return self._offer_reply({"ok": True, "status": "countered",
                                      "counter_price": counter})
        # accept: продавець приймає pending за price_coins; покупець
        # приймає countered за counter_price (різниця ескроу — доплата
        # або повернення в тій самій транзакції).
        expected_status = offer["status"]
        if is_seller and offer["status"] == "pending":
            final_price = offer["price_coins"]
        elif is_buyer and offer["status"] == "countered":
            final_price = offer["counter_price"]
        else:
            conn.close()
            return self._error("Пропозиція недоступна.",
                               HTTPStatus.BAD_REQUEST)
        royalty = fee_share(final_price, offer["royalty_percent"])
        commission = fee_share(final_price, 5)
        seller_share = final_price - royalty - commission
        try:
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_listings SET status = 'sold'"
                    " WHERE id = ? AND status = 'active'",
                    (offer["listing_id"],))
                if cursor.rowcount != 1:
                    raise _RaceLost
                cursor = conn.execute(
                    "UPDATE marketplace_offers SET status = 'accepted',"
                    " updated_at = ? WHERE id = ? AND status = ?",
                    (now_iso(), offer_id, expected_status))
                if cursor.rowcount != 1:
                    raise _RaceLost
                diff = final_price - offer["price_coins"]
                if diff > 0 and not self._spend_coins(
                        conn, offer["buyer_id"], diff, "offer_escrow"):
                    raise _RaceLost
                if diff < 0:
                    self._credit_coins(conn, offer["buyer_id"], -diff,
                                       "offer_refund", offer_id)
                # Інші відкриті пропозиції на цю річ — повернення ескроу.
                others = conn.execute(
                    "SELECT id, buyer_id, price_coins"
                    " FROM marketplace_offers WHERE listing_id = ?"
                    " AND id != ? AND status IN ('pending', 'countered')",
                    (offer["listing_id"], offer_id)).fetchall()
                for other in others:
                    conn.execute(
                        "UPDATE marketplace_offers SET status = 'declined',"
                        " updated_at = ? WHERE id = ?",
                        (now_iso(), other["id"]))
                    self._credit_coins(conn, other["buyer_id"],
                                       other["price_coins"], "offer_refund", other["id"])
                cursor = conn.execute(
                    "UPDATE edition_items SET owner_id = ?,"
                    " price_paid = ?, acquired_at = ? WHERE id = ?"
                    " AND owner_id = ?",
                    (offer["buyer_id"], final_price, now_iso(),
                     offer["item_id"], offer["seller_id"]))
                if cursor.rowcount != 1:
                    raise _RaceLost
                conn.execute(
                    "INSERT INTO ownership_history (item_id, from_user_id,"
                    " to_user_id, price_coins, kind, created_at)"
                    " VALUES (?, ?, ?, ?, 'resale', ?)",
                    (offer["item_id"], offer["seller_id"],
                     offer["buyer_id"], final_price, now_iso()))
                self._credit_coins(conn, offer["seller_id"], seller_share,
                                   "marketplace_sale")
                self._ledger_platform(
                    conn, "resale_platform", commission,
                    offer["buyer_id"], offer["seller_id"],
                    offer["listing_id"])
                self._credit_coins(conn, offer["creator_id"], royalty,
                                   "edition_royalty")
                grant_items(conn, offer["buyer_id"],
                            [(offer["field"], offer["value"])],
                            "marketplace")
                reconcile_resale(conn, offer)
                self._notify(
                    conn,
                    offer["buyer_id"] if is_seller else offer["seller_id"],
                    user["id"], "offer")
        except _RaceLost:
            conn.close()
            return self._error(
                "Лістинг уже продано або не вистачає монет на різницю.",
                HTTPStatus.BAD_REQUEST)
        conn.close()
        return self._offer_reply({"ok": True, "status": "accepted",
                                  "price": final_price,
                                  "royalty": royalty,
                                  "commission": commission,
                                  "seller_share": seller_share})

    def _offer_reply(self, payload: dict) -> None:
        if self._wants_json():
            self._send_json(payload)
        else:
            self._redirect("/marketplace")

    # -- 3D-пайплайн продуктів брендів --------------------------------------

    def action_submit_product(self) -> None:
        """Бренд подає фото реального продукту → 3D-скін на шаблоні слота."""
        files: dict = {}
        if (self.headers.get("Content-Type") or "").startswith(
                "multipart/form-data"):
            try:
                data, files = self._read_multipart()
            except ValueError:
                return self._error("Запит завеликий або некоректний.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            ctx = self._authed_write_data(data)
        else:
            ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_business"]:
            conn.close()
            return self._error(
                "Продукти подають бізнес-сторінки: увімкніть бізнес-профіль"
                " у налаштуваннях.", HTTPStatus.FORBIDDEN)
        if str(data.get("rights_confirmed") or "") not in ("1", "true", "on"):
            conn.close()
            return self._error(
                "Підтвердьте права на дизайн і товарний знак продукту.",
                HTTPStatus.BAD_REQUEST)
        slot = str(data.get("slot") or "")
        title = str(data.get("title") or "").strip()[:100]
        color = str(data.get("color") or "#22252a").strip()
        if slot not in SLOT_TEMPLATES or not title:
            conn.close()
            return self._error("Оберіть слот посадки й назву продукту.",
                               HTTPStatus.BAD_REQUEST)
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            conn.close()
            return self._error("Колір — у форматі #rrggbb.",
                               HTTPStatus.BAD_REQUEST)
        try:
            edition_size = int(data.get("edition_size") or 100)
            price = int(data.get("price_coins") or 100)
            fit_data = json.loads(data["fit"]) if data.get("fit") else None
        except (TypeError, ValueError):
            conn.close()
            return self._error("Некоректні параметри продукту.",
                               HTTPStatus.BAD_REQUEST)
        fit = validate_slot_fit(slot, fit_data)
        if fit is None or not 1 <= edition_size <= 100000 or price <= 0:
            conn.close()
            return self._error(
                "Посадка поза межами шаблону слота або некоректний тираж/ціна.",
                HTTPStatus.BAD_REQUEST)
        incoming = sum(len(files[f"photo{i}"][2]) for i in range(1, 9)
                       if files.get(f"photo{i}") is not None)
        guard = self._media_guard(conn, user, incoming)
        if guard:
            conn.close()
            return self._error(guard, HTTPStatus.INSUFFICIENT_STORAGE)
        photos: list[dict] = []
        saved: list[Path] = []
        upload_dir = Path(self.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)
        for index in range(1, 9):
            upload = files.get(f"photo{index}")
            if upload is None:
                continue
            _name, _type, payload = upload
            if len(payload) > MAX_IMAGE_BYTES:
                for path in saved:
                    path.unlink(missing_ok=True)
                conn.close()
                return self._error("Фото завелике.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            inspected = inspect_image(payload)
            if inspected is None:
                for path in saved:
                    path.unlink(missing_ok=True)
                conn.close()
                return self._error(
                    "Фото продукту: лише PNG/JPEG/GIF/WebP за сигнатурою.",
                    HTTPStatus.BAD_REQUEST)
            extension, _mime, width, height = inspected
            image_name = f"{secrets.token_hex(16)}.{extension}"
            path = upload_dir / image_name
            path.write_bytes(strip_media_metadata(payload, extension))
            saved.append(path)
            photos.append({"name": image_name, "width": width,
                           "height": height, "bytes": len(payload)})
        quality = product_photo_quality(slot, photos)
        status = "in_review" if quality["ready_for_review"] else "needs_photos"
        try:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO product_submissions (brand_id, title, slot,"
                    " color, status, photos_json, quality_json, fit_json,"
                    " edition_size, price_coins, rights_confirmed,"
                    " created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)",
                    (user["id"], title, slot, color, status,
                     json.dumps(photos), json.dumps(quality),
                     json.dumps(fit), edition_size, price,
                     now_iso(), now_iso()))
        except Exception:
            for path in saved:
                path.unlink(missing_ok=True)
            conn.close()
            raise
        submission_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json(
                {"ok": True, "id": submission_id, "status": status,
                 "quality": quality, "fit": fit,
                 "slot_template": SLOT_TEMPLATES[slot]["label"]},
                HTTPStatus.CREATED)
        else:
            self._redirect("/brand/products")

    def api_product_preview(self, submission_id: int) -> None:
        """Превʼю посадки: конфіг аватара з річчю на шаблоні слота."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._error("Потрібно увійти.", HTTPStatus.UNAUTHORIZED)
            row = conn.execute(
                "SELECT * FROM product_submissions WHERE id = ?",
                (submission_id,)).fetchone()
            if row is None:
                return self._error("Продукт не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            if row["brand_id"] != viewer["id"] and not viewer["is_admin"]:
                return self._error("Превʼю доступне бренду й модерації.",
                                   HTTPStatus.FORBIDDEN)
        template = SLOT_TEMPLATES[row["slot"]]
        config = avatar_config_of(viewer)
        config[template["field"]] = template["value"]
        if row["color"] in {v for v, _ in
                            AVATAR_OPTIONS[template["color_field"]]}:
            config[template["color_field"]] = row["color"]
        self._send_json({
            "ok": True, "title": row["title"], "slot": row["slot"],
            "status": row["status"], "avatar_config": config,
            "fit": json.loads(row["fit_json"] or "{}"),
            "quality": json.loads(row["quality_json"] or "{}"),
            "skin_budget": SKIN_BUDGET})

    def action_review_product(self, submission_id: int) -> None:
        """Модерація: approve публікує лімітований дроп, reject — з причиною."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Ревʼю продуктів — лише модерація.",
                               HTTPStatus.FORBIDDEN)
        decision = str(data.get("decision") or "")
        note = str(data.get("note") or "").strip()[:300]
        row = conn.execute(
            "SELECT * FROM product_submissions WHERE id = ?",
            (submission_id,)).fetchone()
        if row is None:
            conn.close()
            return self._error("Продукт не знайдено.", HTTPStatus.NOT_FOUND)
        if row["status"] not in ("in_review", "approved"):
            conn.close()
            return self._error(
                f"Продукт у стані {row['status']}: ревью недоступне.",
                HTTPStatus.BAD_REQUEST)
        if decision == "reject":
            if not note:
                conn.close()
                return self._error("Вкажіть причину відхилення.",
                                   HTTPStatus.BAD_REQUEST)
            with conn:
                conn.execute(
                    "UPDATE product_submissions SET status = 'rejected',"
                    " review_note = ?, updated_at = ? WHERE id = ?",
                    (note, now_iso(), submission_id))
            conn.close()
            if self._wants_json():
                self._send_json({"ok": True, "status": "rejected"})
            else:
                self._redirect("/brand/products")
            return
        if decision != "approve":
            conn.close()
            return self._error("decision: approve або reject.",
                               HTTPStatus.BAD_REQUEST)
        template = SLOT_TEMPLATES[row["slot"]]
        with immediate(conn):
            cursor = conn.execute(
                "INSERT INTO limited_editions (creator_id, field, value,"
                " title, edition_size, price_coins, royalty_percent,"
                " creator_type, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, 5, 'brand', ?)",
                (row["brand_id"], template["field"], template["value"],
                 row["title"], row["edition_size"], row["price_coins"],
                 now_iso()))
            edition_id = cursor.lastrowid
            conn.execute(
                "UPDATE product_submissions SET status = 'published',"
                " edition_id = ?, review_note = ?, updated_at = ?"
                " WHERE id = ?", (edition_id, note, now_iso(), submission_id))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "status": "published",
                             "edition_id": edition_id}, HTTPStatus.CREATED)
        else:
            self._redirect("/marketplace")

    def page_brand_products(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if viewer["is_admin"]:
                rows = conn.execute(
                    "SELECT p.*, u.username FROM product_submissions p"
                    " JOIN users u ON u.id = p.brand_id"
                    " ORDER BY p.id DESC LIMIT 50").fetchall()
            else:
                rows = conn.execute(
                    "SELECT p.*, u.username FROM product_submissions p"
                    " JOIN users u ON u.id = p.brand_id"
                    " WHERE p.brand_id = ? ORDER BY p.id DESC LIMIT 50",
                    (viewer["id"],)).fetchall()
        slot_options = "".join(
            f'<option value="{esc(key)}">{esc(t["label"])}'
            f' (фото: {t["min_photos"]}+ — {esc(", ".join(t["angles"]))})'
            f'</option>' for key, t in SLOT_TEMPLATES.items())
        cards = []
        for row in rows:
            quality = json.loads(row["quality_json"] or "{}")
            warnings = "".join(
                f'<li>{esc(w)}</li>' for w in quality.get("warnings", []))
            review = ""
            if viewer["is_admin"] and row["status"] == "in_review":
                review = f"""
                <form method="post" action="/brand/products/{row['id']}/review">
                  <input type="hidden" name="csrf_token"
                         value="{esc(viewer['csrf_token'])}">
                  <input type="text" name="note" maxlength="300"
                         placeholder="Нотатка модерації">
                  <button type="submit" name="decision" value="approve"
                          class="btn btn-primary">{self._p('Схвалити й опублікувати дроп')}</button>
                  <button type="submit" name="decision" value="reject"
                          class="btn btn-secondary">{self._p('Відхилити')}</button>
                </form>"""
            cards.append(f"""
            <div class="item-card">
              <strong>{esc(row['title'])}</strong>
              <span class="muted">@{esc(row['username'])} ·
                {esc(SLOT_TEMPLATES[row['slot']]['label'])} ·
                стан: {esc(row['status'])}</span>
              <span>Тираж {row['edition_size']} · {icon("coin", "icon coin-inline")} {row['price_coins']}</span>
              {f'<ul>{warnings}</ul>' if warnings else ''}
              {f'<p class="muted">{esc(row["review_note"])}</p>' if row['review_note'] else ''}
              {review}
            </div>""")
        content = f"""
        <h1>{self._p('3D-продукти бренду')}</h1>
        <section class="card">
          <p>Сфотографуйте реальний продукт із кількох ракурсів — Orysa
             посадить його на шаблон слота аватара як реалістичний 3D-скін
             лімітованим тиражем. Нейтральний фон, рівне світло, продукт
             займає 70–90% кадру, окремо — логотип крупним планом.
             Після модерації прав і якості дроп зʼявиться на маркетплейсі.</p>
          <form method="post" action="/brand/products"
                enctype="multipart/form-data" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <label>Назва продукту
              <input type="text" name="title" maxlength="100" required></label>
            <label>Слот посадки
              <select name="slot">{slot_options}</select></label>
            <label>Основний колір
              <input type="color" name="color" value="#22252a"></label>
            <label>Тираж (прозорий і незмінний)
              <input type="number" name="edition_size" value="100"
                     min="1" max="100000" required></label>
            <label>Ціна в монетах (тестовий режим)
              <input type="number" name="price_coins" value="100"
                     min="1" required></label>
            <label>Фото 1 <input type="file" name="photo1"
                   accept="image/png,image/jpeg,image/webp"></label>
            <label>Фото 2 <input type="file" name="photo2"
                   accept="image/png,image/jpeg,image/webp"></label>
            <label>Фото 3 <input type="file" name="photo3"
                   accept="image/png,image/jpeg,image/webp"></label>
            <label>Фото 4 <input type="file" name="photo4"
                   accept="image/png,image/jpeg,image/webp"></label>
            <label><input type="checkbox" name="rights_confirmed" value="1"
                   required> Підтверджую права на дизайн і товарний знак</label>
            <button type="submit" class="btn btn-primary">
              Подати продукт на 3D-скін</button>
          </form>
        </section>
        <h2>{self._p('Ваші продукти')}</h2>
        <div class="item-grid">{''.join(cards) or '<p class="muted">Поки порожньо.</p>'}</div>"""
        self._send_html(self._page("3D-продукти бренду", content, viewer))

    def _authenticity_code(self) -> str:
        return secrets.token_hex(8).upper()

    def action_rotate_authenticity(self, item_id: int) -> None:
        """Власник перевипускає код автентичності (старий перестає діяти)."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        item = conn.execute(
            "SELECT id FROM edition_items WHERE id = ? AND owner_id = ?",
            (item_id, user["id"])).fetchone()
        if item is None:
            conn.close()
            return self._error("Річ не знайдено.", HTTPStatus.NOT_FOUND)
        code = self._authenticity_code()
        with conn:
            conn.execute(
                "UPDATE edition_items SET authenticity_hash = ? WHERE id = ?",
                (_token_hash(code), item_id))
        conn.close()
        self._send_json({"ok": True, "authenticity_code": code,
                         "verify_url": f"/verify/item/{item_id}"})

    def page_verify_item(self, item_id: int) -> None:
        """Публічний реєстр: серія, власник, історія — антипідробка."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            item = conn.execute(
                "SELECT i.*, e.title, e.edition_size, e.minted,"
                " u.username AS owner_name, c.username AS creator_name,"
                " c.business_verified FROM edition_items i"
                " JOIN limited_editions e ON e.id = i.edition_id"
                " JOIN users u ON u.id = i.owner_id"
                " JOIN users c ON c.id = e.creator_id WHERE i.id = ?",
                (item_id,)).fetchone()
            if item is None:
                return self._error("Річ не знайдено.", HTTPStatus.NOT_FOUND)
            # Історія росте з кожним перепродажем безмежно: показуємо
            # найновіші 100 записів, порядок лишаємо хронологічним
            # (той самий прийом підзапиту, що й у DM/каналі спільноти).
            history = conn.execute(
                "SELECT * FROM (SELECT h.id, h.kind, h.price_coins,"
                " h.created_at, t.username AS to_name"
                " FROM ownership_history h"
                " JOIN users t ON t.id = h.to_user_id"
                " WHERE h.item_id = ? ORDER BY h.id DESC LIMIT 100)"
                " ORDER BY id ASC", (item_id,)).fetchall()
        rows = "".join(
            f'<li>{esc(h["kind"])} → @{esc(h["to_name"])} · '
            f'{icon("coin", "icon coin-inline")} {h["price_coins"]} · {esc(format_datetime(h["created_at"]))}</li>'
            for h in history)
        csrf = (f'<input type="hidden" name="csrf_token" '
                f'value="{esc(viewer["csrf_token"])}">' if viewer else "")
        content = f"""
        <h1>{esc(item['title'])}</h1>
        <section class="card">
          <p>Екземпляр <strong>#{item['serial']}/{item['edition_size']}</strong>
             · випущено {item['minted']} з {item['edition_size']} ·
             творець @{esc(item['creator_name'])}
             {'✓' if item['business_verified'] else ''} ·
             власник @{esc(item['owner_name'])}</p>
          <p class="muted">Тираж публічний і незмінний: підробити серійний
             номер неможливо, реєстр показує справжнього власника.</p>
          <h2>{self._p('Історія володіння')}</h2>
          <ul>{rows or '<li class="muted">Порожньо.</li>'}</ul>
          <form method="post" action="/verify/item/{item_id}" class="form">
            {csrf}
            <label>Код автентичності власника
              <input type="text" name="code" maxlength="32"
                     autocomplete="off"></label>
            <button type="submit" class="btn btn-primary">
              Перевірити код</button>
          </form>
        </section>"""
        self._send_html(self._page("Перевірка речі", content, viewer))

    def action_verify_item(self, item_id: int) -> None:
        data = self._read_body()
        code = str(data.get("code") or "").strip().upper()
        with connect(self.db_path) as conn:
            item = conn.execute(
                "SELECT authenticity_hash FROM edition_items WHERE id = ?",
                (item_id,)).fetchone()
        if item is None:
            return self._error("Річ не знайдено.", HTTPStatus.NOT_FOUND)
        genuine = bool(code and item["authenticity_hash"] and hmac.compare_digest(
            _token_hash(code), item["authenticity_hash"]))
        if self._wants_json():
            self._send_json({"ok": True, "genuine": genuine})
        else:
            verdict = (icon("check") + " Код справжній: річ належить власнику з реєстру."
                       if genuine else
                       icon("ban") + " Код не збігається з реєстром.")
            self._send_html(self._page(
                "Перевірка речі",
                f"<h1>{self._p('Перевірка автентичності')}</h1><p>{verdict}</p>"
                f'<p><a href="/verify/item/{item_id}">До реєстру речі</a></p>'))

    def _brand_stats(self, conn, brand_id: int) -> dict:
        editions = conn.execute(
            "SELECT e.*, (SELECT COUNT(*) FROM edition_items i"
            " WHERE i.edition_id = e.id) AS owners,"
            " (SELECT COUNT(*) FROM ownership_history h"
            "  JOIN edition_items i ON i.id = h.item_id"
            "  WHERE i.edition_id = e.id AND h.kind = 'resale')"
            "  AS resales"
            " FROM limited_editions e WHERE e.creator_id = ?"
            " ORDER BY e.id DESC", (brand_id,)).fetchall()
        revenue = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM coin_transactions"
            " WHERE user_id = ? AND reason IN"
            " ('edition_sale', 'edition_royalty')",
            (brand_id,)).fetchone()[0]
        wearing = 0
        for edition in editions:
            for row in conn.execute(
                    "SELECT u.avatar_config FROM edition_items i"
                    " JOIN users u ON u.id = i.owner_id"
                    " WHERE i.edition_id = ?", (edition["id"],)):
                config = avatar_config_of(row)
                if config.get(edition["field"]) == edition["value"]:
                    wearing += 1
        return {"editions": editions, "revenue_coins": revenue,
                "wearing_now": wearing}

    def page_brand_cabinet(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if not viewer["is_business"]:
                return self._error(
                    "Кабінет бренду — для бізнес-сторінок.",
                    HTTPStatus.FORBIDDEN)
            stats = self._brand_stats(conn, viewer["id"])
            submissions = conn.execute(
                "SELECT status, COUNT(*) AS c FROM product_submissions"
                " WHERE brand_id = ? GROUP BY status",
                (viewer["id"],)).fetchall()
            partner_keys = conn.execute(
                "SELECT id, name, key_prefix, scopes, last_used_at,"
                " expires_at, created_at FROM partner_keys"
                " WHERE user_id = ? AND revoked_at IS NULL"
                " ORDER BY id DESC", (viewer["id"],)).fetchall()
        cards = "".join(f"""
            <div class="item-card">
              <strong>{esc(e['title'])}</strong>
              <span>Тираж {e['minted']}/{e['edition_size']} ·
                власників {e['owners']} · перепродажів {e['resales']}</span>
              <span class="muted">{'Дроп: ' + esc(format_datetime(e['release_at'])) if e['release_at'] else 'Дроп відкрито'}</span>
              <form method="post" action="/brand/editions/{e['id']}/codes"
                    class="inline-form">
                <input type="hidden" name="csrf_token"
                       value="{esc(viewer['csrf_token'])}">
                <input type="number" name="count" value="10" min="1"
                       max="1000" aria-label="Кількість QR-кодів">
                <button type="submit" class="btn btn-secondary">
                  QR-коди для упаковки</button>
              </form>
            </div>""" for e in stats["editions"])
        scope_boxes = "".join(
            f'<label><input type="checkbox" name="scope_{sc}" value="1"'
            f'{" checked" if sc == "brand:catalog:read" else ""}> {sc}</label>'
            for sc in PARTNER_SCOPES)
        key_rows = "".join(f"""
            <li><strong>{esc(k['name'])}</strong> · <code>{esc(k['key_prefix'])}…</code>
              · {esc(k['scopes'])}
              · <span class="muted">останнє використання:
              {esc(k['last_used_at'] or 'ще не було')}</span>
              <form method="post" action="/brand/partner-keys/{k['id']}/revoke"
                    class="inline-form">
                <input type="hidden" name="csrf_token"
                       value="{esc(viewer['csrf_token'])}">
                <button type="submit" class="btn btn-secondary">Відкликати</button>
              </form></li>""" for k in partner_keys)
        keys_section = f"""
        <section class="card">
          <h2>{self._p('Партнерські ключі API (фаза 3)')}</h2>
          <p class="muted">Ключ бачить лише каталог і аналітику вашого
             бренду в межах обраних скоупів. Доступу до повідомлень,
             підписників і даних неповнолітніх ключі не дають.
             Секрет показується один раз при створенні; у базі — лише хеш.</p>
          <ul>{key_rows or '<li class="muted">Ключів ще немає.</li>'}</ul>
          <form method="post" action="/brand/partner-keys" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <label>Назва ключа
              <input type="text" name="name" maxlength="60" required></label>
            <fieldset><legend>Скоупи</legend>{scope_boxes}</fieldset>
            <button type="submit" class="btn btn-primary">Створити ключ</button>
          </form>
        </section>"""
        content = f"""
        <h1>{icon('building')} {self._p('Кабінет бренду')}</h1>
        <section class="card">
          <p>Дохід із дропів і роялті (тестові монети):
             <strong>{icon("coin", "icon coin-inline")} {stats['revenue_coins']}</strong> ·
             речей зараз носять на аватарах:
             <strong>{stats['wearing_now']}</strong></p>
          <p class="muted">3D-продукти за станами:
             {esc(', '.join(f"{r['status']}: {r['c']}" for r in submissions) or 'ще немає')}</p>
          <p><a class="btn btn-primary" href="/brand/products">
               3D-продукти</a>
             <a class="btn btn-secondary" href="/brand/report.json">
               Експорт кейс-звіту (JSON)</a>
             <a class="btn btn-secondary" href="/registry">
               Публічний реєстр тиражів</a></p>
        </section>
        {keys_section}
        <h2>{self._p('Ваші дропи')}</h2>
        <div class="item-grid">{cards or '<p class="muted">Дропів ще немає.</p>'}</div>"""
        self._send_html(self._page("Кабінет бренду", content, viewer))

    def action_create_partner_key(self) -> None:
        """Ключ створює лише вебсесія дорослого власника бренду;
        секрет (ory_pk_live_…) показується один раз, у базі — хеш."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if (self.headers.get("Authorization") or "").startswith("Bearer "):
            conn.close()
            return self._error(
                "Партнерські ключі створюють лише з вебсесії бренду.",
                HTTPStatus.FORBIDDEN)
        if not user["is_business"] or user["age_band"] != "18+":
            conn.close()
            return self._error("Кабінет бренду — для дорослих бізнес-сторінок.",
                               HTTPStatus.FORBIDDEN)
        name = str(data.get("name") or "").strip()[:60]
        raw_scopes = data.get("scopes") or ""
        if isinstance(raw_scopes, str):
            scopes = [sc.strip() for sc in raw_scopes.split(",")]
        else:
            scopes = [str(sc).strip() for sc in raw_scopes]
        # Вебформа: по одному checkbox на скоуп (parse_qs тримає
        # лише перше значення повторюваного імені поля).
        scopes += [sc for sc in PARTNER_SCOPES
                   if str(data.get(f"scope_{sc}") or "") in ("1", "on")]
        scopes = [sc for sc in dict.fromkeys(scopes) if sc in PARTNER_SCOPES]
        if not name or not scopes:
            conn.close()
            return self._error("Назва ключа й хоча б один скоуп зі списку.",
                               HTTPStatus.BAD_REQUEST)
        count = conn.execute(
            "SELECT COUNT(*) FROM partner_keys WHERE user_id = ?"
            " AND revoked_at IS NULL", (user["id"],)).fetchone()[0]
        if count >= 5:
            conn.close()
            return self._error("Максимум 5 активних партнерських ключів.",
                               HTTPStatus.BAD_REQUEST)
        secret = "ory_pk_live_" + secrets.token_urlsafe(32)
        expires = (datetime.now(timezone.utc)
                   + timedelta(days=365)).isoformat(timespec="seconds")
        with conn:
            cursor = conn.execute(
                "INSERT INTO partner_keys (user_id, name, key_hash,"
                " key_prefix, scopes, expires_at, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user["id"], name, _token_hash(secret), secret[:18],
                 ",".join(scopes), expires, now_iso()))
        key_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": key_id, "key": secret,
                             "scopes": scopes, "expires_at": expires},
                            HTTPStatus.CREATED)
        else:
            self._send_html(self._page(
                "Партнерський ключ",
                f"<h1>{icon('key')} {self._p('Партнерський ключ створено')}</h1>"
                "<section class=\"card\">"
                "<p>Збережіть ключ зараз — він більше не показується:</p>"
                f"<p><code>{esc(secret)}</code></p>"
                f"<p class=\"muted\">Скоупи: {esc(', '.join(scopes))}</p>"
                "<p><a class=\"btn btn-primary\" href=\"/brand\">"
                "До кабінету бренду</a></p></section>", user))

    def action_revoke_partner_key(self, key_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        with conn:
            cursor = conn.execute(
                "UPDATE partner_keys SET revoked_at = ?"
                " WHERE id = ? AND user_id = ? AND revoked_at IS NULL",
                (now_iso(), key_id, user["id"]))
        conn.close()
        if cursor.rowcount != 1:
            return self._error("Ключ не знайдено.", HTTPStatus.NOT_FOUND)
        if self._wants_json():
            self._send_json({"ok": True, "revoked": True})
        else:
            self._redirect("/brand")

    def api_brand_report(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None or not viewer["is_business"]:
                return self._error("Кабінет бренду — для бізнес-сторінок.",
                                   HTTPStatus.FORBIDDEN)
            stats = self._brand_stats(conn, viewer["id"])
        self._send_json({
            "ok": True, "brand": viewer["business_name"],
            "revenue_coins": stats["revenue_coins"],
            "wearing_now": stats["wearing_now"],
            "editions": [{
                "id": e["id"], "title": e["title"],
                "edition_size": e["edition_size"], "minted": e["minted"],
                "owners": e["owners"], "resales": e["resales"],
                "price_coins": e["price_coins"],
                "release_at": e["release_at"],
            } for e in stats["editions"]],
            "note": "Тестовий режим: монети зароблені, не реальні гроші."})

    def page_registry(self) -> None:
        """Публічний реєстр тиражів і власників (прозорість)."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            editions = conn.execute(
                "SELECT e.*, u.username, u.business_name,"
                " u.business_verified FROM limited_editions e"
                " JOIN users u ON u.id = e.creator_id"
                " ORDER BY e.id DESC LIMIT 100").fetchall()
        rows = "".join(
            f"<tr><td>{esc(e['title'])}</td>"
            f"<td>@{esc(e['username'])}"
            f"{' ✓' if e['business_verified'] else ''}</td>"
            f"<td>{e['minted']}/{e['edition_size']}</td>"
            f"<td>{esc(format_datetime(e['release_at'])) if e['release_at'] else 'відкрито'}</td></tr>"
            for e in editions)
        content = f"""
        <h1>{icon('doc')} {self._p('Реєстр тиражів')}</h1>
        <section class="card">
          <p>Кожен тираж публічний і незмінний. Власника й історію
             екземпляра перевіряйте за кодом автентичності на сторінці
             речі (/verify/item/&lt;id&gt;).</p>
          <table><thead><tr><th>Річ</th><th>Творець</th>
          <th>Випущено/тираж</th><th>Дроп</th></tr></thead>
          <tbody>{rows or '<tr><td colspan="4">Порожньо.</td></tr>'}</tbody>
          </table>
        </section>"""
        self._send_html(self._page("Реєстр тиражів", content, viewer))

    def action_generate_codes(self, edition_id: int) -> None:
        """QR/NFC-коди в упаковку фізичного продукту (phygital)."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        edition = conn.execute(
            "SELECT * FROM limited_editions WHERE id = ?"
            " AND creator_id = ?", (edition_id, user["id"])).fetchone()
        if edition is None:
            conn.close()
            return self._error("Видання не знайдено.",
                               HTTPStatus.NOT_FOUND)
        try:
            count = int(data.get("count") or 10)
        except (TypeError, ValueError):
            count = 0
        if not 1 <= count <= 1000:
            conn.close()
            return self._error("Кількість кодів: 1–1000.",
                               HTTPStatus.BAD_REQUEST)
        codes = ["ORYSA-" + secrets.token_hex(6).upper()
                 for _ in range(count)]
        try:
            with immediate(conn):
                fresh = conn.execute(
                    "SELECT minted, edition_size FROM limited_editions"
                    " WHERE id = ?", (edition_id,)).fetchone()
                active_codes = conn.execute(
                    "SELECT COUNT(*) FROM phygital_codes"
                    " WHERE edition_id = ? AND redeemed_by IS NULL",
                    (edition_id,)).fetchone()[0]
                if (fresh["minted"] + active_codes + count
                        > fresh["edition_size"]):
                    raise _RaceLost
                conn.executemany(
                    "INSERT INTO phygital_codes (edition_id, code_hash,"
                    " created_at) VALUES (?, ?, ?)",
                    [(edition_id, _token_hash(code), now_iso())
                     for code in codes])
        except _RaceLost:
            conn.close()
            return self._error(
                "Кодів не може бути більше, ніж залишок тиражу.",
                HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "codes": codes},
                            HTTPStatus.CREATED)
        else:
            items = "".join(f"<li><code>{esc(c)}</code></li>"
                            for c in codes)
            self._send_html(self._page(
                "QR-коди",
                f"<h1>{self._p('QR-коди для упаковки')}</h1><section class=\"card\">"
                "<p>Кожен код один раз відкриває скін покупцю фізичного"
                " продукту. Коди показуються лише зараз:</p>"
                f"<ul>{items}</ul></section>", user))

    def action_redeem_phygital(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        code = str(data.get("code") or "").strip().upper()
        row = conn.execute(
            "SELECT c.*, e.field, e.value, e.creator_id"
            " FROM phygital_codes c"
            " JOIN limited_editions e ON e.id = c.edition_id"
            " WHERE c.code_hash = ?", (_token_hash(code),)).fetchone()
        if row is None or row["redeemed_by"] is not None:
            conn.close()
            return self._error("Код недійсний або вже використаний.",
                               HTTPStatus.BAD_REQUEST)
        if row["creator_id"] == user["id"]:
            conn.close()
            return self._error("Творець не може погасити власний код.",
                               HTTPStatus.BAD_REQUEST)
        try:
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE phygital_codes SET redeemed_by = ?,"
                    " redeemed_at = ? WHERE id = ?"
                    " AND redeemed_by IS NULL",
                    (user["id"], now_iso(), row["id"]))
                if cursor.rowcount != 1:
                    raise _RaceLost
                cursor = conn.execute(
                    "UPDATE limited_editions SET minted = minted + 1"
                    " WHERE id = ? AND minted < edition_size",
                    (row["edition_id"],))
                if cursor.rowcount != 1:
                    raise _RaceLost
                serial = conn.execute(
                    "SELECT minted FROM limited_editions WHERE id = ?",
                    (row["edition_id"],)).fetchone()[0]
                authenticity_code = self._authenticity_code()
                cursor = conn.execute(
                    "INSERT INTO edition_items (edition_id, serial,"
                    " owner_id, price_paid, acquired_at, authenticity_hash)"
                    " VALUES (?, ?, ?, 0, ?, ?)",
                    (row["edition_id"], serial, user["id"], now_iso(),
                     _token_hash(authenticity_code)))
                item_id = cursor.lastrowid
                conn.execute(
                    "INSERT INTO ownership_history (item_id, from_user_id,"
                    " to_user_id, price_coins, kind, created_at)"
                    " VALUES (?, ?, ?, 0, 'mint', ?)",
                    (item_id, row["creator_id"], user["id"], now_iso()))
                grant_items(conn, user["id"],
                            [(row["field"], row["value"])], "phygital")
        except _RaceLost:
            conn.close()
            return self._error("Код уже використано або тираж вичерпано.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "item_id": item_id,
                             "serial": serial,
                             "authenticity_code": authenticity_code},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/marketplace")

    # -- UGC-дизайнери (№58) -------------------------------------------------
    # Дизайнер 18+ подає річ із підтвердженням прав; публікація лише
    # після модерації каталогу. Частка дизайнера 80% + роялті з
    # перепродажу; самовикуп і платний буст заборонені правилами ринку.

    def page_designer(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            submissions = conn.execute(
                "SELECT * FROM ugc_submissions WHERE designer_id = ?"
                " ORDER BY id DESC LIMIT 30", (viewer["id"],)).fetchall()
            earnings = conn.execute(
                "SELECT COALESCE(SUM(amount), 0) AS total"
                " FROM coin_transactions WHERE user_id = ?"
                " AND reason IN ('edition_sale', 'resale_royalty')",
                (viewer["id"],)).fetchone()["total"]
            pending = []
            if viewer["is_admin"]:
                pending = conn.execute(
                    "SELECT s.*, u.username FROM ugc_submissions s"
                    " JOIN users u ON u.id = s.designer_id"
                    " WHERE s.status = 'pending' ORDER BY s.id LIMIT 50"
                ).fetchall()
        adult = viewer["age_band"] == "18+" and not viewer["is_ai"]
        field_options = "".join(
            f'<option value="{esc(field)}">{esc(field)}</option>'
            for field in ITEM_RARITY)
        value_options = "".join(
            f'<option value="{esc(value)}">{esc(field)}: {esc(value)}'
            f' ({esc(rarity)})</option>'
            for field, values in ITEM_RARITY.items()
            for value, rarity in values.items())
        status_labels = {"pending": "на модерації", "approved": "опубліковано",
                         "rejected": "відхилено"}
        my_items = "".join(
            f'<li><strong>{esc(s["title"])}</strong> · '
            f'{esc(s["field"])}/{esc(s["value"])} · тираж '
            f'{s["edition_size"]} · {icon("coin", "icon coin-inline")} {s["price_coins"]} · '
            f'{status_labels.get(s["status"], s["status"])}'
            + (f' · {esc(s["review_note"])}' if s["review_note"] else "")
            + "</li>" for s in submissions) \
            or '<li class="muted">Ще немає поданих речей.</li>'
        review_html = ""
        if viewer["is_admin"]:
            review_items = "".join(
                f'<li><strong>{esc(s["title"])}</strong> від '
                f'@{esc(s["username"])} · {esc(s["field"])}/'
                f'{esc(s["value"])} · тираж {s["edition_size"]} · '
                f'{icon("coin", "icon coin-inline")} {s["price_coins"]}'
                f'<form method="post" class="inline-form" '
                f'action="/designer/review/{s["id"]}/approve">'
                f'<input type="hidden" name="csrf_token" '
                f'value="{esc(viewer["csrf_token"])}">'
                f'<button type="submit" class="btn btn-primary">'
                f'Опублікувати</button></form>'
                f'<form method="post" class="inline-form" '
                f'action="/designer/review/{s["id"]}/reject">'
                f'<input type="hidden" name="csrf_token" '
                f'value="{esc(viewer["csrf_token"])}">'
                f'<input type="text" name="note" maxlength="200" '
                f'placeholder="Причина">'
                f'<button type="submit" class="btn btn-secondary">'
                f'Відхилити</button></form></li>' for s in pending) \
                or '<li class="muted">Черга порожня.</li>'
            review_html = f"""
        <section class="card">
          <h2>{self._p('Модерація каталогу UGC')}</h2>
          <ul>{review_items}</ul>
        </section>"""
        form_html = f"""
          <form method="post" action="/designer/submit" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <label>Назва речі <input type="text" name="title"
                   maxlength="100" required></label>
            <label>Слот <select name="field">{field_options}</select></label>
            <label>Модель <select name="value">{value_options}</select></label>
            <label>Тираж <input type="number" name="edition_size"
                   min="1" max="100000" value="100" required></label>
            <label>Ціна, монет <input type="number" name="price_coins"
                   min="1" max="10000000" value="100" required></label>
            <label>Роялті з перепродажу, %
              <input type="number" name="royalty_percent" min="0" max="30"
                     value="5"></label>
            <label class="checkbox-row">
              <input type="checkbox" name="rights_confirmed" value="1"
                     required>
              Це моя власна робота; я не копіюю чужі бренди й дизайни</label>
            <button type="submit" class="btn btn-primary">
              Подати на модерацію</button>
          </form>""" if adult else (
            '<p class="muted">Дизайнером речей можна стати з 18 років.</p>')
        content = f"""
        <h1>{self._p('Студія дизайнера')}</h1>
        <section class="card">
          <p>Ваші речі носять аватари всієї мережі. Ви отримуєте
             <strong>80% з кожного продажу</strong> і роялті з кожного
             перепродажу. Тираж прозорий і незмінний, самовикуп і платне
             просування заборонені. Публікація — після модерації каталогу:
             перевіряємо права, копії брендів і якість.</p>
          <p>Зароблено на речах: <strong>{icon("coin", "icon coin-inline")} {earnings}</strong></p>
          {form_html}
        </section>
        <section class="card">
          <h2>{self._p('Мої речі')}</h2>
          <ul>{my_items}</ul>
        </section>
        {review_html}"""
        self._send_html(self._page("Студія дизайнера", content, viewer))

    def action_designer_submit(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        field = str(data.get("field") or "")
        value = str(data.get("value") or "")
        title = str(data.get("title") or "").strip()[:100]
        try:
            edition_size = int(data.get("edition_size"))
            price = int(data.get("price_coins"))
            royalty = int(data.get("royalty_percent") or 5)
        except (TypeError, ValueError):
            conn.close()
            return self._error("Некоректні параметри речі.",
                               HTTPStatus.BAD_REQUEST)
        if data.get("rights_confirmed") != "1":
            conn.close()
            return self._error(
                "Підтвердьте, що це ваша власна робота.",
                HTTPStatus.BAD_REQUEST)
        if (field not in ITEM_RARITY or value not in ITEM_RARITY[field]
                or not title or not 1 <= edition_size <= 100000
                or not 1 <= price <= 10_000_000
                or not 0 <= royalty <= 30):
            conn.close()
            return self._error("Некоректні параметри речі.",
                               HTTPStatus.BAD_REQUEST)
        if moderation.classify_text(title)["action"] == "hold":
            conn.close()
            return self._error("Назва речі неприйнятна.",
                               HTTPStatus.BAD_REQUEST)
        design_hash = hashlib.sha256(
            f"{field}|{value}|{title.lower()}".encode()).hexdigest()
        copy = conn.execute(
            "SELECT designer_id FROM ugc_submissions"
            " WHERE design_hash = ? AND status IN ('pending', 'approved')"
            " AND designer_id <> ?", (design_hash, user["id"])).fetchone()
        if copy is not None:
            conn.close()
            return self._error(
                "Така річ уже подана іншим дизайнером.",
                HTTPStatus.CONFLICT)
        with conn:
            conn.execute(
                "INSERT INTO ugc_submissions (designer_id, field, value,"
                " title, edition_size, price_coins, royalty_percent,"
                " rights_confirmed, design_hash, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)",
                (user["id"], field, value, title, edition_size, price,
                 royalty, design_hash, now_iso()))
        conn.close()
        self._redirect("/designer")

    def action_designer_review(self, submission_id: int,
                               decision: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Лише модератори каталогу.",
                               HTTPStatus.FORBIDDEN)
        submission = conn.execute(
            "SELECT * FROM ugc_submissions WHERE id = ?"
            " AND status = 'pending'", (submission_id,)).fetchone()
        if submission is None:
            conn.close()
            return self._error("Заявку не знайдено.", HTTPStatus.NOT_FOUND)
        note = str(data.get("note") or "").strip()[:200]
        with conn:
            if decision == "approve":
                cursor = conn.execute(
                    "INSERT INTO limited_editions (creator_id, field,"
                    " value, title, edition_size, price_coins,"
                    " royalty_percent, creator_type, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, 'ugc', ?)",
                    (submission["designer_id"], submission["field"],
                     submission["value"], submission["title"],
                     submission["edition_size"],
                     submission["price_coins"],
                     submission["royalty_percent"], now_iso()))
                conn.execute(
                    "UPDATE ugc_submissions SET status = 'approved',"
                    " edition_id = ?, review_note = ? WHERE id = ?",
                    (cursor.lastrowid, note, submission_id))
            else:
                conn.execute(
                    "UPDATE ugc_submissions SET status = 'rejected',"
                    " review_note = ? WHERE id = ?",
                    (note or "Не пройшла модерацію каталогу.",
                     submission_id))
        conn.close()
        self._redirect("/designer")

    def page_marketplace(self) -> None:
        cat = (self.query.get("cat", ["all"])[0] or "all").strip().lower()
        if cat not in dict(MARKET_CATEGORIES):
            cat = "all"
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            my_offers = []
            if viewer is not None and viewer["age_band"] == "18+":
                self._expire_offers(conn)
                my_offers = conn.execute(
                    "SELECT o.*, e.title, l.seller_id,"
                    " l.price_coins AS listing_price,"
                    " bu.username AS buyer_name,"
                    " su.username AS seller_name"
                    " FROM marketplace_offers o"
                    " JOIN marketplace_listings l ON l.id = o.listing_id"
                    " JOIN edition_items i ON i.id = l.item_id"
                    " JOIN limited_editions e ON e.id = i.edition_id"
                    " JOIN users bu ON bu.id = o.buyer_id"
                    " JOIN users su ON su.id = l.seller_id"
                    " WHERE (o.buyer_id = ? OR l.seller_id = ?)"
                    " AND o.status IN ('pending', 'countered')"
                    " ORDER BY o.id DESC LIMIT 30",
                    (viewer["id"], viewer["id"])).fetchall()
            editions = conn.execute(
                "SELECT e.*, u.username, u.business_name,"
                " u.business_verified,"
                " (SELECT COUNT(*) FROM drop_waitlist w"
                "  WHERE w.edition_id = e.id) AS waitlist_count,"
                " EXISTS(SELECT 1 FROM drop_waitlist w"
                "  WHERE w.edition_id = e.id AND w.user_id = ?) AS waitlisted,"
                " EXISTS(SELECT 1 FROM edition_watchlist w"
                "  WHERE w.edition_id = e.id AND w.user_id = ?) AS watched,"
                " (SELECT COUNT(*) FROM ownership_history h"
                "  JOIN edition_items i ON i.id = h.item_id"
                "  WHERE i.edition_id = e.id AND h.price_coins > 0)"
                "  AS deals,"
                " (SELECT h.price_coins FROM ownership_history h"
                "  JOIN edition_items i ON i.id = h.item_id"
                "  WHERE i.edition_id = e.id AND h.price_coins > 0"
                "  ORDER BY h.id DESC LIMIT 1) AS last_price"
                " FROM limited_editions e"
                " JOIN users u ON u.id = e.creator_id"
                " ORDER BY e.id DESC LIMIT 50",
                (viewer["id"] if viewer else 0,
                 viewer["id"] if viewer else 0)).fetchall()
            listings = conn.execute(
                "SELECT l.*, e.title, e.field, e.value, i.serial, e.edition_size,"
                " u.username AS seller_name FROM marketplace_listings l"
                " JOIN edition_items i ON i.id = l.item_id"
                " JOIN limited_editions e ON e.id = i.edition_id"
                " JOIN users u ON u.id = l.seller_id"
                " WHERE l.status = 'active' ORDER BY l.id DESC LIMIT 50"
            ).fetchall()
        def _in_cat(field: str, value: str) -> bool:
            if cat == "all":
                return True
            if cat == "exclusive":
                return ITEM_RARITY.get(field, {}).get(value) in (
                    "legendary", "mythic")
            return market_category(field) == cat
        editions = [e for e in editions if _in_cat(e["field"], e["value"])]
        listings = [l for l in listings if _in_cat(l["field"], "")]
        cat_icons = {"items": "shirt", "rooms": "home",
                     "pets": "paw", "cars": "car"}
        edition_cards = "".join(
            f'<div class="item-card market-card" data-piece="{esc(e["value"])}"><div class="item-stage market-stage stage-v{sum(e["title"].encode()) % 4}" aria-hidden="true">'
            f'{icon(cat_icons.get(market_category(e["field"]), "sparkles"), "icon item-icon")}'
            f'<span class="rarity-tag rarity-{ITEM_RARITY.get(e["field"], {}).get(e["value"], "common")}">{esc(RARITY_LABELS.get(ITEM_RARITY.get(e["field"], {}).get(e["value"], "common"), ""))}</span></div>'
            f'<strong>{esc(e["title"])}</strong>'
            f'<span class="muted market-meta">від @{esc(e["username"])}'
            f'{" ✓" if e["business_verified"] else ""}</span>'
            f'<span class="muted market-meta">Тираж {e["minted"]}/{e["edition_size"]}'
            f' · роялті {e["royalty_percent"]}%</span>'
            f'<span class="market-price">{icon("coin", "icon")} {e["price_coins"]} <span class="muted">{coins_usd(e["price_coins"])}</span></span>'
            + (f'<span class="muted market-meta">Угод: {e["deals"]} · остання ціна {e["last_price"]}</span>'
               if e["deals"] else '')
            + (f'<form class="market-buy" method="post" action="/marketplace/editions/'
               f'{e["id"]}/buy"><input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<input type="hidden" name="idem" '
               f'value="{secrets.token_urlsafe(12)}">'
               f'<button type="submit" class="btn btn-primary">'
               f'Купити</button></form>'
               if viewer is not None and e["minted"] < e["edition_size"]
               else '<span class="muted">Тираж вичерпано</span>'
               if e["minted"] >= e["edition_size"] else "")
            + (f'<form class="market-waitlist" method="post" '
               f'action="/marketplace/editions/{e["id"]}/waitlist">'
               f'<input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<button type="submit" class="btn btn-secondary" '
               f'aria-pressed="{"true" if e["waitlisted"] else "false"}">'
               f'{"Ви у списку" if e["waitlisted"] else "Нагадати про дроп"}'
               f' · {e["waitlist_count"]}</button></form>'
               if viewer is not None else "")
            + (f'<form class="market-waitlist" method="post" '
               f'action="/marketplace/editions/{e["id"]}/watch">'
               f'<input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<button type="submit" class="btn btn-secondary" '
               f'aria-pressed="{"true" if e["watched"] else "false"}">'
               f'{"Стежите за річчю" if e["watched"] else "Стежити за річчю"}'
               f'</button></form>'
               if viewer is not None else "")
            + "</div>" for e in editions)
        listing_cards = "".join(
            f'<div class="item-card market-card" data-piece="{esc(l["value"])}"><div class="item-stage market-stage stage-v{sum(l["title"].encode()) % 4}" aria-hidden="true">'
            f'{icon(cat_icons.get(market_category(l["field"]), "hanger"), "icon item-icon")}'
            f'<span class="rarity-tag rarity-{ITEM_RARITY.get(l["field"], {}).get(l["value"], "common")}">{esc(RARITY_LABELS.get(ITEM_RARITY.get(l["field"], {}).get(l["value"], "common"), ""))}</span></div>'
            f'<strong>{esc(l["title"])}</strong>'
            f'<span class="muted market-meta">#{l["serial"]}/'
            f'{l["edition_size"]} · @{esc(l["seller_name"])}</span>'
            f'<span class="market-price">{icon("coin", "icon")} {l["price_coins"]} <span class="muted">{coins_usd(l["price_coins"])}</span></span>'
            + (f'<form class="market-buy" method="post" action="/marketplace/listings/'
               f'{l["id"]}/buy"><input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<button type="submit" class="btn btn-primary">Купити</button></form>'
               if viewer is not None else "")
            + (f'<form class="market-offer" method="post" '
               f'action="/marketplace/listings/{l["id"]}/offer">'
               f'<input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<label class="visually-hidden" for="offer-{l["id"]}">'
               f'Ваша ціна, монет</label>'
               f'<input id="offer-{l["id"]}" type="number" '
               f'name="price_coins" min="{(l["price_coins"] + 1) // 2}" '
               f'max="{l["price_coins"] - 1}" required '
               f'placeholder="Ваша ціна">'
               f'<button type="submit" class="btn btn-secondary">'
               f'Запропонувати</button></form>'
               if viewer is not None and viewer["age_band"] == "18+"
               and l["seller_id"] != viewer["id"] else "")
            + (f'<form class="market-buy" method="post" '
               f'action="/marketplace/listings/{l["id"]}/cancel">'
               f'<input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<button type="submit" class="btn btn-secondary">'
               f'Скасувати продаж</button></form>'
               if viewer is not None
               and l["seller_id"] == viewer["id"] else "")
            + "</div>"
            for l in listings)
        empty_state = (
            '<section class="card empty empty-state">'
            f'<span class="empty-ring" aria-hidden="true">{icon("ring", "icon empty-icon")}</span>'
            '<p>Перші лімітовані речі ще в дорозі.</p>'
            '<p class="muted">Загляньте до магазину — там уже є образи.</p>'
            '<p><a class="btn btn-primary" href="/shop">До магазину</a></p>'
            '</section>')
        offers_section = ""
        if my_offers:
            rows = []
            for o in my_offers:
                csrf = esc(viewer["csrf_token"])
                mine = o["buyer_id"] == viewer["id"]
                who = (f'від @{esc(o["buyer_name"])}' if not mine
                       else f'продавцеві @{esc(o["seller_name"])}')
                price_line = f'{o["price_coins"]} монет'
                if o["status"] == "countered":
                    price_line += (f' · зустрічна {o["counter_price"]} монет')
                actions = ""
                if not mine and o["status"] == "pending":
                    actions = (
                        f'<form method="post" action="/marketplace/offers/'
                        f'{o["id"]}/accept"><input type="hidden" '
                        f'name="csrf_token" value="{csrf}">'
                        f'<button type="submit" class="btn btn-primary">'
                        f'Прийняти</button></form>'
                        f'<form method="post" action="/marketplace/offers/'
                        f'{o["id"]}/counter"><input type="hidden" '
                        f'name="csrf_token" value="{csrf}">'
                        f'<input type="number" name="price_coins" '
                        f'min="{o["price_coins"] + 1}" '
                        f'max="{o["listing_price"] - 1}" required '
                        f'placeholder="Зустрічна ціна" '
                        f'aria-label="Зустрічна ціна, монет">'
                        f'<button type="submit" class="btn btn-secondary">'
                        f'Зустрічна</button></form>'
                        f'<form method="post" action="/marketplace/offers/'
                        f'{o["id"]}/decline"><input type="hidden" '
                        f'name="csrf_token" value="{csrf}">'
                        f'<button type="submit" class="btn btn-secondary">'
                        f'Відхилити</button></form>')
                elif mine and o["status"] == "countered":
                    actions = (
                        f'<form method="post" action="/marketplace/offers/'
                        f'{o["id"]}/accept"><input type="hidden" '
                        f'name="csrf_token" value="{csrf}">'
                        f'<button type="submit" class="btn btn-primary">'
                        f'Прийняти зустрічну</button></form>'
                        f'<form method="post" action="/marketplace/offers/'
                        f'{o["id"]}/decline"><input type="hidden" '
                        f'name="csrf_token" value="{csrf}">'
                        f'<button type="submit" class="btn btn-secondary">'
                        f'Відхилити</button></form>')
                elif mine:
                    actions = (
                        f'<form method="post" action="/marketplace/offers/'
                        f'{o["id"]}/withdraw"><input type="hidden" '
                        f'name="csrf_token" value="{csrf}">'
                        f'<button type="submit" class="btn btn-secondary">'
                        f'Скасувати пропозицію</button></form>')
                rows.append(
                    f'<li class="offer-row"><div>'
                    f'<strong>{esc(o["title"])}</strong> '
                    f'<span class="muted">{who} · {price_line} · '
                    f'ціна лістингу {o["listing_price"]}</span></div>'
                    f'<div class="offer-actions">{actions}</div></li>')
            offers_section = (
                '<section class="card"><h2>Пропозиції ціни</h2>'
                '<p class="muted">Монети пропозиції заморожені в ескроу '
                'до рішення; відхилення, скасування або 72 години без '
                'відповіді повертають їх повністю.</p>'
                f'<ul class="offer-list">{"".join(rows)}</ul></section>')
        basic_cards = "".join(
            f'<div class="item-card basic3d-card">'
            f'<div class="item-stage basic3d-stage">'
            f'<canvas class="basic3d-canvas" width="480" height="480" '
            f'data-item-3d="{esc(json.dumps({"src": "/static/models/" + fname, "color": color, "rim": rim, "accent": BASIC_3D_FINISH[_key][0], "finish": BASIC_3D_FINISH[_key][1]}))}" '
            f'role="img" aria-label="{esc(self._p(label))} — 3D"></canvas>'
            f'<span class="rarity-tag rarity-common">'
            f'{self._p("3D-форма · базова · для всіх")}</span></div>'
            f'<strong>{esc(self._p(label))}</strong>'
            f'<span class="muted market-meta">'
            f'{self._p("Покрути пальцем · рідкісні версії — за активність")}'
            f'</span></div>'
            for _key, label, item_cat, fname, color, rim in BASIC_3D_ITEMS
            if cat in ("all", item_cat))
        basic_section = (
            f'<h2>{self._p("Базові 3D-речі")}</h2>'
            f'<div class="item-grid basic3d-grid">{basic_cards}</div>'
            if basic_cards else "")
        brand_cards = "".join(
            f'<div class="item-card basic3d-card">'
            f'<div class="item-stage basic3d-stage">'
            f'<canvas class="basic3d-canvas" width="480" height="480" '
            f'data-item-3d="{esc(json.dumps({"src": "/static/models/" + fname, "textured": True}))}" '
            f'role="img" aria-label="{esc(self._p(label))} — 3D"></canvas>'
            f'<span class="rarity-tag rarity-rare">'
            f'{self._p("3D-форма · марка Orysa · справжні текстури")}</span></div>'
            f'<strong>{esc(self._p(label))}</strong>'
            f'<span class="muted market-meta">'
            f'{self._p("Покрути пальцем · у гардеробі — 3D-вітрина")}'
            f'</span></div>'
            for _key, label, fname in BRAND_3D_ITEMS
            if cat in ("all", "items"))
        brand_section = (
            f'<h2>{self._p("3D-речі марки Orysa")}</h2>'
            f'<div class="item-grid basic3d-grid">{brand_cards}</div>'
            if brand_cards else "")
        content = f"""
        <div class="screen-head"><h1>{self._p('Маркетплейс')}</h1></div>
        <p class="muted screen-sub">{self._p('Лімітовані речі брендів із номером екземпляра. Тираж і роялті прозорі.')}
          <a href="/pricing">{self._p('Як це працює')}</a></p>
        <nav class="world-tabs market-tabs" aria-label="{self._p('Маркетплейс')}">
          {''.join(f'<a class="chip{" chip-active" if key == cat else ""}"{" aria-current='page'" if key == cat else ""} href="/marketplace?cat={key}">{self._p(label)}</a>' for key, label in MARKET_CATEGORIES)}
        </nav>
        {basic_section}
        {brand_section}
        {f'<h2>{self._p("Лімітовані видання")}</h2>'
          f'<div class="item-grid">{edition_cards}</div>'
         if edition_cards else empty_state}
        {f'<h2>{self._p("Перепродаж")}</h2>'
          f'<div class="item-grid">{listing_cards}</div>'
         if listing_cards else ''}
        {offers_section}
        <details class="card rules-card">
          <summary>{self._p('Комісії та правила')}</summary>
          <p class="muted">Тестовий режим: лише зароблені монети.
             Комісії: первинні дропи брендів 15%, UGC 20%; перепродаж —
             5% Orysa + роялті творцю за умовами видання. Ліміт на руки й
             період охолодження перепродажу захищають від спекуляцій;
             аукціонів, таймерів тиску й графіків зростання ціни немає.</p>
        </details>"""
        self._send_html(self._page("Маркетплейс", content, viewer))

    def page_pricing(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            plus_active = False
            balance = 0
            if viewer is not None:
                plus_active = conn.execute(
                    "SELECT 1 FROM subscriptions WHERE user_id = ?"
                    " AND status = 'active' AND renews_at > ?",
                    (viewer["id"], now_iso())).fetchone() is not None
                balance = coin_balance(conn, viewer["id"])
            variant = experiment_assign(conn, viewer, "pricing_layout") or "a"
        ladder_rows = "".join(
            f"<tr><td>{esc(r['country'])}</td>"
            f"<td>${r['plus_month']:.2f}</td>"
            f"<td>${r['plus_year']:.2f}</td>"
            f"<td>${r['season_pass']:.2f}</td></tr>"
            for r in pricing.ladder())
        plus_action = ""
        if viewer is not None and not plus_active:
            plus_action = f"""
            <form method="post" action="/plus/subscribe">
              <input type="hidden" name="csrf_token"
                     value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-primary">
                Спробувати Orysa+ за {PLUS_PRICE_COINS} монет (тест)</button>
            </form>"""
        elif viewer is not None:
            plus_action = f"""
            <p>{icon('sparkles')} Orysa+ активна.</p>
            <form method="post" action="/plus/cancel">
              <input type="hidden" name="csrf_token"
                     value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-secondary">
                Скасувати в один дотик</button>
            </form>"""
        content = f"""
        <h1>{self._p('Як Orysa заробляє')}</h1>
        <section class="card">
          <p>{self._p('Чесно й прозоро: платять за красу, зручність і підтримку авторів — без платного гемблінгу, продажу випадковості та pay-to-win. Гроші не дають бусту у стрічці.')}</p>
          <p class="muted">Зараз тестовий режим: усе за зароблені монети
             (ваш баланс: {icon("coin", "icon coin-inline")} {balance}). Реальні платежі з'являться лише
             після юридичної особи, податків і окремого рішення.</p>
        </section>
        <section class="card">
          <h2>{icon('sparkles')} Orysa+ — ${PRICE_REFERENCE_USD["orysa_plus_month"]}/міс
             або ${pricing.BASE_PRICES_USD["orysa_plus_year"]}/рік</h2>
          <ul>
            <li>{self._p('Ексклюзивні сцени, пози й анімації аватара')}</li>
            <li>{self._p('Бейдж підписника, розширена аналітика автора')}</li>
            <li>{self._p('Ранній доступ до колекцій (без ексклюзиву назавжди)')}</li>
            <li>{self._p('Скасування в один дотик, нагадування перед списанням')}</li>
          </ul>
          {plus_action}
        </section>
        <section class="card">
          <h2>{icon('target')} Сезонний пропуск — ${PRICE_REFERENCE_USD["season_pass"]}</h2>
          <p>{self._p('Платна доріжка косметики за прогрес місій. Увесь вміст видно наперед, прогрес не згорає після сезону — можна доробити пізніше. Жодних випадкових нагород.')}</p>
        </section>
        <section class="card">
          <h2>{icon('gift')} {self._p('Подарунки авторам — 70% автору')}</h2>
          <p>{self._p('Автор отримує 70% вартості подарунка, платформа — 30%. Курс монет відкритий, облік — у аналітиці автора. Виведення коштів — лише після KYC і податкової інфраструктури.')}</p>
        </section>
        <section class="card">
          <h2>{icon('building')} {self._p('Бізнес-сторінки')}</h2>
          <p>Офіційні сторінки брендів і колекції образів із чесним
             маркуванням. Реклама — лише контекстна й за окремим
             публічним рішенням, без поведінкового таргетингу.</p>
          <p class="muted">Варіант сторінки: {variant}</p>
        </section>
        <section class="card">
          <h2>{icon('building')} Тарифи бізнес-сторінок</h2>
          <ul>{''.join(
              f"<li><strong>{esc(plan['name'])}</strong> — "
              f"${plan['price_usd_month']}/міс: "
              f"{esc(', '.join(plan['features']))}</li>"
              for plan in pricing.BUSINESS_PLANS.values())}</ul>
          <h2>{icon('bolt')} Тарифи API</h2>
          <ul>{''.join(
              f"<li><strong>{esc(plan['name'])}</strong> — "
              + (f"${plan['price_usd_month']}/міс" if plan['price_usd_month'] is not None else "за обсягом")
              + (f", {plan['requests_month']} запитів/міс" if plan['requests_month'] else ", без ліміту за договором")
              + f", вебхуки: {'так' if plan['webhooks'] else 'ні'}</li>"
              for plan in pricing.API_PLANS.values())}</ul>
          <p class="muted">Канали спільнот і квитки подій: власник або
          організатор отримує 90%, платформа — 10%. Сума власника видна
          до оплати.</p>
        </section>
        <section class="card">
          <h2>{self._p('Ціни за країнами')}</h2>
          <p>{self._p('Ціна залежить лише від країни, однакова для всіх у ній і вже включає податки. Жодних персональних цін за поведінкою, таймерів і фейкових знижок.')}</p>
          <table><thead><tr><th>Країна</th><th>Orysa+/міс</th>
          <th>Orysa+/рік</th><th>Сезонний пропуск</th></tr></thead>
          <tbody>{ladder_rows}</tbody></table>
          <p class="muted">Референс у USD-еквіваленті; у застосунку й на
             вебі ціна в межах країни однакова.</p>
        </section>"""
        self._send_html(self._page("Ціни й монетизація", content, viewer))

    def page_referrals(self) -> None:
        """Запрошення друзів (dir-growth P0-2): особисте посилання,
        фіксований косметичний набір обом сторонам, без випадковості,
        монет і розсилок контактам. Лише для дорослих."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if viewer["age_band"] != "18+":
                return self._send_html(self._page(
                    self._p("Запрошення"), f"""
        <section class="card">
          <h1>{self._p('Запроси друга')}</h1>
          <p>{self._p('Запрошення з подарунками доступні лише дорослим '
                      'користувачам.')}</p>
        </section>""", viewer))
            code = referral_code_for(conn, viewer["id"])
            invited, rewarded = conn.execute(
                "SELECT COUNT(*), COALESCE(SUM(rewarded), 0) FROM referrals"
                " WHERE referrer_id = ?", (viewer["id"],)).fetchone()
        link = f"/register?ref={code}"
        content = f"""
        <section class="card">
          <h1>{self._p('Запроси друга')}</h1>
          <p>{self._p('Поділися своїм посиланням. Коли друг зареєструється '
                      'за ним, ви обоє отримаєте однаковий фіксований набір: '
                      'окуляри й сцену «Захід». Без випадковості, без монет, '
                      'без таймерів.')}</p>
          <p><code>{esc(link)}</code></p>
          <p class="muted">{self._p('Запрошено друзів')}: {invited} ·
          {self._p('Наборів видано')}: {rewarded} / {REFERRAL_REWARD_CAP}</p>
        </section>"""
        self._send_html(self._page(self._p("Запрошення"), content, viewer))

    def page_beta(self) -> None:
        """Закрита бета (№65): заявка, інвайт, фідбек, бейдж тестера.

        Жодної зовнішньої розсилки: коди створює лише оператор і передає
        сам; у базі лише хеш коду. Хвилі відкриваються за метриками.
        """
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            stats = conn.execute(
                "SELECT (SELECT COUNT(*) FROM users WHERE beta_tester = 1)"
                " AS testers, (SELECT COUNT(*) FROM beta_feedback)"
                " AS feedback, (SELECT COUNT(*) FROM beta_applications"
                " WHERE status = 'new') AS applications").fetchone()
            my_feedback = []
            admin_invites = []
            admin_applications = []
            if viewer is not None and viewer["is_admin"]:
                admin_invites = conn.execute(
                    "SELECT id, wave, uses, max_uses, expires_at,"
                    " revoked_at FROM beta_invites"
                    " ORDER BY id DESC LIMIT 20").fetchall()
                admin_applications = conn.execute(
                    "SELECT id, name, contact, language, interest, status"
                    " FROM beta_applications WHERE status = 'new'"
                    " ORDER BY id LIMIT 20").fetchall()
            if viewer is not None:
                my_feedback = conn.execute(
                    "SELECT kind, status, created_at FROM beta_feedback"
                    " WHERE user_id = ? ORDER BY id DESC LIMIT 10",
                    (viewer["id"],)).fetchall()
        csrf = esc(viewer["csrf_token"]) if viewer else ""
        applied_html = ('<section class="card" role="status"><h2>'
                        'Заявку отримано</h2><p>Запрошення передасть '
                        'оператор особисто. Подавати ще раз не треба.</p>'
                        '</section>'
                        if self.query.get("applied", [""])[0] == "1"
                        else "")
        admin_form = ""
        if viewer is not None and viewer["is_admin"]:
            invite_rows = "".join(
                f"<li>#{r['id']} · хвиля {r['wave']} · "
                f"{r['uses']}/{r['max_uses']} · до "
                f"{esc(format_date(r['expires_at']))}"
                + (" · відкликано" if r["revoked_at"] else
                   f' <form method="post" action="/beta/invites/revoke"'
                   f' class="inline-form">'
                   f'<input type="hidden" name="csrf_token" value="{csrf}">'
                   f'<input type="hidden" name="invite_id" value="{r["id"]}">'
                   f'<button class="btn btn-ghost" type="submit">'
                   f'Відкликати</button></form>')
                + "</li>" for r in admin_invites)
            application_rows = "".join(
                f"<li>{esc(r['name'])} · {esc(r['contact'])} · "
                f"{esc(r['language'])} · {esc(r['interest'])}"
                + "".join(
                    f' <form method="post"'
                    f' action="/beta/applications/status"'
                    f' class="inline-form">'
                    f'<input type="hidden" name="csrf_token" value="{csrf}">'
                    f'<input type="hidden" name="application_id"'
                    f' value="{r["id"]}">'
                    f'<input type="hidden" name="status" value="{st}">'
                    f'<button class="btn btn-ghost" type="submit">'
                    f'{label}</button></form>'
                    for st, label in (("invited", "Запрошено"),
                                      ("declined", "Відхилити")))
                + "</li>" for r in admin_applications)
            admin_form = f"""
        <section class="card"><h2>Оператор: створити інвайт</h2>
          <form method="post" action="/beta/invites" class="form">
            <input type="hidden" name="csrf_token" value="{csrf}">
            <label>Хвиля <select name="wave">
              <option value="0">0 — внутрішня</option>
              <option value="1" selected>1 — закрита (100)</option>
              <option value="2">2 — розширена</option>
              <option value="3">3 — передпублічна</option></select></label>
            <label>Використань <input type="number" name="max_uses"
              min="1" max="100" value="1"></label>
            <label>Днів дії <input type="number" name="days"
              min="1" max="90" value="30"></label>
            <button class="btn btn-primary" type="submit">Створити код</button>
          </form>
          <p class="muted">Код показується один раз; у базі лише його хеш.
          Нових заявок: {stats["applications"]}.</p>
          <ul>{invite_rows or "<li>Інвайтів ще немає.</li>"}</ul>
          <h3>Заявки</h3><ul>{application_rows or "<li>Нових заявок немає.</li>"}</ul></section>"""
        redeem_form = ""
        feedback_form = ""
        if viewer is not None:
            badge = ("Ви бета-тестер"
                     + (f" хвилі {viewer['beta_wave']}"
                        if viewer["beta_wave"] is not None else "")
                     if viewer["beta_tester"] else "Ще не тестер")
            redeem_form = f"""
        <section class="card"><h2>{badge}</h2>
          <form method="post" action="/beta/redeem" class="form">
            <input type="hidden" name="csrf_token" value="{csrf}">
            <label>Код запрошення
              <input type="text" name="code" maxlength="64" required
                     autocomplete="off"></label>
            <button class="btn btn-primary" type="submit">Активувати</button>
          </form></section>"""
            rows = "".join(
                f"<li>{esc(r['kind'])} · {esc(r['status'])} · "
                f"{esc(format_date(r['created_at']))}</li>"
                for r in my_feedback)
            feedback_form = f"""
        <section class="card"><h2>Фідбек бети</h2>
          <form method="post" action="/beta/feedback" class="form">
            <input type="hidden" name="csrf_token" value="{csrf}">
            <label>Тип <select name="kind">
              <option value="bug">Баг</option>
              <option value="idea" selected>Ідея</option>
              <option value="friction">Незручно</option>
              <option value="survey">Тижневий опитувальник</option>
              </select></label>
            <label>Оцінка 1–5 (необов'язково)
              <input type="number" name="rating" min="1" max="5"></label>
            <label>Сторінка <input type="text" name="page" maxlength="120"
              placeholder="/avatar"></label>
            <label>Повідомлення <textarea name="body" rows="4"
              maxlength="2000" required></textarea></label>
            <button class="btn btn-primary" type="submit">Надіслати</button>
          </form>
          <p class="muted">Без винагороди за позитивну оцінку і без
          примусу. Ваші звернення:</p><ul>{rows or '<li>Ще немає.</li>'}</ul>
        </section>"""
        content = f"""
        <h1>{icon('flask')} Закрита бета Orysa</h1>
        <section class="card">
          <p>Хвилі 100 → 300–500 → 1000 відкриваються за метриками
          (активація ≥60%, D7 ≥20%), а не за датою. Тестерів зараз:
          {stats["testers"]}, фідбеку отримано: {stats["feedback"]}.</p>
          <p class="muted">Бета нічого не продає за реальні гроші.
          Підлітки — окрема пізніша хвиля без фінансових механік.</p>
        </section>
        {admin_form}{redeem_form}{feedback_form}
        {applied_html}
        <section class="card"><h2>Заявка на участь</h2>
          <form method="post" action="/beta/apply" class="form">
            <label>Ім'я або нік <input type="text" name="name"
              maxlength="60" required></label>
            <label>Мова <input type="text" name="language" maxlength="10"
              placeholder="uk"></label>
            <label>Пристрій <input type="text" name="device" maxlength="60"
              placeholder="Android / iPhone / комп'ютер"></label>
            <label>Чим хочете займатися <select name="interest">
              <option value="look">Образ і гардероб</option>
              <option value="video">Відео</option>
              <option value="design">Дизайн речей</option>
              <option value="brand">Бренд</option>
              <option value="community">Спільнота</option></select></label>
            <label>Контакт для запрошення (email або @нік)
              <input type="text" name="contact" maxlength="120" required
                     autocomplete="email"></label>
            <label>Коротко про себе <textarea name="note" rows="3"
              maxlength="500"></textarea></label>
            <label><input type="checkbox" name="agree" value="1" required>
              Погоджуюся з правилами бети</label>
            <button class="btn btn-primary" type="submit">Подати заявку</button>
          </form>
          <p class="muted">Заявка не надсилає листів і нічого не обіцяє:
          запрошення передає оператор особисто.</p></section>"""
        self._send_html(self._page("Закрита бета", content, viewer))

    def action_beta_apply(self) -> None:
        if self._rate_limited("register", self._client_ip()):
            return
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.",
                               HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        name = str(data.get("name") or "").strip()[:60]
        interest = str(data.get("interest") or "look")
        if interest not in ("look", "video", "design", "brand", "community"):
            interest = "look"
        contact = str(data.get("contact") or "").strip()[:120]
        if not name or not contact or not data.get("agree"):
            return self._error("Вкажіть ім'я й погодьтеся з правилами бети.",
                               HTTPStatus.BAD_REQUEST)
        with connect(self.db_path) as conn:
            with conn:
                conn.execute(
                    "INSERT INTO beta_applications (name, language, device,"
                    " interest, note, contact, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (name, str(data.get("language") or "").strip()[:10],
                     str(data.get("device") or "").strip()[:60], interest,
                     str(data.get("note") or "").strip()[:500], contact,
                     now_iso()))
        if self._wants_json():
            self._send_json({"ok": True}, HTTPStatus.CREATED)
        else:
            self._redirect("/beta?applied=1")

    def action_beta_create_invite(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Інвайти створює лише оператор.",
                               HTTPStatus.FORBIDDEN)
        try:
            wave = min(3, max(0, int(data.get("wave") or 1)))
            max_uses = min(100, max(1, int(data.get("max_uses") or 1)))
            days = min(90, max(1, int(data.get("days") or 30)))
        except (TypeError, ValueError):
            conn.close()
            return self._error("Некоректні параметри інвайта.",
                               HTTPStatus.BAD_REQUEST)
        code = "ORYSA-" + secrets.token_urlsafe(12)
        expires = (datetime.now(timezone.utc)
                   + timedelta(days=days)).isoformat(timespec="seconds")
        with conn:
            conn.execute(
                "INSERT INTO beta_invites (code_hash, created_by, wave,"
                " max_uses, expires_at, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (_token_hash(code), user["id"], wave, max_uses, expires,
                 now_iso()))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "code": code, "wave": wave,
                             "max_uses": max_uses, "expires_at": expires},
                            HTTPStatus.CREATED)
        else:
            self._send_html(self._page(
                "Інвайт створено",
                f"<h1>{icon("flask")} Інвайт хвилі {wave}</h1><section class=\"card\">"
                f"<p>Код (показується один раз): <code>{esc(code)}</code></p>"
                f"<p class=\"muted\">Використань: {max_uses}, діє до "
                f"{esc(format_date(expires))}. Передайте особисто.</p>"
                "<p><a href=\"/beta\">До бети</a></p></section>", user))

    def action_beta_revoke_invite(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Інвайти відкликає лише оператор.",
                               HTTPStatus.FORBIDDEN)
        try:
            invite_id = int(data.get("invite_id") or 0)
        except (TypeError, ValueError):
            invite_id = 0
        with conn:
            cur = conn.execute(
                "UPDATE beta_invites SET revoked_at = ?"
                " WHERE id = ? AND revoked_at IS NULL",
                (now_iso(), invite_id))
        conn.close()
        if cur.rowcount != 1:
            return self._error("Інвайт не знайдено або вже відкликано.",
                               HTTPStatus.BAD_REQUEST)
        if self._wants_json():
            self._send_json({"ok": True, "revoked": invite_id})
        else:
            self._redirect("/beta?revoked=1")

    def action_beta_application_status(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Заявки обробляє лише оператор.",
                               HTTPStatus.FORBIDDEN)
        status = str(data.get("status") or "")
        if status not in ("invited", "declined"):
            conn.close()
            return self._error("Некоректний статус заявки.",
                               HTTPStatus.BAD_REQUEST)
        try:
            application_id = int(data.get("application_id") or 0)
        except (TypeError, ValueError):
            application_id = 0
        with conn:
            cur = conn.execute(
                "UPDATE beta_applications SET status = ?"
                " WHERE id = ? AND status = 'new'",
                (status, application_id))
        conn.close()
        if cur.rowcount != 1:
            return self._error("Заявку не знайдено або вже оброблено.",
                               HTTPStatus.BAD_REQUEST)
        if self._wants_json():
            self._send_json({"ok": True, "status": status})
        else:
            self._redirect("/beta")

    def action_beta_redeem(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        code = str(data.get("code") or "").strip()
        if user["is_ai"]:
            conn.close()
            return self._error("ШІ-персонажі не є тестерами.",
                               HTTPStatus.FORBIDDEN)
        invite = conn.execute(
            "SELECT * FROM beta_invites WHERE code_hash = ?",
            (_token_hash(code),)).fetchone() if code else None
        if (invite is None or invite["revoked_at"]
                or invite["uses"] >= invite["max_uses"]
                or (invite["expires_at"] and invite["expires_at"] < now_iso())):
            conn.close()
            return self._error("Код запрошення недійсний або вичерпаний.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            cur = conn.execute(
                "UPDATE beta_invites SET uses = uses + 1 WHERE id = ?"
                " AND uses < max_uses AND revoked_at IS NULL",
                (invite["id"],))
            if cur.rowcount != 1:
                conn.close()
                return self._error("Код запрошення вже вичерпаний.",
                                   HTTPStatus.BAD_REQUEST)
            conn.execute(
                "UPDATE users SET beta_tester = 1, beta_wave = ?"
                " WHERE id = ?", (invite["wave"], user["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "beta_tester": True,
                             "wave": invite["wave"]})
        else:
            self._redirect("/beta?tester=1")

    def action_beta_feedback(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        kind = str(data.get("kind") or "idea")
        if kind not in ("bug", "idea", "friction", "survey"):
            kind = "idea"
        body = str(data.get("body") or "").strip()[:2000]
        if not body:
            conn.close()
            return self._error("Напишіть повідомлення фідбеку.",
                               HTTPStatus.BAD_REQUEST)
        rating = None
        if str(data.get("rating") or "").strip():
            try:
                rating = min(5, max(1, int(data["rating"])))
            except (TypeError, ValueError):
                rating = None
        with conn:
            cur = conn.execute(
                "INSERT INTO beta_feedback (user_id, kind, rating, body,"
                " page, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (user["id"], kind, rating, body,
                 str(data.get("page") or "").strip()[:120], now_iso()))
            feedback_id = cur.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": feedback_id},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/beta?feedback=1")

    def page_trust(self) -> None:
        """Центр довіри (№67): публічні агрегати, алгоритми, ціни, діти.

        Малі числа (<10) не розкриваємо по категоріях, щоб не вказати
        на осіб; методика підрахунку — на цій самій сторінці.
        """
        since = (datetime.now(timezone.utc)
                 - timedelta(days=90)).isoformat(timespec="seconds")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            reports_total = conn.execute(
                "SELECT COUNT(*) FROM reports WHERE created_at >= ?",
                (since,)).fetchone()[0]
            reports_resolved = conn.execute(
                "SELECT COUNT(*) FROM reports WHERE created_at >= ?"
                " AND status = 'resolved'", (since,)).fetchone()[0]
            by_category = conn.execute(
                "SELECT category, COUNT(*) AS c FROM reports"
                " WHERE created_at >= ? GROUP BY category ORDER BY c DESC",
                (since,)).fetchall()
            appeals_total = conn.execute(
                "SELECT COUNT(*) FROM appeals WHERE created_at >= ?",
                (since,)).fetchone()[0]
            appeals_overturned = conn.execute(
                "SELECT COUNT(*) FROM appeals WHERE created_at >= ?"
                " AND status = 'overturned'", (since,)).fetchone()[0]
            ai_posts = conn.execute(
                "SELECT COUNT(*) FROM posts WHERE ai_generated = 1"
                " AND created_at >= ?", (since,)).fetchone()[0]
            # Медіанний час рішення за скаргами (dir-moderation P0-2):
            # навантаження й швидкість модерації — публічний агрегат.
            decision_hours = sorted(
                r[0] for r in conn.execute(
                    "SELECT (julianday(resolved_at)"
                    " - julianday(created_at)) * 24 FROM reports"
                    " WHERE created_at >= ? AND status = 'resolved'"
                    " AND resolved_at IS NOT NULL", (since,)).fetchall()
                if r[0] is not None and r[0] >= 0)
        def shown(n: int) -> str:
            return str(n) if n >= 10 else "менше 10"
        if len(decision_hours) >= 10:
            mid = len(decision_hours) // 2
            median_h = (decision_hours[mid] if len(decision_hours) % 2
                        else (decision_hours[mid - 1]
                              + decision_hours[mid]) / 2)
            median_min = round(median_h * 60)
            if median_min < 120:
                decision_text = f"{max(1, median_min)} хв"
            elif median_h < 48:
                decision_text = f"{median_h:.1f} год"
            else:
                decision_text = f"{median_h / 24:.1f} доби"
        else:
            # Той самий поріг приватності, що й для лічильників.
            decision_text = "ще недостатньо даних"
        category_rows = "".join(
            f"<li>{esc(REPORT_CATEGORIES.get(r['category'], (r['category'], 0))[0])}: "
            f"{shown(r['c'])}</li>" for r in by_category)
        content = f"""
        <h1>{icon('shield')} Центр довіри Orysa</h1>
        <section class="card"><h2>Правила</h2>
          <p>Коротко й людською мовою: повага, безпека дітей, приватність,
          чесність, жодного платного гемблінгу. Повний текст —
          <a href="/rules">правила спільноти</a>. Рішення модерації можна
          оскаржити; апеляцію розглядає інша людина.</p></section>
        <section class="card"><h2>Модерація у цифрах (90 днів)</h2>
          <ul>
            <li>Скарг подано: {shown(reports_total)}</li>
            <li>Скарг розглянуто: {shown(reports_resolved)}</li>
            <li>Медіанний час рішення за скаргою: {decision_text}</li>
            <li>Апеляцій: {shown(appeals_total)}, з них задоволено:
                {shown(appeals_overturned)}</li>
            <li>Дописів із позначкою ШІ: {shown(ai_posts)}</li>
          </ul>
          <p>За категоріями:</p><ul>{category_rows or '<li>Скарг ще не було.</li>'}</ul>
          <p class="muted">Методика: фактичні числа з бази за 90 днів;
          значення менше 10 показуємо як «менше 10», щоб не розкрити осіб.
          Ціль для P0 (безпека дітей, загрози) — рішення ≤1 години.</p>
        </section>
        <section class="card"><h2>Як працює стрічка</h2>
          <p>На кожному дописі є «Чому я це бачу?». Враховуємо підписки,
          теми, мову, якість за діями людей і різноманітність. Ніколи не
          враховуємо приватні повідомлення, вразливості чи емоційний стан;
          неповнолітніх не профайлимо. Ціль — задоволення й осмислені дії,
          не час у застосунку. Керування: «показувати менше такого»,
          скидання інтересів і вимкнення персоналізації в налаштуваннях.</p>
          <p>Тренди рахуються за унікальними людьми й осмисленими діями.
          Ящики нагород — лише за активність, вміст і ймовірності
          60/30/10 видно до відкриття.</p></section>
        <section class="card"><h2>Ціни й комісії</h2>
          <p>Повна правда — на <a href="/pricing">сторінці цін</a>: ціни з
          податками, регіональна драбина опублікована, автор отримує 70%
          подарунка, комісії маркетплейсу 15% брендові дропи / 20% UGC /
          5% + роялті перепродаж. Жодних фейкових знижок, таймерів тиску й
          оманливого дефіциту; тираж лімітованої речі публічний і незмінний.</p>
        </section>
        <section class="card"><h2>Мої дані</h2>
          <p>Збираємо лише потрібне для роботи мережі, без трекерів третіх
          сторін. Експорт усіх своїх даних і видалення акаунта — у
          <a href="/settings">налаштуваннях</a>. Фото→3D обробляється на
          пристрої: фото й лендмарки не йдуть на сервер.</p></section>
        <section class="card"><h2>Безпека дітей</h2>
          <p>Мінімальний вік 13 років (16, де вимагає закон). Неповнолітнім:
          приватні дефолти, повідомлення лише від взаємних підписників,
          жодних фінансових механік (економіка — 18+), жодного
          профайлювання. Загрозу дитині повідомляйте скаргою категорії
          безпеки — це P0, відповідь ≤1 години.</p></section>"""
        self._send_html(self._page("Центр довіри", content, viewer))

    def page_rules(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
        content = f"""
        <h1>{self._p('Правила спільноти Orysa')}</h1>
        <section class="card">
          <p>{self._p('Orysa — простір для творчості, образів і спілкування. Щоб усім було безпечно:')}</p>
          <ol>
            <li><strong>Повага.</strong> Без цькування, мови ворожнечі,
                погроз і переслідування.</li>
            <li><strong>Безпека дітей.</strong> Мінімальний вік — 13 років.
                Будь-яка сексуалізація неповнолітніх і грумінг — негайний
                остаточний бан і передача матеріалів правоохоронцям.</li>
            <li><strong>Приватність.</strong> Не публікуйте чужі адреси,
                телефони, локацію та інтимні матеріали без згоди.</li>
            <li><strong>Чесність.</strong> Без шахрайства, спаму, накрутки,
                імперсонації та чужих творів без прав.</li>
            <li><strong>Контент.</strong> Без насильницького, сексуального
                публічного та небезпечного контенту; самопошкодження не
                романтизуємо — натомість підтримуємо й даємо ресурси
                допомоги.</li>
            <li><strong>Економіка.</strong> Скіни, монети й подарунки —
                лише косметика за зароблену активність. Жодного платного
                гемблінгу й обіцянок доходу.</li>
          </ol>
          <p>{self._p('Порушення розглядаються пропорційно: попередження → обмеження → тимчасовий бан → остаточний бан. Кожне рішення можна оскаржити через апеляцію в налаштуваннях.')}</p>
        </section>"""
        self._send_html(self._page("Правила спільноти", content, viewer))

    def _help_contact_form(self, viewer) -> str:
        if viewer is None:
            return '<p><a class="btn btn-primary" href="/login">Увійти й написати підтримці</a></p>'
        return f"""
        <section class="card">
          <h2>{self._p('Написати підтримці')}</h2>
          <form method="post" action="/help/contact" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer['csrf_token'])}">
            <label>Пріоритет
              <select name="priority">
                <option value="P0">P0 — терміново, безпека</option>
                <option value="P1">P1 — не працює важливе</option>
                <option value="P2" selected>P2 — звичайне питання</option>
                <option value="P3">P3 — пропозиція</option>
              </select></label>
            <label>Тема <input type="text" name="subject" maxlength="120" required></label>
            <label>Повідомлення
              <textarea name="body" rows="4" maxlength="2000" required></textarea></label>
            <button type="submit" class="btn btn-primary" data-testid="help-send">{self._p('Надіслати')}</button>
          </form>
        </section>"""

    def page_help(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
        query = (parse_qs(urlparse(self.path).query).get("q", [""])[0]
                 .strip().lower())
        items = []
        for slug, (title, text) in help_articles.ARTICLES.items():
            if query and query not in (title + " " + text).lower():
                continue
            items.append(f'<div class="person"><div class="person-meta">'
                         f'<a class="author-name" href="/help/{slug}">{esc(title)}</a>'
                         f'</div></div>')
        content = f"""
        <h1>{self._p('Довідка')}</h1>
        <form method="get" action="/help" class="search-form">
          <input type="search" name="q" enterkeyhint="search" value="{esc(query)}"
                 placeholder="Що сталося?" aria-label="Пошук у довідці">
          <button type="submit" class="btn btn-secondary">{self._p('Знайти')}</button>
        </form>
        <section class="card people-list">{''.join(items) or '<p class="muted">Нічого не знайдено. Напишіть підтримці нижче.</p>'}</section>
        {self._help_contact_form(viewer)}"""
        self._send_html(self._page("Довідка", content, viewer))

    def page_help_article(self, slug: str) -> None:
        article = help_articles.ARTICLES.get(slug)
        if article is None:
            return self._error("Статтю не знайдено.", HTTPStatus.NOT_FOUND)
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
        title, text = article
        content = f"""
        <p><a href="/help">{self._p('← Довідка')}</a></p>
        <h1>{esc(title)}</h1>
        <section class="card"><p>{esc(text)}</p></section>
        {self._help_contact_form(viewer)}"""
        self._send_html(self._page(title, content, viewer))

    def action_help_contact(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, viewer, data = ctx
        priority = str(data.get("priority") or "P2")
        if priority not in ("P0", "P1", "P2", "P3"):
            priority = "P2"
        subject = str(data.get("subject") or "").strip()[:120]
        body = str(data.get("body") or "").strip()[:2000]
        if not subject or not body:
            conn.close()
            return self._error("Заповніть тему й повідомлення.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "INSERT INTO support_tickets(user_id, priority, subject,"
                " body, created_at) VALUES (?, ?, ?, ?, ?)",
                (viewer["id"], priority, subject, body, now_iso()))
        conn.close()
        self._redirect("/help?sent=1")

    def action_follow_request(self, request_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        row = conn.execute(
            "SELECT * FROM follow_requests WHERE id = ? AND target_id = ?",
            (request_id, user["id"])).fetchone()
        if row is None:
            conn.close()
            return self._error("Запит не знайдено.", HTTPStatus.NOT_FOUND)
        requester = conn.execute(
            "SELECT age_band FROM users WHERE id = ?",
            (row["requester_id"],)).fetchone()
        allowed = (requester is not None
                   and (requester["age_band"] == "18+")
                   == (user["age_band"] == "18+")
                   and not self._block_between(
                       conn, row["requester_id"], user["id"]))
        with conn:
            conn.execute("DELETE FROM follow_requests WHERE id = ?",
                         (request_id,))
            if action == "approve" and allowed:
                conn.execute(
                    "INSERT OR IGNORE INTO follows"
                    " (follower_id, following_id, created_at)"
                    " VALUES (?, ?, ?)",
                    (row["requester_id"], user["id"], now_iso()))
                self._notify(conn, row["requester_id"], user["id"], "follow")
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "approved": action == "approve"})
        else:
            self._back("/settings")

    def action_toggle_follow(self, username: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        target = conn.execute("SELECT * FROM users WHERE username = ?",
                              (username,)).fetchone()
        if target is None:
            conn.close()
            return self._error("Користувача не знайдено.", HTTPStatus.NOT_FOUND)
        if target["id"] == user["id"]:
            conn.close()
            return self._error("Не можна підписатися на себе.", HTTPStatus.BAD_REQUEST)
        if self._block_between(conn, user["id"], target["id"]):
            conn.close()
            return self._error("Підписка на цього користувача недоступна.",
                               HTTPStatus.FORBIDDEN)
        existing = conn.execute(
            "SELECT 1 FROM follows WHERE follower_id = ? AND following_id = ?",
            (user["id"], target["id"])).fetchone()
        if not existing and (user["age_band"] == "18+") != \
                (target["age_band"] == "18+"):
            conn.close()
            return self._error("Підписка недоступна за віком.",
                               HTTPStatus.FORBIDDEN)
        if not existing and target["is_private"]:
            pending = conn.execute(
                "SELECT id FROM follow_requests"
                " WHERE requester_id = ? AND target_id = ?",
                (user["id"], target["id"])).fetchone()
            with conn:
                if pending:
                    conn.execute("DELETE FROM follow_requests WHERE id = ?",
                                 (pending["id"],))
                    requested = False
                else:
                    conn.execute(
                        "INSERT INTO follow_requests"
                        " (requester_id, target_id, created_at)"
                        " VALUES (?, ?, ?)",
                        (user["id"], target["id"], now_iso()))
                    requested = True
                    self._notify(conn, target["id"], user["id"], "follow")
            conn.close()
            if self._wants_json():
                self._send_json({"ok": True, "following": False,
                                 "requested": requested})
            else:
                self._back("/people")
            return
        with conn:
            if existing:
                conn.execute("DELETE FROM follows WHERE follower_id = ? AND following_id = ?",
                             (user["id"], target["id"]))
                chat_spaces.cancel_pending(conn, user["id"], target["id"], online_only=True)
                following = False
            else:
                conn.execute(
                    "INSERT OR IGNORE INTO follows (follower_id, following_id, created_at) VALUES (?, ?, ?)",
                    (user["id"], target["id"], now_iso()))
                following = True
                self._notify(conn, target["id"], user["id"], "follow")
        follower_count = conn.execute(
            "SELECT COUNT(*) AS c FROM follows WHERE following_id = ?",
            (target["id"],)).fetchone()["c"]
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "following": following,
                             "follower_count": follower_count})
        else:
            self._back("/people")

    def action_edit_profile(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        display_name = strip_bidi(str(data.get("display_name") or "")).strip()
        bio = str(data.get("bio") or "").strip()
        if not display_name or len(display_name) > LIMITS["display_name"]:
            conn.close()
            return self._error(f"Ім'я має містити від 1 до {LIMITS['display_name']} символів.",
                               HTTPStatus.BAD_REQUEST)
        if len(bio) > LIMITS["bio"]:
            conn.close()
            return self._error(f"Опис «про себе» — щонайбільше {LIMITS['bio']} символів.",
                               HTTPStatus.BAD_REQUEST)
        # Редагуємо лише профіль користувача з сесії — чужий змінити неможливо.
        with conn:
            conn.execute("UPDATE users SET display_name = ?, bio = ? WHERE id = ?",
                         (display_name, bio, user["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect(f"/profile/{quote(user['username'])}")


class BoundedThreadingHTTPServer(ThreadingHTTPServer):
    """Ліміт одночасних з'єднань: надлишок отримує 503, а не новий потік."""

    daemon_threads = True
    request_queue_size = 128

    def __init__(self, *args, max_connections: int = 64, **kwargs):
        self.request_slots = threading.BoundedSemaphore(max_connections)
        self.wakeups = realtime.Wakeups()
        self._worker = threading.local()
        self._chat_visits = {}
        self._chat_lock = threading.Lock()
        super().__init__(*args, **kwargs)

    _next_delivery = 0.0

    def service_actions(self):
        # Never wait on the SQLite writer on the HTTP accept loop. A busy
        # database leaves the transaction intact for the next sweep.
        if time.monotonic() < self._next_delivery or not hasattr(self.RequestHandlerClass, "db_path"):
            return
        self._next_delivery = time.monotonic() + 2
        try:
            conn = sqlite3.connect(self.RequestHandlerClass.db_path, timeout=0)
            try:
                conn.row_factory = sqlite3.Row
                conn.execute("PRAGMA foreign_keys=ON")
                delivered = SocialHandler.deliver_scheduled(conn, now_iso())
            finally:
                conn.close()
        except sqlite3.Error as exc:
            if getattr(exc, "sqlite_errorcode", None) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                print("Scheduled delivery failed:", getattr(exc, "sqlite_errorname", "SQLite error"))
            return
        for uid in set(delivered):
            self.wakeups.notify(uid, b"m")

    def chat_presence(self, viewer_id: int, peer_id: int) -> bool:
        """Only show mutual followers active in this specific chat, never last-seen times."""
        with self._chat_lock:
            now = time.monotonic()
            # Refresh in insertion order. No persistent activity log.
            while self._chat_visits:
                oldest = next(iter(self._chat_visits))
                if self._chat_visits[oldest] > now - 15:
                    break
                del self._chat_visits[oldest]
            pair = (viewer_id, peer_id)
            self._chat_visits.pop(pair, None)
            self._chat_visits[pair] = now
            return (peer_id, viewer_id) in self._chat_visits

    def process_request(self, request, client_address):
        if not self.request_slots.acquire(blocking=False):
            try:
                request.sendall(
                    b"HTTP/1.1 503 Service Unavailable\r\n"
                    b"Content-Length: 0\r\nConnection: close\r\n\r\n")
            except OSError:
                pass
            self.shutdown_request(request)
            return
        super().process_request(request, client_address)

    def transfer_slot(self):
        # The upgraded connection already occupies a bounded wakeup slot.
        self._worker.upgraded = True
        self.request_slots.release()

    def process_request_thread(self, request, client_address):
        self._worker.upgraded = False
        try:
            super().process_request_thread(request, client_address)
        finally:
            if not self._worker.upgraded:
                self.request_slots.release()


def backfill_media_dimensions(db_path: str, upload_dir: str,
                              limit: int = 500) -> int:
    """Розміри для медіа, завантажених до появи media_width/height.

    Читає лише заголовок файлу (256 КБ), порціями при старті; биті чи
    відсутні файли пропускає. Повертає кількість оновлених записів."""
    updated = 0
    with connect(db_path) as conn:
        for table in ("posts", "stories"):
            rows = conn.execute(
                f"SELECT id, image_name FROM {table}"
                " WHERE media_kind = 'image' AND media_width = 0"
                " AND image_name IS NOT NULL LIMIT ?", (limit,)).fetchall()
            for row in rows:
                name = row["image_name"]
                if not MEDIA_NAME_RE.fullmatch(name):
                    continue
                try:
                    with open(Path(upload_dir) / name, "rb") as fh:
                        head = fh.read(256 * 1024)
                except OSError:
                    continue
                inspected = inspect_image(head)
                if inspected is None:
                    continue
                conn.execute(
                    f"UPDATE {table} SET media_width = ?, media_height = ?"
                    " WHERE id = ?",
                    (inspected[2], inspected[3], row["id"]))
                updated += 1
        conn.commit()
    return updated


def make_server(host: str, port: int, db_path: str,
                upload_dir: str | None = None) -> ThreadingHTTPServer:
    init_db(db_path)
    if upload_dir is None:
        upload_dir = os.environ.get(
            "UPLOAD_DIR", str(Path(db_path).expanduser().parent / "uploads"))
    Path(upload_dir).mkdir(parents=True, exist_ok=True)
    backfill_media_dimensions(db_path, upload_dir)
    handler = type("BoundSocialHandler", (SocialHandler,), {
        "db_path": db_path,
        "upload_dir": upload_dir,
        "rate_limiter": RateLimiter(),
        "rate_limits": default_rate_limits(),
    })
    max_connections = max(4, _env_int("MAX_CONNECTIONS", 64))
    server = BoundedThreadingHTTPServer(
        (host, port), handler, max_connections=max_connections)
    server.rate_limiter = handler.rate_limiter  # type: ignore[attr-defined]
    server.rate_limits = handler.rate_limits  # type: ignore[attr-defined]
    return server


def main() -> None:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    db_path = os.environ.get("DATABASE_PATH", str(BASE_DIR / "social.db"))
    # Кілька воркерів за проксі (етап 2): кожен процес слухає свій порт
    # PORT..PORT+WORKERS-1, Caddy/nginx балансує. SQLite WAL допускає
    # кілька процесів; rate limiter у кожного свій (ліміт × WORKERS) —
    # на масштабі це замінює Postgres/Redis, див. DEPLOY.md.
    workers = max(1, _env_int("WORKERS", 1))
    if workers > 1 and hasattr(os, "fork"):
        children = []
        for index in range(1, workers):
            pid = os.fork()
            if pid == 0:  # дитина: свій порт, далі як звичайний сервер
                port = port + index
                break
            children.append(pid)
        else:
            print(f"{APP_NAME}: {workers} воркерів на портах "
                  f"{port}..{port + workers - 1}")
            try:
                for pid in children:
                    os.waitpid(pid, 0)
            except KeyboardInterrupt:
                for pid in children:
                    try:
                        os.kill(pid, signal.SIGTERM)
                    except OSError:
                        pass
            return
    server = make_server(host, port, db_path)
    # Docker/Kubernetes зупиняють процес SIGTERM: завершуємо прийом
    # нових з'єднань і даємо активним запитам допрацювати, замість
    # жорсткого вбивства посеред запису в БД.
    def _stop(signum, frame):  # noqa: ARG001
        threading.Thread(target=server.shutdown, daemon=True).start()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            signal.signal(sig, _stop)
        except (ValueError, OSError):
            pass
    print(f"{APP_NAME} працює: http://{host}:{port}  (база: {db_path})")
    print("Зупинити: Ctrl+C")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nЗупинено.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
