"""Disposable Orysa server for controlled tests. Never import this from app.py."""
import argparse
import contextlib
import json
import os
from pathlib import Path
import secrets
import signal
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
MARKER = ".orysa-lab-v1"


def sandbox():
    # Child process only. Never inherit deployment or integration credentials.
    for key in set(os.environ) - {"PATH", "LANG", "LC_ALL", "TZ", "SYSTEMROOT"}:
        del os.environ[key]
    os.environ.update(REGISTRATION_MODE="invite", USER_MEDIA_QUOTA_MB="32",
                      MAX_CONNECTIONS="24", COOKIE_SECURE="0")
    os.umask(0o077)

    def offline(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            raise PermissionError("QA server does not contact remote services")
    sys.addaudithook(offline)


def data_directory(root):
    if root.is_symlink():
        raise ValueError("Refusing symlink")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    marker = root / MARKER
    if not any(root.iterdir()):
        marker.write_text("synthetic only\n")
    if (marker.is_symlink() or not marker.is_file() or
            marker.read_text() != "synthetic only\n" or
            any(p.is_symlink() or p.name not in {
                MARKER, "lab.db", "lab.db-wal", "lab.db-shm", "lab.db-journal", "media"
            } for p in root.iterdir())):
        raise ValueError("Expected an empty or previously initialized QA directory")
    return str(root / "lab.db"), str(root / "media")


def seed(app, db):
    with contextlib.closing(app.connect(db)) as conn, conn:
        ids = []
        for suffix in ("a", "b"):
            username = "lab_" + suffix
            row = conn.execute("SELECT id FROM users WHERE username=? AND is_admin=0",
                               (username,)).fetchone()
            if row:
                ids.append(row["id"])
                continue
            ids.append(conn.execute(
                "INSERT INTO users(username,display_name,password_hash,age_band,"
                "rules_accepted_at,created_at) VALUES (?,?,?,'18+',?,?)",
                (username, "Orysa QA " + suffix.upper(), app.hash_password(secrets.token_urlsafe(36)),
                 app.now_iso(), app.now_iso())).lastrowid)
        conn.execute("DELETE FROM sessions")
    return ids


def create_lab(root, port, *, access=None, bind="127.0.0.1"):
    if access is None and bind != "127.0.0.1":
        raise ValueError("Native bootstrap requires loopback")
    db, media = data_directory(root)
    sys.path.insert(0, str(ROOT))
    import app
    if access:
        os.environ["COOKIE_SECURE"] = "1"
    server = app.make_server(bind, port, db, media)
    ids = seed(app, db)
    authority = access.host if access else f"127.0.0.1:{server.server_port}"
    ws = ("wss://" if access else "ws://") + authority
    paths = [] if access else ["/qa-start/" + secrets.token_urlsafe(32) for _ in ids]
    pending = dict(zip(paths, ids))
    expires = time.monotonic() + 600
    guard = threading.Lock()
    sessions = {}

    class LabHandler(server.RequestHandlerClass):
        def log_message(self, *args):
            pass

        def end_headers(self):
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Robots-Tag", "noindex, nofollow")
            self.send_header("Content-Security-Policy",
                             "connect-src 'self' " + ws + "; img-src 'self' data: blob:; "
                             "media-src 'self' data: blob:; frame-src 'none'; form-action 'self'; "
                             "frame-ancestors 'none'; worker-src 'self' blob:")
            super().end_headers()

        def finish_request_qa(self, status, token=None):
            self.close_connection = True
            self.send_response(status)
            if token:
                self.send_header(*self._cookie_header(token, 3600))
                self.send_header("Location", "/play")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _dispatch(self, method):
            if self.path == "/health" and method == "GET":
                return self.finish_request_qa(200)
            if self.headers.get("Host") != authority:
                return self.finish_request_qa(403)
            if access and self.headers.get("X-Forwarded-Proto") != "https":
                return self.finish_request_qa(403)
            now = time.monotonic()
            with guard:
                uid = pending.pop(self.path, None) if self.command == "GET" and now < expires else None
                allowed = sessions.get(self._session_cookie_value(), 0) > now
            if access and self.path == "/lab":
                if self.command == "GET":
                    return access.form(self)
                uid = access.authenticate(self, ids)
                if uid is None:
                    return self.finish_request_qa(403)
            if uid is not None:
                with contextlib.closing(app.connect(db)) as conn:
                    token, _ = app.create_session(conn, uid, "Orysa Lab")
                with guard:
                    for old in [k for k, t in sessions.items() if t <= now]:
                        del sessions[old]
                    sessions[token] = now + 3600
                return self.finish_request_qa(303, token)
            if not allowed or self.path.startswith("/qa-start/"):
                return self.finish_request_qa(403)
            super()._dispatch(method)

    server.RequestHandlerClass = LabHandler
    if access:
        return server, None
    return server, {"base_url": "http://" + authority, "entry_path": paths[0],
                    "second_path": paths[1]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--native-info", type=Path, required=True)
    parser.add_argument("--state-dir", type=Path, help="Empty private folder to test restarts")
    args = parser.parse_args()
    target = args.native_info.resolve()
    if target.is_relative_to(ROOT):
        parser.error("Store the one-time entry file outside the repository")
    sandbox()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    with tempfile.TemporaryDirectory(prefix="orysa-lab-") as tmp:
        server, info = create_lab(args.state_dir or Path(tmp), args.port)
        with server:
            with target.open("x") as handle:
                inode = os.fstat(handle.fileno())
                json.dump(info, handle)
            try:
                print("Orysa Lab on loopback port", server.server_port, flush=True)
                server.serve_forever()
            finally:
                if target.exists() and os.path.samestat(inode, target.stat()):
                    target.unlink()


if __name__ == "__main__":
    main()
