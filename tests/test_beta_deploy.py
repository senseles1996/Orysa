"""Сухий прогін закритої бети: Railway-оточення, admin reset, квоти.

Запуск із кореня: python3 -m unittest tests.test_beta_deploy
"""

import http.client
import json
import os
import re
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as social_app  # noqa: E402


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def request(port, method, path, data=None, cookies=None):
    body = None
    headers = {}
    if data is not None:
        body = urllib.parse.urlencode(data)
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if cookies:
        headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in cookies.items())
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read().decode("utf-8", errors="replace")
    hdrs = {}
    jar = dict(cookies or {})
    for key, value in resp.getheaders():
        hdrs.setdefault(key.lower(), []).append(value)
        if key.lower() == "set-cookie":
            pair = value.split(";", 1)[0]
            if "=" in pair:
                name, val = pair.split("=", 1)
                if val:
                    jar[name.strip()] = val.strip()
    conn.close()
    return resp.status, hdrs, raw, jar


class BetaDeployDryRunTest(unittest.TestCase):
    def test_railway_env_dry_run_and_admin_reset(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            port = free_port()
            env = dict(os.environ)
            env.update({
                "HOST": "127.0.0.1", "PORT": str(port),
                "DATABASE_PATH": str(data / "social.db"),
                "UPLOAD_DIR": str(data / "uploads"),
                "COOKIE_SECURE": "1", "TRUST_PROXY": "1",
                "WORKERS": "1", "PBKDF2_ITERATIONS": "1000",
                "DISK_MIN_FREE_MB": "1", "USER_MEDIA_QUOTA_MB": "1024",
                "REGISTRATION_MODE": "invite",
                "BOOTSTRAP_SECRET": "dry-run-secret-0123456789abcdefg",
            })
            proc = subprocess.Popen(
                [sys.executable, "app.py"], cwd=ROOT, env=env,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            try:
                deadline = time.time() + 30
                health = None
                while time.time() < deadline:
                    if proc.poll() is not None:
                        out = proc.stdout.read() if proc.stdout else ""
                        self.fail(f"сервер впав на старті: {out}")
                    try:
                        status, _, body, _ = request(port, "GET", "/health")
                        if status == 200:
                            health = json.loads(body)
                            break
                    except OSError:
                        time.sleep(0.2)
                self.assertIsNotNone(health, "health не відповів за 30 с")
                self.assertTrue(health["ok"])

                status, _, body, _ = request(port, "GET", "/ready")
                self.assertEqual(status, 200, body)
                ready = json.loads(body)
                self.assertEqual(ready["checks"]["disk"], "ok")
                self.assertIsInstance(ready["disk_free_mb"], int)

                status, hdrs, body, jar = request(port, "POST", "/register", {
                    "username": "beta_owner", "display_name": "Власник",
                    "password": "first-password-1",
                    "date_of_birth": "1990-01-01", "rules_accepted": "1",
                    "invite_code": "dry-run-secret-0123456789abcdefg"})
                self.assertEqual(status, 303, body)
                self.assertIn("session", jar)
                cookie = hdrs["set-cookie"][0]
                self.assertIn("Secure", cookie)
                self.assertIn("HttpOnly", cookie)
                import sqlite3 as _sq
                with _sq.connect(data / "social.db") as _c:
                    row = _c.execute("SELECT is_admin, beta_tester FROM users"
                                     " WHERE username='beta_owner'").fetchone()
                self.assertEqual(row, (1, 1), "bootstrap-власник = адмін")
                status, _, body, _ = request(
                    port, "GET", "/api/username-available?u=beta_owner")
                avail = json.loads(body)
                self.assertFalse(avail["available"])
                self.assertTrue(avail["suggestions"])
                status, _, body, _ = request(
                    port, "GET", "/api/username-available?u=free_name_1")
                self.assertTrue(json.loads(body)["available"])
                status, _, body, _ = request(
                    port, "GET", "/api/username-available?u=orysa")
                self.assertFalse(json.loads(body)["available"])

                # Пошти нема: оператор скидає пароль через CLI.
                reset = subprocess.run(
                    [sys.executable, "scripts/admin.py", "--db",
                     str(data / "social.db"), "reset-password", "beta_owner"],
                    cwd=ROOT, env=env, capture_output=True, text=True,
                    timeout=30)
                self.assertEqual(reset.returncode, 0, reset.stderr)
                match = re.search(r"пароль для beta_owner: (\S+)", reset.stdout)
                self.assertIsNotNone(match, reset.stdout)
                temp_password = match.group(1)

                # Старий пароль і стара сесія мертві, тимчасовий працює.
                status, _, _, _ = request(port, "POST", "/login", {
                    "username": "beta_owner",
                    "password": "first-password-1"})
                self.assertEqual(status, 401)
                status, _, body, jar2 = request(port, "POST", "/login", {
                    "username": "beta_owner", "password": temp_password})
                self.assertEqual(status, 303, body)
                self.assertIn("session", jar2)
                self.assertNotEqual(jar["session"], jar2["session"])

                # Закрита бета: другий акаунт без коду не реєструється.
                status, _, body, _ = request(port, "POST", "/register", {
                    "username": "stranger", "display_name": "Чужий",
                    "password": "stranger-pass-1",
                    "date_of_birth": "1990-01-01", "rules_accepted": "1"})
                self.assertEqual(status, 400, body)
                # З дійсним кодом — реєструється і стає бета-тестером.
                import hashlib
                code = "ORYSA-test-invite-code"
                conn0 = sqlite3.connect(data / "social.db")
                try:
                    conn0.execute(
                        "INSERT INTO beta_invites (code_hash, wave,"
                        " max_uses, created_at) VALUES (?, 1, 1, ?)",
                        (hashlib.sha256(code.encode()).hexdigest(),
                         "2026-12-14T00:00:00+00:00"))
                    conn0.commit()
                finally:
                    conn0.close()
                status, _, body, jar3 = request(port, "POST", "/register", {
                    "username": "invited_one", "display_name": "Запрошений",
                    "password": "invited-pass-1", "invite_code": code,
                    "date_of_birth": "1990-01-01", "rules_accepted": "1"})
                self.assertEqual(status, 303, body)
                self.assertIn("session", jar3)

                conn = sqlite3.connect(data / "social.db")
                try:
                    audit = conn.execute(
                        "SELECT COUNT(*) FROM audit_log"
                        " WHERE action = 'admin_password_reset'").fetchone()[0]
                finally:
                    conn.close()
                self.assertEqual(audit, 1)
                conn = sqlite3.connect(data / "social.db")
                try:
                    tester = conn.execute(
                        "SELECT beta_tester FROM users"
                        " WHERE username = 'invited_one'").fetchone()[0]
                    uses = conn.execute(
                        "SELECT uses FROM beta_invites").fetchone()[0]
                finally:
                    conn.close()
                self.assertEqual(tester, 1)
                self.assertEqual(uses, 1)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()

    def test_media_guard_disk_and_quota(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            db_path = tmp_path / "social.db"
            uploads = tmp_path / "uploads"
            uploads.mkdir()
            social_app.init_db(str(db_path))
            name = "a" * 32 + ".png"
            (uploads / name).write_bytes(b"x" * (2 * 1024 * 1024))
            with social_app.connect(str(db_path)) as conn:
                conn.execute(
                    "INSERT INTO users (username, display_name, bio,"
                    " password_hash, created_at) VALUES (?, ?, '', ?, ?)",
                    ("quota_user", "Квота", "hash", social_app.now_iso()))
                uid = conn.execute(
                    "SELECT id FROM users WHERE username = 'quota_user'"
                ).fetchone()[0]
                conn.execute(
                    "INSERT INTO posts (author_id, body, image_name,"
                    " created_at) VALUES (?, '', ?, ?)",
                    (uid, name, social_app.now_iso()))
                conn.commit()
                handler = social_app.SocialHandler.__new__(
                    social_app.SocialHandler)
                handler.upload_dir = str(uploads)
                user = {"id": uid}
                with mock.patch.dict(os.environ,
                                     {"USER_MEDIA_QUOTA_MB": "1",
                                      "DISK_MIN_FREE_MB": "1"}):
                    self.assertIn("ліміту медіа",
                                  handler._media_guard(conn, user, 10))
                with mock.patch.dict(os.environ,
                                     {"USER_MEDIA_QUOTA_MB": "0",
                                      "DISK_MIN_FREE_MB": "999999999"}):
                    self.assertIn("закінчується місце",
                                  handler._media_guard(conn, user, 10))
                with mock.patch.dict(os.environ,
                                     {"USER_MEDIA_QUOTA_MB": "0",
                                      "DISK_MIN_FREE_MB": "1"}):
                    self.assertIsNone(handler._media_guard(conn, user, 10))

    def test_media_visibility_and_voice_block(self):
        import threading
        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "social.db")
            server = social_app.make_server("127.0.0.1", 0, db_path)
            for bucket in server.rate_limits:
                server.rate_limits[bucket] = (100000, 3600)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever,
                                      daemon=True)
            thread.start()
            try:
                status, _, body, jar = request(port, "POST", "/register", {
                    "username": "media_owner", "display_name": "Власник",
                    "password": "media-pass-1",
                    "date_of_birth": "1990-01-01", "rules_accepted": "1"})
                self.assertEqual(status, 303, body)
                uploads = Path(tmp) / "uploads"
                uploads.mkdir(exist_ok=True)
                name = "c" * 32 + ".png"
                (uploads / name).write_bytes(b"\x89PNG close")
                voice = "d" * 32 + ".webm"
                (uploads / voice).write_bytes(b"voice")
                with social_app.connect(db_path) as conn:
                    uid = conn.execute(
                        "SELECT id FROM users WHERE username = 'media_owner'"
                    ).fetchone()[0]
                    conn.execute(
                        "INSERT INTO posts (author_id, body, image_name,"
                        " audience, status, created_at)"
                        " VALUES (?, '', ?, 'close', 'published', ?)",
                        (uid, name, social_app.now_iso()))
                    conn.commit()
                # Гість не бачить close-медіа за прямим посиланням.
                status, _, _, _ = request(port, "GET", f"/media/{name}")
                self.assertEqual(status, 404)
                # Власник бачить.
                status, _, _, _ = request(port, "GET", f"/media/{name}",
                                          cookies=jar)
                self.assertEqual(status, 200)
                # Голосове через /media не віддається нікому.
                status, _, _, _ = request(port, "GET", f"/media/{voice}",
                                          cookies=jar)
                self.assertEqual(status, 404)  # orphan webm без допису: fail-closed
                audio = "e" * 32 + ".ogg"
                (uploads / audio).write_bytes(b"voice")
                status, _, _, _ = request(port, "GET", f"/media/{audio}",
                                          cookies=jar)
                self.assertEqual(status, 404)
            finally:
                server.shutdown()
                server.server_close()

    def test_railway_config_files(self):
        toml = (ROOT / "railway.toml").read_text(encoding="utf-8")
        self.assertIn('builder = "DOCKERFILE"', toml)
        self.assertIn('healthcheckPath = "/health"', toml)
        entry = (ROOT / "docker-entrypoint.sh").read_text(encoding="utf-8")
        self.assertIn("runuser -u orysa", entry)
        docker = (ROOT / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("docker-entrypoint.sh", docker)
        self.assertNotIn("\nUSER orysa", docker)


if __name__ == "__main__":
    unittest.main()
