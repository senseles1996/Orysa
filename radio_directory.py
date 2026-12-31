"""On-demand public radio metadata. No audio, station URLs or user data are proxied."""
from http.client import HTTPException
from html import unescape
import json
import radio_library
import random
import re
import threading
import time
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener
from radio_stations import STATIONS


_REGIONS = ("UA", "US", "ES", "PL", "world")
_MIRRORS = ("fi1.api.radio-browser.info", "de1.api.radio-browser.info")
_DISCOVERY = "https://all.api.radio-browser.info/json/servers"
_NOW_PLAYING = "https://radio.midnightradio.cloud/api/nowplaying/midnight-radio"
_REVIEWED_STREAMS = {station["stream"]: key for key, station in STATIONS.items()}
_ERRORS = (OSError, HTTPException, ValueError, RecursionError)
_cache = {}
_candidates = {}
_refresh = {key: threading.Lock() for key in (*_REGIONS, "servers", *STATIONS)}


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = build_opener(_NoRedirect)


def _read(url, size, timeout, accept):
    request = Request(url, headers={"User-Agent": "Orysa/1.0 (https://github.com/senseles1996/Orysa)",
                                   "Accept": accept})
    with _opener.open(request, timeout=timeout) as response:
        data = response.read(size + 1)
        if response.status != 200 or len(data) > size:
            raise ValueError
        return data


def _get(url, size, timeout):
    return json.loads(_read(url, size, timeout, "application/json"))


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


def _stations(rows, region, candidates=None):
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
        if uid in result:
            continue
        item = {"id": uid, "name": name, "country": country, "tags": " · ".join(labels[:3])}
        # The player only uses the existing catalog, never a directory URL.
        for candidate in (url, row.get("url")):
            if isinstance(candidate, str) and candidate in _REVIEWED_STREAMS:
                item["station"] = _REVIEWED_STREAMS[candidate]
                break
        if "station" not in item and candidates is not None and str(row.get("codec", "")).upper() in {"MP3", "AAC", "AAC+"}:
            try:
                direct = radio_library._url(url)
                radio_library._check_publication(radio_library._name(name[:36]), direct, {})
            except ValueError:
                pass
            else:
                item["playable"] = True
                candidates[uid] = {"name": name, "url": direct}
        result[uid] = item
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
        candidates = {}
        stations = _stations(rows, region, candidates)
        if stations:
            _candidates[region] = (time.monotonic(), candidates)
            return stations
    raise ValueError


def directory(region):
    if region not in _REGIONS:
        raise ValueError
    stations, stale = _cached(region, 600, 86400, lambda: _search(region))
    return {"stations": stations or [], "stale": stale}


def private_candidate(uuid):
    # A mutation never requests the URL, and never trusts a URL supplied by a client.
    for saved, candidates in list(_candidates.values()):
        if time.monotonic() - saved < 86400 and uuid in candidates:
            return candidates[uuid]
    return None


def _sun_title():
    # SUN FM puts a length-prefixed ICY title after its first audio interval.
    # Read only that first block. No audio is retained or returned.
    req = Request(STATIONS["sunplus"]["stream"], headers={
        "User-Agent": "Orysa/1.0 (https://github.com/senseles1996/Orysa)", "Icy-MetaData": "1"})
    with _opener.open(req, timeout=5) as response:
        interval = int(response.headers.get("icy-metaint", "0"))
        if response.status != 200 or not 1 <= interval <= 65536 or len(response.read(interval)) != interval:
            raise ValueError
        length = response.read(1)
        if not length or not length[0]:
            raise ValueError
        block = response.read(length[0] * 16).decode("utf-8", errors="replace")
        title = re.search(r"StreamTitle='(.*?)';", block)
        return _text(title[1], 160) if title else ""


def _song(station="midnight"):
    if station == "sunplus":
        return _sun_title()
    if station in ("hitua", "black"):
        channel = "hitu" if station == "hitua" else "radio3black"
        songs = _get("https://o.tavr.media/" + channel, 131072, 5)
        if not isinstance(songs, list) or not songs or not isinstance(songs[0], dict):
            raise ValueError
        return " — ".join(filter(None, (_text(songs[0].get("singer"), 70), _text(songs[0].get("song"), 90))))
    if station == "ltbr":
        data = _get("https://stream.ltbr.fm/status-json.xsl", 65536, 5)
        stats = data.get("icestats") if isinstance(data, dict) else None
        sources = stats.get("source") if isinstance(stats, dict) else None
        for source in sources if isinstance(sources, list) else [sources]:
            if (isinstance(source, dict) and isinstance(source.get("listenurl"), str)
                    and source["listenurl"].endswith("/live")):
                return _text(source.get("title"), 160)
        raise ValueError
    if station == "sidewinder":
        data = _get("https://radiosidewinder.airtime.pro/api/live-info", 65536, 5)
        current = data.get("current") if isinstance(data, dict) else None
        if isinstance(current, dict) and isinstance(current.get("name"), str):
            return _text(unescape(current["name"]), 160)
        raise ValueError
    if station == "mdk":
        data = _get("https://radio.mdkband.com/now-playing.json", 65536, 5)
        if not isinstance(data, dict):
            raise ValueError
        return " — ".join(filter(None, (_text(data.get("artist"), 50), _text(data.get("track_title"), 100))))
    if station == "sinfonia":
        raw = _read("https://sinfonia-technica.com/sinfonia-technica/live/jetzt.txt", 4096, 5, "text/plain")
        return _text(raw.decode("utf-8-sig").partition("|")[0], 160)
    endpoints = {"midnight": _NOW_PLAYING, "airfm": "https://airfm.airstudio.lk/api/nowplaying/air_fm",
                 "oldforge": "https://radio.oldforge.tech/api/nowplaying/global",
                 "ericade": "https://radio.ericade.net/api/nowplaying/1"}
    if station not in endpoints:
        return ""
    data = _get(endpoints[station], 65536, 5)
    for key in ("now_playing", "song", "text"):
        if not isinstance(data, dict) or key not in data:
            raise ValueError
        data = data[key]
    return _text(data, 160)


def now_playing(station="midnight"):
    if station not in STATIONS:
        raise ValueError
    title, _ = _cached(station, 30, 90, lambda: _song(station))
    return {"title": title or ""}
