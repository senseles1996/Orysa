"""On-demand public radio metadata. No audio, station URLs or user data are proxied."""
from http.client import HTTPException
import json
import random
import re
import threading
import time
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener


_REGIONS = ("UA", "US", "ES", "PL", "world")
_MIRRORS = ("fi1.api.radio-browser.info", "de1.api.radio-browser.info")
_DISCOVERY = "https://all.api.radio-browser.info/json/servers"
_NOW_PLAYING = "https://radio.midnightradio.cloud/api/nowplaying/midnight-radio"
_ERRORS = (OSError, HTTPException, ValueError, RecursionError)
_cache = {}
_refresh = {key: threading.Lock() for key in (*_REGIONS, "servers", "song")}


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = build_opener(_NoRedirect)


def _get(url, size, timeout):
    request = Request(url, headers={"User-Agent": "Orysa/1.0 (https://github.com/senseles1996/Orysa)",
                                   "Accept": "application/json"})
    with _opener.open(request, timeout=timeout) as response:
        data = response.read(size + 1)
        if response.status != 200 or len(data) > size:
            raise ValueError
        return json.loads(data)


def _cached(key, ttl, max_age, load):
    """Only the first request refreshes a key. Concurrent callers never wait on I/O."""
    lock = _refresh[key]
    if lock.acquire(blocking=False):
        try:
            retry, saved, value = _cache.get(key, (0, 0, None))
            if time.monotonic() >= retry:
                try:
                    value = load()
                except _ERRORS:
                    # Back off even on a cold miss. Never extend the age of stale data.
                    retry = time.monotonic() + 15
                else:
                    saved = time.monotonic()
                    retry = saved + ttl
                _cache[key] = (retry, saved, value)
        finally:
            lock.release()
    _, saved, value = _cache.get(key, (0, 0, None))
    age = time.monotonic() - saved
    return (value if age < max_age else None), value is None or age >= ttl


def _discover():
    rows = _get(_DISCOVERY, 16384, 3)
    if not isinstance(rows, list):
        raise ValueError
    hosts = {row["name"] for row in rows if isinstance(row, dict)
             and isinstance(row.get("name"), str)
             and re.fullmatch(r"[a-z]{2}[1-9][0-9]?\.api\.radio-browser\.info", row["name"])}
    if not hosts:
        raise ValueError
    return tuple(hosts)


def _text(value, limit):
    if not isinstance(value, str):
        return ""
    value = "".join(c for c in " ".join(value[:512].split()) if c.isprintable())
    if re.search(r"://|www\.|[<>]", value, re.I):
        return ""
    return value[:limit].strip()


def _stations(rows, region):
    if not isinstance(rows, list):
        return []
    result = {}
    for row in rows[:80]:
        if not isinstance(row, dict) or row.get("lastcheckok") != 1 or row.get("ssl_error"):
            continue
        url = row.get("url_resolved") or row.get("url")
        if not isinstance(url, str) or not url.startswith("https://"):
            continue
        uid, country = row.get("stationuuid"), row.get("countrycode")
        if not isinstance(uid, str) or not re.fullmatch(
                r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", uid, re.I | re.ASCII):
            continue
        if not isinstance(country, str) or not re.fullmatch("[A-Z]{2}", country):
            continue
        name = _text(row.get("name"), 80)
        if not name or (region != "world" and country != region):
            continue
        tags = row.get("tags")
        parts = tags[:512].split(",") if isinstance(tags, str) else []
        labels = [label for part in parts if (label := _text(part, 32))]
        uid = uid.lower()
        result.setdefault(uid, {"id": uid, "name": name, "country": country,
                                "tags": " · ".join(labels[:3])})
    return list(result.values())


def _search(region):
    mirrors, _ = _cached("servers", 3600, 86400, _discover)
    hosts = list(mirrors or _MIRRORS)
    random.shuffle(hosts)
    hosts.extend(host for host in _MIRRORS if host not in hosts)
    params = {} if region == "world" else {"countrycode": region}
    params.update(limit=80, hidebroken="true", is_https="true", order="clickcount", reverse="true")
    for host in hosts[:2]:
        try:
            rows = _get(f"https://{host}/json/stations/search?{urlencode(params)}", 262144, 5)
        except _ERRORS:
            continue
        stations = _stations(rows, region)
        if stations:
            return stations
    raise ValueError


def directory(region):
    if region not in _REGIONS:
        raise ValueError
    stations, stale = _cached(region, 600, 86400, lambda: _search(region))
    return {"stations": stations or [], "stale": stale}


def _song():
    data = _get(_NOW_PLAYING, 65536, 3)
    for key in ("now_playing", "song", "text"):
        if not isinstance(data, dict) or key not in data:
            raise ValueError
        data = data[key]
    return _text(data, 160)


def now_playing():
    title, _ = _cached("song", 30, 90, _song)
    return {"title": title or ""}
