"""Optional coturn REST credentials on successful call admission responses."""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import time
from urllib.parse import urlsplit

import app
import providers
import managed_turn


def admitted(path: str, status: int, data: dict) -> bool:
    if path == "/calls":
        return status == 201 and data.get("status") == "ringing"
    if re.fullmatch(r"/calls/[0-9]+/accept", path):
        return status == 200 and data.get("status") == "accepted"
    if (re.fullmatch(r"/groups/[^/]+/channels/[0-9]+/call/start", path)
            or re.fullmatch(r"/group-calls/[0-9]+/join", path)):
        return status in (200, 201) and data.get("ok") is True and bool(data.get("room"))
    return False


def issue_turn() -> dict | None:
    config = providers.turn_config()
    if not config:
        return managed_turn.issue()
    urls, secret = config
    # coturn REST uses a Unix expiry and HMAC-SHA1. No profile identifier.
    username = f"{int(time.time()) + 3600}:{secrets.token_hex(12)}"
    digest = hmac.new(secret, username.encode("ascii"), hashlib.sha1).digest()
    return {"urls": urls, "username": username,
            "credential": base64.b64encode(digest).decode("ascii")}


class TurnHandler(app.SocialHandler):
    def _send_json(self, payload, status=200, extra_headers=None):
        # Authentication, CSRF, blocking and room checks run in the original
        # handlers. Do not issue credentials on GET, polling or signalling.
        if (self.command == "POST" and isinstance(payload, dict)
                and admitted(urlsplit(self.path).path, status, payload)):
            turn = issue_turn()
            if turn:
                payload = {**payload, "turn": turn}
        super()._send_json(payload, status, extra_headers)


if __name__ == "__main__":
    # make_server derives the bound handler from this class in each worker.
    app.SocialHandler = TurnHandler
    app.main()
