"""Short headline index. Only fixed publishers are contacted, off the HTTP thread."""
import logging
import threading
import time
import urllib.request
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

SOURCES = (
    ("NASA", "https://www.nasa.gov/feed/", "nasa.gov"),
    ("ESA", "https://www.esa.int/rssfeed/TopNews", "esa.int"),
)
_lock = threading.Lock()
_next = 0
_pending = False
_cache = {}
_MAX = 1500000


def parse(raw, publisher, domain, now):
    if len(raw) > _MAX or b"<!doctype" in raw.lower() or b"<!entity" in raw.lower() or b"\0" in raw:
        raise ValueError("invalid feed")
    out = []
    for item in ET.fromstring(raw).iter("item"):
        title = " ".join((item.findtext("title") or "").split())
        url = (item.findtext("link") or "").strip()
        try:
            link = urlsplit(url)
            stamp = int(parsedate_to_datetime(item.findtext("pubDate") or "").timestamp())
        except (TypeError, ValueError, OverflowError, OSError):
            continue
        if (not title or len(title) > 240 or len(url) > 1024 or link.scheme != "https"
                or link.username is not None or "\\" in url or not link.hostname
                or not (link.hostname == domain or link.hostname.endswith("." + domain))
                or not now - 14*86400 <= stamp <= now + 300):
            continue
        out.append(dict(title=title, url=url, source=publisher, published=stamp))
    return sorted(out, key=lambda row: -row["published"])[:8]


def _refresh():
    global _pending, _next
    try:
        for name, url, host in SOURCES:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "OrysaFeed/1.0"})
                with urllib.request.urlopen(req, timeout=5) as response:
                    rows = parse(response.read(_MAX+1), name, host, time.time())
                if rows:
                    with _lock:
                        _cache[name] = rows
            except Exception as error:
                logging.warning("News %s: %s", name, type(error).__name__)
    finally:
        with _lock:
            _pending = False
            _next = time.monotonic() + (900 if _cache else 180)


def snapshot():
    global _pending
    with _lock:
        if not _pending and time.monotonic() >= _next:
            _pending = True
            threading.Thread(target=_refresh, name="news", daemon=True).start()
        stories = {}
        for rows in _cache.values():
            for row in rows:
                if row["published"] >= time.time() - 14*86400:
                    stories.setdefault(row["title"].casefold(), row)
        return dict(items=sorted(stories.values(), key=lambda row: -row["published"])[:6],
                    refreshing=_pending)
