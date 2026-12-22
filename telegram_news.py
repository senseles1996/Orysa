"""Opt-in news from public channels approved for republication.

Use a dedicated bot without a webhook. getUpdates consumes that bot's queue,
including skipped updates. Neither the cursor nor articles are stored on disk.
"""
from datetime import datetime, timezone
from http.client import HTTPSConnection
import json
import os
import re
import threading
import time

_MAX_AGE = 24 * 3600
_MAX_POSTS = 12
_BATCH = 25
_MAX_BYTES = 1_000_000
_lock = threading.Lock()
_feed = None


def _config():
    token = os.getenv("ORYSA_NEWS_TELEGRAM_TOKEN", "").strip()
    raw = os.getenv("ORYSA_NEWS_TELEGRAM_CHANNELS", "").strip()
    if not re.fullmatch(r"[1-9][0-9]{0,15}:[a-zA-Z0-9_-]{30,64}", token) or not raw or len(raw) > 2048:
        return None
    channels = {}
    names = set()
    for entry in raw.split(","):
        match = re.fullmatch(r"@([a-z][a-z0-9_]{4,31}):(-100[0-9]{5,12})(?::(uk|en))?", entry.strip().lower())
        if not match:
            return None
        name, number, lang = match.groups()
        if int(number) in channels or name in names:
            return None
        channels[int(number)] = (name, lang or "uk")
        names.add(name)
    return token, channels


def enabled():
    return _config() is not None


def _updates(token, offset):
    """Fixed HTTPS origin, no redirects. Never log URLs or response bodies."""
    payload = json.dumps({"offset": offset, "limit": _BATCH, "timeout": 2,
                          "allowed_updates": ["channel_post", "edited_channel_post"]})
    connection = HTTPSConnection("api.telegram.org", timeout=5)
    try:
        connection.request("POST", f"/bot{token}/getUpdates", payload, {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError("news unavailable")
        data = response.read(_MAX_BYTES + 1)
        if len(data) > _MAX_BYTES:
            raise ValueError("oversized response")
        result = json.loads(data)
        if not isinstance(result, dict) or result.get("ok") is not True:
            raise ValueError("invalid response")
        updates = result.get("result")
        if not isinstance(updates, list) or len(updates) > _BATCH:
            raise ValueError("invalid batch")
        return updates
    finally:
        connection.close()


def _article(post, name, lang, now):
    if (any(key.startswith("forward_") for key in post) or post.get("is_automatic_forward")
            or post.get("has_protected_content") or post.get("is_paid_post") or post.get("paid_media")):
        return None
    stamp = post.get("date")
    if type(stamp) is not int or not now - _MAX_AGE <= stamp <= now + 300:
        return None
    text = post.get("text") or post.get("caption")
    if not isinstance(text, str) or len(text) > 4096 or re.search(r"[\ud800-\udfff\x00]", text):
        return None
    # Never expose hidden text or resolve entity URLs, media, or embedded posts.
    entities = post.get("entities" if post.get("text") else "caption_entities", [])
    if not isinstance(entities, list) or any(not isinstance(e, dict) or e.get("type") == "spoiler" for e in entities):
        return None
    lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    if not lines or len(lines) > 65:
        return None
    if len(lines) > 1 and len(lines[0]) <= 200:
        title = lines.pop(0)
    else:
        title = re.split(r"(?<=[.!?…])\s", lines[0], maxsplit=1)[0]
        if len(title) > 200:
            title = title[:199].rsplit(" ", 1)[0] + "…"
    return dict(title=title, source=f"@{name} · Telegram", lang=lang,
                date=datetime.fromtimestamp(stamp, timezone.utc).isoformat(),
                link=f"https://t.me/{name}/{post['message_id']}", video=False, body=lines)


class _Feed:
    def __init__(self, config):
        self.config = config
        self.posts = {}
        self.offset = self.due = 0
        self.loading = False

    def merge(self, updates, now):
        _, channels = self.config
        posts = self.posts.copy()
        offset = self.offset
        # Sort by Telegram update ID so a retried original cannot override an edit.
        valid = [u for u in updates if isinstance(u, dict) and type(u.get("update_id")) is int
                 and self.offset <= u["update_id"] < 2**52]
        for update in sorted(valid, key=lambda u: u["update_id"]):
            if update["update_id"] < offset:
                continue
            offset = update["update_id"] + 1
            post = update.get("edited_channel_post", update.get("channel_post"))
            if not isinstance(post, dict) or not isinstance(post.get("chat"), dict):
                continue
            chat = post["chat"]
            channel, mid = chat.get("id"), post.get("message_id")
            if type(channel) is not int or channel not in channels:
                continue
            name, lang = channels[channel]
            username = chat.get("username")
            if (chat.get("type") != "channel" or not isinstance(username, str)
                    or not username.isascii() or username.lower() != name or chat.get("has_protected_content")):
                # A renamed or newly private channel must not keep old public links.
                posts = {k: v for k, v in posts.items() if k[0] != channel}
                continue
            if type(mid) is not int or not 0 < mid < 2**52:
                continue
            key = channel, mid
            posts.pop(key, None)  # Also retract edits which no longer qualify.
            card = _article(post, name, lang, now)
            if card:
                posts[key] = (post["date"], card)
        latest = sorted(posts.items(), key=lambda pair: pair[1][0], reverse=True)
        return dict(latest[:_MAX_POSTS]), offset

    def refresh(self):
        try:
            updates = _updates(self.config[0], self.offset)
            posts, offset = self.merge(updates, time.time())
            wait = 3 if len(updates) == _BATCH else 30
        except Exception:
            # Even transport errors may include the secret Bot API path.
            posts, offset, wait = self.posts, self.offset, 60
        with _lock:
            self.posts, self.offset = posts, offset
            self.due = time.monotonic() + wait
            self.loading = False


def edition():
    """Return a bounded snapshot immediately, at most one background poll per bot."""
    global _feed
    config = _config()
    with _lock:
        if not config:
            _feed = None
            return []
        if _feed is None or _feed.config != config:
            _feed = _Feed(config)
        if not _feed.loading and time.monotonic() >= _feed.due:
            _feed.loading = True
            try:
                threading.Thread(target=_feed.refresh, daemon=True).start()
            except RuntimeError:
                _feed.loading = False
                _feed.due = time.monotonic() + 60
        cutoff = time.time() - _MAX_AGE
        return [dict(card, body=card["body"].copy()) for stamp, card in _feed.posts.values() if stamp >= cutoff]
