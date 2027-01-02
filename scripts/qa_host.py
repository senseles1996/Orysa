"""Optional private HTTPS test service. Never used by the production entrypoint."""
from contextlib import nullcontext
import os
from pathlib import Path
import re
import secrets
import tempfile
from urllib.parse import parse_qs

if __package__:
    from .qa_server import sandbox, create_lab
else:
    from qa_server import sandbox, create_lab

FORM = """<!doctype html>
<html lang="uk"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Тестове середовище Orysa</title>
<style>
body{margin:0;background:#131423;color:#fff;font:17px system-ui}
main{max-width:22em;padding:12vh 24px;margin:auto}
h1{margin-bottom:0}p{color:#ced1e8;line-height:1.55}
input,button{font:inherit;width:100%;box-sizing:border-box;padding:14px;
border-radius:16px;border:0;margin:9px 0;background:#272b46;color:white}
button{background:#bcf5dc;color:#132135;font-weight:650}
button+button{background:#d6c5ff}
</style>
<main><h1>Orysa Lab</h1><p>Приватний тестовий сервер. Тут діють вигадані профілі.
Не додавай особистих даних і не вводь пароль від Orysa.</p>
<form method="post" action="/lab" autocomplete="off">
<label>Ключ лабораторії<input name="key" type="password" required maxlength="128"
autocomplete="off"></label>
<button name="who" value="a">Увійти як A</button>
<button name="who" value="b">Увійти як B</button></form></main></html>""".encode()


class Access:
    def __init__(self, host, key):
        if (not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,61}\.up\.railway\.app", host)
                or host == "orysa-production.up.railway.app"):
            raise ValueError("A separate Railway domain is required")
        if not re.fullmatch(r"[a-zA-Z0-9_-]{43,128}", key):
            raise ValueError("Expected an independent random lab key")
        self.host, self.key = host, key

    def form(self, handler):
        handler.send_response(200)
        handler.send_header("Content-Type", "text/html; charset=utf-8")
        handler.send_header("Content-Security-Policy",
                            "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'")
        handler.send_header("Cache-Control", "no-store")
        handler.send_header("Content-Length", str(len(FORM)))
        handler.end_headers()
        handler.wfile.write(FORM)

    def authenticate(self, handler, ids):
        if (handler.command != "POST" or handler.headers.get("Origin") != "https://" + self.host or
                handler.headers.get_content_type() != "application/x-www-form-urlencoded" or
                "Transfer-Encoding" in handler.headers):
            return None
        try:
            size = int(handler.headers.get("Content-Length", "0"))
            if not 1 <= size <= 512:
                return None
            values = parse_qs(handler.rfile.read(size).decode("ascii"), strict_parsing=True, max_num_fields=2)
            key, = values["key"]
            who, = values["who"]
            if who in ("a", "b") and secrets.compare_digest(key.encode("ascii"), self.key.encode("ascii")):
                return ids[who == "b"]
        except (ValueError, KeyError):
            pass
        return None


def main():
    if (os.environ.get("ORYSA_LAB_ONLY") != "1" or
            os.environ.get("RAILWAY_ENVIRONMENT_NAME") != "staging" or
            os.environ.get("RAILWAY_SERVICE_NAME") != "orysa-lab"):
        raise SystemExit("Dedicated orysa-lab staging service required")
    access = Access(os.environ.get("RAILWAY_PUBLIC_DOMAIN", ""), os.environ.get("ORYSA_LAB_KEY", ""))
    port = int(os.environ.get("PORT", "8000"))
    storage = os.environ.get("RAILWAY_VOLUME_MOUNT_PATH")
    if storage and storage != "/lab-data":
        raise SystemExit("Unexpected volume")
    sandbox()
    with (nullcontext("/lab-data/qa") if storage else tempfile.TemporaryDirectory()) as directory:
        server, _ = create_lab(Path(directory), port, access=access, bind="0.0.0.0")
        with server:
            server.serve_forever()


if __name__ == "__main__":
    main()
