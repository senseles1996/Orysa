"""Check an isolated lab via the local HTTP listener. Never follow redirects."""
from contextlib import closing
from http.client import HTTPConnection
import json
import re
from urllib.parse import urlencode


def verify(port, access):
    """Check ingress, identities and a persistent direct message without logging payloads."""
    phase = "guest"

    def request(path, status=200, cookie=None, form=None, payload=None):
        headers = {"Host": access.host, "Origin": "https://" + access.host,
                   "X-Forwarded-Proto": "https"}
        if cookie:
            headers["Cookie"] = cookie
        body = None
        if form is not None:
            body = urlencode(form)
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        elif payload is not None:
            body = json.dumps(payload)
            headers.update({"Content-Type": "application/json", "Accept": "application/json",
                            "X-CSRF-Token": csrf})
        with closing(HTTPConnection("127.0.0.1", port, timeout=8)) as conn:
            conn.request("POST" if body is not None else "GET", path, body, headers)
            response = conn.getresponse()
            data = response.read()
            session = response.getheader("Set-Cookie", "").split(";", 1)[0]
            if response.status != status or (status == 403 and session):
                raise ValueError
            return session, data

    def api(path, cookie, payload=None, status=200):
        return json.loads(request(path, status, cookie, payload=payload)[1])

    def login(who):
        session, _ = request("/lab", 303, form={"key": access.key, "who": who})
        if not session or api("/api/v1/me", session)["data"]["username"] != "lab_" + who:
            raise ValueError
        return session

    try:
        request("/api/v1/me", 403)
        phase = "invalid login"
        request("/lab", 403, form={"key": "invalid", "who": "a"})
        phase = "identity"
        sender, recipient = login("a"), login("b")
        phase = "session"
        page = request("/play", cookie=sender)[1]
        csrf = re.search(rb'name="csrf-token" content="([^"]+)"', page)[1].decode("ascii")
        phase = "receipt"
        key = "orysa_lab_canary_v1"
        message = "Orysa Lab · Перевірка доставки"
        receipt = api("/messages/lab_b/receipt", sender, {"kind": "dm", "client_message_id": key})
        if receipt["state"] == "unknown":
            phase = "initial delivery"
            if api("/messages/lab_a/poll?after=0", recipient)["messages"]:
                raise ValueError
            receipt = api("/messages/lab_b", sender, {
                "client_message_id": key, "body": message, "silent": True}, 201)
            result = "created"
        elif receipt["state"] == "sent":
            result = "restored"
        else:
            raise ValueError
        phase = "recipient visibility"
        mid = int(receipt["id"])
        inbox = api(f"/messages/lab_a/poll?after={mid - 1}", recipient)["messages"]
        if not inbox or inbox[0]["id"] != mid or inbox[0]["mine"] is not False or inbox[0]["body"] != message:
            raise ValueError
        return result
    except Exception:
        raise RuntimeError("Lab verification failed at " + phase) from None
