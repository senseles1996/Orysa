"""Passkeys: синтетичний автентифікатор ES256 проходить реєстрацію й
вхід; підроблений підпис, чужий origin і повторний challenge — ні."""

import base64
import hashlib
import json
import os
import secrets
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
import webauthn  # noqa: E402
from test_app import Client  # noqa: E402


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def cbor(value) -> bytes:
    if isinstance(value, int):
        if value >= 0:
            return _cbor_head(0, value)
        return _cbor_head(1, -1 - value)
    if isinstance(value, bytes):
        return _cbor_head(2, len(value)) + value
    if isinstance(value, str):
        raw = value.encode()
        return _cbor_head(3, len(raw)) + raw
    if isinstance(value, dict):
        out = _cbor_head(5, len(value))
        for key, item in value.items():
            out += cbor(key) + cbor(item)
        return out
    raise TypeError(value)


def _cbor_head(major: int, arg: int) -> bytes:
    if arg < 24:
        return bytes([(major << 5) | arg])
    if arg < 256:
        return bytes([(major << 5) | 24, arg])
    return bytes([(major << 5) | 25]) + arg.to_bytes(2, "big")


class FakeAuthenticator:
    """P-256 ключ + підпис ECDSA (детермінований k лише для тесту)."""

    def __init__(self):
        self.private = secrets.randbelow(webauthn._N - 1) + 1
        self.public = webauthn._mul(self.private)
        self.credential_id = secrets.token_bytes(32)
        self.sign_count = 0

    def _sign(self, message: bytes) -> bytes:
        z = int.from_bytes(hashlib.sha256(message).digest(), "big")
        k = (self.private * 7919 + z) % (webauthn._N - 1) + 1
        r = webauthn._mul(k)[0] % webauthn._N
        s = pow(k, -1, webauthn._N) * (z + r * self.private) % webauthn._N
        def der_int(v):
            raw = v.to_bytes((v.bit_length() + 7) // 8 or 1, "big")
            if raw[0] & 0x80:
                raw = b"\x00" + raw
            return b"\x02" + bytes([len(raw)]) + raw
        body = der_int(r) + der_int(s)
        return b"\x30" + bytes([len(body)]) + body

    def create(self, challenge: str, origin: str, rp_id: str):
        client_data = json.dumps({
            "type": "webauthn.create", "challenge": challenge,
            "origin": origin, "crossOrigin": False}).encode()
        x, y = self.public
        cose = cbor({1: 2, 3: -7, -1: 1,
                     -2: x.to_bytes(32, "big"), -3: y.to_bytes(32, "big")})
        auth_data = (hashlib.sha256(rp_id.encode()).digest()
                     + bytes([0x01 | 0x04 | 0x40])
                     + (0).to_bytes(4, "big") + bytes(16)
                     + len(self.credential_id).to_bytes(2, "big")
                     + self.credential_id + cose)
        attestation = cbor({"fmt": "none", "attStmt": {},
                            "authData": auth_data})
        return {"client_data": b64url(client_data),
                "attestation": b64url(attestation), "label": "Тест",
                "transports": ["internal"]}

    def get(self, challenge: str, origin: str, rp_id: str,
            tamper: bool = False):
        self.sign_count += 1
        client_data = json.dumps({
            "type": "webauthn.get", "challenge": challenge,
            "origin": origin, "crossOrigin": False}).encode()
        auth_data = (hashlib.sha256(rp_id.encode()).digest()
                     + bytes([0x01 | 0x04])
                     + self.sign_count.to_bytes(4, "big"))
        signature = self._sign(
            auth_data + hashlib.sha256(client_data).digest())
        if tamper:
            signature = signature[:-1] + bytes([signature[-1] ^ 1])
        return {"id": b64url(self.credential_id),
                "client_data": b64url(client_data),
                "auth_data": b64url(auth_data),
                "signature": b64url(signature)}


class PasskeyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(
            target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.origin = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def test_register_login_and_rejections(self):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": "passkey_user", "display_name": "Passkey",
                  "password": "secret123", "date_of_birth": "1990-01-01",
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        csrf = client.csrf()
        auth = FakeAuthenticator()

        status, _, body = client.request(
            "POST", "/settings/passkeys/options", json_body={},
            headers={"X-CSRF-Token": csrf})
        self.assertEqual(status, 403, body)
        status, _, body = client.request(
            "POST", "/settings/passkeys/options", json_body={"password": "secret123"},
            headers={"X-CSRF-Token": csrf})
        self.assertEqual(status, 200, body)
        options = json.loads(body)
        self.assertEqual(options["rp_id"], "127.0.0.1")

        payload = auth.create(options["challenge"], self.origin,
                              options["rp_id"])
        status, _, body = client.request(
            "POST", "/settings/passkeys/register", json_body=payload,
            headers={"X-CSRF-Token": csrf})
        self.assertEqual(status, 201, body)

        # Повторний той самий challenge — відмова.
        status, _, _ = client.request(
            "POST", "/settings/passkeys/register", json_body=payload,
            headers={"X-CSRF-Token": csrf})
        self.assertEqual(status, 400)

        # Вхід новим клієнтом лише passkey.
        guest = Client(self.port)
        status, _, body = guest.request(
            "POST", "/login/passkey/options", json_body={})
        self.assertEqual(status, 200, body)
        challenge = json.loads(body)["challenge"]

        # Підроблений підпис — 401, challenge при цьому згорає.
        bad = auth.get(challenge, self.origin, "127.0.0.1", tamper=True)
        status, _, _ = guest.request(
            "POST", "/login/passkey", json_body=bad)
        self.assertEqual(status, 401)

        # Чужий origin — 400.
        status, _, body = guest.request(
            "POST", "/login/passkey/options", json_body={})
        challenge = json.loads(body)["challenge"]
        evil = auth.get(challenge, "https://evil.example", "127.0.0.1")
        status, _, _ = guest.request(
            "POST", "/login/passkey", json_body=evil)
        self.assertEqual(status, 400)

        # Чесний вхід.
        status, _, body = guest.request(
            "POST", "/login/passkey/options", json_body={})
        challenge = json.loads(body)["challenge"]
        good = auth.get(challenge, self.origin, "127.0.0.1")
        status, _, body = guest.request(
            "POST", "/login/passkey", json_body=good)
        self.assertEqual(status, 200, body)
        self.assertIn("session", guest.cookies)
        status, _, body = guest.request("GET", "/settings")
        self.assertEqual(status, 200)
        self.assertIn("Passkeys", body)
        self.assertIn("Тест", body)
