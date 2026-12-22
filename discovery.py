"""Shared public RSS and Atom reader. Viewers never supply an upstream URL."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
from http.client import HTTPSConnection
import logging
import re
import threading
import time
import xml.etree.ElementTree as ET

import telegram_news
import reco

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


class _Paragraphs(HTMLParser):
    """Keep plain text, never a publisher's markup, embedded media or scripts."""
    ignore = {"script", "style", "noscript", "iframe", "svg", "figure", "figcaption",
              "nav", "footer", "form", "aside", "section", "template", "video", "audio"}
    blocks = {"p", "li", "h2", "h3", "h4", "blockquote", "div", "br"}

    def __init__(self, nasa=False):
        super().__init__()
        self.nasa = nasa
        self.hidden = []
        self.parts = []
        self.text = []
        self.paragraph = False
        self.ended = False

    def flush(self):
        line = " ".join("".join(self.text).split())
        self.text.clear()
        if not line or line == "Переглянути фото" or re.search(
                r"<[^>]+>|^Запис .*з[’']яви|^The post .* appeared first", line):
            return
        if self.nasa:
            if line.strip("-–— ").casefold() in {"end", "media contacts"}:
                self.ended = True
            if self.ended or line.startswith(("Image credit:", "For more information", "https://")):
                return
            if "@nasa.gov" in line:
                return
        self.parts.append(line)

    def handle_starttag(self, tag, attrs):
        if tag in self.ignore:
            self.hidden.append(tag)
        elif not self.hidden and tag in self.blocks:
            self.flush()
            if tag != "br":
                self.paragraph = tag in {"p", "li", "h2", "h3", "h4"}

    def handle_endtag(self, tag):
        if self.hidden:
            if self.hidden[-1] == tag:
                self.hidden.pop()
        elif tag in self.blocks:
            self.flush()
            self.paragraph = False

    def handle_data(self, data):
        if not self.hidden and (not self.nasa or self.paragraph):
            self.text.append(data)

    def read(self, html):
        self.feed(html)
        self.close()
        self.flush()
        return self.parts


def _story(card, item, host, html):
    """Official open texts only. For other publishers, use a short RSS teaser."""
    body = []
    if host == "www.kmu.gov.ua":
        # This RSS field joins adjacent paragraphs without a space.
        text = item.findtext("{*}full-text", "")
        text = re.sub(r"(?<!Дія)([.!?…])(?=[А-ЯІЇЄҐ«])", r"\1<br>", text)
        body = _Paragraphs().read(text.replace("\n", "<br>"))
    elif host == "mincult.gov.ua":
        body = _Paragraphs().read(html)
    elif host == "www.nasa.gov":
        # NASA newsroom releases and HQ image articles only. Ignore partner bylines.
        creator = item.findtext("{*}creator", "")
        if (("/news-release/" in card["link"] and creator and "@nasa.gov" in html) or
                ("/image-article/" in card["link"] and creator == "HQ Web Team")):
            if not re.search(r"©|copyright|Caltech|JPL|STScI|Smithsonian|\bESA\b|Jet Propulsion Laboratory",
                             creator + " " + html, re.I):
                body = _Paragraphs(nasa=True).read(html)
    if body and len(body) <= 65 and sum(map(len, body)) <= 16000:
        card["body"] = body
        if host != "www.nasa.gov":
            card["license"] = "CC BY 4.0"
            author = " ".join(item.findtext("{*}author", "").split())
            if author and len(author) <= 220 and "<" not in author:
                card["author"] = author
        return
    description = _Paragraphs().read(item.findtext("{*}description", ""))
    if description:
        text = description[0].split("[…]")[0].strip()
        if text and text != card["title"]:
            brief = " ".join(text.split()[:25])
            if len(brief) > 190:
                brief = brief[:189].rsplit(" ", 1)[0]
            card["summary"] = brief if text == brief else brief.rstrip(",. –:;") + "…"


class _Feed:
    limit = 2_000_000
    max_cards = 5

    def __init__(self, host, source, lang, prefix="/", *, path="/feed/"):
        self.host, self.source, self.lang = host, source, lang
        self.path = path
        self.prefix = f"https://{host}{prefix}"
        self.cards = []
        self.images = {}
        self.due = 0
        self.loading = False

    def parse(self, data):
        now = datetime.now(timezone.utc)
        seen = set()
        root = ET.fromstring(data, parser=ET.XMLParser(target=_FeedXML()))
        for item in root.findall("./{*}channel/{*}item"):
            link = item.findtext("{*}link", "").strip()
            if self.host == "mincult.gov.ua":
                link = link.partition("?utm_source=rss")[0]
            title = " ".join(unescape(item.findtext("{*}title", "")).split())
            if not title or len(title) > 300 or link in seen or not link.startswith(self.prefix):
                continue
            if not re.fullmatch(r"[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*/?", link[len(self.prefix):]):
                continue
            if self.lang == "uk" and not self.host.endswith(".gov.ua") and item.findtext("{*}category") != "Новини":
                continue
            try:
                date = parsedate_to_datetime(item.findtext("{*}pubDate", "")).astimezone(timezone.utc)
            except (ValueError, TypeError, OverflowError):
                continue
            if not now - MAX_AGE <= date <= now + timedelta(minutes=15):
                continue
            seen.add(link)
            path = None
            html = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded", "")
            if self.host == "www.nasa.gov":
                match = re.search(r'<img\b[^>]*?\bsrc="https://www\.nasa\.gov(/wp-content/uploads/[a-zA-Z0-9/_-]+\.jpe?g)[?"]', html, re.I)
                if match and "meatball" not in match[1].lower():
                    path = match[1]
            video = item.find('{http://search.yahoo.com/mrss/}content[@medium="video"]')
            card = dict(title=title, link=link, date=date.isoformat(), source=self.source,
                        lang=self.lang, video=video is not None)
            _story(card, item, self.host, html)
            yield card, path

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


