"""Shared public NASA feed. No request from a viewer controls an upstream URL."""
from datetime import timezone
from email.utils import parsedate_to_datetime
from html import unescape
from http.client import HTTPSConnection
import logging
import re
import threading
import time
import xml.etree.ElementTree as ET

_lock = threading.Lock()
_next = 0
_cards = []
_images = {}


def _read(path, limit):
    connection = HTTPSConnection("www.nasa.gov", timeout=5)
    try:
        connection.request("GET", path, headers={"User-Agent": "Orysa/1.0 (RSS reader)"})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(response.status)
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError("oversized response")
        return data
    finally:
        connection.close()


def parse(data):
    if b"<!DOCTYPE" in data.partition(b"<rss")[0].upper():
        raise ValueError("unexpected DTD")
    seen = set()
    for item in ET.fromstring(data).findall("./channel/item"):
        link = item.findtext("link", "").strip()
        title = unescape(item.findtext("title", "")).strip()[:160]
        if not title or link in seen or not link.startswith("https://www.nasa.gov/"):
            continue
        try:
            date = parsedate_to_datetime(item.findtext("pubDate", "")).astimezone(timezone.utc)
        except (ValueError, TypeError, OverflowError):
            continue
        seen.add(link)
        html = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded", "")
        photo = re.search(r'<img\b[^>]*?\bsrc="https://www\.nasa\.gov(/wp-content/uploads/[a-zA-Z0-9/_-]+\.jpe?g)[?"]', html, re.I)
        video = item.find('{http://search.yahoo.com/mrss/}content[@medium="video"]')
        yield dict(title=title, link=link, date=date.isoformat(), video=video is not None), photo and photo[1]


def _refresh():
    global _cards, _images, _next
    try:
        entries = list(parse(_read("/feed/", 2_000_000)))
        if not entries:
            return
        entries.sort(key=lambda pair: pair[0]["date"], reverse=True)
        photos = {}
        for card, path in entries[:4]:
            if not path or "meatball" in path or len(photos) >= 2:
                continue
            try:
                data = _read(path + "?w=800", 1_500_000)
                if data.startswith(b"\xff\xd8\xff"):
                    key = path.rsplit("/", 1)[-1]
                    photos[key] = data
                    card["image"] = "/api/discovery?image=" + key
            except Exception:
                logging.info("NASA thumbnail unavailable")
        with _lock:
            _images = photos
            _cards = [card for card, _ in entries[:8]]
            _next = time.monotonic() + 1800
    except Exception:
        logging.warning("NASA feed unavailable, retaining previous edition")


def edition():
    global _next
    with _lock:
        if time.monotonic() >= _next:
            _next = time.monotonic() + 300
            threading.Thread(target=_refresh, daemon=True).start()
        return {"items": _cards}


def photo(key):
    return _images.get(key)
