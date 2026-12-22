"""Shared public RSS and Atom headlines. Viewers never supply an upstream URL."""
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from http.client import HTTPSConnection
import logging
import re
import threading
import time
import xml.etree.ElementTree as ET

_lock = threading.Lock()
MAX_AGE = timedelta(days=10)


def _read(host, path, limit):
    connection = HTTPSConnection(host, timeout=5)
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


class _FeedXML(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ValueError("unexpected DTD")


class _Feed:
    path = "/feed/"
    limit = 2_000_000
    max_cards = 5

    def __init__(self, host, source, lang, prefix="/"):
        self.host, self.source, self.lang = host, source, lang
        self.prefix = f"https://{host}{prefix}"
        self.cards = []
        self.images = {}
        self.due = 0
        self.loading = False

    def parse(self, data):
        now = datetime.now(timezone.utc)
        seen = set()
        root = ET.fromstring(data, parser=ET.XMLParser(target=_FeedXML()))
        for item in root.findall("./channel/item"):
            link = item.findtext("link", "").strip()
            title = " ".join(unescape(item.findtext("title", "")).split())
            if not title or len(title) > 300 or link in seen or not link.startswith(self.prefix):
                continue
            if not re.fullmatch(r"[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*/?", link[len(self.prefix):]):
                continue
            if self.lang == "uk" and item.findtext("category") != "Новини":
                continue
            try:
                date = parsedate_to_datetime(item.findtext("pubDate", "")).astimezone(timezone.utc)
            except (ValueError, TypeError, OverflowError):
                continue
            if not now - MAX_AGE <= date <= now + timedelta(minutes=15):
                continue
            seen.add(link)
            path = None
            if self.host == "www.nasa.gov":
                html = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded", "")
                match = re.search(r'<img\b[^>]*?\bsrc="https://www\.nasa\.gov(/wp-content/uploads/[a-zA-Z0-9/_-]+\.jpe?g)[?"]', html, re.I)
                if match and "meatball" not in match[1].lower():
                    path = match[1]
            video = item.find('{http://search.yahoo.com/mrss/}content[@medium="video"]')
            yield dict(title=title, link=link, date=date.isoformat(), source=self.source,
                       lang=self.lang, video=video is not None), path

    def _pictures(self, entries):
        images = {}
        # Prefer NASA photo stories to press releases; never copy publisher artwork.
        candidates = [(card, path) for card, path in entries if path]
        candidates.sort(key=lambda pair: "/image-article/" not in pair[0]["link"])
        for card, path in candidates[:5]:
            key = path.removeprefix("/wp-content/uploads/").replace("/", "_")
            if key in images:
                continue
            try:
                data = self.images.get(key) or _read(self.host, path + "?w=800", 1_500_000)
                if data.startswith(b"\xff\xd8\xff"):
                    images[key] = data
                    card["image"] = "/api/discovery?image=" + key
                    if len(images) == 4:
                        break
            except Exception:
                logging.info("NASA thumbnail unavailable")
        return images

    def refresh(self):
        try:
            entries = sorted(self.parse(_read(self.host, self.path, self.limit)),
                             key=lambda pair: pair[0]["date"], reverse=True)
            if not entries:
                raise ValueError("no recent news")
            images = self._pictures(entries)
            cards = [card for card, _ in entries]
            if self.host == "www.nasa.gov":
                cards.sort(key=lambda card: ("image" not in card, not card["video"]))
                cards = cards[:6]
            else:
                cards = cards[:self.max_cards]
        except Exception:
            logging.warning("%s feed unavailable, retaining previous edition", self.source)
            with _lock:
                self.due = time.monotonic() + (300 if self.cards else 60)
                self.loading = False
            return
        with _lock:
            self.images, self.cards = images, cards
            self.due = time.monotonic() + 1800
            self.loading = False


class _NasaVideos(_Feed):
    channel = "UCLA_DiR1FfKNvjuUpBHmylQ"
    path = "/feeds/videos.xml?channel_id=" + channel
    limit = 256_000
    max_cards = 2

    def __init__(self):
        super().__init__("www.youtube.com", "NASA · YouTube", "en")

    def parse(self, data):
        # Only link out to verified channel entries. Do not load embeds or thumbnails.
        root = ET.fromstring(data, parser=ET.XMLParser(target=_FeedXML()))
        now = datetime.now(timezone.utc)
        seen = set()
        for item in root.findall("{*}entry"):
            if item.findtext("{*}channelId") != self.channel:
                continue
            video_id = item.findtext("{*}videoId", "")
            title = " ".join(item.findtext("{*}title", "").split())
            if not title or len(title) > 300 or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
                continue
            try:
                date = datetime.fromisoformat(item.findtext("{*}published", "").replace("Z", "+00:00"))
                if not date.tzinfo or not now - MAX_AGE <= date <= now + timedelta(minutes=15):
                    continue
            except (ValueError, OverflowError):
                continue
            if video_id not in seen:
                seen.add(video_id)
                yield dict(title=title, link=self.prefix + "watch?v=" + video_id,
                           date=date.astimezone(timezone.utc).isoformat(), source=self.source,
                           lang=self.lang, video=True), None


_feeds = (
    _Feed("mezha.ua", "Межа", "uk", "/news/"),
    _Feed("chytomo.com", "Читомо", "uk"),
    _Feed("universemagazine.com", "Universe Space Tech", "uk"),
    _Feed("www.nasa.gov", "NASA", "en"),
    _NasaVideos(),
)


def edition():
    """Refresh independently. A slow source never blocks a viewer or another feed."""
    now = time.monotonic()
    cutoff = (datetime.now(timezone.utc) - MAX_AGE).isoformat()
    with _lock:
        for feed in _feeds:
            if not feed.loading and now >= feed.due:
                feed.loading = True
                threading.Thread(target=feed.refresh, daemon=True).start()
        items = [card for feed in _feeds for card in feed.cards if card["date"] >= cutoff]
        pending = any(feed.loading for feed in _feeds)
        delay = 5 if pending else max(1, round(min(feed.due for feed in _feeds) - now))
        return {"items": sorted(items, key=lambda item: item["date"], reverse=True),
                "pending": pending, "retryAfter": delay}


def photo(key):
    with _lock:
        for feed in _feeds:
            if key in feed.images:
                return feed.images[key]