class _Videos(_Feed):
    age = MAX_AGE
    limit = 256_000

    def __init__(self, channel, source, lang, max_cards):
        self.channel, self.max_cards = channel, max_cards
        super().__init__("www.youtube.com", source + " · YouTube", lang,
                         path="/feeds/videos.xml?channel_id=" + channel)

    def parse(self, data):
        # Construct watch links from verified channel IDs. No third-party embeds on load.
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
            if re.search(r"[<>]|https?://|\b(?:наживо|прямий ефір|live now)\b", title, re.I):
                continue
            try:
                date = datetime.fromisoformat(item.findtext("{*}published", "").replace("Z", "+00:00"))
                if not date.tzinfo or not now - self.age <= date <= now + timedelta(minutes=15):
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
    _Feed("www.kmu.gov.ua", "Урядовий портал", "uk", "/news/", path="/api/rss"),
    _Feed("mincult.gov.ua", "Мінкультури України", "uk", "/news/"),
    _Videos("UCLA_DiR1FfKNvjuUpBHmylQ", "NASA", "en", 2),
    _Videos("UCPY6gj8G7dqwPxg9KwHrj5Q", "Суспільне Новини", "uk", 3),
)


def edition():
    """Refresh independently. A slow source never blocks a viewer or another feed."""
    now = time.monotonic()
    cutoff = (datetime.now(timezone.utc) - MAX_AGE).isoformat()
    channels = telegram_news.edition() if telegram_news.enabled() else None
    with _lock:
        for feed in _feeds:
            if not feed.loading and now >= feed.due:
                feed.loading = True
                threading.Thread(target=feed.refresh, daemon=True).start()
        items = [card for feed in _feeds for card in feed.cards if card["date"] >= cutoff]
        pending = any(feed.loading for feed in _feeds)
        delay = 5 if pending else max(1, round(min(feed.due for feed in _feeds) - now))
        if channels is not None:
            items.extend(channels)
            delay = min(30, delay)
        return {"items": sorted(items, key=lambda item: item["date"], reverse=True),
                "pending": pending, "retryAfter": delay}


def photo(key):
    with _lock:
        for feed in _feeds:
            if key in feed.images:
                return feed.images[key]

# This catalogue is separate from the time-sensitive news edition. No key,
# viewer identity or arbitrary URLs are passed to a publisher.
class _Channel(_Videos):
    age = timedelta(days=45)

    def __init__(self, channel, source, lang, topic):
        super().__init__(channel, source, lang, 5)
        self.topic = topic


_catalog = (
    _Channel("UCbNaKxi1j-Q5jWZDpJZp56g", "Ukraїner", "uk", "culture"),
    _Channel("UCwmZiChSryoWQCZMIQezgTg", "BBC Earth", "en", "nature"),
    _Channel("UCpzZB5rRJ0W7KzjVvfbMxew", "Суспільне Культура", "uk", "culture"),
    _Channel("UC4eYXhJI4-7wSWc8UNRwD4A", "NPR Music", "en", "music"),
    _Channel("UCioz7pLeEpBNrFfwHb2m-pA", "Клятий раціоналіст", "uk", "science"),
    _Channel("UCsooa4yRKGN_zEE8iknghZA", "TED-Ed", "en", "science"),
    _Channel("UCKwyN6Zgf3foTk1FWaEE-ZA", "Суспільне Документалістика", "uk", "culture"),
    _Channel("UC3I2GFN_F8WudD_2jUZbojA", "KEXP", "en", "music"),
    _Channel("UCQwVj4PyS5leCgEJY4I2t1Q", "DW Українською", "uk", "world"),
    _Channel("UCLA_DiR1FfKNvjuUpBHmylQ", "NASA", "en", "science"),
)
_workers = ThreadPoolExecutor(max_workers=3, thread_name_prefix="channels")


def video_edition():
    """Interleave publishers. One slow channel never holds up the page."""
    now = time.monotonic()
    cutoff = (datetime.now(timezone.utc) - _Channel.age).isoformat()
    with _lock:
        for feed in _catalog:
            if not feed.loading and now >= feed.due:
                feed.loading = True
                _workers.submit(feed.refresh)
        pending = any(feed.loading for feed in _catalog)
        delay = 3 if pending else max(1, round(min(feed.due for feed in _catalog) - now))
        # Keep order stable between responses, including ties. Never modify
        # the cached cards for another viewer or include arbitrary embed HTML.
        entries = []
        seen = set()
        for index in range(max(len(feed.cards) for feed in _catalog)):
            for feed in _catalog:
                if index >= len(feed.cards):
                    continue
                card = feed.cards[index]
                if card["date"] < cutoff or card["link"] in seen:
                    continue
                seen.add(card["link"])
                entries.append(dict(card, topic=feed.topic,
                                    moods=[key for key in reco.MOODS
                                           if reco.mood_match(key, card["title"])]))
        return {"items": entries, "pending": pending, "retryAfter": delay}
