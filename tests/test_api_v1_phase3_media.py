"""API v1 фаза 3 (залишки): партнерські ключі/скоупи в кабінеті бренду
та двофазне медіа-API (init → PUT content → споживання дописом/продуктом).
"""

import base64
import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
    "Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")


class Phase3MediaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = social_app.make_server(
            "127.0.0.1", 0, str(Path(cls.tmp.name) / "test.db"))
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever,
                         daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, username, dob="1990-01-01"):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "secret123", "date_of_birth": dob,
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def make_brand(self, username):
        client = self.register(username)
        status, _, body = client.request(
            "POST", "/settings/business",
            json_body={"is_business": "1", "business_name": "Phase3 Co",
                       "business_category": "Одяг"},
            headers={"X-CSRF-Token": client.csrf()})
        self.assertEqual(status, 200, body)
        return client

    def create_key(self, brand, scopes, name="Інтеграція"):
        payload = {"name": name}
        for sc in scopes:
            payload[f"scope_{sc}"] = "1"
        status, _, raw = brand.request(
            "POST", "/brand/partner-keys", json_body=payload,
            headers={"X-CSRF-Token": brand.csrf()})
        self.assertEqual(status, 201, raw)
        return json.loads(raw)["key"]

    def bearer(self, key):
        return {"Authorization": f"Bearer {key}"}

    def put_bytes(self, client, path, payload):
        hdrs = {"Content-Type": "application/octet-stream",
                "Accept": "application/json",
                "X-CSRF-Token": client.csrf()}
        if client.cookies:
            hdrs["Cookie"] = "; ".join(
                f"{k}={v}" for k, v in client.cookies.items())
        conn = http.client.HTTPConnection("127.0.0.1", self.port,
                                          timeout=10)
        conn.request("PUT", path, body=payload, headers=hdrs)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", errors="replace")
        conn.close()
        return resp.status, raw

    # -- партнерські ключі ------------------------------------------------

    def test_partner_key_scopes_and_revoke(self):
        brand = self.make_brand("p3_brand")
        key = self.create_key(brand, ["brand:analytics:read"])
        self.assertTrue(key.startswith("ory_pk_live_"))
        # Кабінет показує префікс і скоупи, але не секрет.
        status, _, raw = brand.request("GET", "/brand")
        self.assertEqual(status, 200, raw)
        self.assertIn("brand:analytics:read", raw)
        self.assertNotIn(key, raw)

        anon = Client(self.port)
        status, _, raw = anon.request(
            "GET", "/api/v1/brands/me/analytics", headers=self.bearer(key))
        self.assertEqual(status, 200, raw)
        self.assertIn("revenue_coins", json.loads(raw)["data"])
        # Скоупу catalog:read у ключа немає — 403 problem+json.
        status, _, raw = anon.request(
            "GET", "/api/v1/brands/me/products", headers=self.bearer(key))
        self.assertEqual(status, 403, raw)
        self.assertIn("insufficient-scope", raw)
        # Ключ не працює поза брендовими маршрутами.
        status, _, raw = anon.request(
            "GET", "/api/v1/me/wallet", headers=self.bearer(key))
        self.assertEqual(status, 401, raw)
        # Відкликання вбиває ключ одразу.
        status, _, raw = brand.request(
            "GET", "/brand")
        import re
        m = re.search(r"/brand/partner-keys/(\d+)/revoke", raw)
        self.assertIsNotNone(m)
        status, _, raw = brand.request(
            "POST", f"/brand/partner-keys/{m.group(1)}/revoke",
            data={"csrf_token": brand.csrf()})
        self.assertIn(status, (200, 303), raw)
        status, _, raw = anon.request(
            "GET", "/api/v1/brands/me/analytics", headers=self.bearer(key))
        self.assertEqual(status, 401, raw)

    def test_partner_key_catalog_write_and_minor_barrier(self):
        brand = self.make_brand("p3_catalog")
        key = self.create_key(
            brand, ["brand:catalog:read", "brand:catalog:write"])
        anon = Client(self.port)
        # Без підтвердження прав — 422.
        status, _, raw = anon.request(
            "POST", "/api/v1/brands/me/products",
            json_body={"title": "Худі P3", "slot": "hoodie"},
            headers=self.bearer(key))
        self.assertEqual(status, 422, raw)
        status, _, raw = anon.request(
            "POST", "/api/v1/brands/me/products",
            json_body={"title": "Худі P3", "slot": "hoodie",
                       "rights_confirmed": True},
            headers=self.bearer(key))
        self.assertEqual(status, 201, raw)
        self.assertEqual(json.loads(raw)["data"]["status"], "needs_photos")
        status, _, raw = anon.request(
            "GET", "/api/v1/brands/me/products", headers=self.bearer(key))
        self.assertEqual(status, 200, raw)
        self.assertEqual(len(json.loads(raw)["data"]), 1)
        # Не-бренд ключ створити не може.
        plain = self.register("p3_plain")
        status, _, raw = plain.request(
            "POST", "/brand/partner-keys",
            json_body={"name": "x", "scope_brand:catalog:read": "1"},
            headers={"X-CSRF-Token": plain.csrf()})
        self.assertEqual(status, 403, raw)
        # Неповнолітній бренд — теж ні (фінансові механіки 18+).
        minor = self.register("p3_minor", dob="2012-01-01")
        status, _, raw = minor.request(
            "POST", "/settings/business",
            json_body={"is_business": "1", "business_name": "Minor Co"},
            headers={"X-CSRF-Token": minor.csrf()})
        status, _, raw = minor.request(
            "POST", "/brand/partner-keys",
            json_body={"name": "x", "scope_brand:catalog:read": "1"},
            headers={"X-CSRF-Token": minor.csrf()})
        self.assertEqual(status, 403, raw)

    # -- двофазне медіа ----------------------------------------------------

    def test_two_phase_media_flow(self):
        user = self.register("p3_media")
        csrf = {"X-CSRF-Token": user.csrf()}
        # Фаза 1: валідація kind/size.
        status, _, raw = user.request(
            "POST", "/api/v1/media/uploads",
            json_body={"kind": "image", "size": len(PNG) + 1},
            headers=csrf)
        self.assertEqual(status, 201, raw)
        upload_id = json.loads(raw)["data"]["upload_id"]
        # Розмір не збігається з оголошеним — 400.
        status, raw = self.put_bytes(
            user, f"/api/v1/media/uploads/{upload_id}/content", PNG)
        self.assertEqual(status, 400, raw)
        # Правильний розмір: нова фаза 1 + PUT тих самих байтів двічі.
        status, _, raw = user.request(
            "POST", "/api/v1/media/uploads",
            json_body={"kind": "image", "size": len(PNG)}, headers=csrf)
        upload_id = json.loads(raw)["data"]["upload_id"]
        status, raw = self.put_bytes(
            user, f"/api/v1/media/uploads/{upload_id}/content", PNG)
        self.assertEqual(status, 201, raw)
        media_name = json.loads(raw)["data"]["media_name"]
        status, raw = self.put_bytes(
            user, f"/api/v1/media/uploads/{upload_id}/content", PNG)
        self.assertEqual(status, 200, raw)  # ідемпотентний повтор
        # Чужий статус — 404 без оракула.
        other = self.register("p3_other")
        status, _, raw = other.request(
            "GET", f"/api/v1/media/uploads/{upload_id}")
        self.assertEqual(status, 404, raw)
        status, _, raw = user.request(
            "GET", f"/api/v1/media/uploads/{upload_id}")
        self.assertEqual(json.loads(raw)["data"]["status"], "uploaded")
        # Споживання дописом: один раз.
        status, _, raw = user.request(
            "POST", "/api/v1/posts",
            json_body={"body": "Фото двофазно",
                       "media_upload_id": upload_id}, headers=csrf)
        self.assertEqual(status, 201, raw)
        status, _, raw = user.request(
            "GET", f"/api/v1/media/uploads/{upload_id}")
        self.assertEqual(json.loads(raw)["data"]["status"], "consumed")
        status, _, raw = user.request(
            "POST", "/api/v1/posts",
            json_body={"body": "Ще раз те саме медіа",
                       "media_upload_id": upload_id}, headers=csrf)
        self.assertEqual(status, 400, raw)
        # Файл реально віддається через /media.
        status, _, raw = Client(self.port).request(
            "GET", f"/media/{media_name}")
        self.assertEqual(status, 200, raw)

    def test_media_phase2_rejects_fake_image(self):
        user = self.register("p3_fake")
        status, _, raw = user.request(
            "POST", "/api/v1/media/uploads",
            json_body={"kind": "image", "size": 32},
            headers={"X-CSRF-Token": user.csrf()})
        upload_id = json.loads(raw)["data"]["upload_id"]
        status, raw = self.put_bytes(
            user, f"/api/v1/media/uploads/{upload_id}/content",
            b"<svg onload=alert(1)>...........")
        self.assertEqual(status, 400, raw)


if __name__ == "__main__":
    unittest.main()
