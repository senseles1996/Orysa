"""Optional Cloudflare Realtime TURN broker for admitted calls only."""
import http.client
import json
import os
import re
from threading import BoundedSemaphore

_slots = BoundedSemaphore(3)
_ALLOWED = (
    "turn:turn.cloudflare.com:3478?transport=udp",
    "turn:turn.cloudflare.com:3478?transport=tcp",
    "turns:turn.cloudflare.com:443?transport=tcp",
    "turns:turn.cloudflare.com:5349?transport=tcp",
)


def config():
    key = os.getenv("CF_TURN_KEY_ID", "").strip()
    token = os.getenv("CF_TURN_API_TOKEN", "").strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{8,128}", key) and re.fullmatch(r"[!-~]{16,4096}", token):
        return key, token
    return None


def issue():
    settings = config()
    if not settings or not _slots.acquire(blocking=False):
        return None
    key, token = settings
    try:
        # Fixed HTTPS host, no redirects, no durable client or credential cache.
        conn = http.client.HTTPSConnection("rtc.live.cloudflare.com", timeout=2)
        try:
            conn.request("POST", f"/v1/turn/keys/{key}/credentials/generate-ice-servers",
                         body=b'{"ttl":3600}', headers={"Authorization": "Bearer " + token,
                                                     "Content-Type": "application/json"})
            response = conn.getresponse()
            if response.status != 201:
                return None
            raw = response.read(16385)
        finally:
            conn.close()
        if len(raw) > 16384:
            return None
        payload = json.loads(raw)
        entries = payload.get("iceServers") if isinstance(payload, dict) else None
        for entry in entries if isinstance(entries, list) else []:
            if not isinstance(entry, dict) or not isinstance(entry.get("urls"), list):
                continue
            urls = [url for url in _ALLOWED if url in entry["urls"]]
            user, password = entry.get("username"), entry.get("credential")
            if urls and all(isinstance(v, str) and 0 < len(v) <= 1024 and v != token
                            for v in (user, password)):
                return {"urls": urls, "username": user, "credential": password}
    except (OSError, ValueError, http.client.HTTPException, RecursionError):
        # Admission already committed. Keep direct ICE available during outages.
        return None
    finally:
        _slots.release()
    return None
